from functools import lru_cache
from sentence_transformers import SentenceTransformer
from flask import current_app


@lru_cache(maxsize=1)
def get_sbert_model():
    """
    Load and return the SentenceTransformer exactly once.
    Subsequent calls are instantaneous.
    """
    return SentenceTransformer(current_app.config.get("SBERT_MODEL"))
