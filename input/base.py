"""Abstract input source interface."""

from abc import ABC, abstractmethod
import numpy as np


class InputSource(ABC):
    """Base class for all input sources (simulated or live)."""

    @abstractmethod
    def next(self) -> np.ndarray:
        """Return the next feature vector."""
        ...

    @abstractmethod
    def reset(self):
        """Reset the source to its initial state."""
        ...

    def has_more(self) -> bool:
        """Whether there are more inputs. Default: always True (streaming)."""
        return True
