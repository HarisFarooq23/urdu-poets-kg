function drawLineage(id, G, big) {
  const el = document.getElementById(id);
  if (!el || !window.vis || !G.nodes.length) { if (el) el.style.display = G.nodes.length ? '' : 'none'; return; }
  // monochrome: Delhi = solid white border, Lucknow = dashed light border, no school = grey
  const col = s => s === 'DelhiSchool' ? '#ffffff' : s === 'LucknowSchool' ? '#cfcfcf' : '#5a5a5a';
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
    color: {background: n.id === G.focus ? '#ffffff' : '#0d0d0d', border: col(n.school),
            highlight: {background: '#ffffff', border: '#ffffff'}, hover: {background: '#1c1c1c', border: '#ffffff'}},
    shapeProperties: {borderDashes: n.school === 'LucknowSchool' ? [4, 3] : false, borderRadius: 0},
    font: {color: n.id === G.focus ? '#000' : '#ededed', size: big ? 15 : 13, face: 'Inter Tight, Inter, sans-serif'},
    borderWidth: n.id === G.focus ? 2 : 1.2, margin: 8,
  }));
  const edges = G.edges.map(e => ({from: e.from, to: e.to, arrows: 'to', color: {color: '#6b6b6b', highlight: '#ffffff', hover: '#bdbdbd'}, width: 1,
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
