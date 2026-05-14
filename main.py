from __future__ import annotations

import argparse
import asyncio
import json
from dataclasses import asdict
from pathlib import Path

from review_creatives.agent import ReviewCreativeTeam
from review_creatives.config import load_openai_config
from review_creatives.image_generation import OpenAIImageProducer


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Transform ecommerce product reviews into ad creatives."
    )
    parser.add_argument("url", help="Product page URL")
    parser.add_argument(
        "--out",
        default="output",
        help="Directory where campaign.json and creative HTML files will be written.",
    )
    parser.add_argument(
        "--max-reviews",
        type=int,
        default=80,
        help="Maximum reviews to consider before ranking.",
    )
    parser.add_argument(
        "--llm-analysis",
        action="store_true",
        help="Use a low-cost OpenAI model to interpret and select reviews.",
    )
    parser.add_argument(
        "--generate-images",
        action="store_true",
        help="Generate final PNG creatives with the configured OpenAI image model.",
    )
    return parser


async def async_main() -> None:
    args = build_parser().parse_args()
    out_dir = Path(args.out)
    openai_config = load_openai_config()
    team = ReviewCreativeTeam(
        max_reviews=args.max_reviews,
        use_openai_analysis=args.llm_analysis,
        openai_config=openai_config,
    )
    campaign = await team.run(args.url)

    out_dir.mkdir(parents=True, exist_ok=True)
    for creative in campaign.creatives:
        (out_dir / f"{creative.slug}.html").write_text(creative.html, encoding="utf-8")

    if args.generate_images:
        image_producer = OpenAIImageProducer(openai_config)
        image_producer.generate(campaign.product, campaign.brand, campaign.creatives, out_dir)

    campaign_payload = asdict(campaign)
    for creative in campaign_payload["creatives"]:
        creative.pop("html", None)

    (out_dir / "campaign.json").write_text(
        json.dumps(campaign_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(f"Generated {len(campaign.creatives)} creatives in {out_dir.resolve()}")
    if args.llm_analysis:
        print(f"Review analysis model: {openai_config.analysis_model}")
    if args.generate_images:
        print(f"Image generation model: {openai_config.image_model}")


def main() -> None:
    asyncio.run(async_main())


if __name__ == "__main__":
    main()
