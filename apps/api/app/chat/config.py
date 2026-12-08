"""Constants of the answer path."""

MIN_RELEVANCE_SCORE = 0.30  # below this best cosine similarity the bot says it does not know
TOP_CHUNKS = 4
MAX_QUESTION_CHARS = 2_000
FALLBACK_ANSWER = "I couldn't find that in our documents."

# US dollars per million tokens (OpenAI list prices; check them when a model changes)
EMBEDDING_PRICE = 0.02
CHAT_INPUT_PRICE = 2.50
CHAT_OUTPUT_PRICE = 10.00
