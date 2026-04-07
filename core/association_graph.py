"""Association graph: Hebbian co-activation links between concepts with spreading activation."""

import config


class AssociationGraph:
    """Weighted undirected graph of concept associations.

    Edges strengthen when concepts co-activate (Hebbian) and decay over time.
    Supports iterative spreading activation for recall.
    """

    def __init__(self):
        # edges keyed by sorted (id_a, id_b) tuple → weight float
        self._edges: dict[tuple[str, str], float] = {}

    @staticmethod
    def _edge_key(a: str, b: str) -> tuple[str, str]:
        return (min(a, b), max(a, b))

    def get_weight(self, a: str, b: str) -> float:
        return self._edges.get(self._edge_key(a, b), 0.0)

    def strengthen(self, concept_ids: list[str], activations: dict[str, float]):
        """Strengthen edges between all pairs of co-active concepts.
        Weight increase ∝ rate × act_i × act_j.
        """
        for i in range(len(concept_ids)):
            for j in range(i + 1, len(concept_ids)):
                a, b = concept_ids[i], concept_ids[j]
                key = self._edge_key(a, b)
                act_product = activations.get(a, 0.0) * activations.get(b, 0.0)
                delta = config.ASSOCIATION_STRENGTHEN_RATE * act_product
                current = self._edges.get(key, 0.0)
                self._edges[key] = min(current + delta,
                                       config.MAX_ASSOCIATION_WEIGHT)

    def decay_all(self):
        """Global decay of all edge weights. Remove edges that fall to zero."""
        to_remove = []
        for key in self._edges:
            self._edges[key] -= config.ASSOCIATION_DECAY_RATE
            if self._edges[key] <= 0.0:
                to_remove.append(key)
        for key in to_remove:
            del self._edges[key]

    def get_neighbors(self, concept_id: str, min_weight: float = 0.01) -> list[tuple[str, float]]:
        """Return neighbors of a concept sorted by edge weight descending."""
        neighbors = []
        for (a, b), w in self._edges.items():
            if w < min_weight:
                continue
            if a == concept_id:
                neighbors.append((b, w))
            elif b == concept_id:
                neighbors.append((a, w))
        neighbors.sort(key=lambda x: x[1], reverse=True)
        return neighbors

    def spread_activation(
        self,
        initial_activations: dict[str, float],
        steps: int = None,
        decay: float = None,
    ) -> list[dict[str, float]]:
        """Iterative spreading activation through the graph.

        Returns a list of activation snapshots (one per step),
        including the initial state as step 0.
        """
        if steps is None:
            steps = config.SPREADING_ACTIVATION_STEPS
        if decay is None:
            decay = config.SPREADING_DECAY

        current = dict(initial_activations)
        snapshots = [dict(current)]

        for _ in range(steps):
            new_activations: dict[str, float] = {}
            for node_id, act in current.items():
                if node_id not in new_activations:
                    new_activations[node_id] = 0.0
                # Keep own activation (decayed)
                new_activations[node_id] = max(new_activations[node_id], act * decay)
                # Spread to neighbors
                for neighbor_id, weight in self.get_neighbors(node_id):
                    spread = act * weight * decay
                    if neighbor_id not in new_activations:
                        new_activations[neighbor_id] = 0.0
                    new_activations[neighbor_id] = max(
                        new_activations[neighbor_id], spread
                    )
            # Filter out negligible activations
            current = {k: v for k, v in new_activations.items() if v > 0.01}
            snapshots.append(dict(current))

        return snapshots

    def get_edges(self, min_weight: float = 0.01) -> list[dict]:
        """All edges for serialization."""
        return [
            {"source": a, "target": b, "weight": round(w, 4)}
            for (a, b), w in self._edges.items()
            if w >= min_weight
        ]

    def get_active_edges(self, active_ids: set[str], min_weight: float = 0.01) -> list[dict]:
        """Edges where both endpoints are in the active set."""
        return [
            {"source": a, "target": b, "weight": round(w, 4)}
            for (a, b), w in self._edges.items()
            if w >= min_weight and a in active_ids and b in active_ids
        ]

    def get_recently_strengthened(self, concept_ids: list[str]) -> list[dict]:
        """Edges among the given concepts (used to highlight after strengthening)."""
        id_set = set(concept_ids)
        result = []
        for (a, b), w in self._edges.items():
            if a in id_set and b in id_set:
                result.append({"source": a, "target": b, "weight": round(w, 4)})
        return result

    def to_dict(self) -> dict:
        return {
            "edges": self.get_edges(),
            "edge_count": len(self._edges),
        }

    def __len__(self):
        return len(self._edges)
