function drawLineage(id, G, big) {
  const el = document.getElementById(id);
  if (!el || !window.vis || !G.nodes.length) { if (el) el.style.display = G.nodes.length ? '' : 'none'; return; }
  // paper theme: Delhi = blue border, Lucknow = dashed ink border, no school = grey
  const col = s => s === 'DelhiSchool' ? '#1f78d1' : s === 'LucknowSchool' ? '#0d1115' : '#a3a8ae';
  // level = generation: length of the longest ustad chain above the poet (so silsilas read top-down)
  const parents = {};
  G.edges.forEach(e => (parents[e.to] = parents[e.to] || []).push(e.from));
  const gen = {};
  const depth = (n, seen = new Set()) => {
    if (gen[n] !== undefined) return gen[n];
    if (seen.has(n)) return 0;
    seen.add(n);
    gen[n] = Math.max(0, ...(parents[n] || []).map(p => depth(p, seen) + 1));
    return gen[n];
  };
  G.nodes.forEach(n => depth(n.id));
  const nodes = G.nodes.map(n => ({
    id: n.id, label: n.label + (n.born ? '\n' + n.born : ''), shape: 'box', level: gen[n.id] || 0,
    color: {background: n.id === G.focus ? '#1f78d1' : '#ffffff', border: col(n.school),
            highlight: {background: '#eaf2fb', border: '#1f78d1'}, hover: {background: '#f7f3ea', border: '#1f78d1'}},
    shapeProperties: {borderDashes: n.school === 'LucknowSchool' ? [4, 3] : false, borderRadius: 6},
    font: {color: n.id === G.focus ? '#ffffff' : '#0d1115', size: big ? 15 : 13, face: 'Poppins, sans-serif'},
    borderWidth: n.id === G.focus ? 2 : 1.6, margin: 8, shadow: {enabled: true, color: 'rgba(13,17,21,.12)', size: 8, x: 0, y: 3},
  }));
  const edges = G.edges.map(e => ({from: e.from, to: e.to, arrows: 'to', color: {color: '#2c55d6', highlight: '#1f78d1', hover: '#0d1115', opacity: .55}, width: 1,
    smooth: {type: 'cubicBezier', forceDirection: big ? 'horizontal' : 'vertical', roundness: 0.5}}));
  const net = new vis.Network(el, {nodes, edges}, {
    layout: {hierarchical: {direction: big ? 'LR' : 'UD', sortMethod: 'directed', shakeTowards: 'roots',
             levelSeparation: big ? 230 : 70, nodeSpacing: big ? 48 : 160, treeSpacing: big ? 60 : 120}},
    nodes: {scaling: {label: {drawThreshold: 1}}},
    physics: false, interaction: {hover: true}});
  net.once('afterDrawing', () => net.fit());
  net.on('doubleClick', p => { if (p.nodes.length) location.href = '/poet/' + p.nodes[0]; });
  net.on('click', p => { if (p.nodes.length && big) location.href = '/poet/' + p.nodes[0]; });
}
