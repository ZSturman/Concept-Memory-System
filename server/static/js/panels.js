/* ============================================================
   panels.js — Input, Active Concepts, Concept Detail, Episodes
   ============================================================ */

const Panels = {
    featureNames: [],

    setFeatureNames(names) {
        this.featureNames = names;
    },

    // --- Feature color based on value ---
    _featureColor(value) {
        // Cool (blue) to warm (orange/red) gradient
        const r = Math.round(40 + value * 200);
        const g = Math.round(80 + (1 - Math.abs(value - 0.5) * 2) * 120);
        const b = Math.round(220 - value * 180);
        return `rgb(${r}, ${g}, ${b})`;
    },

    // --- Feature mini heatmap ---
    _featureMiniHtml(values) {
        if (!values) return '';
        return '<div class="feature-mini">' +
            values.map(v => {
                const color = this._featureColor(v);
                return `<div class="feature-mini-cell" style="background:${color}" title="${v.toFixed(2)}"></div>`;
            }).join('') +
            '</div>';
    },

    // ============================================================
    // Input Features Panel
    // ============================================================
    renderInput(features, featuresRaw) {
        const container = document.getElementById('input-bars');
        if (!features || !featuresRaw) {
            container.innerHTML = '<p class="placeholder">No input yet</p>';
            return;
        }

        const names = this.featureNames.length > 0
            ? this.featureNames
            : Object.keys(features);

        let html = '';
        for (let i = 0; i < names.length; i++) {
            const name = names[i];
            const val = featuresRaw[i] !== undefined ? featuresRaw[i] : (features[name] || 0);
            const pct = (val * 100).toFixed(1);
            const color = this._featureColor(val);
            html += `
                <div class="bar-row">
                    <span class="bar-label">${name}</span>
                    <div class="bar-track">
                        <div class="bar-fill" style="width:${pct}%;background:${color}"></div>
                    </div>
                    <span class="bar-value">${val.toFixed(2)}</span>
                </div>`;
        }
        container.innerHTML = html;
    },

    // ============================================================
    // Active Concepts Panel
    // ============================================================
    renderActiveConcepts(concepts, stepResult) {
        const container = document.getElementById('active-list');
        if (!concepts || concepts.length === 0) {
            container.innerHTML = '<p class="placeholder">No concepts yet</p>';
            return;
        }

        // Determine which concept was just matched/created
        const matchedId = stepResult?.matched_concept?.id;
        const isNew = stepResult?.is_new_concept;

        // Sort by activation descending
        const sorted = [...concepts].sort((a, b) => b.activation - a.activation);

        let html = '';
        for (const c of sorted) {
            const selected = c.id === App.selectedConceptId ? ' selected' : '';
            const actPct = (c.activation * 100).toFixed(0);

            let badge = '';
            if (c.id === matchedId) {
                badge = isNew
                    ? '<span class="concept-badge badge-new">NEW</span>'
                    : '<span class="concept-badge badge-reinforced">reinforced</span>';
            }

            html += `
                <div class="concept-item${selected}" data-id="${c.id}"
                     onclick="App.selectConcept('${c.id}')">
                    <span class="concept-label" title="${c.id}">${c.label}</span>
                    <div class="concept-activation">
                        <div class="concept-activation-fill" style="width:${actPct}%"></div>
                    </div>
                    <span class="badge-strength">s:${c.strength.toFixed(2)}</span>
                    ${badge}
                </div>`;
        }
        container.innerHTML = html;
    },

    // ============================================================
    // Concept Detail Panel
    // ============================================================
    renderConceptDetail(concept) {
        const container = document.getElementById('detail-content');
        if (!concept) {
            container.innerHTML = '<p class="placeholder">Click a concept to inspect</p>';
            return;
        }

        // Stats section
        let html = `
            <div class="detail-section">
                <h3>${concept.label} <span style="color:var(--text-dim);font-weight:normal">(${concept.id})</span></h3>
                <div class="detail-stat"><span class="stat-label">Strength</span><span class="stat-value">${concept.strength.toFixed(3)}</span></div>
                <div class="detail-stat"><span class="stat-label">Activation</span><span class="stat-value">${concept.activation.toFixed(3)}</span></div>
                <div class="detail-stat"><span class="stat-label">Stability</span><span class="stat-value">${(concept.stability !== undefined ? concept.stability : 0).toFixed(3)}</span></div>
                <div class="detail-stat"><span class="stat-label">Exposures</span><span class="stat-value">${concept.exposure_count}</span></div>
                <div class="detail-stat"><span class="stat-label">Created at tick</span><span class="stat-value">${concept.created_at}</span></div>
                <div class="detail-stat"><span class="stat-label">Last active</span><span class="stat-value">${concept.last_activated}</span></div>
            </div>`;

        // Prototype bar chart
        const protoRaw = concept.prototype_raw || [];
        if (protoRaw.length > 0) {
            html += '<div class="detail-section"><h3>Prototype</h3><div class="mini-bar-chart">';
            const names = this.featureNames.length > 0
                ? this.featureNames
                : protoRaw.map((_, i) => `feat_${i}`);
            for (let i = 0; i < protoRaw.length; i++) {
                const val = protoRaw[i];
                const pct = (val * 100).toFixed(1);
                const color = this._featureColor(val);
                html += `
                    <div class="bar-row">
                        <span class="bar-label">${names[i] || 'f' + i}</span>
                        <div class="bar-track">
                            <div class="bar-fill" style="width:${pct}%;background:${color}"></div>
                        </div>
                        <span class="bar-value">${val.toFixed(2)}</span>
                    </div>`;
            }
            html += '</div></div>';
        }

        // Drift history
        if (concept.history && concept.history.length > 1) {
            html += '<div class="detail-section"><h3>Prototype Drift</h3>';
            html += '<canvas id="drift-canvas" class="drift-chart"></canvas>';
            html += '</div>';
        }

        // Linked episodes
        if (concept.episode_ids && concept.episode_ids.length > 0) {
            html += '<div class="detail-section"><h3>Linked Episodes (recent)</h3>';
            concept.episode_ids.slice(-5).forEach(eid => {
                html += `<div class="linked-ep-item">${eid}</div>`;
            });
            html += '</div>';
        }

        container.innerHTML = html;

        // Draw drift chart if present
        if (concept.history && concept.history.length > 1) {
            this._drawDriftChart(concept.history);
        }
    },

    _drawDriftChart(history) {
        const canvas = document.getElementById('drift-canvas');
        if (!canvas) return;
        const ctx = canvas.getContext('2d');
        const w = canvas.offsetWidth;
        const h = canvas.offsetHeight;
        canvas.width = w;
        canvas.height = h;

        ctx.clearRect(0, 0, w, h);

        // Compute average drift between consecutive snapshots
        const drifts = [];
        for (let i = 1; i < history.length; i++) {
            const prev = history[i - 1].prototype;
            const curr = history[i].prototype;
            let sum = 0;
            for (let j = 0; j < prev.length; j++) {
                sum += (curr[j] - prev[j]) ** 2;
            }
            drifts.push(Math.sqrt(sum));
        }

        if (drifts.length === 0) return;

        const maxDrift = Math.max(...drifts, 0.01);
        const stepW = w / Math.max(drifts.length - 1, 1);

        ctx.strokeStyle = '#58a6ff';
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        drifts.forEach((d, i) => {
            const x = i * stepW;
            const y = h - (d / maxDrift) * (h - 4);
            if (i === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
        });
        ctx.stroke();

        // Dots
        ctx.fillStyle = '#58a6ff';
        drifts.forEach((d, i) => {
            const x = i * stepW;
            const y = h - (d / maxDrift) * (h - 4);
            ctx.beginPath();
            ctx.arc(x, y, 2, 0, Math.PI * 2);
            ctx.fill();
        });
    },

    // ============================================================
    // Episodes Panel
    // ============================================================
    renderEpisodes(episodes) {
        const container = document.getElementById('episode-list');
        if (!episodes || episodes.length === 0) {
            container.innerHTML = '<p class="placeholder">No episodes yet</p>';
            return;
        }

        const reversed = [...episodes].reverse(); // newest first
        let html = '';
        for (const ep of reversed) {
            const concepts = ep.active_concepts || [];
            const badges = concepts.map(c =>
                `<span class="episode-concept-badge">${c.label || c.id.slice(0, 6)}</span>`
            ).join('');

            const mini = this._featureMiniHtml(ep.features_raw);

            html += `
                <div class="episode-item" data-id="${ep.id}">
                    <span class="episode-tick">t=${ep.tick}</span>
                    ${mini}
                    <div class="episode-concepts">${badges}</div>
                </div>`;
        }
        container.innerHTML = html;
    },
};
