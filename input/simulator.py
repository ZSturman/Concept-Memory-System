"""Synthetic input simulator with configurable motifs and noise."""

import numpy as np
import config
from input.base import InputSource


# Pre-defined motifs: each is a named prototype feature vector.
# Features: hue, sat, bright, size, pos_x, pos_y, roundness, motion, temporal, texture
MOTIFS = {
    "warm_blob": np.array([0.9, 0.8, 0.7, 0.6, 0.3, 0.5, 0.9, 0.1, 0.0, 0.2]),
    "cool_streak": np.array([0.2, 0.6, 0.4, 0.2, 0.7, 0.3, 0.1, 0.8, 0.0, 0.7]),
    "bright_dot": np.array([0.5, 0.3, 1.0, 0.1, 0.5, 0.5, 1.0, 0.0, 0.0, 0.1]),
    "dark_block": np.array([0.1, 0.2, 0.1, 0.8, 0.4, 0.6, 0.0, 0.1, 0.0, 0.9]),
    "moving_flash": np.array([0.6, 0.9, 0.9, 0.3, 0.5, 0.2, 0.5, 0.9, 0.5, 0.3]),
    "soft_glow": np.array([0.4, 0.4, 0.6, 0.5, 0.5, 0.5, 0.7, 0.0, 0.3, 0.1]),
}


class SimulatedInput(InputSource):
    """Generates feature vectors from pre-defined motifs with Gaussian noise.

    Args:
        sequence: List of motif names to iterate through.
        sigma: Noise standard deviation (default 0.05).
        seed: Random seed for reproducibility.
    """

    def __init__(self, sequence: list[str] = None, sigma: float = 0.05,
                 seed: int = 42):
        self.sigma = sigma
        self.rng = np.random.default_rng(seed)
        self._seed = seed

        if sequence is None:
            sequence = list(MOTIFS.keys())

        self.sequence = sequence
        self._index = 0

    def next(self) -> np.ndarray:
        if self._index >= len(self.sequence):
            self._index = 0

        motif_name = self.sequence[self._index]
        base = MOTIFS.get(motif_name)
        if base is None:
            base = np.zeros(config.FEATURE_DIM)

        noise = self.rng.normal(0.0, self.sigma, size=base.shape)
        vec = np.clip(base + noise, 0.0, 1.0)

        self._index += 1
        return vec

    def has_more(self) -> bool:
        return True  # loops forever

    def reset(self):
        self._index = 0
        self.rng = np.random.default_rng(self._seed)

    def peek_name(self) -> str:
        """Return the name of the next motif (for logging)."""
        if self._index >= len(self.sequence):
            return self.sequence[0]
        return self.sequence[self._index]

    @staticmethod
    def get_motif_names() -> list[str]:
        return list(MOTIFS.keys())

    @staticmethod
    def get_motif(name: str) -> np.ndarray | None:
        m = MOTIFS.get(name)
        return m.copy() if m is not None else None
