from __future__ import annotations

from dataclasses import dataclass
import json
import re
from typing import Any

import httpx

from backend.config import Settings


@dataclass(frozen=True)
class LLMResult:
    category: str
    reply: str
    confidence: float | None
    raw_provider_text: str


class OpenAIChatLLM:
    def __init__(self, settings: Settings):
        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required")
        self._settings = settings

    async def classify_and_reply(self, *, subject: str, from_email: str, text: str) -> LLMResult:
        system = (
            "Você é um assistente que classifica emails corporativos em 'Produtivo' ou 'Improdutivo' "
            "e sugere uma resposta curta e profissional em português. "
            "Responda APENAS com um JSON válido, sem markdown, sem texto extra."
        )

        user = (
            "Classifique e sugira resposta.\n\n"
            f"Assunto: {subject or '(vazio)'}\n"
            f"Remetente: {from_email or '(vazio)'}\n\n"
            "Email:\n"
            f"{text}\n\n"
            "Formato obrigatório do JSON:\n"
            "{\"category\":\"Produtivo|Improdutivo\",\"reply\":\"...\",\"confidence\":0.0}"
        )

        payload: dict[str, Any] = {
            "model": self._settings.openai_model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0.2,
        }

        url = f"{self._settings.openai_base_url}/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self._settings.openai_api_key}",
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient(timeout=self._settings.openai_timeout_s) as client:
            resp = await client.post(url, headers=headers, json=payload)

        if resp.status_code in (401, 403):
            raise RuntimeError("Authentication failed (401/403). Check OPENAI_API_KEY.")

        if resp.status_code >= 400:
            raise RuntimeError(f"OpenAI error {resp.status_code}: {resp.text[:500]}")

        data = resp.json()
        content = (
            (data.get("choices") or [{}])[0].get("message") or {}
        ).get("content")
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("OpenAI returned empty content")

        obj = _extract_json_object(content)
        category = str(obj.get("category", "")).strip()
        reply = str(obj.get("reply", "")).strip()
        confidence = obj.get("confidence")
        if confidence is not None:
            try:
                confidence = float(confidence)
            except Exception:
                confidence = None

        if category not in {"Produtivo", "Improdutivo"}:
            raise RuntimeError("Invalid category from LLM")
        if not reply:
            raise RuntimeError("Empty reply from LLM")

        return LLMResult(category=category, reply=reply, confidence=confidence, raw_provider_text=content)


_JSON_RE = re.compile(r"\{[\s\S]*\}")


def _extract_json_object(text: str) -> dict[str, Any]:
    text = text.strip()

    # Primeiro tenta parse direto.
    try:
        v = json.loads(text)
        if isinstance(v, dict):
            return v
    except Exception:
        pass

    # Depois pega o maior bloco entre chaves.
    m = _JSON_RE.search(text)
    if not m:
        raise RuntimeError("LLM did not return JSON")

    candidate = m.group(0)
    try:
        v = json.loads(candidate)
    except Exception as e:
        raise RuntimeError("Failed to parse JSON from LLM") from e

    if not isinstance(v, dict):
        raise RuntimeError("LLM JSON is not an object")
    return v


