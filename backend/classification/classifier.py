from __future__ import annotations

from dataclasses import dataclass

from backend.classification.nb import NaiveBayesTextClassifier
from backend.classification.training_data import SAMPLES
from backend.nlp.preprocess import preprocess_text


@dataclass(frozen=True)
class LocalClassification:
    category: str
    confidence: float
    cleaned_text: str


class LocalEmailClassifier:
    def __init__(self) -> None:
        self._model = NaiveBayesTextClassifier(labels=["Produtivo", "Improdutivo"], alpha=1.0)

        docs: list[tuple[list[str], str]] = []
        for text, label in SAMPLES:
            pre = preprocess_text(text)
            docs.append((pre.tokens, label))

        self._model.fit(docs)

    def classify(self, text: str) -> LocalClassification:
        pre = preprocess_text(text)
        if not pre.tokens:
            # Se não tem tokens, assume improdutivo com baixa confiança.
            return LocalClassification(category="Improdutivo", confidence=0.51, cleaned_text=pre.cleaned_text)

        pred = self._model.predict(pre.tokens)
        return LocalClassification(category=pred.label, confidence=float(pred.prob), cleaned_text=pre.cleaned_text)
