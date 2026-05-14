from __future__ import annotations

import json
import re
import urllib.request
from html.parser import HTMLParser
from typing import Any

from .models import ProductPage, Review
from .utils import absolute_url, clean_text, extract_hex_colors


class MetadataParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title = ""
        self._in_title = False
        self.meta: dict[str, str] = {}
        self.links: list[dict[str, str]] = []
        self.images: list[str] = []
        self.scripts: list[str] = []
        self._script_buffer: list[str] | None = None
        self.body_text_chunks: list[str] = []
        self._capture_text = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = {key.lower(): value or "" for key, value in attrs}
        if tag == "title":
            self._in_title = True
        elif tag == "meta":
            key = attr.get("property") or attr.get("name")
            content = attr.get("content")
            if key and content:
                self.meta[key.lower()] = content
        elif tag == "link":
            self.links.append(attr)
        elif tag == "img":
            src = attr.get("src") or attr.get("data-src") or attr.get("data-original")
            if src:
                self.images.append(src)
        elif tag == "script":
            script_type = attr.get("type", "").lower()
            if "ld+json" in script_type or not script_type:
                self._script_buffer = []
        elif tag in {"p", "span", "div", "blockquote", "h1", "h2", "h3"}:
            self._capture_text = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False
        elif tag == "script" and self._script_buffer is not None:
            script = clean_text(" ".join(self._script_buffer))
            if script:
                self.scripts.append(script)
            self._script_buffer = None
        elif tag in {"p", "span", "div", "blockquote", "h1", "h2", "h3"}:
            self._capture_text = False

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title += data
        if self._script_buffer is not None:
            self._script_buffer.append(data)
        if self._capture_text:
            text = clean_text(data)
            if len(text) > 20:
                self.body_text_chunks.append(text)


class ProductPageScout:
    def __init__(self, max_reviews: int = 80) -> None:
        self.max_reviews = max_reviews

    async def extract(self, url: str) -> ProductPage:
        html = await self._fetch_rendered_html(url)
        if not html:
            html = self._fetch_static_html(url)
        return self._parse(url, html)

    async def _fetch_rendered_html(self, url: str) -> str | None:
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            return None

        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(headless=True)
            page = await browser.new_page(viewport={"width": 1440, "height": 1200})
            await page.goto(url, wait_until="networkidle", timeout=45000)
            await self._try_reveal_reviews(page)
            html = await page.content()
            await browser.close()
            return html

    async def _try_reveal_reviews(self, page: Any) -> None:
        labels = ["reviews", "avaliacoes", "avaliações", "depoimentos", "comentarios"]
        for label in labels:
            locator = page.get_by_text(re.compile(label, re.I)).first
            try:
                if await locator.count():
                    await locator.click(timeout=1500)
                    await page.wait_for_timeout(800)
            except Exception:
                continue
        await page.mouse.wheel(0, 4000)
        await page.wait_for_timeout(1000)

    def _fetch_static_html(self, url: str) -> str:
        request = urllib.request.Request(
            url,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
                )
            },
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.read().decode("utf-8", errors="replace")

    def _parse(self, url: str, raw_html: str) -> ProductPage:
        parser = MetadataParser()
        parser.feed(raw_html)

        json_objects = self._extract_json_objects(parser.scripts)
        reviews = self._extract_reviews(json_objects)
        reviews.extend(self._extract_review_like_text(parser.body_text_chunks))
        reviews = self._dedupe_reviews(reviews)[: self.max_reviews]

        product_name = self._extract_product_name(parser, json_objects)
        product_image = self._extract_product_image(url, parser, json_objects)
        logo_url = self._extract_logo(url, parser)
        colors = extract_hex_colors(raw_html)

        return ProductPage(
            url=url,
            title=clean_text(parser.title),
            product_name=product_name,
            product_image=product_image,
            logo_url=logo_url,
            colors=colors,
            reviews=reviews,
        )

    def _extract_json_objects(self, scripts: list[str]) -> list[Any]:
        objects: list[Any] = []
        for script in scripts:
            if "{" not in script or "}" not in script:
                continue
            try:
                parsed = json.loads(script)
            except json.JSONDecodeError:
                continue
            if isinstance(parsed, list):
                objects.extend(parsed)
            else:
                objects.append(parsed)
        return objects

    def _extract_reviews(self, objects: list[Any]) -> list[Review]:
        reviews: list[Review] = []

        def walk(node: Any) -> None:
            if isinstance(node, dict):
                node_type = node.get("@type")
                if isinstance(node_type, list):
                    is_review = "Review" in node_type
                else:
                    is_review = node_type == "Review"
                if is_review:
                    review = self._review_from_jsonld(node)
                    if review:
                        reviews.append(review)
                for value in node.values():
                    walk(value)
            elif isinstance(node, list):
                for item in node:
                    walk(item)

        for obj in objects:
            walk(obj)
        return reviews

    def _review_from_jsonld(self, node: dict[str, Any]) -> Review | None:
        text = clean_text(node.get("reviewBody") or node.get("description"))
        if len(text) < 35:
            return None
        author = node.get("author")
        if isinstance(author, dict):
            author = author.get("name")
        rating_value = None
        rating = node.get("reviewRating")
        if isinstance(rating, dict):
            try:
                rating_value = float(rating.get("ratingValue"))
            except (TypeError, ValueError):
                rating_value = None
        return Review(
            text=text,
            author=clean_text(author),
            rating=rating_value,
            title=clean_text(node.get("name")),
            source="json-ld",
        )

    def _extract_review_like_text(self, chunks: list[str]) -> list[Review]:
        markers = [
            "comprei",
            "produto",
            "qualidade",
            "recomendo",
            "amei",
            "gostei",
            "entrega",
            "funcionou",
            "uso",
            "estrela",
        ]
        reviews: list[Review] = []
        for chunk in chunks:
            text = clean_text(chunk)
            lowered = text.lower()
            if 45 <= len(text) <= 480 and any(marker in lowered for marker in markers):
                reviews.append(Review(text=text, source="page-text"))
        return reviews

    def _dedupe_reviews(self, reviews: list[Review]) -> list[Review]:
        seen: set[str] = set()
        unique: list[Review] = []
        for review in reviews:
            key = re.sub(r"\W+", "", review.text.lower())[:120]
            if key and key not in seen:
                seen.add(key)
                unique.append(review)
        return unique

    def _extract_product_name(self, parser: MetadataParser, objects: list[Any]) -> str:
        for obj in objects:
            product = self._find_type(obj, "Product")
            if product and product.get("name"):
                return clean_text(product.get("name"))
        return clean_text(
            parser.meta.get("og:title")
            or parser.meta.get("twitter:title")
            or parser.title
            or "Produto"
        )

    def _extract_product_image(
        self, url: str, parser: MetadataParser, objects: list[Any]
    ) -> str | None:
        for obj in objects:
            product = self._find_type(obj, "Product")
            if product and product.get("image"):
                image = product["image"]
                if isinstance(image, list):
                    image = image[0] if image else None
                elif isinstance(image, dict):
                    image = image.get("url")
                return absolute_url(url, image)
        image = parser.meta.get("og:image") or parser.meta.get("twitter:image")
        if image:
            return absolute_url(url, image)
        return absolute_url(url, parser.images[0]) if parser.images else None

    def _extract_logo(self, url: str, parser: MetadataParser) -> str | None:
        for link in parser.links:
            rel = link.get("rel", "").lower()
            if "icon" in rel and link.get("href"):
                return absolute_url(url, link.get("href"))
        return None

    def _find_type(self, node: Any, node_type: str) -> dict[str, Any] | None:
        if isinstance(node, dict):
            current_type = node.get("@type")
            if current_type == node_type or (
                isinstance(current_type, list) and node_type in current_type
            ):
                return node
            for value in node.values():
                found = self._find_type(value, node_type)
                if found:
                    return found
        elif isinstance(node, list):
            for item in node:
                found = self._find_type(item, node_type)
                if found:
                    return found
        return None
