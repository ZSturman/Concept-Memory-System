"""Episode: a compact trace of a single moment."""

import uuid
import numpy as np
from core.feature_space import vector_to_dict


class Episode:
    """A single episodic memory trace."""

    def __init__(self, tick: int, feature_vec: np.ndarray,
                 active_concepts: list[dict], context: dict = None):
        self.id: str = uuid.uuid4().hex[:10]
        self.tick: int = tick
        self.feature_snapshot: np.ndarray = feature_vec.copy()
        # Each entry: {"id": concept_id, "activation": float, "label": str}
        self.active_concepts: list[dict] = active_concepts
        self.context: dict = context or {}

    @property
    def concept_ids(self) -> set[str]:
        return {c["id"] for c in self.active_concepts}

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "tick": self.tick,
            "features": vector_to_dict(self.feature_snapshot),
            "features_raw": [round(float(v), 4) for v in self.feature_snapshot],
            "active_concepts": self.active_concepts,
            "context": self.context,
        }

    def __repr__(self):
        concepts_str = ", ".join(c["label"] for c in self.active_concepts[:3])
        return f"Episode(t={self.tick} [{concepts_str}])"
