"""Best-chunk scores of sample questions against sample_kb, for choosing MIN_RELEVANCE_SCORE (REQ-028).

Run from apps/api with OPENAI_API_KEY set: `python -m scripts.tune_relevance`. It makes one paid embedding call.
"""

import asyncio
from pathlib import Path

from app.chat import config
from app.chat.retrieval import _cosine, _floats
from app.documents import embeddings
from app.documents.chunking import split_text

ANSWERED = (
    "When do courses start?",
    "How much does a course cost?",
    "Can I get my money back if I cancel?",
    "What are the sample projects?",
    "Do I get a certificate?",
    "When is the office open?",
)
UNANSWERED = (
    "What is the capital of France?",
    "How do I bake sourdough bread?",
    "Who won the last football world cup?",
    "Do you offer student housing?",
    "Is there a course on graphic design?",
    "What is your parking policy?",
)


async def main() -> None:
    files = sorted((Path(__file__).parent / "sample_kb").iterdir())
    chunks = [chunk for file in files for chunk in split_text(file.read_text(encoding="utf-8"))]
    vectors = [_floats(v) for v in await embeddings.embed([*chunks, *ANSWERED, *UNANSWERED])]
    targets = iter(vectors[len(chunks) :])
    for label, questions in (("answered", ANSWERED), ("unanswered", UNANSWERED)):
        print(f"\n{label} by the documents:")
        for question in questions:
            target = next(targets)
            print(f"  {max(_cosine(target, v) for v in vectors[: len(chunks)]):.3f}  {question}")
    print(f"\nMIN_RELEVANCE_SCORE is {config.MIN_RELEVANCE_SCORE}")


if __name__ == "__main__":
    asyncio.run(main())
