"""Pre-built demo scenarios for the concept memory system."""

from input.simulator import SimulatedInput


def basic_formation(repeats: int = 10) -> SimulatedInput:
    """Repeat 3 motifs N times each to demonstrate concept stabilization.
    Pattern: warm_blob x N, cool_streak x N, bright_dot x N.
    """
    sequence = (
        ["warm_blob"] * repeats +
        ["cool_streak"] * repeats +
        ["bright_dot"] * repeats
    )
    return SimulatedInput(sequence=sequence, sigma=0.05, seed=42)


def co_occurrence(repeats: int = 12) -> SimulatedInput:
    """Two motifs always appear consecutively to build association.
    Pattern: (warm_blob, bright_dot) x N, then (cool_streak, dark_block) x N.
    """
    pair_a = []
    pair_b = []
    for _ in range(repeats):
        pair_a.extend(["warm_blob", "bright_dot"])
        pair_b.extend(["cool_streak", "dark_block"])
    return SimulatedInput(sequence=pair_a + pair_b, sigma=0.05, seed=123)


def recall_demo() -> SimulatedInput:
    """Learn motifs, then the system should be queried with partial cues.
    This just provides the learning phase. Recall is triggered separately.
    """
    sequence = (
        ["warm_blob"] * 8 +
        ["cool_streak"] * 8 +
        ["bright_dot"] * 8 +
        ["warm_blob", "bright_dot"] * 4 +
        ["cool_streak", "dark_block"] * 4
    )
    return SimulatedInput(sequence=sequence, sigma=0.05, seed=456)


def full_demo() -> SimulatedInput:
    """Combined scenario: formation → association → (then recall triggered separately).
    Annotated phases for the event log.
    """
    sequence = (
        # Phase 1: Concept Formation (30 inputs)
        ["warm_blob"] * 10 +
        ["cool_streak"] * 10 +
        ["bright_dot"] * 10 +
        # Phase 2: Association Building (24 inputs)
        ["warm_blob", "bright_dot"] * 6 +
        ["cool_streak", "dark_block"] * 6 +
        # Phase 3: Mixed (12 inputs)
        ["warm_blob", "cool_streak", "bright_dot", "dark_block"] * 3
    )
    return SimulatedInput(sequence=sequence, sigma=0.05, seed=789)


SCENARIOS = {
    "basic_formation": basic_formation,
    "co_occurrence": co_occurrence,
    "recall_demo": recall_demo,
    "full_demo": full_demo,
}


def get_scenario(name: str) -> SimulatedInput | None:
    factory = SCENARIOS.get(name)
    if factory:
        return factory()
    return None


def list_scenarios() -> list[str]:
    return list(SCENARIOS.keys())
