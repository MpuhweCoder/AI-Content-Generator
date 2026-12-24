"""AI Content Generator: blog posts, social captions and summaries."""

from .generator import ContentGenerator, GenerationRequest, GenerationResult
from .metrics import count_stats

__all__ = ["ContentGenerator", "GenerationRequest", "GenerationResult", "count_stats"]
__version__ = "1.0.0"
