from functools import lru_cache
from pathlib import Path
from typing import Self

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "config"
PROMPTS_DIR = ROOT / "prompts"
AGENTS_YAML = CONFIG_DIR / "agents.yaml"


def _strip(value: str) -> str:
    return value.strip()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "LegalX-Band"
    api_prefix: str = "/api/v1"
    api_host: str = "0.0.0.0"
    api_port: int = 8080

    # Primary — Feather Premium ($25/mo, 4 concurrency slots)
    featherless_api_key: str = ""
    featherless_base_url: str = "https://api.featherless.ai/v1"
    featherless_model: str = "meta-llama/Llama-3.1-8B-Instruct"
    featherless_synthesis_model: str = "meta-llama/Llama-3.3-70B-Instruct"

    # Fallback — AI/ML API pay-as-you-go ($20 min top-up)
    aiml_api_key: str = ""
    aiml_base_url: str = "https://api.aimlapi.com/v1"
    aiml_model: str = "google/gemma-3-12b-it"
    aiml_synthesis_model: str = "google/gemma-3-27b-it"

    # Band Pro ($17.99/mo)
    band_rest_url: str = "https://app.band.ai/api/v1"
    band_ws_url: str = "wss://app.band.ai/api/v1/socket/websocket"

    agents_config_path: str = str(AGENTS_YAML)

    @model_validator(mode="after")
    def strip_secrets(self) -> Self:
        for name in (
            "featherless_api_key",
            "aiml_api_key",
        ):
            object.__setattr__(self, name, _strip(getattr(self, name)))
        return self

    @property
    def inference_provider(self) -> str:
        if self.featherless_api_key:
            return "featherless"
        if self.aiml_api_key:
            return "aiml"
        return "none"

    @property
    def inference_api_key(self) -> str:
        return self.featherless_api_key or self.aiml_api_key

    @property
    def inference_base_url(self) -> str:
        if self.featherless_api_key:
            return self.featherless_base_url
        return self.aiml_base_url

    def model_for_tier(self, tier: str) -> str:
        if self.inference_provider == "aiml":
            return self.aiml_synthesis_model if tier == "synthesis" else self.aiml_model
        return self.featherless_synthesis_model if tier == "synthesis" else self.featherless_model

    @property
    def band_rest_base(self) -> str:
        url = self.band_rest_url.rstrip("/")
        if url.endswith("/agent"):
            return url[: -len("/agent")]
        if url.endswith("/api/v1"):
            return url[: -len("/api/v1")]
        return url


@lru_cache
def get_settings() -> Settings:
    return Settings()
