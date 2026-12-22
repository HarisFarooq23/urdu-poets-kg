function drawLineage(id, G, big) {
  const el = document.getElementById(id);
  if (!el || !window.vis || !G.nodes.length) { if (el) el.style.display = G.nodes.length ? '' : 'none'; return; }
  // road-sign theme: Delhi = yellow sign, Lucknow = lavender with a dashed outline, no school = cream; all outlined in purple
  const col = s => s === 'DelhiSchool' ? '#f7c21b' : s === 'LucknowSchool' ? '#cdc6f3' : '#fff6d8';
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
    color: {background: n.id === G.focus ? '#33204e' : col(n.school), border: '#33204e',
            highlight: {background: '#f39a1a', border: '#33204e'}, hover: {background: '#f39a1a', border: '#33204e'}},
    shapeProperties: {borderDashes: n.school === 'LucknowSchool' ? [4, 3] : false, borderRadius: 10},
    font: {color: n.id === G.focus ? '#f7c21b' : '#33204e', size: big ? 16 : 14, face: 'Itim, sans-serif'},
    borderWidth: 2.5, margin: 9, shadow: {enabled: true, color: 'rgba(51,32,78,.85)', size: 0, x: 0, y: 4},
  }));
  const edges = G.edges.map(e => ({from: e.from, to: e.to, arrows: 'to', color: {color: '#33204e', highlight: '#f39a1a', hover: '#f39a1a', opacity: .6}, width: 1.6,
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
