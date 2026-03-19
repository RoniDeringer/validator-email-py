from __future__ import annotations

from dataclasses import dataclass
import math
from collections import Counter


@dataclass(frozen=True)
class NBResult:
    label: str
    prob: float


class NaiveBayesTextClassifier:
    def __init__(self, labels: list[str], alpha: float = 1.0):
        if len(labels) < 2:
            raise ValueError("expected >= 2 labels")
        self._labels = labels
        self._alpha = alpha
        self._vocab: set[str] = set()
        self._class_token_counts: dict[str, Counter[str]] = {l: Counter() for l in labels}
        self._class_total_tokens: dict[str, int] = {l: 0 for l in labels}
        self._class_doc_counts: dict[str, int] = {l: 0 for l in labels}
        self._total_docs: int = 0

    def fit(self, docs: list[tuple[list[str], str]]) -> "NaiveBayesTextClassifier":
        for tokens, label in docs:
            if label not in self._class_token_counts:
                raise ValueError(f"unknown label: {label}")
            self._total_docs += 1
            self._class_doc_counts[label] += 1
            counts = Counter(tokens)
            self._class_token_counts[label].update(counts)
            self._class_total_tokens[label] += sum(counts.values())
            self._vocab.update(counts.keys())
        return self

    def predict_proba(self, tokens: list[str]) -> dict[str, float]:
        if self._total_docs == 0:
            raise RuntimeError("model not fitted")

        vocab_size = max(len(self._vocab), 1)
        token_counts = Counter(tokens)

        log_probs: dict[str, float] = {}
        for label in self._labels:
            prior = self._class_doc_counts[label] / self._total_docs
            logp = math.log(prior + 1e-12)

            denom = self._class_total_tokens[label] + self._alpha * vocab_size
            class_counts = self._class_token_counts[label]

            for tok, c in token_counts.items():
                num = class_counts.get(tok, 0) + self._alpha
                logp += c * math.log(num / denom)

            log_probs[label] = logp

        # Softmax
        m = max(log_probs.values())
        exps = {k: math.exp(v - m) for k, v in log_probs.items()}
        s = sum(exps.values())
        return {k: (v / s) for k, v in exps.items()}

    def predict(self, tokens: list[str]) -> NBResult:
        probs = self.predict_proba(tokens)
        label = max(probs, key=probs.get)
        return NBResult(label=label, prob=float(probs[label]))
