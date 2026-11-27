from functools import lru_cache

import numpy as np

from app.config import get_settings

# The model reads ~256 tokens at a time, so long papers are split into chunks
# and their embeddings averaged into one vector per paper.
CHUNK_WORDS = 180
MAX_CHUNKS = 64


@lru_cache
def load_model():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(get_settings().embedding_model)


def embed_document(text: str) -> list[float]:
    words = text.split()
    chunks = [
        " ".join(words[i : i + CHUNK_WORDS]) for i in range(0, len(words), CHUNK_WORDS)
    ][:MAX_CHUNKS] or [""]
    vectors = load_model().encode(chunks, normalize_embeddings=True)
    mean = np.mean(vectors, axis=0)
    return (mean / (np.linalg.norm(mean) or 1.0)).tolist()
