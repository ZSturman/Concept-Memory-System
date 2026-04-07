"""Memory system orchestrator: ties all components into one coherent loop."""

import numpy as np
from core.concept_memory import ConceptMemory
from core.association_graph import AssociationGraph
from core.episodic_memory import EpisodicMemory
from core.recall_engine import RecallEngine, RecallTrace
from core.feature_space import vector_to_dict
import config


class MemorySystem:
    """Top-level memory system that owns all components and runs the main loop."""

    def __init__(self):
        self.concept_memory = ConceptMemory()
        self.association_graph = AssociationGraph()
        self.episodic_memory = EpisodicMemory()
        self.recall_engine = RecallEngine(
            self.concept_memory, self.association_graph, self.episodic_memory
        )
        self.tick: int = 0
        self.current_input: np.ndarray | None = None
        self.event_log: list[dict] = []

    def _log(self, event_type: str, detail: dict):
        entry = {"tick": self.tick, "type": event_type, **detail}
        self.event_log.append(entry)
        # Keep log bounded
        if len(self.event_log) > 1000:
            self.event_log = self.event_log[-500:]
        return entry

    def process_input(self, feature_vec: np.ndarray) -> dict:
        """Full processing loop for one input. Returns event summary dict."""
        self.tick += 1
        self.current_input = feature_vec.copy()

        events = []

        # Log input
        events.append(self._log("input", {
            "features": vector_to_dict(feature_vec),
        }))

        # 1. Activate all concepts
        active_list = self.concept_memory.activate(feature_vec, self.tick)

        # 2. Match or create concept
        matched_concept, is_new = self.concept_memory.match_or_create(
            feature_vec, self.tick
        )

        if is_new:
            events.append(self._log("concept_created", {
                "concept_id": matched_concept.id,
                "label": matched_concept.label,
            }))
        else:
            events.append(self._log("concept_reinforced", {
                "concept_id": matched_concept.id,
                "label": matched_concept.label,
                "strength": round(matched_concept.strength, 4),
                "exposure_count": matched_concept.exposure_count,
            }))

        # Ensure matched concept is in active list
        matched_concept.activation = 1.0

        # 3. Get all currently active concepts
        all_active = self.concept_memory.get_all_active()
        active_ids = [c.id for c in all_active]
        activations = {c.id: c.activation for c in all_active}

        # 4. Strengthen associations among co-active concepts
        if len(active_ids) >= 2:
            self.association_graph.strengthen(active_ids, activations)
            strengthened = self.association_graph.get_recently_strengthened(active_ids)
            if strengthened:
                events.append(self._log("association_strengthened", {
                    "edges": strengthened,
                    "concept_ids": active_ids,
                }))

        # 5. Store episode
        episode_concepts = [
            {"id": c.id, "label": c.label, "activation": round(c.activation, 4)}
            for c in all_active
        ]
        episode = self.episodic_memory.store(
            tick=self.tick,
            feature_vec=feature_vec,
            active_concepts=episode_concepts,
        )
        # Link episode to concepts
        for c in all_active:
            c.link_episode(episode.id)

        events.append(self._log("episode_stored", {
            "episode_id": episode.id,
            "concept_count": len(episode_concepts),
        }))

        # 6. Decay
        self.concept_memory.decay_all(self.tick)
        self.association_graph.decay_all()

        # Build summary
        return {
            "tick": self.tick,
            "events": events,
            "matched_concept": matched_concept.to_dict(),
            "is_new_concept": is_new,
            "active_concepts": [c.to_dict() for c in all_active],
            "episode": episode.to_dict(),
            "input_features": vector_to_dict(feature_vec),
        }

    def recall(self, cue_vector: np.ndarray) -> RecallTrace:
        """Perform cue-based recall and log it."""
        trace = self.recall_engine.recall(cue_vector, self.tick)
        self._log("recall", {
            "initial_matches": len(trace.initial_matches),
            "final_concepts": len(trace.final_ranking),
            "episodes_retrieved": len(trace.retrieved_episodes),
            "explanation": trace.explanation,
        })
        return trace

    def get_state(self) -> dict:
        """Full serializable snapshot for UI."""
        return {
            "tick": self.tick,
            "current_input": (
                vector_to_dict(self.current_input) if self.current_input is not None
                else None
            ),
            "current_input_raw": (
                [round(float(v), 4) for v in self.current_input]
                if self.current_input is not None else None
            ),
            "concepts": self.concept_memory.to_dict(),
            "concept_count": len(self.concept_memory),
            "graph": self.association_graph.to_dict(),
            "graph_nodes": [
                {
                    "id": c.id,
                    "label": c.label,
                    "strength": round(c.strength, 4),
                    "activation": round(c.activation, 4),
                }
                for c in self.concept_memory.concepts.values()
            ],
            "episodes": self.episodic_memory.to_dict(n=30),
            "episode_count": len(self.episodic_memory),
            "recent_events": self.event_log[-50:],
        }

    def reset(self):
        """Clear all memory."""
        self.__init__()
