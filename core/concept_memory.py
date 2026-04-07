"""Concept memory store: match-or-create logic and activation management."""

import numpy as np
import config
from core.concept import Concept
from core.feature_space import pattern_similarity


class ConceptMemory:
    """Stores all learned concepts and handles matching, creation, and activation."""

    def __init__(self):
        self.concepts: dict[str, Concept] = {}

    def activate(self, input_vec: np.ndarray, tick: int) -> list[tuple[Concept, float]]:
        """Compute activation for all concepts against input. Returns list of
        (concept, activation) for those above MIN_ACTIVATION_THRESHOLD, sorted descending.
        """
        results = []
        for concept in self.concepts.values():
            act = concept.compute_activation(input_vec)
            concept.activation = max(concept.activation, act)
            concept.last_activated = tick
            if act >= config.MIN_ACTIVATION_THRESHOLD:
                results.append((concept, act))
        results.sort(key=lambda x: x[1], reverse=True)
        return results

    def match_or_create(self, input_vec: np.ndarray, tick: int) -> tuple[Concept, bool]:
        """Find the best matching concept and reinforce it, or create a new one.

        Returns (concept, is_new).
        """
        best_concept = None
        best_sim = -1.0

        for concept in self.concepts.values():
            sim = pattern_similarity(concept.prototype, input_vec)
            if sim > best_sim:
                best_sim = sim
                best_concept = concept

        if best_concept is not None and best_sim >= config.CONCEPT_MATCH_THRESHOLD:
            best_concept.reinforce(input_vec, tick)
            return best_concept, False

        # Create new concept
        new_concept = Concept(prototype=input_vec, tick=tick)
        self.concepts[new_concept.id] = new_concept
        return new_concept, True

    def get_top_active(self, n: int = 5) -> list[Concept]:
        """Return the top N concepts by current activation."""
        active = [(c, c.activation) for c in self.concepts.values()
                  if c.activation >= config.MIN_ACTIVATION_THRESHOLD]
        active.sort(key=lambda x: x[1], reverse=True)
        return [c for c, _ in active[:n]]

    def get_all_active(self) -> list[Concept]:
        """Return all concepts above the activation threshold."""
        return [c for c in self.concepts.values()
                if c.activation >= config.MIN_ACTIVATION_THRESHOLD]

    def decay_all(self, tick: int):
        """Decay activation for all concepts."""
        for concept in self.concepts.values():
            concept.decay_activation()

    def get_concept(self, concept_id: str) -> Concept | None:
        return self.concepts.get(concept_id)

    def to_dict(self) -> list[dict]:
        """Serialize all concepts."""
        return [c.to_dict() for c in sorted(
            self.concepts.values(),
            key=lambda c: c.activation,
            reverse=True
        )]

    def __len__(self):
        return len(self.concepts)
