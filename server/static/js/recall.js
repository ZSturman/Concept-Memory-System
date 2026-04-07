/* ============================================================
   recall.js — Recall trace visualization
   ============================================================ */

const RecallPanel = {
    _lastTrace: null,
    _animStep: 0,
    _animTimer: null,

    render(trace) {
        this._lastTrace = trace;
        const container = document.getElementById('recall-content');

        if (!trace) {
            container.innerHTML = '<p class="placeholder">No recall yet</p>';
            return;
        }

        let html = '';

        // Cue
        html += '<div class="recall-step">';
        html += '<div class="recall-step-title">Cue Vector</div>';
        if (trace.cue_raw) {
            const names = Panels.featureNames.length > 0
                ? Panels.featureNames
                : trace.cue_raw.map((_, i) => `f${i}`);
            trace.cue_raw.forEach((v, i) => {
                if (v !== null && v !== undefined) {
                    html += `<div class="recall-match-item">
                        <span>${names[i] || 'f' + i}</span>
                        <span>${v.toFixed(3)}</span>
                    </div>`;
                }
            });
        }
        html += '</div>';

        // Initial matches
        if (trace.initial_matches && trace.initial_matches.length > 0) {
            html += '<div class="recall-step">';
            html += '<div class="recall-step-title">Step 1: Direct Matches</div>';
            trace.initial_matches.forEach(m => {
                html += `<div class="recall-match-item">
                    <span>${m.label}</span>
                    <span>${m.activation.toFixed(3)}</span>
                </div>`;
            });
            html += '</div>';
        }

        // Spreading activation steps
        if (trace.spread_steps && trace.spread_steps.length > 1) {
            for (let step = 1; step < trace.spread_steps.length; step++) {
                const snapshot = trace.spread_steps[step];
                const entries = Object.entries(snapshot).sort((a, b) => b[1] - a[1]).slice(0, 8);
                html += `<div class="recall-step">`;
                html += `<div class="recall-step-title">Step ${step + 1}: Spread (iteration ${step})</div>`;
                entries.forEach(([id, act]) => {
                    // Find label
                    const label = this._findLabel(trace, id);
                    const wasInitial = trace.initial_matches?.some(m => m.id === id);
                    const marker = wasInitial ? '' : ' ★';
                    html += `<div class="recall-match-item">
                        <span>${label}${marker}</span>
                        <span>${act.toFixed(3)}</span>
                    </div>`;
                });
                html += '</div>';
            }
        }

        // Final ranking
        if (trace.final_ranking && trace.final_ranking.length > 0) {
            html += '<div class="recall-step">';
            html += '<div class="recall-step-title">Final Concept Ranking</div>';
            trace.final_ranking.forEach(r => {
                const marker = r.was_initial ? '' : ' (via spread)';
                html += `<div class="recall-match-item">
                    <span>${r.label}${marker}</span>
                    <span>act=${r.activation.toFixed(3)} str=${r.strength.toFixed(3)}</span>
                </div>`;
            });
            html += '</div>';
        }

        // Retrieved episodes
        if (trace.retrieved_episodes && trace.retrieved_episodes.length > 0) {
            html += '<div class="recall-step">';
            html += '<div class="recall-step-title">Retrieved Episodes</div>';
            trace.retrieved_episodes.forEach(ep => {
                const concepts = (ep.active_concepts || []).map(c => c.label || c.id.slice(0, 6)).join(', ');
                html += `<div class="recall-match-item">
                    <span>t=${ep.tick} [${concepts}]</span>
                    <span>score=${ep.match_score?.toFixed(3) || '?'}</span>
                </div>`;
            });
            html += '</div>';

            // Highlight retrieved episodes in the episode panel
            this._highlightEpisodes(trace.retrieved_episodes.map(e => e.id));
        }

        // Explanation
        if (trace.explanation) {
            html += `<div class="recall-explanation">${trace.explanation}</div>`;
        }

        container.innerHTML = html;

        // Animate graph highlighting through spread steps
        this._animateSpread(trace);
    },

    _findLabel(trace, conceptId) {
        const initial = trace.initial_matches?.find(m => m.id === conceptId);
        if (initial) return initial.label;
        const final_ = trace.final_ranking?.find(r => r.id === conceptId);
        if (final_) return final_.label;
        return conceptId.slice(0, 8);
    },

    _highlightEpisodes(episodeIds) {
        const idSet = new Set(episodeIds);
        document.querySelectorAll('.episode-item').forEach(el => {
            el.classList.toggle('highlighted', idSet.has(el.dataset.id));
        });
    },

    _animateSpread(trace) {
        if (this._animTimer) {
            clearInterval(this._animTimer);
            this._animTimer = null;
        }

        if (!trace.spread_steps || trace.spread_steps.length === 0) return;

        let step = 0;
        this._animTimer = setInterval(() => {
            if (step >= trace.spread_steps.length) {
                clearInterval(this._animTimer);
                this._animTimer = null;
                return;
            }
            ConceptGraph.highlightRecall(trace.spread_steps[step]);
            step++;
        }, 600);
    },

    clear() {
        this._lastTrace = null;
        if (this._animTimer) {
            clearInterval(this._animTimer);
            this._animTimer = null;
        }
        document.getElementById('recall-content').innerHTML = '<p class="placeholder">No recall yet</p>';
    },
};
