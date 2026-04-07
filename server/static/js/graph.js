/* ============================================================
   graph.js — D3.js force-directed concept graph with activation
   ============================================================ */

const ConceptGraph = {
    svg: null,
    simulation: null,
    _nodes: [],
    _edges: [],
    _nodeMap: {},
    _initialized: false,

    _init() {
        const svgEl = document.getElementById('graph-svg');
        const rect = svgEl.parentElement.getBoundingClientRect();
        const width = rect.width - 24;
        const height = rect.height - 40;

        this.svg = d3.select('#graph-svg')
            .attr('width', width)
            .attr('height', height);

        this.svg.selectAll('*').remove();

        // Defs for glow filter
        const defs = this.svg.append('defs');
        const filter = defs.append('filter').attr('id', 'glow');
        filter.append('feGaussianBlur').attr('stdDeviation', '3').attr('result', 'coloredBlur');
        const feMerge = filter.append('feMerge');
        feMerge.append('feMergeNode').attr('in', 'coloredBlur');
        feMerge.append('feMergeNode').attr('in', 'SourceGraphic');

        this._edgeGroup = this.svg.append('g').attr('class', 'edges');
        this._nodeGroup = this.svg.append('g').attr('class', 'nodes');
        this._labelGroup = this.svg.append('g').attr('class', 'labels');

        this.simulation = d3.forceSimulation()
            .force('link', d3.forceLink().id(d => d.id).distance(80).strength(0.3))
            .force('charge', d3.forceManyBody().strength(-120))
            .force('center', d3.forceCenter(width / 2, height / 2))
            .force('collision', d3.forceCollide().radius(25))
            .on('tick', () => this._tick());

        this._width = width;
        this._height = height;
        this._initialized = true;
    },

    update(nodes, edges) {
        if (!this._initialized) this._init();
        if (!nodes) return;

        // Build node map for quick lookup
        const newNodeMap = {};
        nodes.forEach(n => { newNodeMap[n.id] = n; });

        // Merge positions from existing nodes
        const mergedNodes = nodes.map(n => {
            const existing = this._nodeMap[n.id];
            return {
                id: n.id,
                label: n.label,
                strength: n.strength,
                activation: n.activation,
                x: existing ? existing.x : this._width / 2 + (Math.random() - 0.5) * 100,
                y: existing ? existing.y : this._height / 2 + (Math.random() - 0.5) * 100,
                vx: existing ? existing.vx : 0,
                vy: existing ? existing.vy : 0,
            };
        });

        this._nodeMap = {};
        mergedNodes.forEach(n => { this._nodeMap[n.id] = n; });

        // Filter edges to only those whose endpoints exist
        const nodeIds = new Set(mergedNodes.map(n => n.id));
        const validEdges = (edges || []).filter(e =>
            nodeIds.has(e.source?.id || e.source) && nodeIds.has(e.target?.id || e.target)
        ).map(e => ({
            source: e.source?.id || e.source,
            target: e.target?.id || e.target,
            weight: e.weight,
        }));

        this._nodes = mergedNodes;
        this._edges = validEdges;

        this._render();
    },

    _render() {
        // Edges
        const edgeSel = this._edgeGroup.selectAll('.graph-edge')
            .data(this._edges, d => `${d.source}-${d.target}`);

        edgeSel.exit().remove();

        const edgeEnter = edgeSel.enter()
            .append('line')
            .attr('class', 'graph-edge');

        edgeSel.merge(edgeEnter)
            .attr('stroke-width', d => 1 + d.weight * 4)
            .attr('stroke-opacity', d => 0.2 + d.weight * 0.6)
            .attr('stroke', d => {
                // Active edges (both endpoints active) get purple
                const src = this._nodeMap[d.source?.id || d.source];
                const tgt = this._nodeMap[d.target?.id || d.target];
                if (src && tgt && src.activation > 0.3 && tgt.activation > 0.3) {
                    return '#bc8cff';
                }
                return '#30363d';
            });

        // Nodes
        const nodeSel = this._nodeGroup.selectAll('.graph-node')
            .data(this._nodes, d => d.id);

        nodeSel.exit().remove();

        const nodeEnter = nodeSel.enter()
            .append('circle')
            .attr('class', 'graph-node')
            .call(d3.drag()
                .on('start', (e, d) => this._dragStart(e, d))
                .on('drag', (e, d) => this._dragging(e, d))
                .on('end', (e, d) => this._dragEnd(e, d))
            )
            .on('click', (e, d) => {
                App.selectConcept(d.id);
            });

        nodeSel.merge(nodeEnter)
            .attr('r', d => 6 + d.strength * 12)
            .attr('fill', d => this._nodeColor(d.activation))
            .attr('stroke', d => d.activation > 0.3 ? '#58a6ff' : 'transparent')
            .attr('stroke-width', d => d.activation > 0.3 ? 2 : 0)
            .style('filter', d => d.activation > 0.5 ? 'url(#glow)' : 'none');

        // Labels
        const labelSel = this._labelGroup.selectAll('.graph-node-label')
            .data(this._nodes, d => d.id);

        labelSel.exit().remove();

        const labelEnter = labelSel.enter()
            .append('text')
            .attr('class', 'graph-node-label');

        labelSel.merge(labelEnter)
            .text(d => d.label.length > 18 ? d.label.slice(0, 16) + '…' : d.label)
            .attr('dy', d => -(10 + d.strength * 12));

        // Update simulation
        this.simulation.nodes(this._nodes);
        this.simulation.force('link').links(this._edges);
        this.simulation.alpha(0.3).restart();
    },

    _tick() {
        this._edgeGroup.selectAll('.graph-edge')
            .attr('x1', d => d.source.x)
            .attr('y1', d => d.source.y)
            .attr('x2', d => d.target.x)
            .attr('y2', d => d.target.y);

        this._nodeGroup.selectAll('.graph-node')
            .attr('cx', d => d.x = Math.max(10, Math.min(this._width - 10, d.x)))
            .attr('cy', d => d.y = Math.max(10, Math.min(this._height - 10, d.y)));

        this._labelGroup.selectAll('.graph-node-label')
            .attr('x', d => d.x)
            .attr('y', d => d.y);
    },

    _nodeColor(activation) {
        // Cool (dim) → warm (bright)
        if (activation < 0.1) return '#21262d';
        const t = Math.min(activation, 1.0);
        const r = Math.round(30 + t * 200);
        const g = Math.round(60 + (1 - t) * 100);
        const b = Math.round(180 - t * 140);
        return `rgb(${r}, ${g}, ${b})`;
    },

    _dragStart(event, d) {
        if (!event.active) this.simulation.alphaTarget(0.3).restart();
        d.fx = d.x;
        d.fy = d.y;
    },

    _dragging(event, d) {
        d.fx = event.x;
        d.fy = event.y;
    },

    _dragEnd(event, d) {
        if (!event.active) this.simulation.alphaTarget(0);
        d.fx = null;
        d.fy = null;
    },

    // Highlight specific nodes during recall
    highlightRecall(activationMap) {
        if (!activationMap || !this._initialized) return;

        this._nodeGroup.selectAll('.graph-node')
            .attr('fill', d => {
                const act = activationMap[d.id];
                if (act !== undefined) return this._nodeColor(act);
                return '#21262d';
            })
            .attr('stroke', d => activationMap[d.id] > 0.1 ? '#db6d28' : 'transparent')
            .attr('stroke-width', d => activationMap[d.id] > 0.1 ? 3 : 0)
            .style('filter', d => activationMap[d.id] > 0.3 ? 'url(#glow)' : 'none');
    },
};
