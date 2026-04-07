"""Feature space definitions, similarity functions, and vector utilities."""

import numpy as np
import config


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Cosine similarity between two vectors. Returns 0 if either is zero."""
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a < 1e-9 or norm_b < 1e-9:
        return 0.0
    return float(np.dot(a, b) / (norm_a * norm_b))


def pattern_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Similarity based on normalized Euclidean distance. Returns [0, 1].

    More appropriate than cosine similarity for [0,1]-bounded feature vectors,
    where all vectors point into the same orthant and cosine sim clusters high.
    """
    dist = float(np.linalg.norm(a - b))
    max_dist = np.sqrt(len(a))  # max possible distance for [0,1] vectors
    return max(0.0, 1.0 - dist / max_dist)


def partial_match(cue: np.ndarray, target: np.ndarray, mask: np.ndarray = None) -> float:
    """Pattern similarity using only dimensions where cue has non-NaN values.

    If mask is provided, it should be a boolean array where True means
    "this dimension is part of the cue". Otherwise, NaN values in cue mark
    missing dimensions.
    """
    if mask is None:
        mask = ~np.isnan(cue)

    if not np.any(mask):
        return 0.0

    cue_masked = np.nan_to_num(cue)[mask]
    target_masked = target[mask]
    dist = float(np.linalg.norm(cue_masked - target_masked))
    max_dist = np.sqrt(np.sum(mask))
    return max(0.0, 1.0 - dist / max_dist)


def feature_name(index: int) -> str:
    """Return the human-readable name for a feature dimension."""
    if 0 <= index < len(config.FEATURE_NAMES):
        return config.FEATURE_NAMES[index]
    return f"feat_{index}"


def auto_label(vector: np.ndarray, top_n: int = None) -> str:
    """Generate a human-readable label from the dominant features of a vector."""
    if top_n is None:
        top_n = config.LABEL_TOP_FEATURES
    indices = np.argsort(vector)[::-1][:top_n]
    parts = []
    for i in indices:
        val = vector[i]
        if val > 0.7:
            prefix = "hi"
        elif val > 0.4:
            prefix = "mid"
        else:
            prefix = "lo"
        parts.append(f"{prefix}-{feature_name(i)}")
    return "_".join(parts)


def random_vector(rng: np.random.Generator = None) -> np.ndarray:
    """Generate a random feature vector in [0, 1]^FEATURE_DIM."""
    if rng is None:
        rng = np.random.default_rng()
    return rng.random(config.FEATURE_DIM)


def noisy_copy(vector: np.ndarray, sigma: float = 0.05,
               rng: np.random.Generator = None) -> np.ndarray:
    """Return a noisy copy of a vector, clamped to [0, 1]."""
    if rng is None:
        rng = np.random.default_rng()
    noise = rng.normal(0.0, sigma, size=vector.shape)
    return np.clip(vector + noise, 0.0, 1.0)


def vector_to_dict(vector: np.ndarray) -> dict:
    """Serialize a feature vector to a dict with named keys."""
    return {config.FEATURE_NAMES[i]: round(float(vector[i]), 4)
            for i in range(min(len(vector), len(config.FEATURE_NAMES)))}


def make_partial_cue(vector: np.ndarray, keep_indices: list[int]) -> np.ndarray:
    """Create a partial cue from a full vector, setting non-kept dims to NaN."""
    cue = np.full(config.FEATURE_DIM, np.nan)
    for i in keep_indices:
        if 0 <= i < len(vector):
            cue[i] = vector[i]
    return cue
