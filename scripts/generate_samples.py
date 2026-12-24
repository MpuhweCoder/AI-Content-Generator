"""Generate sample outputs for three topics into samples/.

Usage:
    python scripts/generate_samples.py                    # offline demo provider
    python scripts/generate_samples.py --provider openai  # real model (needs OPENAI_API_KEY)
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from content_generator import ContentGenerator, GenerationRequest  # noqa: E402
from content_generator.providers import get_provider  # noqa: E402

SAMPLES = [
    ("blog", "Benefits of Artificial Intelligence in Education", "Professional", "sample_blog_ai_education.md"),
    ("caption", "Benefits of Artificial Intelligence in Education", "Friendly", "sample_caption_ai_education.md"),
    ("blog", "Importance of Digital Marketing for Small Businesses", "Informative", "sample_blog_digital_marketing.md"),
    ("caption", "Importance of Digital Marketing for Small Businesses", "Persuasive", "sample_caption_digital_marketing.md"),
    ("blog", "Healthy Lifestyle Habits for Students", "Creative", "sample_blog_healthy_lifestyle.md"),
    ("caption", "Healthy Lifestyle Habits for Students", "Casual", "sample_caption_healthy_lifestyle.md"),
]

parser = argparse.ArgumentParser()
parser.add_argument("--provider", default="demo", choices=["demo", "openai", "gemini"])
args = parser.parse_args()

generator = ContentGenerator(get_provider(args.provider))
out_dir = ROOT / "samples"
out_dir.mkdir(exist_ok=True)
for ctype, topic, tone, filename in SAMPLES:
    result = generator.generate(GenerationRequest(ctype, topic, tone, "Short"))
    header = (f"<!-- type: {ctype} | tone: {tone} | provider: {result.provider} | "
              f"{result.stats.words} words, {result.stats.characters} characters -->\n\n")
    (out_dir / filename).write_text(header + result.text + "\n", encoding="utf-8")
    print(f"Wrote samples/{filename}  ({result.stats.words} words)")
