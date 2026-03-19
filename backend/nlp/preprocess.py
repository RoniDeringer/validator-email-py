from __future__ import annotations

import re
from dataclasses import dataclass


_STOPWORDS_PT = {
    "a",
    "à",
    "agora",
    "aí",
    "ainda",
    "além",
    "algo",
    "algum",
    "alguma",
    "algumas",
    "alguns",
    "ao",
    "aos",
    "após",
    "as",
    "até",
    "bem",
    "boa",
    "bom",
    "com",
    "como",
    "contra",
    "da",
    "das",
    "de",
    "dela",
    "dele",
    "deles",
    "demais",
    "depois",
    "do",
    "dos",
    "e",
    "ela",
    "ele",
    "eles",
    "em",
    "entre",
    "era",
    "essa",
    "esse",
    "esta",
    "este",
    "eu",
    "faz",
    "foi",
    "for",
    "há",
    "isso",
    "isto",
    "já",
    "la",
    "lá",
    "lhe",
    "lhes",
    "mais",
    "mas",
    "me",
    "mesmo",
    "meu",
    "minha",
    "muito",
    "na",
    "não",
    "nas",
    "nem",
    "no",
    "nos",
    "nós",
    "o",
    "os",
    "ou",
    "para",
    "pela",
    "pelas",
    "pelo",
    "pelos",
    "por",
    "porque",
    "qual",
    "quando",
    "que",
    "se",
    "sem",
    "ser",
    "seu",
    "sua",
    "suas",
    "são",
    "também",
    "te",
    "tem",
    "tendo",
    "tenho",
    "ter",
    "toda",
    "todas",
    "todo",
    "todos",
    "um",
    "uma",
    "umas",
    "uns",
    "você",
    "vocês",
}

_WORD_RE = re.compile(r"[a-zA-ZÀ-ÿ0-9_]+", re.UNICODE)


@dataclass(frozen=True)
class PreprocessResult:
    cleaned_text: str
    tokens: list[str]


def _try_get_stemmer():
    try:
        import snowballstemmer

        return snowballstemmer.stemmer("portuguese")
    except Exception:
        return None


_STEMMER = _try_get_stemmer()


def preprocess_text(text: str) -> PreprocessResult:
    text = (text or "").strip()
    lowered = text.lower()

    tokens = [m.group(0) for m in _WORD_RE.finditer(lowered)]
    tokens = [t for t in tokens if t and t not in _STOPWORDS_PT and len(t) > 1]

    if _STEMMER is not None and tokens:
        try:
            tokens = _STEMMER.stemWords(tokens)
        except Exception:
            pass

    cleaned_text = " ".join(tokens)
    return PreprocessResult(cleaned_text=cleaned_text, tokens=tokens)
