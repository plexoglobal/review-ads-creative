from __future__ import annotations

import re

from .models import Review


ANGLE_RULES = [
    (
        "Prova de qualidade",
        ["qualidade", "material", "acabamento", "resistente", "duravel", "durável"],
    ),
    (
        "Resultado na pratica",
        ["funcionou", "resultado", "resolveu", "melhorou", "perfeito", "serviu"],
    ),
    (
        "Compra sem arrependimento",
        ["recomendo", "compraria", "vale", "satisfeito", "satisfeita", "amei"],
    ),
    (
        "Entrega e experiencia",
        ["entrega", "chegou", "rapido", "rápido", "embalado", "prazo"],
    ),
    (
        "Presente certeiro",
        ["presente", "esposa", "marido", "filho", "filha", "mae", "mãe", "pai"],
    ),
]

POWER_WORDS = {
    "amei",
    "perfeito",
    "excelente",
    "recomendo",
    "maravilhoso",
    "melhor",
    "qualidade",
    "surpreendeu",
    "resolveu",
    "lindo",
    "confortavel",
    "confortável",
}


class ReviewStrategist:
    def select(self, reviews: list[Review], amount: int = 3) -> list[Review]:
        scored = [self._score(review) for review in reviews if self._is_usable(review)]
        scored.sort(key=lambda review: review.score, reverse=True)
        return self._diversify_angles(scored, amount)

    def _is_usable(self, review: Review) -> bool:
        words = review.text.split()
        return 7 <= len(words) <= 85

    def _score(self, review: Review) -> Review:
        text = review.text.lower()
        score = 0.0
        word_count = len(text.split())
        score += max(0, 30 - abs(word_count - 28)) * 0.15
        score += sum(2.0 for word in POWER_WORDS if word in text)
        score += 2.5 if review.rating and review.rating >= 4.5 else 0
        score += 1.0 if re.search(r"\b(eu|meu|minha|uso|comprei)\b", text) else 0
        score += 1.0 if any(char in review.text for char in ["!", "😍", "👏"]) else 0

        angle, angle_score = self._infer_angle(text)
        review.angle = angle
        review.score = score + angle_score
        return review

    def _infer_angle(self, text: str) -> tuple[str, float]:
        best_angle = "Prova social direta"
        best_score = 0.0
        for angle, markers in ANGLE_RULES:
            score = sum(1.25 for marker in markers if marker in text)
            if score > best_score:
                best_angle = angle
                best_score = score
        return best_angle, best_score

    def _diversify_angles(self, reviews: list[Review], amount: int) -> list[Review]:
        selected: list[Review] = []
        used_angles: set[str] = set()
        for review in reviews:
            if review.angle not in used_angles:
                selected.append(review)
                used_angles.add(review.angle or "")
            if len(selected) == amount:
                return selected
        for review in reviews:
            if review not in selected:
                selected.append(review)
            if len(selected) == amount:
                break
        return selected
