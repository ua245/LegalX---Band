import logging

from openai import AsyncOpenAI, RateLimitError

from backend.config import get_settings

logger = logging.getLogger(__name__)


class InferenceClient:
    """Feather Premium primary → AI/ML API fallback on missing key or HTTP 429."""

    def __init__(self, model: str | None = None, *, tier: str = "specialist") -> None:
        settings = get_settings()
        self.tier = tier
        self.model = model or settings.model_for_tier(tier)
        self.provider = settings.inference_provider
        self._settings = settings
        self._client = self._build_client(settings.inference_provider)

    def _build_client(self, provider: str) -> AsyncOpenAI:
        if provider == "featherless":
            return AsyncOpenAI(
                api_key=self._settings.featherless_api_key,
                base_url=self._settings.featherless_base_url,
            )
        if provider == "aiml":
            return AsyncOpenAI(
                api_key=self._settings.aiml_api_key,
                base_url=self._settings.aiml_base_url,
            )
        return AsyncOpenAI(api_key="not-set", base_url=self._settings.aiml_base_url)

    @property
    def available(self) -> bool:
        return bool(get_settings().inference_api_key)

    async def complete(
        self,
        system: str,
        user: str,
        *,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> str:
        if not self.available:
            return (
                "[Inference unavailable — set FEATHERLESS_API_KEY or AIML_API_KEY]\n\n"
                f"Task: {user[:2000]}"
            )

        try:
            return await self._complete_once(system, user, temperature=temperature, max_tokens=max_tokens)
        except RateLimitError:
            if self.provider == "featherless" and self._settings.aiml_api_key:
                logger.warning("Featherless 429 — falling back to AI/ML API")
                self.provider = "aiml"
                self.model = self._settings.model_for_tier(self.tier)
                self._client = self._build_client("aiml")
                return await self._complete_once(
                    system, user, temperature=temperature, max_tokens=max_tokens
                )
            raise

    async def _complete_once(
        self,
        system: str,
        user: str,
        *,
        temperature: float,
        max_tokens: int,
    ) -> str:
        response = await self._client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return (response.choices[0].message.content or "").strip()
