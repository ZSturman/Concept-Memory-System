"""REST and SocketIO API endpoints."""

import numpy as np
from flask import Blueprint, jsonify, request
from flask_socketio import SocketIO, emit

from core.memory_system import MemorySystem
from core.feature_space import make_partial_cue
from input.simulator import SimulatedInput, MOTIFS
from input.scenarios import get_scenario, list_scenarios
import config

api_bp = Blueprint("api", __name__, url_prefix="/api")

# --- Shared state ---
memory_system = MemorySystem()
input_source: SimulatedInput | None = None
_streaming = False
_stream_speed = 1.0  # seconds between steps


def _get_input_source() -> SimulatedInput:
    global input_source
    if input_source is None:
        input_source = SimulatedInput()
    return input_source


# ============================================================
# REST endpoints
# ============================================================

@api_bp.route("/state")
def get_state():
    return jsonify(memory_system.get_state())


@api_bp.route("/concepts")
def get_concepts():
    return jsonify(memory_system.concept_memory.to_dict())


@api_bp.route("/concept/<concept_id>")
def get_concept(concept_id):
    c = memory_system.concept_memory.get_concept(concept_id)
    if c is None:
        return jsonify({"error": "not found"}), 404
    return jsonify(c.to_dict(include_history=True))


@api_bp.route("/episodes")
def get_episodes():
    n = request.args.get("n", 30, type=int)
    return jsonify(memory_system.episodic_memory.to_dict(n=n))


@api_bp.route("/graph")
def get_graph():
    state = memory_system.get_state()
    return jsonify({
        "nodes": state["graph_nodes"],
        "edges": state["graph"]["edges"],
    })


@api_bp.route("/recall", methods=["POST"])
def do_recall():
    data = request.get_json(force=True)
    features = data.get("features")
    if features is None:
        return jsonify({"error": "features required"}), 400

    cue = np.array(features, dtype=float)
    # Replace None with NaN for partial cues
    for i in range(len(cue)):
        if cue[i] is None or np.isnan(cue[i]):
            cue[i] = np.nan

    trace = memory_system.recall(cue)
    return jsonify(trace.to_dict())


@api_bp.route("/inject", methods=["POST"])
def inject_input():
    data = request.get_json(force=True)
    features = data.get("features")
    if features is None:
        return jsonify({"error": "features required"}), 400

    vec = np.array(features, dtype=float)
    result = memory_system.process_input(vec)
    return jsonify(result)


@api_bp.route("/reset", methods=["POST"])
def reset_system():
    global input_source, _streaming
    memory_system.reset()
    input_source = None
    _streaming = False
    return jsonify({"status": "reset", "tick": 0})


@api_bp.route("/scenarios")
def get_scenarios():
    return jsonify(list_scenarios())


@api_bp.route("/scenario/<name>", methods=["POST"])
def load_scenario(name):
    global input_source
    src = get_scenario(name)
    if src is None:
        return jsonify({"error": f"unknown scenario: {name}"}), 404
    input_source = src
    memory_system.reset()
    return jsonify({"status": "loaded", "scenario": name,
                    "steps": len(src.sequence)})


@api_bp.route("/motifs")
def get_motifs():
    return jsonify({
        name: [round(float(v), 4) for v in vec]
        for name, vec in MOTIFS.items()
    })


@api_bp.route("/config")
def get_config():
    return jsonify({
        "FEATURE_DIM": config.FEATURE_DIM,
        "FEATURE_NAMES": config.FEATURE_NAMES,
        "CONCEPT_MATCH_THRESHOLD": config.CONCEPT_MATCH_THRESHOLD,
        "MIN_ACTIVATION_THRESHOLD": config.MIN_ACTIVATION_THRESHOLD,
        "SPREADING_ACTIVATION_STEPS": config.SPREADING_ACTIVATION_STEPS,
        "MAX_EPISODES": config.MAX_EPISODES,
    })


# ============================================================
# SocketIO events
# ============================================================

def register_socketio_events(sio: SocketIO):

    @sio.on("connect")
    def on_connect():
        emit("state_update", memory_system.get_state())

    @sio.on("step")
    def on_step():
        """Advance one tick: get next input from source, process it."""
        src = _get_input_source()
        motif_name = src.peek_name()
        vec = src.next()
        result = memory_system.process_input(vec)
        result["motif_hint"] = motif_name
        state = memory_system.get_state()
        emit("step_result", result)
        emit("state_update", state)
        # Broadcast to all clients
        sio.emit("state_update", state, broadcast=True, include_self=False)

    @sio.on("start_stream")
    def on_start_stream(data=None):
        global _streaming, _stream_speed
        _streaming = True
        speed = 0.5
        if data and "speed" in data:
            speed = max(0.1, min(5.0, float(data["speed"])))
        _stream_speed = speed
        _run_stream(sio)

    @sio.on("stop_stream")
    def on_stop_stream():
        global _streaming
        _streaming = False

    @sio.on("recall")
    def on_recall(data):
        features = data.get("features")
        if features is None:
            emit("error", {"message": "features required"})
            return
        cue = np.array(features, dtype=float)
        for i in range(len(cue)):
            if cue[i] is None:
                cue[i] = np.nan
        trace = memory_system.recall(cue)
        emit("recall_result", trace.to_dict())

    @sio.on("recall_current")
    def on_recall_current():
        """Use the current input as a recall cue."""
        if memory_system.current_input is not None:
            trace = memory_system.recall(memory_system.current_input)
            emit("recall_result", trace.to_dict())
        else:
            emit("error", {"message": "no current input"})

    @sio.on("load_scenario")
    def on_load_scenario(data):
        global input_source
        name = data.get("name", "full_demo")
        src = get_scenario(name)
        if src is None:
            emit("error", {"message": f"unknown scenario: {name}"})
            return
        input_source = src
        memory_system.reset()
        emit("scenario_loaded", {"name": name, "steps": len(src.sequence)})
        emit("state_update", memory_system.get_state())

    @sio.on("reset")
    def on_reset():
        global input_source, _streaming
        _streaming = False
        memory_system.reset()
        input_source = None
        emit("state_update", memory_system.get_state())

    @sio.on("set_speed")
    def on_set_speed(data):
        global _stream_speed
        _stream_speed = max(0.1, min(5.0, float(data.get("speed", 0.5))))


def _run_stream(sio: SocketIO):
    """Background streaming loop."""
    import eventlet

    def stream_loop():
        global _streaming
        src = _get_input_source()
        while _streaming:
            motif_name = src.peek_name()
            vec = src.next()
            result = memory_system.process_input(vec)
            result["motif_hint"] = motif_name
            state = memory_system.get_state()
            sio.emit("step_result", result)
            sio.emit("state_update", state)
            eventlet.sleep(_stream_speed)

    eventlet.spawn(stream_loop)
