from __future__ import annotations

import json
from typing import Any

from .config import OpenAIConfig
from .models import ProductPage, Review
from .strategy import ReviewStrategist


class LLMReviewStrategist:
    def __init__(self, config: OpenAIConfig) -> None:
        self.config = config
        self.fallback = ReviewStrategist()

    def select(self, product: ProductPage, amount: int = 3) -> list[Review]:
        if not self.config.enabled:
            return self.fallback.select(product.reviews, amount=amount)

        try:
            selected = self._select_with_openai(product, amount)
        except Exception:
            return self.fallback.select(product.reviews, amount=amount)

        if len(selected) < amount:
            return self.fallback.select(product.reviews, amount=amount)
        return selected

    def _select_with_openai(self, product: ProductPage, amount: int) -> list[Review]:
        from openai import OpenAI

        usable_reviews = [
            review for review in product.reviews if 7 <= len(review.text.split()) <= 95
        ]
        payload = {
            "product_name": product.product_name,
            "reviews": [
                {
                    "id": index,
                    "text": review.text,
                    "author": review.author,
                    "rating": review.rating,
                }
                for index, review in enumerate(usable_reviews[:80])
            ],
        }

        client = OpenAI(api_key=self.config.api_key)
        response = client.responses.create(
            model=self.config.analysis_model,
            input=[
                {
                    "role": "system",
                    "content": (
                        "Voce e um estrategista de performance criativa para ecommerce. "
                        "Escolha reviews reais com maior potencial de conversao. "
                        "Valorize especificidade, emocao, quebra de objecao, prova de uso "
                        "e diversidade de angulos. Responda somente JSON valido."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        "Selecione exatamente "
                        f"{amount} reviews para virar criativos de ads. "
                        "Retorne este formato: "
                        '{"selected":[{"id":0,"angle":"...","score":9.5,'
                        '"why":"...","headline":"...","body":"...","cta":"..."}]}\n\n'
                        + json.dumps(payload, ensure_ascii=False)
                    ),
                },
            ],
        )

        parsed = json.loads(response.output_text)
        selections = parsed.get("selected", [])
        return self._hydrate_reviews(usable_reviews, selections, amount)

    def _hydrate_reviews(
        self, reviews: list[Review], selections: list[dict[str, Any]], amount: int
    ) -> list[Review]:
        selected: list[Review] = []
        for item in selections:
            try:
                review = reviews[int(item["id"])]
            except (KeyError, TypeError, ValueError, IndexError):
                continue
            review.angle = str(item.get("angle") or "Prova social direta")
            try:
                review.score = float(item.get("score") or 0)
            except (TypeError, ValueError):
                review.score = 0
            selected.append(review)
            if len(selected) == amount:
                break
        return selected
