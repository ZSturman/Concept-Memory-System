"""Concept node: a learned internal pattern over features."""

import uuid
import numpy as np
import config
from core.feature_space import pattern_similarity, auto_label, vector_to_dict


class Concept:
    """A single concept node with prototype, activation, strength, and history."""

    def __init__(self, prototype: np.ndarray, tick: int, label: str = None):
        self.id: str = uuid.uuid4().hex[:10]
        self.prototype: np.ndarray = prototype.copy()
        self.activation: float = 1.0
        self.strength: float = 0.0
        self.exposure_count: int = 1
        self.created_at: int = tick
        self.last_activated: int = tick
        self.label: str = label or auto_label(prototype)
        self.episode_ids: list[str] = []

        # History: list of (tick, prototype_snapshot) for drift visualization
        self._history: list[dict] = [
            {"tick": tick, "prototype": prototype.copy(), "event": "created"}
        ]
        self._reinforcement_count: int = 0

    @property
    def stability(self) -> float:
        """How stable the prototype is. Derived from recent drift.
        Returns value in [0, 1] where 1 = very stable.
        """
        if len(self._history) < 2:
            return 0.0
        recent = self._history[-1]["prototype"]
        prev = self._history[-2]["prototype"]
        drift = float(np.linalg.norm(recent - prev))
        # Sigmoid-ish mapping: small drift → high stability
        return float(1.0 / (1.0 + drift * 10.0))

    def compute_activation(self, input_vec: np.ndarray) -> float:
        """Compute activation (pattern similarity to prototype)."""
        act = pattern_similarity(self.prototype, input_vec)
        return max(0.0, act)

    def reinforce(self, input_vec: np.ndarray, tick: int):
        """Update prototype toward input_vec with adaptive learning rate.
        More stable / stronger concepts learn more slowly.
        """
        lr = config.LEARNING_RATE_INITIAL / (1.0 + self.strength * 3.0)
        self.prototype = self.prototype * (1.0 - lr) + input_vec * lr
        self.prototype = np.clip(self.prototype, 0.0, 1.0)

        self.strength = min(self.strength + config.STRENGTH_GROWTH_RATE,
                            config.MAX_STRENGTH)
        self.exposure_count += 1
        self.last_activated = tick
        self.activation = 1.0
        self._reinforcement_count += 1

        # Update label from current prototype
        self.label = auto_label(self.prototype)

        # Snapshot history at intervals
        if self._reinforcement_count % config.HISTORY_SNAPSHOT_INTERVAL == 0:
            self._history.append({
                "tick": tick,
                "prototype": self.prototype.copy(),
                "event": "reinforced",
            })
            if len(self._history) > config.MAX_HISTORY_SNAPSHOTS:
                # Keep first (creation) and trim oldest middle entries
                self._history = [self._history[0]] + self._history[-(config.MAX_HISTORY_SNAPSHOTS - 1):]

    def decay_activation(self, rate: float = None):
        """Multiplicative decay of transient activation."""
        if rate is None:
            rate = config.ACTIVATION_DECAY_RATE
        self.activation *= (1.0 - rate)
        if self.activation < 0.01:
            self.activation = 0.0

    def link_episode(self, episode_id: str):
        self.episode_ids.append(episode_id)

    def to_dict(self, include_history: bool = False) -> dict:
        """Serialize to JSON-safe dict."""
        d = {
            "id": self.id,
            "label": self.label,
            "prototype": vector_to_dict(self.prototype),
            "prototype_raw": [round(float(v), 4) for v in self.prototype],
            "activation": round(self.activation, 4),
            "strength": round(self.strength, 4),
            "stability": round(self.stability, 4),
            "exposure_count": self.exposure_count,
            "created_at": self.created_at,
            "last_activated": self.last_activated,
            "episode_ids": self.episode_ids[-10:],  # last 10
        }
        if include_history:
            d["history"] = [
                {
                    "tick": h["tick"],
                    "prototype": [round(float(v), 4) for v in h["prototype"]],
                    "event": h["event"],
                }
                for h in self._history
            ]
        return d

    def __repr__(self):
        return (f"Concept({self.id[:6]}… '{self.label}' "
                f"str={self.strength:.2f} act={self.activation:.2f} "
                f"exp={self.exposure_count})")
