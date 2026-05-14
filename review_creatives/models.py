from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Review:
    text: str
    author: str | None = None
    rating: float | None = None
    title: str | None = None
    source: str | None = None
    score: float = 0.0
    angle: str | None = None


@dataclass
class ProductPage:
    url: str
    title: str
    product_name: str
    product_image: str | None
    logo_url: str | None
    colors: list[str]
    reviews: list[Review] = field(default_factory=list)


@dataclass
class BrandIdentity:
    primary_color: str
    secondary_color: str
    accent_color: str
    text_color: str
    background_color: str
    logo_url: str | None


@dataclass
class Creative:
    slug: str
    angle: str
    headline: str
    body: str
    proof: str
    cta: str
    review: Review
    html: str
    image_path: str | None = None


@dataclass
class Campaign:
    product: ProductPage
    brand: BrandIdentity
    selected_reviews: list[Review]
    creatives: list[Creative]
