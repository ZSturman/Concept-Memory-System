/* ============================================================
   main.js — App controller, socket management, mode switching
   ============================================================ */

const App = {
    socket: null,
    state: null,
    selectedConceptId: null,
    streaming: false,
    featureNames: [],
    lastStepResult: null,

    init() {
        this.socket = io();
        this._bindSocket();
        this._bindControls();
        this._loadScenarios();
        this._loadConfig();
    },

    _bindSocket() {
        this.socket.on('connect', () => {
            this._status('Connected', 'var(--accent-green)');
        });

        this.socket.on('disconnect', () => {
            this._status('Disconnected', 'var(--accent-red)');
            this.streaming = false;
            this._updatePlayButtons();
        });

        this.socket.on('state_update', (data) => {
            this.state = data;
            this._onStateUpdate(data);
        });

        this.socket.on('step_result', (data) => {
            this.lastStepResult = data;
            this._onStepResult(data);
        });

        this.socket.on('recall_result', (data) => {
            RecallPanel.render(data);
        });

        this.socket.on('scenario_loaded', (data) => {
            this._status(`Loaded: ${data.name} (${data.steps} steps)`, 'var(--accent-cyan)');
        });

        this.socket.on('error', (data) => {
            this._status(`Error: ${data.message}`, 'var(--accent-red)');
        });
    },

    _bindControls() {
        document.getElementById('btn-step').addEventListener('click', () => {
            this.socket.emit('step');
        });

        document.getElementById('btn-play').addEventListener('click', () => {
            const speed = parseFloat(document.getElementById('speed-slider').value);
            this.socket.emit('start_stream', { speed });
            this.streaming = true;
            this._updatePlayButtons();
            this._status('Streaming…', 'var(--accent-blue)');
        });

        document.getElementById('btn-stop').addEventListener('click', () => {
            this.socket.emit('stop_stream');
            this.streaming = false;
            this._updatePlayButtons();
            this._status('Stopped', 'var(--accent-yellow)');
        });

        document.getElementById('speed-slider').addEventListener('input', (e) => {
            const speed = parseFloat(e.target.value);
            document.getElementById('speed-label').textContent = speed.toFixed(1) + 's';
            if (this.streaming) {
                this.socket.emit('set_speed', { speed });
            }
        });

        document.getElementById('btn-load').addEventListener('click', () => {
            const name = document.getElementById('scenario-select').value;
            if (name) {
                this.socket.emit('load_scenario', { name });
            }
        });

        document.getElementById('btn-reset').addEventListener('click', () => {
            if (confirm('Reset all memory?')) {
                this.socket.emit('reset');
                this.selectedConceptId = null;
                this.streaming = false;
                this._updatePlayButtons();
                EventLog.clear();
                RecallPanel.clear();
                this._status('Reset', 'var(--accent-yellow)');
            }
        });

        document.getElementById('btn-recall-current').addEventListener('click', () => {
            this.socket.emit('recall_current');
        });

        document.getElementById('btn-recall-custom').addEventListener('click', () => {
            const text = document.getElementById('cue-text').value.trim();
            if (!text) return;
            const parts = text.split(',').map(s => {
                s = s.trim();
                if (s === '?' || s === '' || s === 'null') return null;
                const n = parseFloat(s);
                return isNaN(n) ? null : n;
            });
            // Pad to FEATURE_DIM
            while (parts.length < (this.featureNames.length || 10)) parts.push(null);
            this.socket.emit('recall', { features: parts });
        });

        document.getElementById('btn-clear-log').addEventListener('click', () => {
            EventLog.clear();
        });

        // Log filter buttons
        document.querySelectorAll('.filter-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                EventLog.setFilter(btn.dataset.type);
            });
        });
    },

    _loadScenarios() {
        fetch('/api/scenarios')
            .then(r => r.json())
            .then(scenarios => {
                const sel = document.getElementById('scenario-select');
                scenarios.forEach(name => {
                    const opt = document.createElement('option');
                    opt.value = name;
                    opt.textContent = name;
                    sel.appendChild(opt);
                });
            });
    },

    _loadConfig() {
        fetch('/api/config')
            .then(r => r.json())
            .then(cfg => {
                this.featureNames = cfg.FEATURE_NAMES || [];
                Panels.setFeatureNames(this.featureNames);
            });
    },

    _onStateUpdate(data) {
        document.getElementById('tick-counter').textContent = data.tick;
        Panels.renderInput(data.current_input, data.current_input_raw);
        Panels.renderActiveConcepts(data.concepts, this.lastStepResult);
        if (this.selectedConceptId) {
            const concept = data.concepts.find(c => c.id === this.selectedConceptId);
            if (concept) Panels.renderConceptDetail(concept);
        }
        Panels.renderEpisodes(data.episodes);
        ConceptGraph.update(data.graph_nodes, data.graph?.edges || []);
    },

    _onStepResult(data) {
        // Log events
        if (data.events) {
            data.events.forEach(ev => EventLog.addEntry(ev));
        }
        // Show motif hint
        if (data.motif_hint) {
            const el = document.getElementById('input-motif');
            if (el) el.textContent = `motif: ${data.motif_hint}`;
        }
    },

    selectConcept(conceptId) {
        this.selectedConceptId = conceptId;
        // Fetch full detail with history
        fetch(`/api/concept/${conceptId}`)
            .then(r => r.json())
            .then(detail => {
                Panels.renderConceptDetail(detail);
            });
        // Update selection highlight
        document.querySelectorAll('.concept-item').forEach(el => {
            el.classList.toggle('selected', el.dataset.id === conceptId);
        });
    },

    _updatePlayButtons() {
        document.getElementById('btn-play').disabled = this.streaming;
        document.getElementById('btn-stop').disabled = !this.streaming;
    },

    _status(msg, color) {
        const el = document.getElementById('status-msg');
        el.textContent = msg;
        el.style.color = color || 'var(--accent-green)';
    },
};
