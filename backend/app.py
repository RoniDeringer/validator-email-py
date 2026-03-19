from __future__ import annotations

import logging
import time
import uuid

from fastapi import FastAPI, File, Form, HTTPException, UploadFile, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend.ai.openai_chat import OpenAIChatLLM
from backend.classification.classifier import LocalEmailClassifier
from backend.config import load_settings
from backend.nlp.extract import ExtractError, extract_text_from_bytes
from backend.replies import build_template_reply


settings = load_settings()

logging.basicConfig(
    level=getattr(logging, settings.log_level, logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("email_classifier")

app = FastAPI(title="Email Classifier", version="0.1.0")

# Permite front em Apache (XAMPP) chamar o backend em dev.
# Em produção, prefira mesma origem (servir o front pelo FastAPI) e/ou restrinja origens.
if settings.app_env.strip().lower() != "prod":
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost",
            "http://127.0.0.1",
            "http://localhost:80",
            "http://127.0.0.1:80",
            "http://localhost:8000",
            "http://127.0.0.1:8000",
        ],
        allow_credentials=False,
        allow_methods=["POST", "GET", "OPTIONS"],
        allow_headers=["*"]
    )

# Servir o front pelo próprio backend (mesma origem, sem CORS).
app.mount("/assets", StaticFiles(directory="assets"), name="assets")


class ProcessEmailResponse(BaseModel):
    category: str
    reply: str
    confidence: float | None = None
    provider: str
    demo: bool = False

    # Observabilidade/diagnóstico (útil em dev e para a banca)
    request_id: str | None = None
    trace: list[str] | None = None
    debug: dict[str, object] | None = None


_classifier = LocalEmailClassifier()
_llm = OpenAIChatLLM(settings) if settings.openai_api_key else None


def _trace_enabled() -> bool:
    return settings.app_env.strip().lower() != "prod"


def _is_pdf(filename: str | None, content_type: str | None, data: bytes) -> bool:
    filename = (filename or "").lower()
    content_type = (content_type or "").lower()
    if filename.endswith(".pdf"):
        return True
    if content_type == "application/pdf":
        return True
    return data[:4] == b"%PDF"


@app.get("/")
def index():
    return FileResponse("index.html")


@app.get("/index.html")
def index_html():
    return FileResponse("index.html")

@app.get("/results.html")
def results_page():
    return FileResponse("results.html")


@app.get("/health")
def health():
    return {
        "ok": True,
        "app_env": settings.app_env,
        "llm_mode": settings.llm_mode,
        "llm_enabled": settings.openai_api_key is not None,
        "openai_model": settings.openai_model,
        "max_upload_mb": settings.max_upload_mb,
        "log_level": settings.log_level,
    }


@app.post("/api/process-email", response_model=ProcessEmailResponse)
async def process_email(
    response: Response,
    source: str = Form(...),
    subject: str = Form(""),
    from_email: str = Form("", alias="from"),
    text: str = Form(""),
    file: UploadFile | None = File(None),
):
    request_id = uuid.uuid4().hex
    response.headers["X-Request-Id"] = request_id

    started = time.perf_counter()
    trace: list[str] = []

    def add(step: str) -> None:
        trace.append(step)
        logger.info("[%s] %s", request_id, step)

    source = (source or "").strip().lower()
    subject = (subject or "").strip()
    from_email = (from_email or "").strip()

    has_openai_key = settings.openai_api_key is not None
    add(
        "init: source="
        + source
        + " llm_mode="
        + settings.llm_mode
        + " llm_enabled="
        + str(has_openai_key)
        + " model="
        + settings.openai_model
    )

    raw_text = ""
    filename: str | None = None
    content_type: str | None = None
    file_kind: str | None = None
    file_bytes: int | None = None

    if source == "text":
        raw_text = (text or "").strip()
        add(f"input(text): chars={len(raw_text)}")
        if not raw_text:
            add("error: missing text")
            raise HTTPException(status_code=400, detail="text is required when source=text")

    elif source == "file":
        if file is None:
            add("error: missing file")
            raise HTTPException(status_code=400, detail="file is required when source=file")

        filename = file.filename
        content_type = file.content_type
        add(f"lendo arquivo: {filename} (content_type={content_type})")

        data = await file.read()
        file_bytes = len(data)
        add(f"arquivo lido: bytes={file_bytes}")
        max_bytes = int(settings.max_upload_mb) * 1024 * 1024
        if file_bytes > max_bytes:
            add(f"error: file too large bytes={file_bytes} max_bytes={max_bytes}")
            raise HTTPException(status_code=413, detail=f"file too large (max {settings.max_upload_mb}MB)")

        file_kind = "pdf" if _is_pdf(filename, content_type, data) else "txt"
        add(f"arquivo identificado como {file_kind}; iniciando processamento")
        add(
            "input(file): filename="
            + str(filename)
            + " content_type="
            + str(content_type)
            + " kind="
            + file_kind
            + " bytes="
            + str(file_bytes)
        )

        try:
            add(f"extração: iniciando (tipo={file_kind})")
            raw_text = extract_text_from_bytes(filename, content_type, data)
        except ExtractError as e:
            add(f"error: extract failed: {e}")
            raise HTTPException(status_code=400, detail=str(e)) from e

        add(f"extract: ok chars={len(raw_text)}")
        add("texto extraído: iniciando classificação")
        if not raw_text:
            add("error: extract returned empty")
            raise HTTPException(status_code=400, detail="could not extract text from file")

    else:
        add("error: invalid source")
        raise HTTPException(status_code=400, detail="invalid source (expected 'file' or 'text')")

    local = _classifier.classify(raw_text)
    category = local.category
    confidence: float | None = local.confidence
    token_count = len(local.cleaned_text.split()) if local.cleaned_text else 0
    add(f"classify(local): category={category} confidence={confidence:.3f} tokens={token_count}")

    reply = build_template_reply(category, subject)
    add(f"reply(template): chars={len(reply)}")

    provider = "local"
    demo = True
    llm_used = False
    llm_error: str | None = None

    if _llm is None:
        add("ia: desativada (OPENAI_API_KEY ausente) -> usando baseline local")
    elif settings.llm_mode == "off":
        add("ia: desativada (LLM_MODE=off) -> usando baseline local")


    # Se houver LLM, tenta enriquecer (classificação e/ou resposta).
    if settings.llm_mode != "off" and _llm is not None:
        add("ia(OpenAI): enviando request (classificar + resposta)")
        try:
            llm_out = await _llm.classify_and_reply(subject=subject, from_email=from_email, text=raw_text)
            llm_used = True
            add(
                "llm: ok category="
                + llm_out.category
                + " reply_chars="
                + str(len(llm_out.reply))
                + " confidence="
                + ("null" if llm_out.confidence is None else f"{llm_out.confidence:.3f}")
            )

            if settings.llm_mode in {"classify", "both"}:
                category = llm_out.category
                confidence = llm_out.confidence
            if settings.llm_mode in {"reply", "both"}:
                reply = llm_out.reply

            provider = "openai"
            demo = False
        except Exception as e:
            llm_error = f"{type(e).__name__}: {str(e)[:220]}"
            add(f"llm: failed {llm_error} -> fallback local")
            if "empty content" in (llm_error or "").lower():
                add("ia(OpenAI): resposta vazia (content vazio) -> fallback local")

    elapsed_ms = int((time.perf_counter() - started) * 1000)
    add(f"done: provider={provider} demo={demo} elapsed_ms={elapsed_ms}")

    debug: dict[str, object] | None = None
    trace_out: list[str] | None = None
    if _trace_enabled():
        debug = {
            "app_env": settings.app_env,
            "source": source,
            "subject_present": bool(subject),
            "from_present": bool(from_email),
            "filename": filename,
            "content_type": content_type,
            "file_kind": file_kind,
            "file_bytes": file_bytes,
            "extracted_chars": len(raw_text),
            "local_tokens": token_count,
            "llm_enabled": has_openai_key,
            "openai_key_present": has_openai_key,
            "llm_mode": settings.llm_mode,
            "llm_used": llm_used,
            "llm_error": llm_error,
            "model": settings.openai_model,
            "provider": provider,
            "elapsed_ms": elapsed_ms,
        }
        trace_out = trace

    return ProcessEmailResponse(
        category=category,
        reply=reply,
        confidence=confidence,
        provider=provider,
        demo=demo,
        request_id=request_id,
        trace=trace_out,
        debug=debug,
    )




