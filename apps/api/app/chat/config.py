"""Constants of the answer path."""

MIN_RELEVANCE_SCORE = 0.30  # below this best cosine similarity the bot says it does not know
TOP_CHUNKS = 4
MAX_QUESTION_CHARS = 2_000
MAX_NAME_CHARS = 100
RATE_WINDOW_SECONDS = 60  # a session sends at most the deployment's rate_limit_per_minute in this time
OPENING_MESSAGE = "I am {persona_name}, please tell me your name, also please state your query."
NAME_ONLY_REPLY = "Nice to meet you, {name}. What would you like to ask?"
FALLBACK_ANSWER = "I couldn't find that in our documents."

# US dollars per million tokens (OpenAI list prices; check them when a model changes)
EMBEDDING_PRICE = 0.02
CHAT_INPUT_PRICE = 2.50
CHAT_OUTPUT_PRICE = 10.00
