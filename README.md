# Concept Memory System

A compact, inspectable experimental memory architecture that learns distributed concepts from sensory-like feature vectors, links co-active concepts via Hebbian association, stores episodic traces, and supports cue-based recall with spreading activation — all visible through a real-time browser dashboard.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run the system
python run.py

# Options
python run.py --port 8080        # custom port
python run.py --no-browser       # don't auto-open browser
```

The dashboard opens automatically at `http://127.0.0.1:5000`.

## The Memory Loop

```
  Sensory Input (feature vector)
       │
       ▼
  ┌─────────────────┐
  │  Feature Space   │  10 named features: hue, saturation, brightness,
  │  [0,1]^10        │  size, position_x/y, shape_roundness, motion,
  └────────┬─────────┘  temporal_phase, texture_regularity
           │
           ▼
  ┌─────────────────┐
  │ Concept Memory   │  Compare input to all concept prototypes (cosine sim)
  │                  │  ≥ 0.75 → reinforce existing concept
  │                  │  < 0.75 → create new concept
  └────────┬─────────┘
           │
           ▼
  ┌─────────────────┐
  │ Association      │  Co-active concepts strengthen shared edges
  │ Graph            │  (Hebbian: Δw ∝ act_i × act_j)
  └────────┬─────────┘  Edges decay each tick
           │
           ▼
  ┌─────────────────┐
  │ Episodic Memory  │  Store compact trace: feature snapshot +
  │                  │  active concepts + tick number
  └────────┬─────────┘
           │
           ▼
  ┌─────────────────┐
  │ Recall Engine    │  Cue → match concepts → spread activation
  │                  │  → rank concepts → retrieve episodes
  └──────────────────┘
```

## Concepts Are Not Labels

Each concept is a **learned prototype** — a feature vector that represents the "center" of a recurring pattern. The concept drifts as it absorbs new inputs, stabilizing over time as strength increases (learning rate decays: `lr = 0.3 / (1 + strength × 3)`). Labels like `"hi-hue_hi-saturation_hi-brightness"` are auto-generated from the prototype's dominant features and exist only for visualization.

## Dashboard Panels

### Input Features
Horizontal bar chart showing the current 10-dimensional feature vector. Color-coded from cool (low) to warm (high).

### Active Concepts
Currently activated concepts sorted by activation. Shows:
- **Label** (auto-generated from prototype)
- **Activation bar** (how well it matches current input)
- **Strength** (familiarity from repeated reinforcement)
- **Badge**: `NEW` (just created) or `reinforced` (matched existing concept)

Click any concept to inspect it in the detail panel.

### Concept Detail
For a selected concept:
- **Prototype** bar chart (its learned feature representation)
- **Stats**: strength, stability, exposure count, creation tick
- **Drift chart**: how the prototype has changed over successive reinforcements (shows stabilization)
- **Linked episodes**: recent episodes where this concept was active

### Concept Graph
D3.js force-directed graph:
- **Nodes** = concepts (size ∝ strength, color ∝ activation)
- **Edges** = association weights (thickness ∝ weight)
- Active nodes glow; active edges turn purple
- During recall: animated spreading activation wave
- Drag nodes to rearrange; click to select

### Episodes
Scrollable list of recent episodes (newest first). Each shows:
- Tick number
- Mini feature heatmap
- Concept badges

During recall, retrieved episodes are highlighted in orange.

### Recall Trace
Step-by-step breakdown of the last recall:
1. **Cue vector** (which features were provided)
2. **Direct matches** (concepts matching the cue)
3. **Spreading activation** (each iteration, showing new concepts reached via graph edges)
4. **Final ranking** (all activated concepts after spread)
5. **Retrieved episodes** (linked to top-ranked concepts)
6. **Explanation** (auto-generated text summary)

### Event Log
Timestamped, color-coded log of all system activity:
- 🔵 **INPUT** — feature vector received
- 🟡 **CREATED** — new concept formed
- 🟢 **REINFORCE** — existing concept strengthened
- 🟣 **ASSOC** — association edges strengthened
- ⚫ **EPISODE** — episode stored
- 🟠 **RECALL** — recall event

Filter buttons to isolate event types.

## Interaction Modes

### Learning Mode (Play)
1. Select a scenario from the dropdown → click **Load**
2. Click **▶ Play** to stream inputs automatically
3. Adjust **Speed** slider (0.1s to 2.0s per tick)
4. Watch concepts form, strengthen, and link in real time
5. Click **⏹ Stop** to pause

### Step Mode
Click **Step** to advance exactly one tick. Useful for:
- Watching a single input propagate through the system
- Observing when a concept is reinforced vs. created
- Seeing which edges strengthen after co-activation

### Recall Mode
- **Recall Current**: use the last input as a cue
- **Custom Cue**: enter partial features as comma-separated values. Use `?` for unknown dimensions.
  Example: `0.9,0.8,?,?,?,?,0.9,?,?,?` (cue with only hue, saturation, and roundness)

## Scenarios

| Scenario | What it demonstrates |
|----------|---------------------|
| `basic_formation` | Three motifs repeated 10× each → concept stabilization |
| `co_occurrence` | Two motif pairs appear consecutively → association building |
| `recall_demo` | Mixed learning then partial-cue recall |
| `full_demo` | Formation → association → mixed exposure (66 steps) |

## Example Walkthrough

1. **Load** `full_demo` → **Play** (speed 0.5s)
2. Watch the first 10 ticks: `warm_blob` motif repeats, a concept forms and stabilizes (strength climbs, drift decreases)
3. Ticks 11–20: `cool_streak` forms a second concept — observe two separate nodes in the graph
4. Ticks 21–30: `bright_dot` forms a third concept
5. Ticks 31–42: `warm_blob` and `bright_dot` alternate rapidly — an association edge appears and thickens between them
6. **Stop**. Click `warm_blob` concept → detail panel shows high strength, low drift, linked episodes
7. Click **Recall Current** or enter custom cue `0.9,0.8,?,?,?,?,?,?,?,?` → recall trace shows:
   - Direct match to `warm_blob` concept
   - Spread reaches `bright_dot` via association edge
   - Episodes involving both concepts are retrieved
8. Observe the graph: `warm_blob` and `bright_dot` nodes glow during recall, their shared edge pulses

## Architecture

```
project/
├── run.py                    # Entry point
├── config.py                 # All tunable parameters
├── core/
│   ├── feature_space.py      # Feature definitions, cosine similarity, partial match
│   ├── concept.py            # Concept node (prototype, reinforcement, history)
│   ├── concept_memory.py     # Concept store, match-or-create logic
│   ├── association_graph.py  # Hebbian co-activation graph, spreading activation
│   ├── episode.py            # Episode dataclass
│   ├── episodic_memory.py    # Episode store + retrieval
│   ├── recall_engine.py      # Cue → match → spread → retrieve → trace
│   └── memory_system.py      # Orchestrator
├── input/
│   ├── base.py               # Abstract InputSource interface
│   ├── simulator.py          # Synthetic motif generator with noise
│   └── scenarios.py          # Pre-built demo sequences
├── server/
│   ├── app.py                # Flask + SocketIO setup
│   ├── api.py                # REST + WebSocket endpoints
│   └── static/               # Dashboard (HTML, CSS, JS)
└── requirements.txt
```

## Tunable Parameters (config.py)

| Parameter | Default | Purpose |
|-----------|---------|---------|
| `CONCEPT_MATCH_THRESHOLD` | 0.75 | Cosine similarity to count as "same concept" |
| `LEARNING_RATE_INITIAL` | 0.3 | Prototype update rate (decays with strength) |
| `STRENGTH_GROWTH_RATE` | 0.1 | Strength increase per reinforcement |
| `ASSOCIATION_STRENGTHEN_RATE` | 0.15 | Hebbian edge weight increase rate |
| `ASSOCIATION_DECAY_RATE` | 0.01 | Global edge decay per tick |
| `SPREADING_ACTIVATION_STEPS` | 3 | Iterations of activation spread during recall |
| `SPREADING_DECAY` | 0.5 | Decay factor per spread step |
| `MAX_EPISODES` | 500 | FIFO episode memory cap |
| `ACTIVATION_DECAY_RATE` | 0.4 | Per-tick concept activation decay |

## Design Decisions

- **No database** — all in-memory, JSON-serializable for snapshots
- **No pretrained ML** — cosine similarity + weighted averaging only
- **Hebbian co-activation** — simple, biologically-inspired linking
- **Hardware-aware** — compact representations, simple ops, abstract `InputSource` interface supports future sensor/camera swap
- **Labels are secondary** — auto-generated from prototype features; the prototype IS the concept
