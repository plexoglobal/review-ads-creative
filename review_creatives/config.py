from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _load_dotenv() -> None:
    env_file = Path(__file__).parent.parent / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv()


@dataclass(frozen=True)
class OpenAIConfig:
    api_key: str | None
    analysis_model: str
    image_model: str
    image_quality: str
    image_size: str

    @property
    def enabled(self) -> bool:
        return bool(self.api_key)


def load_openai_config() -> OpenAIConfig:
    return OpenAIConfig(
        api_key=os.getenv("OPENAI_API_KEY"),
        analysis_model=os.getenv("REVIEW_ANALYSIS_MODEL", "gpt-5.4-mini"),
        image_model=os.getenv("CREATIVE_IMAGE_MODEL", "gpt-image-1.5"),
        image_quality=os.getenv("CREATIVE_IMAGE_QUALITY", "high"),
        image_size=os.getenv("CREATIVE_IMAGE_SIZE", "1024x1024"),
    )
