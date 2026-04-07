/* ============================================================
   log.js — Event log with filtering
   ============================================================ */

const EventLog = {
    _entries: [],
    _filter: 'all',
    _maxEntries: 500,

    addEntry(event) {
        this._entries.push(event);
        if (this._entries.length > this._maxEntries) {
            this._entries = this._entries.slice(-this._maxEntries);
        }
        this._appendToDOM(event);
    },

    _appendToDOM(event) {
        if (this._filter !== 'all' && event.type !== this._filter) return;

        const container = document.getElementById('event-log');
        const el = document.createElement('div');
        el.className = 'log-entry';
        el.dataset.type = event.type;

        const detail = this._formatDetail(event);

        el.innerHTML = `
            <span class="log-tick">${event.tick}</span>
            <span class="log-type log-type-${event.type}">${this._formatType(event.type)}</span>
            <span class="log-detail">${detail}</span>
        `;

        container.appendChild(el);

        // Auto-scroll to bottom
        container.scrollTop = container.scrollHeight;
    },

    _formatType(type) {
        const map = {
            'input': 'INPUT',
            'concept_created': 'CREATED',
            'concept_reinforced': 'REINFORCE',
            'association_strengthened': 'ASSOC',
            'episode_stored': 'EPISODE',
            'recall': 'RECALL',
        };
        return map[type] || type.toUpperCase();
    },

    _formatDetail(event) {
        switch (event.type) {
            case 'input': {
                const feats = event.features;
                if (!feats) return '';
                const top3 = Object.entries(feats)
                    .sort((a, b) => b[1] - a[1])
                    .slice(0, 3)
                    .map(([k, v]) => `${k}:${v.toFixed(2)}`)
                    .join(', ');
                return `Top: ${top3}`;
            }
            case 'concept_created':
                return `New concept "${event.label}" (${event.concept_id?.slice(0, 6)}…)`;
            case 'concept_reinforced':
                return `"${event.label}" str=${event.strength?.toFixed(3)} exp=${event.exposure_count}`;
            case 'association_strengthened': {
                const n = event.edges?.length || 0;
                return `${n} edge(s) among ${event.concept_ids?.length || 0} concepts`;
            }
            case 'episode_stored':
                return `Episode ${event.episode_id?.slice(0, 6)}… (${event.concept_count} concepts)`;
            case 'recall':
                return event.explanation || `${event.initial_matches} matches → ${event.episodes_retrieved} episodes`;
            default:
                return JSON.stringify(event).slice(0, 80);
        }
    },

    setFilter(type) {
        this._filter = type;
        this._rerender();
    },

    _rerender() {
        const container = document.getElementById('event-log');
        container.innerHTML = '';
        for (const entry of this._entries) {
            this._appendToDOM(entry);
        }
    },

    clear() {
        this._entries = [];
        document.getElementById('event-log').innerHTML = '';
    },
};
