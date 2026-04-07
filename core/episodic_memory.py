"""Episodic memory store: FIFO-capped storage with concept and feature retrieval."""

import numpy as np
import config
from core.episode import Episode
from core.feature_space import pattern_similarity


class EpisodicMemory:
    """Stores and retrieves episodic memory traces."""

    def __init__(self):
        self.episodes: list[Episode] = []

    def store(self, tick: int, feature_vec: np.ndarray,
              active_concepts: list[dict], context: dict = None) -> Episode:
        """Create and store a new episode. Evicts oldest if at capacity."""
        ep = Episode(tick=tick, feature_vec=feature_vec,
                     active_concepts=active_concepts, context=context)
        self.episodes.append(ep)
        if len(self.episodes) > config.MAX_EPISODES:
            self.episodes = self.episodes[-config.MAX_EPISODES:]
        return ep

    def retrieve_by_concepts(self, concept_ids: set[str],
                             top_k: int = None) -> list[tuple[Episode, float]]:
        """Score episodes by overlap with the query concept set.
        Returns (episode, score) sorted by score descending.
        """
        if top_k is None:
            top_k = config.EPISODE_RETRIEVAL_TOP_K
        if not concept_ids:
            return []

        scored = []
        for ep in self.episodes:
            overlap = len(ep.concept_ids & concept_ids)
            if overlap > 0:
                score = overlap / max(len(ep.concept_ids), 1)
                scored.append((ep, score))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k]

    def retrieve_by_features(self, cue_vec: np.ndarray,
                             top_k: int = None) -> list[tuple[Episode, float]]:
        """Score episodes by cosine similarity to cue feature vector."""
        if top_k is None:
            top_k = config.EPISODE_RETRIEVAL_TOP_K

        scored = []
        for ep in self.episodes:
            sim = pattern_similarity(cue_vec, ep.feature_snapshot)
            if sim > 0.1:
                scored.append((ep, sim))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k]

    def get_recent(self, n: int = 20) -> list[Episode]:
        return self.episodes[-n:]

    def get_by_id(self, episode_id: str) -> Episode | None:
        for ep in self.episodes:
            if ep.id == episode_id:
                return ep
        return None

    def to_dict(self, n: int = 20) -> list[dict]:
        return [ep.to_dict() for ep in self.episodes[-n:]]

    def __len__(self):
        return len(self.episodes)
