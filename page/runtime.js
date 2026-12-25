// What Python has built in and JavaScript does not: used by the formulas that home/translate.py turned into JavaScript (engine.js).
const P = (() => {
  const isDict = x => x !== null && typeof x === 'object' && !Array.isArray(x) && !ArrayBuffer.isView(x);
  const own = (d, k) => Object.prototype.hasOwnProperty.call(d, k);
  const truthy = x => Array.isArray(x) || ArrayBuffer.isView(x) ? x.length > 0 : isDict(x) && Object.getPrototypeOf(x) === Object.prototype ? Object.keys(x).length > 0 : !!x;
  const each = x => Array.isArray(x) ? x : typeof x === 'string' || ArrayBuffer.isView(x) ? Array.from(x) : Object.keys(x);
  const same = (a, b) => a === b || (Array.isArray(a) && Array.isArray(b) ? a.length === b.length && a.every((v, i) => same(v, b[i]))
    : isDict(a) && isDict(b) && Object.keys(a).length === Object.keys(b).length && Object.keys(a).every(k => own(b, k) && same(a[k], b[k])));

  // ---- numbers as text, the way Python writes them: a five that is exactly half goes to the even side
  function fixed(x, n) {
    if (Number.isInteger(x * 2 ** (n + 1))) {
      const scaled = Math.abs(x) * 10 ** n, low = Math.floor(scaled);
      if (scaled - low === 0.5 && scaled < 2 ** 50 && low % 2 === 0) return (x < 0 ? '-' : '') + (low / 10 ** n).toFixed(n);
    }
    return x.toFixed(n);
  }
  function general(x, digits) {
    if (x === 0) return '0';
    const [head, power] = x.toExponential(digits - 1).split('e'), e = Number(power), strip = t => t.includes('.') ? t.replace(/\.?0+$/, '') : t;
    if (e < -4 || e >= digits) return `${strip(head)}e${e < 0 ? '-' : '+'}${String(Math.abs(e)).padStart(2, '0')}`;
    return strip(x.toFixed(Math.max(0, digits - 1 - e)));
  }
  const commas = t => t.replace(/^(-?)(\d+)/, (_, sign, whole) => sign + whole.replace(/\B(?=(\d{3})+$)/g, ','));
  function format(x, spec) {
    const m = /^(,?)(?:\.(\d+))?([fg%d]?)$/.exec(spec);
    if (!m) throw new Error(`no such format: ${spec}`);
    const [, comma, digits, kind] = m;
    const t = kind === 'f' ? fixed(x, digits === undefined ? 6 : +digits) : kind === 'g' ? general(x, digits === undefined ? 6 : +digits) : kind === '%' ? `${fixed(x * 100, digits === undefined ? 6 : +digits)}%` : String(x);
    return comma ? commas(t) : t;
  }
  const round = (x, n = 0) => Number(fixed(x, n));

  const compare = (a, b) => {
    if (Array.isArray(a)) { for (let i = 0; i < Math.min(a.length, b.length); i++) { const c = compare(a[i], b[i]); if (c) return c; } return a.length - b.length; }
    return a < b ? -1 : a > b ? 1 : 0;
  };
  function extreme(list, sign, key, other) {
    list = each(list);
    if (!list.length) { if (other !== undefined) return other; throw new Error('nothing to compare'); }
    let best = list[0], at = key ? key(best) : best;
    for (let i = 1; i < list.length; i++) { const v = key ? key(list[i]) : list[i]; if (sign * compare(v, at) < 0) { best = list[i]; at = v; } }
    return best;
  }
  return {
    truthy, each, same, format, round,
    or: (a, b) => truthy(a) ? a : b(), and: (a, b) => truthy(a) ? b() : a,
    len: x => isDict(x) ? Object.keys(x).length : x.length,
    has: (box, x) => typeof box === 'string' ? box.includes(x) : isDict(box) ? own(box, x) : box.some(v => same(v, x)),
    is: (x, kind) => kind === 'dict' ? isDict(x) : kind === 'list' ? Array.isArray(x) : kind === 'str' ? typeof x === 'string' : typeof x === 'boolean',
    get: (d, k, other = null) => own(d, k) ? d[k] : other,
    setdefault: (d, k, v) => own(d, k) ? d[k] : (d[k] = v),
    extend: (a, b) => { for (const v of each(b)) a.push(v); },
    sum: (list, start = 0) => { for (const v of list) start += v; return start; },
    min: (list, key, other) => extreme(list, 1, key, other), max: (list, key, other) => extreme(list, -1, key, other),
    any: list => list.some(truthy), all: list => list.every(truthy),
    sorted: (list, key, back) => { const out = each(list).map(v => [key ? key(v) : v, v]).sort((a, b) => compare(a[0], b[0])).map(p => p[1]); return back ? out.reverse() : out; },
    reversed: list => [...each(list)].reverse(),
    range: (a, b, step = 1) => { if (b === undefined) { b = a; a = 0; } const out = []; for (let i = a; step > 0 ? i < b : i > b; i += step) out.push(i); return out; },
    enumerate: (list, start = 0) => each(list).map((v, i) => [i + start, v]),
    zip: (...lists) => { lists = lists.map(each); const n = Math.min(...lists.map(l => l.length)), out = []; for (let i = 0; i < n; i++) out.push(lists.map(l => l[i])); return out; },
    slice: (x, a, b, step) => { const out = []; a = a ?? 0; b = b ?? x.length; if (a < 0) a += x.length; if (b < 0) b += x.length; for (let i = a; i < Math.min(b, x.length); i += step) out.push(x[i]); return out; },
    rep: (list, n) => { if (list.length === 1) return new Array(Math.max(0, n)).fill(list[0]); const out = []; for (let i = 0; i < n; i++) out.push(...list); return out; },
    item: (x, i) => i < 0 ? x[x.length + i] : x[i],
    mod: (a, b) => ((a % b) + b) % b,
    int: x => typeof x === 'string' ? parseInt(x, 10) : Math.trunc(x),
    hex: (x, base) => parseInt(x, base),
    radians: x => x * (Math.PI / 180),
  };
})();
