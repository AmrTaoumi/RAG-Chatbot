from sentence_transformers import SentenceTransformer

# same model and query prefix as retrieval (services/retrieval/main.py),
# so a question gets the same vector in chat and in retrieval
MODEL_NAME = "BAAI/bge-small-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


def load_model():  # takes a few seconds, so chat calls it once at startup
    return SentenceTransformer(MODEL_NAME)


def embed_question(model, question):  # turns the question into 384 numbers, normalised like retrieval's embed()
    return model.encode(QUERY_PREFIX + question, normalize_embeddings=True).tolist()
