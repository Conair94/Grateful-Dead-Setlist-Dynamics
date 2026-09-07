/* Shared pure helpers for event identity, source text and compressed datasets. */
(function (root) {
    function parseHash(hash) {
        try { return decodeURIComponent(hash.replace(/^#/, '')).split('|'); }
        catch { return []; }
    }
    function resolveShow(ref, shows) {
        if (!ref) return -1;
        const exact = shows.findIndex(show => show.id === ref);
        return exact >= 0 ? exact : shows.findIndex(show => show.date === ref);
    }
    function setLabel(set) {
        if (set.role === 'encore') return 'Encore (sourced)';
        return `Set ${set.ordinal}${set.role_status === 'unverified' ? ' · role unverified' : ''}`;
    }
    function csvCell(value) {
        if (typeof value === 'number') return Number.isFinite(value) ? String(value) : '';
        let text = value == null ? '' : String(value);
        if (/^[=+\-@\t\r]/.test(text)) text = "'" + text;
        return '"' + text.replace(/"/g, '""') + '"';
    }
    async function loadDataset(path) {
        if (typeof DecompressionStream !== 'undefined') {
            try {
                const response = await fetch(path + '.gz');
                if (response.ok) {
                    return await new Response(response.body.pipeThrough(new DecompressionStream('gzip'))).json();
                }
            } catch { /* A plain JSON fallback supports older/static hosts. */ }
        }
        const response = await fetch(path);
        if (!response.ok) throw new Error(`Dataset request failed (${response.status})`);
        return response.json();
    }
    function neighborPositions(edges, oldNodes) {
        const positions = new Map();
        function add(id, neighbor) {
            if (!oldNodes.has(neighbor)) return;
            const node = oldNodes.get(neighbor);
            const total = positions.get(id) || {x: 0, y: 0, count: 0};
            total.x += node.x; total.y += node.y; total.count++;
            positions.set(id, total);
        }
        edges.forEach(edge => { add(edge.source, edge.target); add(edge.target, edge.source); });
        return positions;
    }
    const api = {parseHash, resolveShow, setLabel, csvCell, loadDataset, neighborPositions};
    if (typeof module !== 'undefined' && module.exports) module.exports = api;
    else root.SetlistView = api;
})(typeof window === 'undefined' ? {} : window);
