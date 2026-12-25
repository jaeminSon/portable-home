// Small builders for the page: elements, status marks, bars, line charts. They know nothing of houses.
const UI = (() => {
  const el = (tag, set = {}, ...kids) => {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(set)) if (k.startsWith('on')) node.addEventListener(k.slice(2), v); else if (v === true) node.setAttribute(k, ''); else if (v !== false && v != null) node.setAttribute(k, v);
    node.append(...kids.flat(Infinity).filter(k => k != null && k !== '' && k !== false));
    return node;
  };
  const svg = (tag, set = {}, ...kids) => {
    const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [k, v] of Object.entries(set)) node.setAttribute(k, v);
    node.append(...kids.flat(Infinity).filter(k => k != null));
    return node;
  };
  const kind = status => status === 'on paper' ? 'paper' : status;
  const SAY = {met: 'met', 'on paper': 'reached on paper only', missed: 'missed', unknown: 'nobody knows yet'};
  const mark = (status, aim = false, more = '') => el('i', {class: `cell ${kind(status)} ${aim ? 'aim' : ''} ${more}`, title: SAY[status]}, svg('svg', {'aria-hidden': 'true'}, svg('use', {href: '#' + kind(status)})));

  const css = name => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const dark = () => css('--scheme') === 'dark';
  const rgb = hex => [1, 3, 5].map(k => parseInt(hex.slice(k, k + 2), 16) / 255);
  // One hue from light to dark for each kind of amount; on a dark page from dark to light.
  const RAMPS = {share: ['#cce3fd', '#9dc8f7', '#6aabf1', '#338ced', '#2370cd', '#1757ac', '#0e3d7e'], kW: ['#fde3d3', '#fbc4a5', '#f8a476', '#f47230', '#d95c1c', '#b84a13', '#93390d']};
  function ramp(scale, share) {
    if (scale === 'share' && share > 1.005) return rgb(css('--critical'));
    const list = dark() ? [...RAMPS[scale]].reverse() : RAMPS[scale], x = Math.max(0, Math.min(1, share)) * (list.length - 1), k = Math.min(list.length - 2, Math.floor(x));
    return rgb(list[k]).map((v, i) => v + (rgb(list[k + 1])[i] - v) * (x - k));
  }

  // Bars: [{name, value, text, old}]. most: what fills the track. scale: colour them like the house in the picture. limit: beyond it is too much.
  function bars(list, {most = Math.max(...list.map(b => b.value), 1e-9), scale = '', limit = null, plain = false} = {}) {
    return el('ul', {class: `meters ${plain ? 'plain' : ''}`}, list.map(b => {
      const bar = el('i', {class: 'fill'}), share = b.value / most, over = limit !== null && b.value > limit * 1.005;
      bar.style.width = `${Math.max(0, Math.min(1, share)) * 100}%`;
      if (over) bar.style.background = 'var(--critical)'; else if (scale) bar.style.background = `rgb(${ramp(scale, share).map(v => Math.round(v * 255))})`;
      const old = b.old != null && Math.abs(b.old - b.value) > most * 0.004 ? el('i', {class: 'old'}) : null;
      if (old) old.style.left = `${Math.max(0, Math.min(1, b.old / most)) * 100}%`;
      return el('li', {}, el('span', {class: 'v'}, b.text), el('span', {class: 'track'}, bar, old), el('span', {}, b.name, over ? ' (too much)' : ''));
    }));
  }

  const nice = (most, about) => { const raw = most / about, power = 10 ** Math.floor(Math.log10(raw)); return [1, 2, 2.5, 5, 10].map(k => k * power).find(s => s >= raw * 0.999); };
  const short = v => v.toLocaleString('en', {maximumFractionDigits: Math.abs(v) >= 100 ? 0 : 1});

  // Lines over one pair of axes: {x, y, lines: [{name, points: [[x, y, note]]}]}. The pointer or a finger reads the values.
  function lineChart(chart) {
    const box = el('div', {class: 'chart'}), tip = el('p', {class: 'tip', 'aria-hidden': 'true'}), pts = chart.lines.flatMap(l => l.points), many = chart.lines.length > 1;
    const maxX = Math.max(...pts.map(p => p[0]), 0.1), ys = pts.map(p => p[1]), minY = many ? 0 : Math.min(...ys), colour = k => `var(--line${k + 1})`;
    const stepY = nice((Math.max(...ys) - minY) * 1.08 || 1, 4), lowY = Math.floor(minY / stepY) * stepY, highY = Math.ceil(Math.max(...ys) / stepY) * stepY, stepX = nice(maxX, 5);
    let at = null;
    function draw() {
      const w = box.clientWidth, h = 230, left = 40, right = 14, top = 26, bottom = 40;
      if (!w) return;
      const X = v => left + v / maxX * (w - left - right), Y = v => h - bottom - (v - lowY) / (highY - lowY) * (h - top - bottom), kids = [];
      for (let v = lowY; v <= highY + 1e-9; v += stepY) kids.push(svg('line', {x1: left, x2: w - right, y1: Y(v), y2: Y(v), class: 'gridline'}), Object.assign(svg('text', {x: left - 6, y: Y(v) + 4, class: 'end'}), {textContent: short(v)}));
      for (let v = 0; v <= maxX + 1e-9; v += stepX) kids.push(Object.assign(svg('text', {x: X(v), y: h - bottom + 18, class: 'mid'}), {textContent: short(v)}));
      kids.push(Object.assign(svg('text', {x: left - 34, y: 14}), {textContent: chart.y}), Object.assign(svg('text', {x: w - right, y: h - 5, class: 'end'}), {textContent: chart.x}));
      chart.lines.forEach((l, k) => kids.push(svg('path', {d: l.points.map((p, i) => `${i ? 'L' : 'M'}${X(p[0]).toFixed(1)},${Y(p[1]).toFixed(1)}`).join(''), class: 'line', stroke: colour(k)}),
        ...l.points.filter((p, i) => !many || i === l.points.length - 1).map(p => svg('circle', {cx: X(p[0]), cy: Y(p[1]), r: many ? 4 : 3.5, fill: colour(k), class: 'dot'}))));
      if (at !== null) {
        const near = chart.lines.map(l => l.points.reduce((a, b) => Math.abs(b[0] - at) < Math.abs(a[0] - at) ? b : a));
        kids.push(svg('line', {x1: X(near[0][0]), x2: X(near[0][0]), y1: top, y2: h - bottom, class: 'cross'}), ...near.map((p, k) => svg('circle', {cx: X(p[0]), cy: Y(p[1]), r: 5, fill: colour(k), class: 'dot'})));
        tip.replaceChildren(el('b', {}, `${short(near[0][0])} ${chart.x}`), ...near.map((p, k) => el('span', {}, many ? `${chart.lines[k].name}: ` : '', `${short(p[1])} ${chart.y}`, p[2] ? `, ${p[2]}` : '')));
        tip.style.left = `${Math.max(0, Math.min(w - 220, X(near[0][0]) - 110))}px`;
      }
      tip.hidden = at === null;
      picture.replaceChildren(...kids);
      picture.setAttribute('viewBox', `0 0 ${w} ${h}`);
      picture.setAttribute('height', h);
    }
    const picture = svg('svg', {width: '100%', role: 'img', 'aria-label': `${chart.y} against ${chart.x}`});
    const read = e => { const r = picture.getBoundingClientRect(); at = Math.max(0, (e.clientX - r.left - 40) / (r.width - 54)) * maxX; draw(); };
    picture.addEventListener('pointermove', read);
    picture.addEventListener('pointerdown', read);
    picture.addEventListener('pointerleave', () => { at = null; draw(); });
    const legend = many ? el('p', {class: 'legend'}, chart.lines.map((l, k) => { const i = el('i'); i.style.background = colour(k); return el('span', {}, i, l.name); })) : null;
    const table = el('details', {class: 'small'}, el('summary', {}, 'As a table'), el('div', {class: 'scroll'}, el('table', {}, el('tr', {}, el('th', {}, chart.x), chart.lines.map(l => el('th', {}, many ? l.name : chart.y)), many ? null : el('th', {}, 'step')),
      chart.lines[0].points.map((p, i) => el('tr', {}, el('td', {}, short(p[0])), chart.lines.map(l => el('td', {}, short((l.points[i] || p)[1]))), many ? null : el('td', {}, p[2]))))));
    box.append(picture, tip);
    new ResizeObserver(draw).observe(box);
    return [legend, box, table];
  }

  const copy = (button, text) => navigator.clipboard.writeText(text).then(() => { button.textContent = 'Copied'; setTimeout(() => { button.textContent = 'Copy'; }, 1600); }, () => getSelection().selectAllChildren(button.parentElement.querySelector('pre')));
  const code = text => el('div', {class: 'code'}, el('pre', {tabindex: 0}, text), el('button', {type: 'button', onclick: e => copy(e.currentTarget, text)}, 'Copy'));
  const links = list => list.flatMap((s, k) => [k ? ', ' : '', /^https?:/.test(s) ? el('a', {href: new URL(s).href, rel: 'noreferrer', target: '_blank'}, new URL(s).hostname.replace(/^www\./, '')) : s]);
  return {el, mark, SAY, css, dark, rgb, ramp, bars, lineChart, code, links};
})();
