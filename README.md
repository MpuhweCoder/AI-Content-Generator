# AI Content Generator

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Tests](https://img.shields.io/badge/tests-pytest-informational)

Generate **blog posts**, **social media captions** and **summaries** in the tone and length you choose. Includes a Streamlit web app and a CLI, pluggable AI backends (**OpenAI**, **Google Gemini**) and an **offline demo mode** so the project runs without any API key.

> Part of the WeIntern AI internship, Week 2 (Task 3).

## Features

- Blog post and social media caption support, plus the existing text-summary mode
- Inputs: topic (or text to summarise), tone (6 options), length (short / medium / long)
- **Regenerate / refine**: re-run with extra instructions such as "make it shorter"
- Word, character and character-without-spaces counts
- Clean markdown rendering, copy-to-clipboard code block and `.md` download
- Input validation, API error handling, automatic retries with exponential backoff
- Provider abstraction: add a new backend by implementing one method
- 29 automated tests (providers mocked, no network needed)

## Project structure

```text
ai-content-generator/
├── content_generator/
│   ├── prompts.py       # prompt templates (system + user) per content type
│   ├── providers.py     # OpenAI, Gemini and offline Demo providers
│   ├── generator.py     # validation, retries, regenerate
│   └── metrics.py       # word / character counts
├── app.py               # Streamlit UI
├── cli.py               # command-line interface
├── samples/             # example outputs for 3 topics
├── scripts/             # sample generator
└── tests/
```

## Quick start

```bash
git clone https://github.com/<your-username>/ai-content-generator.git
cd ai-content-generator
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### API key setup

1. Create a key at [platform.openai.com](https://platform.openai.com/api-keys) (or [Google AI Studio](https://aistudio.google.com/app/apikey) for Gemini).
2. Copy the example file and add your key:
   ```bash
   cp .env.example .env      # Windows: copy .env.example .env
   ```
3. Edit `.env`:
   ```text
   OPENAI_API_KEY=sk-...
   ```
   `.env` is git-ignored, so your key is never committed. For Gemini also run `pip install google-generativeai`.

No key? Choose the **demo** provider. It uses simple templates (no language model), so it is only meant to show the workflow.

### Run the web app

```bash
streamlit run app.py
```

### Use the CLI

```bash
python cli.py --type blog    --topic "remote work productivity" --tone Casual --provider openai
python cli.py --type caption --topic "our new coffee blend" --length Short
python cli.py --type summary --topic "$(cat article.txt)" --output summary.md
```

### Run the tests

```bash
pip install -r requirements-dev.txt
pytest
```

## Prompt engineering

All prompts live in [`content_generator/prompts.py`](content_generator/prompts.py). Each content type has:

| Part | Purpose |
| --- | --- |
| **System prompt** | Sets the role and hard rules: structure, markdown, "no invented statistics or quotes", "return only the content" |
| **User prompt** | Fills in `{topic}`, `{tone}`, target `{words}` and optional refinement instructions |

| Type | Key prompt rules |
| --- | --- |
| Blog post | Title, hook intro, 3-5 `##` sections, examples, concluding takeaway |
| Caption | Hook first, concise, call to action, 3-5 hashtags, sparing emojis |
| Summary | One-sentence overview + 3-5 bullets, faithful to the source, nothing added |

Regenerate raises the temperature by 0.1 (capped at 1.0) and appends the user's refinement as "Additional instructions".

## Sample outputs

[`samples/`](samples) contains outputs for three topics (blog, caption, summary). They were generated with the offline **demo** provider so the repo is reproducible without a key, which means they are template-based. To replace them with real model output:

```bash
python scripts/generate_samples.py --provider openai
```

## Error handling

| Situation | Behaviour |
| --- | --- |
| Empty topic / invalid option / input over 20,000 characters | Clear validation message, no API call |
| Missing API key | Message naming the variable to set |
| API failure or empty response | Up to 2 retries with backoff, then a readable error (no stack trace in the UI) |

## Adding a provider

Subclass `Provider` in `providers.py`, implement `generate(system, user, temperature) -> str`, raise `ProviderError` on failure and register it in `PROVIDERS`.

## License

MIT, see [LICENSE](LICENSE).
