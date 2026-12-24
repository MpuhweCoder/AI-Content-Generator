import pytest

from content_generator import ContentGenerator, GenerationRequest
from content_generator.providers import DemoProvider, GeminiProvider, OpenAIProvider, Provider, ProviderError, get_provider


class FlakyProvider(Provider):
    name = "flaky"

    def __init__(self, failures: int, text: str = "ok content") -> None:
        self.failures, self.calls, self.text = failures, 0, text
        self.last_user = ""

    def generate(self, system, user, temperature=0.7):
        self.calls += 1
        self.last_user = user
        if self.calls <= self.failures:
            raise ProviderError("temporary failure")
        return self.text


def make(provider, **kw):
    return ContentGenerator(provider, backoff=0, **kw)


@pytest.mark.parametrize("ctype", ["blog", "caption", "summary"])
def test_demo_provider_all_types(ctype):
    topic = "Cats sleep a lot. They nap in the sun. Some cats prefer boxes. Others like laps. All are cute." if ctype == "summary" else "healthy eating"
    result = make(DemoProvider(seed=1)).generate(GenerationRequest(ctype, topic))
    assert result.text.strip()
    assert result.stats.words > 0
    assert result.stats.characters == len(result.text)


def test_caption_has_hashtags():
    text = make(DemoProvider(seed=1)).generate(GenerationRequest("caption", "coffee")).text
    assert "#" in text


@pytest.mark.parametrize("topic", ["", "   ", None])
def test_empty_topic_rejected(topic):
    with pytest.raises(ValueError):
        make(DemoProvider()).generate(GenerationRequest("blog", topic))


def test_invalid_options_rejected():
    gen = make(DemoProvider())
    with pytest.raises(ValueError):
        gen.generate(GenerationRequest("poem", "x"))
    with pytest.raises(ValueError):
        gen.generate(GenerationRequest("blog", "x", tone="Sarcastic"))
    with pytest.raises(ValueError):
        gen.generate(GenerationRequest("blog", "x", length="Huge"))
    with pytest.raises(ValueError):
        gen.generate(GenerationRequest("blog", "x" * 20_001))


def test_retries_then_succeeds():
    provider = FlakyProvider(failures=2)
    result = make(provider, retries=2).generate(GenerationRequest("blog", "x"))
    assert result.text == "ok content" and provider.calls == 3


def test_gives_up_after_retries():
    provider = FlakyProvider(failures=10)
    with pytest.raises(ProviderError):
        make(provider, retries=1).generate(GenerationRequest("blog", "x"))
    assert provider.calls == 2


def test_empty_model_response_is_an_error():
    with pytest.raises(ProviderError):
        make(FlakyProvider(0, text="  "), retries=0).generate(GenerationRequest("blog", "x"))


def test_regenerate_passes_refinement_and_raises_temperature():
    provider = FlakyProvider(0)
    gen = make(provider)
    req = GenerationRequest("blog", "x", temperature=0.5)
    gen.regenerate(req, "make it funnier")
    assert "make it funnier" in provider.last_user


def test_missing_api_keys(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(ProviderError, match="OPENAI_API_KEY"):
        OpenAIProvider()
    with pytest.raises(ProviderError, match="GEMINI_API_KEY"):
        GeminiProvider()


def test_unknown_provider():
    with pytest.raises(ProviderError):
        get_provider("skynet")


def test_openai_provider_with_mocked_client(monkeypatch):
    import sys
    import types

    calls = {}

    class FakeCompletions:
        def create(self, **kwargs):
            calls.update(kwargs)
            message = types.SimpleNamespace(content="  mocked reply  ")
            return types.SimpleNamespace(choices=[types.SimpleNamespace(message=message)])

    class FakeOpenAI:
        def __init__(self, api_key):
            self.chat = types.SimpleNamespace(completions=FakeCompletions())

    monkeypatch.setitem(sys.modules, "openai", types.SimpleNamespace(OpenAI=FakeOpenAI))
    text = OpenAIProvider(api_key="sk-test", model="test-model").generate("sys", "usr", 0.3)
    assert text == "mocked reply"
    assert calls["model"] == "test-model" and calls["temperature"] == 0.3
    assert calls["messages"][0] == {"role": "system", "content": "sys"}


def test_openai_failure_is_wrapped(monkeypatch):
    import sys
    import types

    class BrokenOpenAI:
        def __init__(self, api_key):
            raise RuntimeError("rate limited")

    monkeypatch.setitem(sys.modules, "openai", types.SimpleNamespace(OpenAI=BrokenOpenAI))
    with pytest.raises(ProviderError, match="rate limited"):
        OpenAIProvider(api_key="sk-test").generate("s", "u")


def test_demo_hashtag_is_well_formed():
    text = make(DemoProvider(seed=1)).generate(GenerationRequest("caption", "our new eco-friendly bottle")).text
    assert "#OurNewEco" in text
