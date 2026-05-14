from __future__ import annotations

import base64
import mimetypes
import tempfile
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

from .config import OpenAIConfig
from .models import BrandIdentity, Creative, ProductPage


class OpenAIImageProducer:
    def __init__(self, config: OpenAIConfig) -> None:
        self.config = config

    def generate(
        self,
        product: ProductPage,
        brand: BrandIdentity,
        creatives: list[Creative],
        out_dir: Path,
    ) -> None:
        if not self.config.enabled:
            raise RuntimeError("OPENAI_API_KEY is required to generate images.")
        if not product.product_image:
            raise RuntimeError("Product image was not found on the product page.")

        product_image_path = self._download_product_image(product.product_image)
        try:
            for creative in creatives:
                output_path = out_dir / f"{creative.slug}.png"
                self._generate_one(product, brand, creative, product_image_path, output_path)
                creative.image_path = str(output_path)
        finally:
            product_image_path.unlink(missing_ok=True)

    def _generate_one(
        self,
        product: ProductPage,
        brand: BrandIdentity,
        creative: Creative,
        product_image_path: Path,
        output_path: Path,
    ) -> None:
        from openai import OpenAI

        client = OpenAI(api_key=self.config.api_key)
        prompt = self._build_prompt(product, brand, creative)

        with product_image_path.open("rb") as image_file:
            result = client.images.edit(
                model=self.config.image_model,
                image=image_file,
                prompt=prompt,
                size=self.config.image_size,
                quality=self.config.image_quality,
            )

        image_data = result.data[0]
        if getattr(image_data, "b64_json", None):
            output_path.write_bytes(base64.b64decode(image_data.b64_json))
            return
        if getattr(image_data, "url", None):
            with urllib.request.urlopen(image_data.url, timeout=60) as response:
                output_path.write_bytes(response.read())
            return
        raise RuntimeError("OpenAI image response did not include image bytes or URL.")

    def _build_prompt(
        self, product: ProductPage, brand: BrandIdentity, creative: Creative
    ) -> str:
        return f"""
Create a premium square ecommerce ad creative in Portuguese for Meta Ads.

Use the input image as the product photo/reference. Keep the product recognizable and central.
Follow the ecommerce brand identity inferred from the product page:
- primary color: {brand.primary_color}
- secondary color: {brand.secondary_color}
- accent color: {brand.accent_color}

Ad strategy:
- product: {product.product_name}
- conversion angle: {creative.angle}
- headline: {creative.headline}
- supporting line: {creative.body}
- customer review proof: "{creative.proof}"
- CTA: {creative.cta}

Visual direction:
- premium direct-response ecommerce layout
- high legibility on mobile
- clean product lighting
- strong contrast
- no fake app UI, no price claim, no discount claim
- include the customer review as a testimonial quote
- keep text short and readable
""".strip()

    def _download_product_image(self, image_url: str) -> Path:
        suffix = Path(urlparse(image_url).path).suffix
        if not suffix:
            content_type = mimetypes.guess_type(image_url)[0] or "image/png"
            suffix = mimetypes.guess_extension(content_type) or ".png"

        target = Path(tempfile.NamedTemporaryFile(delete=False, suffix=suffix).name)
        parsed = urlparse(image_url)
        if parsed.scheme == "file":
            source = Path(parsed.path)
            target.write_bytes(source.read_bytes())
            return target

        request = urllib.request.Request(
            image_url,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        with urllib.request.urlopen(request, timeout=45) as response:
            target.write_bytes(response.read())
        return target
