"""Command-line interface.

Examples:
    python cli.py --type blog --topic "remote work productivity" --tone Casual
    python cli.py --type caption --topic "our new coffee blend" --provider openai
    python cli.py --type summary --topic "$(cat article.txt)"
"""

from __future__ import annotations

import argparse
import sys

from content_generator import ContentGenerator, GenerationRequest
from content_generator.prompts import CONTENT_TYPES, LENGTHS, TONES
from content_generator.providers import ProviderError, get_provider


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate blog posts, captions or summaries with AI.")
    parser.add_argument("--type", choices=list(CONTENT_TYPES), default="blog", dest="content_type")
    parser.add_argument("--topic", required=True, help="Topic, or the text to summarise")
    parser.add_argument("--tone", choices=TONES, default="Professional")
    parser.add_argument("--length", choices=list(LENGTHS), default="Medium")
    parser.add_argument("--provider", choices=["openai", "gemini", "demo"], default="demo")
    parser.add_argument("--output", help="Write the result to this file instead of stdout")
    args = parser.parse_args(argv)

    try:
        generator = ContentGenerator(get_provider(args.provider))
        result = generator.generate(GenerationRequest(args.content_type, args.topic, args.tone, args.length))
    except (ValueError, ProviderError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(result.text + "\n")
    else:
        print(result.text)
    print(f"\n[{result.stats.words} words | {result.stats.characters} characters | provider: {result.provider}]", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
