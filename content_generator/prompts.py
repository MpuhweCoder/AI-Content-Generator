"""Prompt templates for each content type.

Each template has a system prompt (role + rules) and a user prompt (the task).
Keeping prompts in one module makes them easy to review, test and tune.
"""

from __future__ import annotations

from dataclasses import dataclass

TONES = [
    "Professional",
    "Friendly",
    "Informative",
    "Casual",
    "Persuasive",
    "Creative",
]
LENGTHS = {"Short": 150, "Medium": 400, "Long": 800}


@dataclass(frozen=True)
class ContentType:
    key: str
    label: str
    system: str
    user: str


BLOG_POST = ContentType(
    key="blog",
    label="Blog post",
    system=(
        "You are an expert content writer. Write original, well-structured blog posts. "
        "Use a compelling title, a short hook introduction, 3-5 sections with markdown '##' headings, "
        "concrete examples, and a concluding takeaway. Do not invent statistics or quotes. "
        "Return only the post in markdown."
    ),
    user=(
        "Write a blog post about: {topic}\n"
        "Tone: {tone}\n"
        "Target length: about {words} words.\n"
        "{extra}"
    ),
)

SOCIAL_CAPTION = ContentType(
    key="caption",
    label="Social media caption",
    system=(
        "You are a social media copywriter. Write punchy, scroll-stopping captions. "
        "Start with a hook, keep it concise, include a clear call to action, add 3-5 relevant hashtags "
        "at the end, and use emojis sparingly. Return only the caption text."
    ),
    user=(
        "Write a social media caption about: {topic}\n"
        "Tone: {tone}\n"
        "Maximum length: about {words} words.\n"
        "{extra}"
    ),
)

SUMMARY = ContentType(
    key="summary",
    label="Summary",
    system=(
        "You are a precise summariser. Condense the provided text faithfully: keep the key facts, "
        "remove filler, never add information that is not in the source. "
        "Start with a one-sentence overview, then 3-5 bullet points. Return only the summary."
    ),
    user=(
        "Summarise the following text.\n"
        "Tone: {tone}\n"
        "Target length: about {words} words.\n"
        "{extra}\n"
        "--- TEXT START ---\n{topic}\n--- TEXT END ---"
    ),
)

CONTENT_TYPES: dict[str, ContentType] = {c.key: c for c in (BLOG_POST, SOCIAL_CAPTION, SUMMARY)}


def build_prompt(
    content_type: str,
    topic: str,
    tone: str,
    words: int,
    refinement: str = "",
    previous_content: str = "",
) -> tuple[str, str]:
    """Return (system_prompt, user_prompt) for a request.

    ``refinement`` carries user feedback such as "make it shorter" on a regenerate.
    """
    try:
        template = CONTENT_TYPES[content_type]
    except KeyError as exc:
        raise ValueError(f"Unknown content type '{content_type}'. Choose from {list(CONTENT_TYPES)}") from exc
    extra_parts = []
    if refinement.strip():
        extra_parts.append(f"Additional instructions: {refinement.strip()}")
    if previous_content.strip():
        extra_parts.append(
            "Previous generated content to revise (preserve useful facts and only change what "
            f"the instructions require):\n{previous_content.strip()}"
        )
    extra = "\n".join(extra_parts)
    return template.system, template.user.format(topic=topic.strip(), tone=tone.lower(), words=words, extra=extra).strip()
