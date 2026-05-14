from __future__ import annotations

from .config import OpenAIConfig, load_openai_config
from .creative import BrandDesigner, CreativeProducer
from .extractor import ProductPageScout
from .llm_strategy import LLMReviewStrategist
from .models import Campaign
from .strategy import ReviewStrategist


class ReviewCreativeTeam:
    def __init__(
        self,
        max_reviews: int = 80,
        use_openai_analysis: bool = False,
        openai_config: OpenAIConfig | None = None,
    ) -> None:
        self.openai_config = openai_config or load_openai_config()
        self.scout = ProductPageScout(max_reviews=max_reviews)
        self.strategist = (
            LLMReviewStrategist(self.openai_config)
            if use_openai_analysis
            else ReviewStrategist()
        )
        self.designer = BrandDesigner()
        self.producer = CreativeProducer()

    async def run(self, product_url: str) -> Campaign:
        product = await self.scout.extract(product_url)
        if isinstance(self.strategist, LLMReviewStrategist):
            selected_reviews = self.strategist.select(product, amount=3)
        else:
            selected_reviews = self.strategist.select(product.reviews, amount=3)
        if len(selected_reviews) < 3:
            raise RuntimeError(
                "Could not find at least 3 usable reviews on the product page."
            )
        brand = self.designer.build(product)
        creatives = self.producer.produce(product, brand, selected_reviews)
        return Campaign(
            product=product,
            brand=brand,
            selected_reviews=selected_reviews,
            creatives=creatives,
        )
