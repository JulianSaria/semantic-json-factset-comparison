from app.model.Entity import Entity
from sentence_transformers import SentenceTransformer, util


def exact_cost(e1: Entity, e2: Entity):
    """Exact match: cost 0 if keys are identical; high cost otherwise."""
    return 0.0 if e1.key == e2.key else 1e6


def normalized_cost(e1: Entity, e2: Entity):
    """Normalized match: cost 0 if normalized keys match; high cost otherwise."""
    return 0.0 if e1.normalized_key == e2.normalized_key else 1e6


def bert_cost(e1: Entity, e2: Entity, model: SentenceTransformer):
    """
    BERT-based cost: compute embeddings for the normalized keys and
    define cost as 1 - cosine_similarity.
    """
    emb1 = model.encode(e1.normalized_key, convert_to_tensor=True)
    emb2 = model.encode(e2.normalized_key, convert_to_tensor=True)
    cosine_sim = util.cos_sim(emb1, emb2).item()
    return 1 - cosine_sim
