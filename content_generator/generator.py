"""High-level generation API with validation, retries and metrics."""

from __future__ import annotations

import time
from dataclasses import dataclass

from .metrics import Stats, count_stats
from .prompts import CONTENT_TYPES, LENGTHS, TONES, build_prompt
from .providers import Provider, ProviderError

MAX_INPUT_CHARS = 20_000


@dataclass
class GenerationRequest:
    content_type: str
    topic: str
    tone: str = "Professional"
    length: str = "Medium"
    refinement: str = ""
    temperature: float = 0.7
    previous_content: str = ""


@dataclass
class GenerationResult:
    text: str
    stats: Stats
    request: GenerationRequest
    provider: str


class ContentGenerator:
    """Validates a request, builds prompts, calls a provider and returns content with counts."""

    def __init__(self, provider: Provider, retries: int = 2, backoff: float = 1.0) -> None:
        self.provider = provider
        self.retries = retries
        self.backoff = backoff

    @staticmethod
    def validate(req: GenerationRequest) -> None:
        if req.content_type not in CONTENT_TYPES:
            raise ValueError(f"Unknown content type '{req.content_type}'.")
        if not req.topic or not req.topic.strip():
            raise ValueError("Please enter a topic (or the text to summarise).")
        if len(req.topic) > MAX_INPUT_CHARS:
            raise ValueError(f"Input is too long (max {MAX_INPUT_CHARS:,} characters).")
        if req.tone not in TONES:
            raise ValueError(f"Unknown tone '{req.tone}'. Choose from {TONES}.")
        if req.length not in LENGTHS:
            raise ValueError(f"Unknown length '{req.length}'. Choose from {list(LENGTHS)}.")

    def generate(self, req: GenerationRequest) -> GenerationResult:
        self.validate(req)
        words = LENGTHS[req.length] if req.content_type != "caption" else min(LENGTHS[req.length], 60)
        system, user = build_prompt(
            req.content_type,
            req.topic,
            req.tone,
            words,
            req.refinement,
            req.previous_content,
        )

        last_error: Exception | None = None
        for attempt in range(self.retries + 1):
            try:
                text = self.provider.generate(system, user, req.temperature)
                if not text.strip():
                    raise ProviderError("The model returned an empty response.")
                return GenerationResult(text, count_stats(text), req, self.provider.name)
            except ProviderError as exc:
                last_error = exc
                if attempt < self.retries and "not set" not in str(exc):
                    time.sleep(self.backoff * (2**attempt))
                else:
                    break
        raise ProviderError(str(last_error))

    def regenerate(self, req: GenerationRequest, refinement: str = "") -> GenerationResult:
        """Generate again with a slightly higher temperature and optional feedback."""
        new = GenerationRequest(
            **{
                **req.__dict__,
                "refinement": refinement or req.refinement,
                "temperature": min(1.0, req.temperature + 0.1),
            }
        )
        return self.generate(new)
