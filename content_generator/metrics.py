"""Word and character counts for generated content."""

from __future__ import annotations

import re
from dataclasses import dataclass

_WORD_RE = re.compile(r"\b[\w'’-]+\b")


@dataclass(frozen=True)
class Stats:
    words: int
    characters: int
    characters_no_spaces: int


def count_stats(text: str) -> Stats:
    return Stats(
        words=len(_WORD_RE.findall(text)),
        characters=len(text),
        characters_no_spaces=len(re.sub(r"\s", "", text)),
    )
