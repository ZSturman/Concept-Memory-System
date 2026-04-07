"""All tunable parameters for the Concept Memory System."""

# Feature space
FEATURE_DIM = 10
FEATURE_NAMES = [
    "hue", "saturation", "brightness", "size",
    "position_x", "position_y", "shape_roundness",
    "motion", "temporal_phase", "texture_regularity",
]

# Concept matching
CONCEPT_MATCH_THRESHOLD = 0.80  # pattern similarity to count as "same concept"
MIN_ACTIVATION_THRESHOLD = 0.5  # below this, a concept is not considered active

# Learning
LEARNING_RATE_INITIAL = 0.3     # prototype update rate for brand-new concepts
STRENGTH_GROWTH_RATE = 0.1      # how much strength increases per reinforcement
MAX_STRENGTH = 1.0

# Association graph
ASSOCIATION_STRENGTHEN_RATE = 0.15
ASSOCIATION_DECAY_RATE = 0.01
MAX_ASSOCIATION_WEIGHT = 1.0

# Spreading activation
SPREADING_ACTIVATION_STEPS = 3
SPREADING_DECAY = 0.5

# Episodic memory
MAX_EPISODES = 500
EPISODE_RETRIEVAL_TOP_K = 5

# Activation decay
ACTIVATION_DECAY_RATE = 0.4     # per-tick multiplicative decay

# Concept history
HISTORY_SNAPSHOT_INTERVAL = 3   # snapshot prototype every N reinforcements
MAX_HISTORY_SNAPSHOTS = 20

# Auto-labeling
LABEL_TOP_FEATURES = 3          # how many dominant features to include in auto-label
