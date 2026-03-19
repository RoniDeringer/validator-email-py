from __future__ import annotations

import io
import re


class ExtractError(RuntimeError):
    pass


def _is_pdf(filename: str | None, content_type: str | None, data: bytes) -> bool:
    if filename and filename.lower().endswith(".pdf"):
        return True
    if content_type and content_type.lower() == "application/pdf":
        return True
    return data[:4] == b"%PDF"


def extract_text_from_bytes(filename: str | None, content_type: str | None, data: bytes) -> str:
    if not data:
        return ""

    if _is_pdf(filename, content_type, data):
        try:
            from pypdf import PdfReader
        except Exception as e:
            raise ExtractError("Dependência 'pypdf' não instalada para ler PDF.") from e

        try:
            reader = PdfReader(io.BytesIO(data))
            parts: list[str] = []
            for page in reader.pages:
                page_text = page.extract_text() or ""
                parts.append(page_text)
            text = "\n".join(parts)
        except Exception as e:
            raise ExtractError("Falha ao extrair texto do PDF.") from e

        return _normalize_whitespace(text)

    # TXT (ou qualquer coisa que não seja PDF)
    text = _decode_text(data)
    return _normalize_whitespace(text)


def _decode_text(data: bytes) -> str:
    # Tenta UTF-8 e cai para latin-1 para reduzir chance de quebra em input real.
    for enc in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


_WS_RE = re.compile(r"[\t\r\f\v]+")


def _normalize_whitespace(text: str) -> str:
    text = (text or "").strip()
    text = _WS_RE.sub(" ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
