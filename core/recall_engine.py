"""Recall engine: cue-based recall with spreading activation and trace recording."""

import numpy as np
from core.concept_memory import ConceptMemory
from core.association_graph import AssociationGraph
from core.episodic_memory import EpisodicMemory
from core.feature_space import pattern_similarity, partial_match, vector_to_dict
import config


class RecallTrace:
    """Complete record of a recall event, step by step."""

    def __init__(self, cue_vector: np.ndarray):
        self.cue_vector: np.ndarray = cue_vector
        self.initial_matches: list[dict] = []       # [{id, label, activation}]
        self.spread_steps: list[dict[str, float]] = []  # activation map per step
        self.final_ranking: list[dict] = []          # [{id, label, activation}]
        self.retrieved_episodes: list[dict] = []     # episode dicts
        self.explanation: str = ""

    def to_dict(self) -> dict:
        return {
            "cue": vector_to_dict(self.cue_vector),
            "cue_raw": [round(float(v), 4) if not np.isnan(v) else None
                        for v in self.cue_vector],
            "initial_matches": self.initial_matches,
            "spread_steps": [
                {k: round(v, 4) for k, v in step.items()}
                for step in self.spread_steps
            ],
            "final_ranking": self.final_ranking,
            "retrieved_episodes": self.retrieved_episodes,
            "explanation": self.explanation,
        }


class RecallEngine:
    """Performs cue-based recall through the concept memory system."""

    def __init__(self, concept_memory: ConceptMemory,
                 association_graph: AssociationGraph,
                 episodic_memory: EpisodicMemory):
        self.concepts = concept_memory
        self.graph = association_graph
        self.episodes = episodic_memory

    def recall(self, cue_vector: np.ndarray, tick: int) -> RecallTrace:
        """Full recall pipeline:
        1. Match cue against all concepts
        2. Spread activation through association graph
        3. Rank final concept activations
        4. Retrieve relevant episodes
        5. Build explanation
        """
        trace = RecallTrace(cue_vector)

        # Step 1: initial concept matching
        # Use a lower threshold for recall than for learning activation,
        # since partial cues naturally produce lower similarity scores
        is_partial = np.any(np.isnan(cue_vector))
        recall_threshold = config.MIN_ACTIVATION_THRESHOLD * 0.6
        initial_activations: dict[str, float] = {}

        for concept in self.concepts.concepts.values():
            if is_partial:
                sim = partial_match(cue_vector, concept.prototype)
            else:
                sim = pattern_similarity(cue_vector, concept.prototype)

            if sim >= recall_threshold:
                initial_activations[concept.id] = sim
                trace.initial_matches.append({
                    "id": concept.id,
                    "label": concept.label,
                    "activation": round(sim, 4),
                })

        trace.initial_matches.sort(key=lambda x: x["activation"], reverse=True)

        if not initial_activations:
            trace.explanation = "No concepts matched the cue above threshold."
            return trace

        # Step 2: spreading activation
        spread_snapshots = self.graph.spread_activation(initial_activations)
        trace.spread_steps = spread_snapshots

        # Step 3: final ranking — use peak activation across all spread steps
        # so that directly-matched concepts retain their strong initial score
        peak_activations: dict[str, float] = {}
        for snapshot in spread_snapshots:
            for cid, act in snapshot.items():
                peak_activations[cid] = max(peak_activations.get(cid, 0.0), act)
        if not peak_activations:
            peak_activations = dict(initial_activations)
        ranked = sorted(peak_activations.items(), key=lambda x: x[1], reverse=True)

        for concept_id, act in ranked[:10]:
            concept = self.concepts.get_concept(concept_id)
            if concept:
                trace.final_ranking.append({
                    "id": concept.id,
                    "label": concept.label,
                    "activation": round(act, 4),
                    "strength": round(concept.strength, 4),
                    "was_initial": concept.id in initial_activations,
                })

        # Step 4: episode retrieval
        top_concept_ids = {r["id"] for r in trace.final_ranking[:5]}
        ep_results = self.episodes.retrieve_by_concepts(top_concept_ids)
        for ep, score in ep_results:
            ep_dict = ep.to_dict()
            ep_dict["match_score"] = round(score, 4)
            trace.retrieved_episodes.append(ep_dict)

        # Step 5: build explanation
        n_initial = len(trace.initial_matches)
        n_spread = len(trace.final_ranking) - n_initial
        n_episodes = len(trace.retrieved_episodes)

        parts = [f"Cue matched {n_initial} concept(s) directly."]
        if n_spread > 0:
            parts.append(f"Spreading activation reached {n_spread} additional concept(s).")
        if n_episodes > 0:
            parts.append(f"Retrieved {n_episodes} related episode(s).")
        if trace.final_ranking:
            top = trace.final_ranking[0]
            parts.append(f"Strongest recall: '{top['label']}' (activation {top['activation']}).")

        trace.explanation = " ".join(parts)
        return trace
