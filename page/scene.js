// The house in 3D: a small WebGL picture without a library. It draws the solids that home/shape.py lists, or the bent mesh of the finite elements. Metres.
const Scene = (() => {
  const canvas = document.getElementById('house'), labels = document.getElementById('labels'), {corners, faces, EDGES, FACES} = Engine.shape;
  const gl = canvas.getContext('webgl', {antialias: true, stencil: true, alpha: false}), calm = matchMedia('(prefers-reduced-motion: reduce)');
  const SUN = [-0.5, 1, 0.65], ANGLE = 0.5;                       // the way to the sun; how much the lens sees, in radians
  const eye = {yaw: 0.72, pitch: 0.4, zoom: 1}, aim = {...eye};   // where we look from, and where we are turning to
  const scene = {parts: [], mesh: [], ground: [0.8, 0.8, 0.8], sky: [1, 1, 1], shade: 1, tags: []};
  let program, places, runs = {}, box = [[0, 0, 0], [4.6, 3, 8]], drop = 0, asked = false, onpick = () => {};

  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const minus = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];

  // ---- from solids to triangles and lines: ten numbers a point, its place, the way it faces, its colour

  function flat(out, p, colour) {
    const n = cross(minus(p[1], p[0]), minus(p[2], p[0])), size = Math.hypot(...n) || 1;
    for (let i = 1; i + 1 < p.length; i++) for (const q of [p[0], p[i], p[i + 1]]) out.push(q[0], q[1], q[2], n[0] / size, n[1] / size, n[2] / size, ...colour);
  }
  const wire = (out, p, pairs, colour) => { for (const pair of pairs) for (const k of pair) out.push(...p[k], 0, 0, 0, ...colour); };

  function build() {
    const lists = {still: [], fresh: [], clear: [], floor: [], stillWire: [], freshWire: []}, low = [1e9, 1e9, 1e9], high = [-1e9, -1e9, -1e9];
    const within = p => { for (let k = 0; k < 3; k++) { low[k] = Math.min(low[k], p[k]); high[k] = Math.max(high[k], p[k]); } };
    for (const part of scene.parts) {
      const c = [...part.colour, part.clear || 1], when = part.fresh ? 'fresh' : 'still', edge = part.bare ? [...scene.line, 0.34] : [...part.colour.map(v => v * 0.5), part.clear ? 0.35 : 0.55];
      for (const at of part.at) {
        if (!part.bare) for (const s of part.pieces) for (const f of faces(s, at)) flat(lists[part.clear ? 'clear' : when], f, c);
        if (!part.plain) for (const s of part.outline.length ? part.outline : part.pieces) if (s.length > 5) wire(lists[when + 'Wire'], corners(s, at), EDGES, edge);
        if (part.framed) for (const s of part.pieces) corners(s, at).forEach(within);
      }
    }
    for (const m of scene.mesh) {
      for (const f of FACES) flat(lists.still, f.map(k => m.corners[k]), [...m.colour, 1]);
      if (m.net) wire(lists.stillWire, m.corners, EDGES.slice(0, 8), [...scene.line, 0.16]);
      m.corners.forEach(within);
    }
    if (low[0] < 1e9) box = [low, high];
    const cx = (box[0][0] + box[1][0]) / 2, cz = (box[0][2] + box[1][2]) / 2, wide = 1.35 * Math.hypot(box[1][0] - box[0][0], box[1][2] - box[0][2]), a = scene.deep ? 0.55 : 0.86;
    for (let k = 0; k < 48; k++) {                                // the ground: a round piece that fades out
      const p = (i, r, a) => lists.floor.push(cx + r * Math.sin(i / 24 * Math.PI), 0, cz + r * Math.cos(i / 24 * Math.PI), 0, 0, 0, ...scene.ground, a);
      p(0, 0, a); p(k, wide * 0.6, a); p(k + 1, wide * 0.6, a);
      p(k, wide * 0.6, a); p(k, wide, 0); p(k + 1, wide, 0); p(k, wide * 0.6, a); p(k + 1, wide, 0); p(k + 1, wide * 0.6, a);
    }
    const all = new Float32Array(Object.values(lists).reduce((n, l) => n + l.length, 0));
    let from = 0;
    for (const [name, list] of Object.entries(lists)) { all.set(list, from); runs[name] = [from / 10, list.length / 10]; from += list.length; }
    gl.bufferData(gl.ARRAY_BUFFER, all, gl.STATIC_DRAW);
  }

  // ---- the camera

  function camera() {
    const w = canvas.clientWidth || 1, h = canvas.clientHeight || 1, f = 1 / Math.tan(ANGLE / 2), aspect = w / h;
    const way = (yaw, pitch) => {
      const back = [Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch)], right = [Math.cos(yaw), 0, -Math.sin(yaw)];
      return {back, right, up: cross(back, right)};
    };
    const mid = [0, 1, 2].map(k => (box[0][k] + box[1][k]) / 2);
    let far = 0;                                                  // near enough to fill the picture, whichever way the house is turned
    for (let k = 0; k < 12; k++) {
      const {back, right, up} = way(k * Math.PI / 6, aim.pitch);
      for (let i = 0; i < 8; i++) {
        const p = minus([box[i & 1][0], box[i >> 1 & 1][1], box[i >> 2][2]], mid);
        far = Math.max(far, dot(p, back) + 1.06 * f * Math.max(Math.abs(dot(p, right)) / aspect, Math.abs(dot(p, up))));
      }
    }
    const v = way(eye.yaw, eye.pitch), from = mid.map((m, k) => m + v.back[k] * far / eye.zoom);
    const project = p => {
      const q = minus(p, from), deep = -dot(q, v.back);
      return [(f / aspect * dot(q, v.right) / deep * 0.5 + 0.5) * w, (0.5 - f * dot(q, v.up) / deep * 0.5) * h, deep];
    };
    const ray = (x, y) => [0, 1, 2].map(k => -v.back[k] + v.right[k] * (x / w * 2 - 1) * aspect / f + v.up[k] * (1 - y / h * 2) / f);
    const near = 0.3, end = 90, a = (end + near) / (near - end), b = 2 * end * near / (near - end), m = [];
    for (let k = 0; k < 3; k++) m.push(f / aspect * v.right[k], f * v.up[k], a * v.back[k], -v.back[k]);
    m.push(-f / aspect * dot(v.right, from), -f * dot(v.up, from), -a * dot(v.back, from) + b, dot(v.back, from));
    return {m, from, project, ray, w, h};
  }

  // ---- drawing

  function setup() {
    const shader = (kind, text) => { const s = gl.createShader(kind); gl.shaderSource(s, text); gl.compileShader(s); return s; };
    program = gl.createProgram();
    gl.attachShader(program, shader(gl.VERTEX_SHADER, `
      attribute vec3 p, n; attribute vec4 c; uniform mat4 m; uniform vec3 sun; uniform float drop, flat_, shade; varying vec4 v;
      void main() {
        vec3 q = p + vec3(0., drop, 0.);
        float h = max(q.y, 0.);
        if (flat_ > 0.) q = vec3(q.x - sun.x * h / sun.y, 0.004, q.z - sun.z * h / sun.y);
        float light = 0.76 + 0.08 * n.y + 0.24 * max(dot(n, normalize(sun)), 0.);
        v = flat_ > 0. ? vec4(0., 0., 0., 0.17) : vec4(c.rgb * mix(1., light, dot(n, n) > 0.5 ? shade : 0.), c.a);
        gl_Position = m * vec4(q, 1.);
      }`));
    gl.attachShader(program, shader(gl.FRAGMENT_SHADER, 'precision mediump float; varying vec4 v; void main() { gl_FragColor = v; }'));
    gl.linkProgram(program);
    gl.useProgram(program);
    places = Object.fromEntries(['m', 'sun', 'drop', 'flat_', 'shade'].map(k => [k, gl.getUniformLocation(program, k)]));
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    [['p', 3, 0], ['n', 3, 12], ['c', 4, 24]].forEach(([k, size, from]) => { const at = gl.getAttribLocation(program, k); gl.enableVertexAttribArray(at); gl.vertexAttribPointer(at, size, gl.FLOAT, false, 40, from); });
    gl.uniform3fv(places.sun, SUN);
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    gl.polygonOffset(1, 2);
    gl.depthFunc(gl.LEQUAL);
  }

  function draw() {
    asked = false;
    if (!runs.still) return;
    let moving = false;
    for (const k of ['yaw', 'pitch', 'zoom']) {
      const left = aim[k] - eye[k];
      if (Math.abs(left) > 2e-3 && !calm.matches) { eye[k] += left * 0.2; moving = true; } else eye[k] = aim[k];
    }
    if (drop > 0.004 && !calm.matches) { drop *= 0.84; moving = true; } else drop = 0;
    const cam = camera(), sharp = Math.min(devicePixelRatio || 1, 2), w = Math.round(cam.w * sharp), h = Math.round(cam.h * sharp);
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    gl.viewport(0, 0, w, h);
    gl.depthMask(true);
    gl.clearColor(...scene.sky, 1);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT | gl.STENCIL_BUFFER_BIT);
    gl.uniformMatrix4fv(places.m, false, cam.m);
    gl.uniform1f(places.shade, scene.shade);
    const run = (name, kind = gl.TRIANGLES) => { gl.uniform1f(places.drop, name.startsWith('fresh') ? drop : 0); if (runs[name][1]) gl.drawArrays(kind, ...runs[name]); };
    gl.enable(gl.DEPTH_TEST);
    gl.disable(gl.BLEND);
    gl.enable(gl.POLYGON_OFFSET_FILL);
    run('still'); run('fresh');                                   // the ground screws too: the ground is laid over them like thin paper
    gl.disable(gl.POLYGON_OFFSET_FILL);
    gl.enable(gl.BLEND);
    gl.depthMask(false);
    run('floor');
    gl.enable(gl.STENCIL_TEST);                                   // the shadow falls once on every spot
    gl.stencilFunc(gl.EQUAL, 0, 255);
    gl.stencilOp(gl.KEEP, gl.KEEP, gl.INCR);
    gl.uniform1f(places.flat_, 1);
    run('still'); run('fresh');
    gl.uniform1f(places.flat_, 0);
    gl.disable(gl.STENCIL_TEST);
    run('stillWire', gl.LINES); run('freshWire', gl.LINES);
    gl.enable(gl.CULL_FACE);
    run('clear');
    gl.disable(gl.CULL_FACE);
    for (const tag of scene.tags) {
      const [x, y] = cam.project(tag.spot || [0, 0, 0]).map((v, k) => v + (tag.aside ? tag.aside[k] || 0 : 0));
      tag.node.style.transform = `translate(${Math.max(24, Math.min(cam.w - 24, x)).toFixed(1)}px, ${Math.max(14, Math.min(cam.h - 14, y)).toFixed(1)}px) translate(-50%, -50%)`;
    }
    if (moving) { restless = true; ask(); } else if (restless) { restless = false; settle(); }       // the tags find their places when the house stands still
  }

  function ask() { if (gl && !asked) { asked = true; requestAnimationFrame(draw); } }

  // ---- finding parts under a finger, and places for the tags

  function through(from, way, p) {                                // how far along a ray it meets a flat face, or nothing
    for (let i = 1; i + 1 < p.length; i++) {
      const a = minus(p[i], p[0]), b = minus(p[i + 1], p[0]), h = cross(way, b), size = dot(a, h);
      if (Math.abs(size) < 1e-12) continue;
      const s = minus(from, p[0]), u = dot(s, h) / size, q = cross(s, a), v = dot(way, q) / size, far = dot(b, q) / size;
      if (u >= 0 && v >= 0 && u + v <= 1 && far > 0) return far;
    }
    return null;
  }

  function hit(x, y) {
    const {from, ray} = camera(), way = ray(x, y);
    let best = null;
    const test = (list, name) => { for (const p of list) { const far = through(from, way, p); if (far !== null && (!best || far < best.far)) best = {far, name}; } };
    for (const part of scene.parts) if (!part.bare) for (const at of part.at) for (const s of part.pieces) test(faces(s.length === 5 && s[4] < 0.035 ? [...s.slice(0, 4), 0.035] : s, at), part.name);      // a rod is hard to hit
    for (const m of scene.mesh) test(FACES.map(f => f.map(k => m.corners[k])), m.name);
    return best && best.name;
  }

  const ASIDE = [[0, 0], [0, -32], [0, 32], [64, 0], [-64, 0], [0, -64], [0, 64], [64, -32], [-64, -32]];
  let restless = false;
  function settle() {                                             // each tag goes to the nearest place it is about that is not taken
    if (!gl) return;
    const {project} = camera(), taken = [], middle = c => [0, 1, 2].map(k => (c[0][k] + c[7][k]) / 2);
    for (const tag of scene.tags) {
      const spots = (tag.spots || scene.parts.filter(p => tag.names.includes(p.name)).flatMap(p => p.at.map(at => middle(corners(p.pieces[0], at))))).map(spot => ({spot, on: project(spot)})).sort((a, b) => a.on[2] - b.on[2]);
      const free = spots.find(s => taken.every(t => Math.hypot(t[0] - s.on[0], t[1] - s.on[1]) > 84)) || spots[0];
      if (!free) continue;
      const clear = by => taken.every(t => Math.abs(t[0] - free.on[0] - by[0]) > 62 || Math.abs(t[1] - free.on[1] - by[1]) > 30);
      Object.assign(tag, {spot: free.spot, aside: ASIDE.find(clear) || [0, 0]});
      taken.push([free.on[0] + tag.aside[0], free.on[1] + tag.aside[1]]);
    }
    ask();
  }

  // ---- hands

  const fingers = new Map();
  let start = null;
  const place = e => { const r = canvas.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  const turn = (yaw, pitch) => {
    aim.yaw = eye.yaw += yaw;
    aim.pitch = eye.pitch = Math.max(0.04, Math.min(1.45, eye.pitch + pitch));
    ask();
  };
  const zoom = by => { aim.zoom = Math.max(0.6, Math.min(5, aim.zoom * by)); ask(); };
  const apart = () => { const [a, b] = [...fingers.values()]; return Math.hypot(a[0] - b[0], a[1] - b[1]); };

  canvas.addEventListener('pointerdown', e => {
    canvas.setPointerCapture(e.pointerId);
    fingers.set(e.pointerId, place(e));
    start = fingers.size === 1 ? {at: place(e), time: e.timeStamp} : null;
  });
  canvas.addEventListener('pointermove', e => {
    if (!fingers.has(e.pointerId)) return;
    const [x0, y0] = fingers.get(e.pointerId), [x, y] = place(e), before = fingers.size === 2 ? apart() : 0;
    fingers.set(e.pointerId, [x, y]);
    if (fingers.size === 2) zoom(apart() / before);
    else turn((x0 - x) * 0.008, e.pointerType === 'touch' ? 0 : (y - y0) * 0.006);     // up and down on a touch screen scrolls the page
  });
  const up = e => {
    if (!fingers.delete(e.pointerId)) return;
    const [x, y] = place(e);
    if (e.type === 'pointerup' && start && Math.hypot(x - start.at[0], y - start.at[1]) < 7 && e.timeStamp - start.time < 500) onpick(hit(x, y));
    settle();
  };
  canvas.addEventListener('pointerup', up);
  canvas.addEventListener('pointercancel', up);
  canvas.addEventListener('wheel', e => { if (e.ctrlKey || e.metaKey) { e.preventDefault(); zoom(Math.exp(-e.deltaY * 0.004)); } }, {passive: false});
  canvas.addEventListener('keydown', e => {
    const step = {ArrowLeft: [0.15, 0], ArrowRight: [-0.15, 0], ArrowUp: [0, 0.1], ArrowDown: [0, -0.1]}[e.key];
    if (step) turn(...step); else if (e.key === '+' || e.key === '=') zoom(1.2); else if (e.key === '-') zoom(1 / 1.2); else return;
    e.preventDefault();
    settle();
  });
  document.getElementById('closer').addEventListener('click', () => zoom(1.25));
  document.getElementById('farther').addEventListener('click', () => zoom(0.8));
  if (gl) {
    setup();
    new ResizeObserver(() => settle()).observe(canvas);
    canvas.addEventListener('webglcontextlost', e => e.preventDefault());
    canvas.addEventListener('webglcontextrestored', () => { setup(); build(); ask(); });
  } else canvas.parentElement.classList.add('flat');

  return {
    works: !!gl,
    pick(f) { onpick = f; },
    turn(yaw, pitch) { aim.yaw = eye.yaw + Math.atan2(Math.sin(yaw - eye.yaw), Math.cos(yaw - eye.yaw)); aim.pitch = pitch; aim.zoom = 1; },
    // what: {parts: as shape.py lists them, each with a colour, or mesh: [{name, corners: eight, colour, net: show its edges}],
    //        tags: [{text, title, names or spots, tap}], ground, sky, line: colours, shade: 0 to 1, deep: see far into the ground, falls: new parts come from above}
    show(what) {
      Object.assign(scene, {parts: [], mesh: []}, what);
      labels.replaceChildren(...scene.tags.map(tag => {
        tag.node = document.createElement('button');
        tag.node.type = 'button';
        tag.node.textContent = tag.text;
        tag.node.title = tag.title;
        tag.node.setAttribute('aria-label', `${tag.title}: ${tag.text}`);
        tag.node.addEventListener('click', tag.tap);
        return tag.node;
      }));
      if (!gl) return;
      if (what.falls && !calm.matches) drop = 0.9;
      build();
      settle();
    },
  };
})();
