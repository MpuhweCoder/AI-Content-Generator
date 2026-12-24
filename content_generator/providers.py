"""AI backends. Every provider implements ``generate(system, user, temperature) -> str``.

Providers import their SDK lazily, so you only need the package for the backend you use.
"""

from __future__ import annotations

import os
import random
import re
from abc import ABC, abstractmethod


class ProviderError(Exception):
    """Raised for configuration problems or API failures, with a user-friendly message."""


class Provider(ABC):
    name = "base"

    @abstractmethod
    def generate(self, system: str, user: str, temperature: float = 0.7) -> str: ...


class OpenAIProvider(Provider):
    name = "openai"

    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        if not self.api_key:
            raise ProviderError("OPENAI_API_KEY is not set. Add it to your environment or .env file.")

    def generate(self, system: str, user: str, temperature: float = 0.7) -> str:
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise ProviderError("Install the OpenAI SDK: pip install openai") from exc
        try:
            client = OpenAI(api_key=self.api_key)
            response = client.chat.completions.create(
                model=self.model,
                temperature=temperature,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            )
            return (response.choices[0].message.content or "").strip()
        except Exception as exc:
            raise ProviderError(f"OpenAI request failed: {exc}") from exc


class GeminiProvider(Provider):
    name = "gemini"

    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.model = model or os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
        if not self.api_key:
            raise ProviderError("GEMINI_API_KEY is not set. Add it to your environment or .env file.")

    def generate(self, system: str, user: str, temperature: float = 0.7) -> str:
        try:
            import google.generativeai as genai
        except ImportError as exc:
            raise ProviderError("Install the Gemini SDK: pip install google-generativeai") from exc
        try:
            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel(self.model, system_instruction=system)
            response = model.generate_content(user, generation_config={"temperature": temperature})
            return (response.text or "").strip()
        except Exception as exc:
            raise ProviderError(f"Gemini request failed: {exc}") from exc


class DemoProvider(Provider):
    """Offline, template-based provider for demos and tests (no API key needed).

    It does NOT use a language model: output is assembled from templates around the
    topic, so quality is intentionally basic. Use OpenAI or Gemini for real content.
    """

    name = "demo"

    def __init__(self, seed: int | None = None) -> None:
        self._rng = random.Random(seed)

    @staticmethod
    def _field(user: str, label: str) -> str:
        match = re.search(rf"^{label}:\s*(.+)$", user, re.MULTILINE | re.IGNORECASE)
        return match.group(1).strip() if match else ""

    def generate(self, system: str, user: str, temperature: float = 0.7) -> str:
        tone = self._field(user, "Tone") or "professional"
        if "Summarise" in user:
            return self._summary(user, tone)
        topic = re.search(r"about:\s*(.+)", user)
        topic = topic.group(1).strip() if topic else "your topic"
        if "social media caption" in user:
            return self._caption(topic, tone)
        return self._blog(topic, tone)

    def _blog(self, topic: str, tone: str) -> str:
        openers = {
            "professional": f"{topic.capitalize()} is becoming a priority for teams and individuals alike.",
            "casual": f"Let's be honest: {topic} is something everyone talks about, but few explain well.",
        }
        intro = openers.get(tone, f"Here is a {tone} look at {topic}.")
        return (
            f"# A Practical Guide to {topic.title()}\n\n{intro}\n\n"
            f"## Why {topic.title()} Matters\n\nUnderstanding {topic} helps you make better decisions, save time and avoid common mistakes.\n\n"
            f"## Getting Started\n\nBegin with the fundamentals of {topic}: define your goal, gather the essentials and take one small step today.\n\n"
            f"## Common Pitfalls\n\nMost people struggle with {topic} because they skip planning or try to do too much at once.\n\n"
            f"## Key Takeaway\n\nStart small, stay consistent and review your progress regularly. {topic.capitalize()} rewards steady effort."
        )

    def _caption(self, topic: str, tone: str) -> str:
        hooks = [f"Ready to level up your {topic}? 🚀", f"{topic.capitalize()}, simplified. ✨", f"Stop scrolling: this is about {topic}. 👀"]
        tag = "".join(w.capitalize() for w in re.findall(r"[A-Za-z0-9]+", topic)[:3]) or "Update"
        return f"{self._rng.choice(hooks)}\nOne small change can make a big difference. Tell us your best tip below! 👇\n#{tag} #Tips #Growth #Learning"

    def _summary(self, user: str, tone: str) -> str:
        text = user.split("--- TEXT START ---")[-1].split("--- TEXT END ---")[0].strip()
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
        if not sentences:
            return "No text provided."
        bullets = "\n".join(f"- {s}" for s in sentences[1:5])
        return f"**Overview:** {sentences[0]}\n\n{bullets}".strip()


PROVIDERS = {"openai": OpenAIProvider, "gemini": GeminiProvider, "demo": DemoProvider}


def get_provider(name: str, **kwargs) -> Provider:
    try:
        return PROVIDERS[name.lower()](**kwargs)
    except KeyError as exc:
        raise ProviderError(f"Unknown provider '{name}'. Choose from {list(PROVIDERS)}") from exc
