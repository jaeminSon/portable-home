// The page: a house to start from, what you change about it, and everything that follows. Every number comes from Engine, which is home/*.py in JavaScript;
// nothing about a house is calculated here.
{
  const data = JSON.parse(document.getElementById('data').textContent), {designs, world, targets, proofs} = data;
  const {el, mark, SAY, css, dark, rgb, ramp, bars, lineChart, code, links} = UI, {spec, best, settings, shape} = Engine, $ = id => document.getElementById(id);
  const big = text => /^[a-z]+\b/.test(text) ? text[0].toUpperCase() + text.slice(1) : text, low = text => text[0].toLowerCase() + text.slice(1);
  const million = (won, digits = 2) => (won / 1e6).toFixed(digits), signed = (v, text) => `${v < 0 ? '−' : '+'}${text}`, unit = t => t.unit ? ` ${t.unit}` : '';
  const pause = () => new Promise(done => setTimeout(done, 30)), calm = matchMedia('(prefers-reduced-motion: reduce)');

  // ---- one house, with everything there is to know about it

  function work(id, choices) {
    const design = settings.changed(designs[id], choices), readings = spec.readings(design, world), kit = design.kind === 'kit' ? new Engine.kit.Kit(design) : null;
    const status = Object.fromEntries(targets.map(t => [t.id, spec.judge(t, readings[t.id])])), met = targets.filter(t => status[t.id] === 'met').length;
    const heaps = kit ? Engine.cost.heaps(kit, world) : {}, won = kit ? Object.values(heaps).reduce((a, b) => a + b, 0) : readings.price_m2.value * readings.room.value * 1e6;
    return {id, design, readings, kit, status, met, heaps, won, loss: kit ? Engine.weather.year(kit, world).loss : null, rows: kit ? spec.specification(kit, world, readings) : []};
  }
  const files = Object.fromEntries(data.order.map(id => [id, work(id, {})]));
  const now = {id: data.start.design, view: 'parts', step: 99, name: null, group: '', bent: false, site: 'inland', door: 0};
  const mine = Object.fromEntries(data.order.map(id => [id, {choices: {}, found: {}, before: []}]));     // each house keeps its own changes: what you set, what a search found, and the steps back
  let house = files[now.id], solved = {}, version = 0;
  const file = () => files[now.id], my = () => mine[now.id], every = () => ({...my().found, ...my().choices}), changed = () => Object.keys(every()).length > 0;
  const value = path => path === 'windows.count' && house.kit ? house.kit.windows : settings.value_of(house.design, path);
  const at = (h, t) => h.readings[t.id].value === null ? 'not known' : spec.show_reading(t, h.readings[t.id]) + (t.rule === 'is' ? '' : unit(t));

  // ---- top

  function top() {
    const area = spec.show(house.readings.room.value), more = house.won - file().won;
    $('finding').textContent = `${area} m² for ${million(house.won, 1)} million won`;
    $('about').textContent = `The ${low(house.design.name)}${changed() ? ' as you have set it' : ''} meets ${house.met} of ${targets.length} targets${Math.abs(more) >= 500 ? ` and costs ${million(Math.abs(more))} million won ${more > 0 ? 'more' : 'less'} than at the start` : ''}. ${house.design.about}`;
    $('houses').replaceChildren(...data.order.map(id => {
      const f = files[id], facts = [`${spec.show(f.readings.room.value)} m²`, f.loss ? `${f.loss.toFixed(0)} W/K` : null, `${f.met} met`].filter(Boolean).join(' · ');
      return el('button', {type: 'button', 'aria-pressed': String(id === now.id), title: f.design.about, onclick: () => start(id)}, el('b', {}, f.design.name), el('span', {}, `${million(f.won, 1)} million won`), el('small', {}, facts));
    }));
    const sum = (label, v, old, unit_, better) => el('div', {}, el('dt', {}, label), el('dd', {}, el('b', {}, v), ` ${unit_}`, old === v ? null : el('span', {class: `was ${better ? 'good' : ''}`}, `was ${old}`)));
    const hours = h => spec.show(h.readings.up_hours.value);
    $('sums').replaceChildren(sum('Price', million(house.won), million(file().won), 'million won', house.won < file().won), sum('Targets met', String(house.met), String(file().met), `of ${targets.length}`, house.met > file().met),
      ...(house.loss ? [sum('Heat lost', house.loss.toFixed(1), file().loss.toFixed(1), 'W/K', house.loss < file().loss)] : []), sum('Building it', hours(house), hours(file()), 'h, two people'));
  }

  // ---- the picture

  const CLEAR = {glass: 0.5, snow: 0.62};
  const LOOK_FROM = {parts: [0.72, 0.4], gust_inland: [0.95, 0.24], gust_coast: [0.95, 0.24], snow: [0.72, 0.46], floor_load: [0.72, 0.5], quake: [0.4, 0.24], cold_night: [0.72, 0.42], hot_day: [0.95, 0.34], hookup_hours: [0.35, 0.3]};
  const UNITS = {share: ' of its strength', kW: ' kW', hours: ' person-hours'};
  const views = () => shape.views(house.design, world);
  // The lines of a view's detail, the largest first: what the picture paints and the bars list.
  function lines(view) {
    const [detail] = Object.values(house.readings[view.id].detail);
    return detail ? Object.entries(detail).map(([name, v]) => ({name, value: v, text: view.scale === 'share' ? v.toFixed(2) : v.toFixed(v < 0.995 ? 2 : 1), names: shape.drawn_for(view.links, name)})).filter(l => l.value > 0.0005).sort((a, b) => b.value - a.value) : [];
  }
  const able = view => view.id === 'parts' || Object.keys(house.readings[view.id].detail).length > 0;
  const tell = (name, text) => $('part').replaceChildren(...(name ? [el('b', {}, name), ` ${text}`] : []));

  function picture(falls = false) {
    const all = views();
    let view = all.find(v => v.id === now.view);
    if (!able(view)) { now.view = 'parts'; view = all[0]; Scene.turn(...LOOK_FROM.parts); }
    $('views').replaceChildren(...all.map(v => el('button', {type: 'button', 'aria-pressed': String(v === view), disabled: !able(v), title: able(v) ? '' : 'This house was calculated elsewhere, and only the result is known', onclick: () => show(v.id)}, v.name)));
    const ground = view.id === 'snow' ? ['#e9ebec', '#6f7579'] : view.id === 'gust_coast' ? ['#e6d8b6', '#51483a'] : ['#cdd8b8', '#333c2c'];
    const stage = {ground: rgb(ground[+dark()]), sky: rgb(css('--surface')), line: rgb(css('--ink')), falls};
    const got = now.bent && solved[view.set] && solved[view.set].got[view.case];
    $('build').hidden = view.id !== 'parts';
    $('bend').hidden = !view.case || !house.kit;
    $('bend').textContent = got ? 'Back to the formulas' : 'Check it with finite elements';
    if (got) return mesh(view, stage, solved[view.set].house, got);
    now.bent = false;

    const steps = shape.stages(house.design, world), list = view.id === 'parts' ? [] : lines(view), most = view.scale === 'share' ? 1 : Math.max(...list.map(l => l.value));
    now.step = Math.min(now.step, steps.length);
    const paint = name => {
      const mine_ = list.filter(l => l.names.includes(name));
      return mine_.length ? ramp(view.scale === 'share' ? 'share' : 'kW', (view.scale === 'share' ? mine_[0].value : mine_.reduce((sum, l) => sum + l.value, 0)) / most) : null;
    };
    const parts = [];
    for (const p of shape.parts(house.design, world)) {
      if ((p.view && p.view !== view.id) || (p.only && p.only !== view.set) || (view.id === 'parts' && p.stage > now.step) || (p.view === 'parts' && now.step < steps.length)) continue;       // people come when the house is ready
      const painted = list.length && !p.view ? paint(p.name) : null, own = rgb(shape.colour(p.look, house.design));
      let colour = painted || (list.length && !p.view ? rgb(css('--quiet')) : own);
      if (now.name === p.name) colour = colour.map((c, k) => c * 0.35 + rgb(css('--blue'))[k] * 0.65);
      parts.push({...p, colour, bare: view.bare.includes(p.name), clear: painted ? 0 : CLEAR[p.look], fresh: falls && p.stage === now.step, plain: p.look === 'person', framed: p.stage > 0 && (p.look !== 'screw' || list.length > 0)});
    }
    const seen = l => l.names.some(n => parts.some(p => p.name === n && !p.bare));
    Scene.show({...stage, parts, shade: list.length ? 0.55 : dark() ? 1.15 : 1, deep: list.length > 0, tags: list.filter(seen).slice(0, 5).map(l => ({text: l.text, title: l.name, names: l.names, tap: () => tell(l.name, l.text + UNITS[view.scale])}))});
    if (view.id === 'parts') {
      const s = steps[now.step - 1];
      Object.assign($('step'), {max: steps.length, value: now.step});
      $('told').replaceChildren(...(s ? [el('b', {}, `${now.step} of ${steps.length}: ${low(s.name)}. `), `${s.about}${s.hours ? ` ${s.hours.toFixed(1)} hours for two people.` : ''}`] : []));
      $('ramp').replaceChildren();
    } else {
      const t = targets.find(t => t.id === view.id);
      $('told').replaceChildren(el('b', {}, `${t.name}: ${at(house, t)}. `), view.about);
      $('ramp').replaceChildren(el('p', {class: 'scale'}, view.scale === 'share' ? 'Share of its strength used, from the formulas; at 1 it gives way' : big(Object.keys(house.readings[view.id].detail)[0])), bars(list, {most, scale: view.scale === 'share' ? 'share' : 'kW', limit: view.scale === 'share' ? 1 : null}));
    }
    const same = parts.filter(p => p.name === now.name);
    if (!same.length) return tell();
    const whole = same.filter(p => p.look !== 'frame'), n = (whole.length ? whole : same).reduce((sum, p) => sum + p.at.length, 0);         // the frame belongs to the window
    tell(`${now.name}${n > 1 ? ` × ${n}` : ''}`, [...new Set(same.map(p => p.about).filter(Boolean)), ...list.filter(l => l.names.includes(now.name)).map(l => `${l.name}: ${l.text}${UNITS[view.scale]}.`)].join(' '));
  }

  // The same load in finite elements: the bent house, drawn larger than life.
  function mesh(view, stage, built, got) {
    const far = Math.max(...got.shifts.map(v => Math.hypot(v[0], v[1], v[2]))), times = [200, 100, 50, 20, 10, 5, 2, 1].find(n => n * far < 0.3) || 1, bent = built.bent(got, times), list = [], worst = {};
    const add = (name, corners, share, net) => {
      if (view.id === 'floor_load' && name === 'Roof panel') return;                      // so that one sees the floor
      list.push({name, corners, colour: ramp('share', share), net});
      const middle = [0, 1, 2].map(k => corners.reduce((sum, c) => sum + c[k], 0) / 8);
      if (!worst[name] || share > worst[name].share) worst[name] = {share, middle};
    };
    for (const [name, p, n, half, skin, core] of bent.panels) add(name, [-half, half].flatMap(by => [0, 1, 3, 2].map(k => p[k].map((v, i) => v + n[i] * by))), Math.max(skin, core), true);
    for (const [name, a, b, half, share] of bent.sticks) {
      const way = b.map((v, k) => v - a[k]), long = Math.hypot(...way) || 1, d = way.map(v => v / long), side = Math.abs(d[1]) > 0.7 ? [d[1], -d[0], 0] : [-d[2], 0, d[0]], size = Math.hypot(...side) || 1;
      const s = side.map(v => v / size * half), t = [d[1] * s[2] - d[2] * s[1], d[2] * s[0] - d[0] * s[2], d[0] * s[1] - d[1] * s[0]];
      add(name, [0, 1, 2, 3, 4, 5, 6, 7].map(k => [0, 1, 2].map(i => (k & 1 ? b : a)[i] + (k & 2 ? s[i] : -s[i]) + (k & 4 ? t[i] : -t[i]))), share, false);
    }
    const tags = Object.entries(worst).sort((a, b) => b[1].share - a[1].share).slice(0, 4);
    Scene.show({...stage, mesh: list, shade: 0.55, deep: true, tags: tags.map(([name, w]) => ({text: w.share.toFixed(2), title: name, spots: [w.middle], tap: () => tell(name, `${w.share.toFixed(2)} of its strength at its most loaded place.`)}))});
    const shares = Object.entries(got.shares).map(([name, v]) => ({name, value: v, text: v.toFixed(2)})).filter(b => b.value > 0.005).sort((a, b) => b.value - a.value);
    $('told').replaceChildren(el('b', {}, `${big(view.case)}, in finite elements. `), `${built.f.nodes.length.toLocaleString('en')} points, ${built.f.springs.length.toLocaleString('en')} springs in the joints. The walls lean ${got.sideways.toFixed(0)} mm, the roof sags ${got.roof.toFixed(0)} mm; the picture shows it ${times} times larger.`);
    $('ramp').replaceChildren(el('p', {class: 'scale'}, 'Share of its strength used at the worst place of each kind of part; at 1 it gives way'), bars(shares.slice(0, 12), {most: 1, scale: 'share', limit: 1}));
    now.name && worst[now.name] ? tell(now.name, `${worst[now.name].share.toFixed(2)} of its strength at its most loaded place.`) : tell();
  }

  // Solves the house at one site, load by load, with a breath between them so that the page can say how far it is.
  async function solve(site, loads, say) {
    const mine_ = version;
    if (!solved[site]) {
      say('Cutting the house into pieces …');
      await pause();
      const built = new Engine.whole.House(house.kit, world, site);
      solved[site] = {house: built, cases: built.cases(), got: {}};
    }
    const s = solved[site];
    for (const c of s.cases) if ((!loads || loads.includes(c.name)) && !s.got[c.name]) {
      say(`Loading it: ${c.name} …`);
      await pause();
      if (mine_ !== version) return null;                             // the house has changed meanwhile
      s.got[c.name] = s.house.solve(c);
    }
    return s;
  }

  Scene.pick(name => { now.name = name === now.name ? null : name; picture(); });
  function show(id) { stop(); Object.assign(now, {view: id, name: null, bent: false}); Scene.turn(...LOOK_FROM[id]); picture(); }
  $('bend').addEventListener('click', async e => {
    const view = views().find(v => v.id === now.view), button = e.currentTarget;
    if (now.bent) { now.bent = false; return picture(); }
    button.disabled = true;
    const got = await solve(view.set, [view.case], text => { button.textContent = text; });
    button.disabled = false;
    now.bent = !!got && now.view === view.id;
    now.name = null;
    picture();
  });

  // Building it, one step after the other
  let clock = 0;
  const stop = () => { clearInterval(clock); clock = 0; $('play').textContent = 'Build it'; };
  const go = n => { const falls = n > now.step; now.step = n; now.name = null; picture(falls); };
  $('step').addEventListener('input', e => { stop(); go(+e.target.value); });
  $('play').addEventListener('click', () => {
    if (clock) return stop();
    now.step = 0;
    go(1);
    $('play').textContent = 'Stop';
    clock = setInterval(() => now.step < +$('step').max ? go(now.step + 1) : stop(), 1700);
  });

  // ---- your choices

  const shown = (s, v) => (v * s.factor).toFixed(Math.max(0, Math.round(0.3 - Math.log10(s.step * s.factor))));
  const controls = {};                                            // the setting on screen: {path: {sync, note}}
  let holding = false;                                            // a slider is being dragged: one step back for the whole drag

  function set(path, v) {                                         // true if such a house can be built
    const own = my(), kept = {choices: own.choices, found: own.found}, choices = {...own.choices, [path]: v}, found = {...own.found};
    delete found[path];
    const without = {...choices};
    delete without[path];
    try {
      if (settings.value_of(settings.changed(designs[now.id], {...found, ...without}), path) === v) delete choices[path];       // it has this value anyway
      const next = work(now.id, {...found, ...choices});
      if (!holding) own.before.push(kept);
      Object.assign(own, {choices, found});
      house = next;
    } catch (e) {
      controls[path].note.replaceChildren(el('span', {class: 'bad'}, `Not possible: ${e.message}.`));
      return false;
    }
    refresh();
    return true;
  }

  function slider(s) {
    const id = `set-${s.path.replace('.', '-')}`, note = el('p', {class: 'note'}), field = el('input', {id, type: 'text', inputmode: 'decimal', autocomplete: 'off'}), range = el('input', {type: 'range', min: s.low, max: s.high, step: s.step, 'aria-label': s.name}), was = el('i', {class: 'file', title: 'where it started'});
    const place = v => `calc(${(Math.max(0, Math.min(1, (v - s.low) / (s.high - s.low))) * 100).toFixed(2)}% + ${(10 - 20 * Math.max(0, Math.min(1, (v - s.low) / (s.high - s.low)))).toFixed(1)}px)`;
    const sync = () => {
      const v = value(s.path), old = settings.value_of(file().design, s.path);
      if (document.activeElement !== field) field.value = shown(s, v);
      range.value = v;
      range.style.setProperty('--at', place(v));
      was.style.left = place(old === 'auto' ? file().kit.windows : old);
    };
    range.addEventListener('input', () => { const ok = set(s.path, +range.value); holding = holding || ok; range.style.setProperty('--at', place(+range.value)); });
    range.addEventListener('change', () => { holding = false; sync(); });
    field.addEventListener('change', () => {
      const v = parseFloat(field.value.replace(',', '.')) / s.factor;
      field.blur();
      if (Number.isFinite(v)) set(s.path, Math.max(s.low, Math.min(s.high, +v.toFixed(6))));
      sync();
    });
    field.addEventListener('keydown', e => { if (e.key === 'Enter') field.blur(); });
    controls[s.path] = {sync, note, setting: s};
    return el('div', {class: 'setting'}, el('label', {for: id}, s.name), el('span', {class: 'field'}, field, s.unit ? el('span', {}, s.unit) : null), el('span', {class: 'slide'}, range, was), s.about ? el('p', {class: 'about'}, s.about) : null, note);
  }

  function options(s) {
    const note = el('p', {class: 'note'}), old = settings.value_of(file().design, s.path);
    const boxes = s.options.map(([v, name]) => el('label', {class: v === old ? 'own' : ''}, el('input', {type: 'radio', name: s.path, onchange: () => { set(s.path, v); sync(); }}), el('span', {}, name)));
    const sync = () => boxes.forEach((b, k) => { b.firstChild.checked = s.options[k][0] === value(s.path); });
    controls[s.path] = {sync, note, setting: s};
    return el('fieldset', {class: 'setting'}, el('legend', {}, s.name), el('div', {class: 'options'}, boxes), s.about ? el('p', {class: 'about'}, s.about) : null, note);
  }

  function colour(s) {
    const id = `set-${s.path.replace('.', '-')}`, note = el('p', {class: 'note'}), swatch = el('i', {class: 'swatch'}), field = el('input', {id, type: 'text', maxlength: 7, spellcheck: 'false', autocomplete: 'off'});
    const sync = () => { if (document.activeElement !== field) field.value = value(s.path); swatch.style.background = value(s.path); };
    field.addEventListener('input', () => {
      const [, hex] = /^#?([0-9a-f]{6}|[0-9a-f]{3})$/i.exec(field.value.trim()) || [], long = hex && hex.length === 3 ? [...hex].map(c => c + c).join('') : hex;
      field.setAttribute('aria-invalid', String(!hex));
      note.textContent = hex ? '' : 'Six digits or letters a to f, such as #2f5d62.';
      if (hex && (hex.length === 6 || field.value.trim().length === 4)) set(s.path, `#${long.toLowerCase()}`);
    });
    field.addEventListener('blur', () => { field.value = value(s.path); field.setAttribute('aria-invalid', 'false'); note.textContent = ''; });
    controls[s.path] = {sync, note, setting: s};
    return el('div', {class: 'setting colour'}, el('label', {for: id}, s.name), el('span', {class: 'field'}, swatch, field), note);
  }

  function panel() {                                              // the settings of one group
    const groups = [...new Set(settings.SETTINGS.map(s => s.group))], fixed = !house.kit;
    now.group = now.group || groups[1];
    for (const id of ['groups', 'search', 'undo', 'reset']) $(id).hidden = fixed;
    $('hint').hidden = fixed || now.group === 'Look';
    $('groups').replaceChildren(...groups.map(g => el('button', {type: 'button', 'aria-pressed': String(g === now.group), onclick: () => { now.group = g; panel(); notes(); }}, g)));
    for (const path in controls) delete controls[path];
    const make = {range: slider, options, colour};
    $('settings').className = now.group === 'Look' ? 'two' : '';
    $('settings').replaceChildren(...(fixed ? [el('p', {}, 'The strength of this house was calculated elsewhere, and its file holds only the results. So there is nothing to change here; it is here to compare with.')] :
      [now.group === 'Look' ? el('p', {class: 'about'}, 'Colours as hex codes. A dark roof or wall takes in more sun, and the cooling counts it.') : null, ...settings.SETTINGS.filter(s => s.group === now.group).map(s => make[s.kind](s))].filter(Boolean)));
    Object.values(controls).forEach(c => c.sync());
  }

  const inWords = names => [...new Set(names.map(name => best.MISSES[name] || low(targets.find(t => t.id === name).name)))].join(', ');
  // What one more step would do: its price, its heat, its weight, the work at every move, and what the house would then miss.
  function effect(changes, label) {
    const d = best.difference(house.design, changes, world, targets);
    if (!d) {
      try { new Engine.kit.Kit(settings.changed(house.design, Object.fromEntries(changes))); } catch (e) { return el('span', {}, `${label}: not possible, ${e.message}.`); }
      return null;
    }
    const won = Math.round(d.won / 1e3) * 1e3, out = [];
    if (won) out.push(signed(won, `${Math.abs(won).toLocaleString('en')} won`));
    if (Math.abs(d.loss) >= 0.005) out.push(signed(d.loss, `${Math.abs(d.loss).toFixed(2)} W/K`));
    if (Math.abs(d.kg) >= 1) out.push(signed(d.kg, `${Math.abs(d.kg).toFixed(0)} kg`));
    if (Math.abs(d.work) >= 0.05) out.push(signed(d.work, `${Math.abs(d.work).toFixed(1)} h`));
    return el('span', {}, `${label}: ${out.join(', ') || 'changes neither price nor heat'}.`, d.breaks.length ? el('span', {class: 'bad'}, ` Then it misses ${inWords(d.breaks)}.`) : null, d.mends.length ? el('span', {class: 'good'}, ` Then it no longer misses ${inWords(d.mends)}.`) : null);
  }
  function notes() {
    for (const [path, {setting: s, note}] of Object.entries(controls)) {
      const v = value(path);
      if (s.kind === 'range' && s.more) {
        const next = +(v + s.more[0]).toFixed(6);
        note.replaceChildren(...[next >= s.low - 1e-9 && next <= s.high + 1e-9 ? effect([[path, next]], s.more[1]) : null].filter(Boolean));
      } else if (s.kind === 'options') {
        const here = s.options.findIndex(o => o[0] === v), others = s.options.filter((o, k) => k !== here && (s.options.length < 4 || Math.abs(k - here) === 1));
        note.replaceChildren(...others.map(([other, name]) => effect([[path, other]], name)).filter(Boolean));
      }
    }
    $('undo').disabled = !my().before.length;
    $('reset').disabled = !changed();
  }

  function back(state) { Object.assign(my(), state); house = work(now.id, every()); refresh(); }
  $('undo').addEventListener('click', () => { if (my().before.length) back(my().before.pop()); });
  $('reset').addEventListener('click', () => { my().before.push({choices: my().choices, found: my().found}); back({choices: {}, found: {}}); $('advice').textContent = ''; });

  $('aims').replaceChildren(...[['price', 'Cheapest'], ['loss', 'Warmest'], ['hours', 'Quickest'], ['kg', 'Lightest']].map(([aim, name]) => el('button', {type: 'button', onclick: () => find(aim)}, name)));
  async function find(aim) {
    const own = my(), keep = Object.keys(own.choices), sites = $('sea').checked ? ['inland', 'coast'] : ['inland'], buttons = [...$('aims').children], was = house;
    buttons.forEach(b => { b.disabled = true; });
    $('advice').textContent = 'Trying some thousand houses …';
    await pause();
    const got = best.search(house.design, aim, world, [], sites, undefined, undefined, undefined, undefined, keep), all = best.found_choices(designs[now.id], got.design, keep), found = Object.fromEntries(Object.entries(all).filter(([path]) => !keep.includes(path)));
    own.before.push({choices: own.choices, found: own.found});
    own.found = found;
    house = work(now.id, every());
    refresh();
    buttons.forEach(b => { b.disabled = false; });
    const misses = inWords(Object.keys(got.misses)), missed = Object.keys(best.short_of(was.kit, world, sites)).filter(name => !(name in got.misses)), more = house.won - was.won, named = Object.entries(found).map(([path, v]) => { const s = settings.SETTINGS.find(s => s.path === path); return s ? `${low(s.name)} ${s.kind === 'range' ? `${shown(s, v)} ${s.unit}` : v}` : `${path.replace(/[._]/g, ' ')} ${v}`; });
    $('advice').textContent = `Of ${got.tries.toLocaleString('en')} houses this one ${best.AIMS[aim]}${misses ? `, but it still misses ${misses}: your own settings leave no better way` : ` and keeps every limit${sites.length === 1 ? ' inland' : ''}`}. `
      + `${Math.abs(more) < 500 ? 'The price stays.' : `It costs ${million(Math.abs(more))} million won ${more > 0 ? 'more' : 'less'} than before${missed.length ? `, when the house missed ${inWords(missed)}` : ''}.`} ${named.length ? `It turned: ${named.join('; ')}.` : 'It turned nothing: the house was already the best.'}`;
  }

  // ---- price and specification

  function money() {
    $('total').replaceChildren(el('b', {}, (Math.round(house.won / 1e4) * 1e4).toLocaleString('en')), ' won');
    const r = house.readings, thousand = v => Math.round(v).toLocaleString('en');
    $('more').textContent = house.kit ? `Standing on its ground screws, delivered once, with fan, air conditioner and wiring. ${spec.show(r.price_m2.value)} million won a square metre. A move with a paid crew costs ${spec.show(r.move_cost.value)} million, a month over its life ${thousand(r.month_cost.value)},000. `
      + 'These are estimates within about 25 %: no maker has quoted yet. Land, kitchen and bathroom are not in it.' : 'As it was worked out for the first study of this house.';
    const heaps = {...house.heaps}, old = file().heaps, names = [...new Set([...Object.keys(heaps), ...Object.keys(old)])].sort((a, b) => (heaps[b] || 0) - (heaps[a] || 0));
    $('heaps').replaceChildren(...(names.length ? [el('p', {class: 'scale'}, 'Million won'), bars(names.map(name => ({name, value: heaps[name] || 0, old: old[name] || 0, text: million(heaps[name] || 0)})))] : []));
    const text = v => typeof v === 'string' ? v : spec.show(v), was = Object.fromEntries(file().rows.map(r => [r.id, text(r.value)]));
    const rows = house.rows.length ? house.rows : targets.filter(t => t.unit && house.readings[t.id].value !== null).map(t => ({id: t.id, group: data.categories.find(c => c.id === t.category).title, name: t.name, value: house.readings[t.id].value, unit: t.unit}));
    $('rows').replaceChildren(...[...new Set(rows.map(r => r.group))].map(g => el('table', {}, el('caption', {}, g), rows.filter(r => r.group === g).map(r => {
      const moved = was[r.id] !== undefined && was[r.id] !== text(r.value);
      return el('tr', {class: moved ? 'moved' : ''}, el('th', {scope: 'row'}, r.name), el('td', {}, el('b', {}, text(r.value)), r.unit ? ` ${r.unit}` : '', moved ? el('span', {class: 'was'}, ` was ${was[r.id]}`) : null));
    }))));
  }

  // ---- the seven questions, and both calculations side by side

  const jump = () => $('look').scrollIntoView({behavior: calm.matches ? 'auto' : 'smooth'});
  function proof() {
    $('proof').hidden = !house.kit;
    if (!house.kit) return;
    $('answers').replaceChildren(...Engine.answers.answers(house.kit, world, house.readings).map(a => el('article', {}, el('div', {}, el('h3', {}, a.question), el('p', {class: 'short'}, a.short), el('ul', {}, a.say.map(s => el('li', {}, s))),
      el('button', {type: 'button', onclick: () => { show(a.view); jump(); }}, 'Show it on the house')), el('div', {}, el('h4', {}, a.heading), bars(a.bars, {limit: a.limit, plain: true, ...(a.limit ? {most: Math.max(a.limit, ...a.bars.map(b => b.value))} : {})}), a.chart ? lineChart(a.chart) : null))));
    elements();
  }

  function elements() {
    const own = solved[now.site], whole = own && own.cases.every(c => own.got[c.name]), kept = !changed() && proofs[now.id] && proofs[now.id][now.site], hand = Engine.proof.by_hand(house.kit, world, now.site);
    $('sites').replaceChildren(...['inland', 'coast'].map(site => el('button', {type: 'button', 'aria-pressed': String(site === now.site), onclick: () => { now.site = site; elements(); }}, site === 'inland' ? 'Inland' : 'At the coast')));
    if (!whole && !kept) {
      const button = el('button', {type: 'button', class: 'main', onclick: async () => { button.disabled = true; if (await solve(now.site, null, text => { button.textContent = text; })) elements(); }}, 'Work it out for this house');
      return $('table').replaceChildren(el('p', {class: 'read'}, `${changed() ? 'You have changed the house, so the kept results no longer fit it.' : 'No results are kept for this house.'} Eight loads take a few seconds on a computer, longer on a phone.`), button);
    }
    const table = whole ? Engine.proof.side_by_side(hand, Object.fromEntries(own.cases.map(c => [c.name, own.got[c.name].shares]))) : kept.table, most = Math.max(1.25, ...table.map(r => Math.max(r.hand || 0, r.finite))), over = table.filter(r => r.finite > 1.005);
    const spot = v => `${Math.min(1, v / most) * 100}%`, dot = (kind, v) => { const i = el('i', {class: kind, title: v.toFixed(2)}); i.style.left = spot(v); return i; }, limit = el('i', {class: 'limit'}), top_ = table.reduce((a, b) => b.finite > a.finite ? b : a);
    limit.style.left = spot(1);
    $('table').replaceChildren(
      el('p', {}, over.length ? el('b', {class: 'bad'}, `Too much: ${over.map(r => low(r.name)).join(', ')}. `) : el('b', {}, 'Every part stays below its limit. '), `The highest share is ${top_.finite.toFixed(2)}: ${low(top_.name).replace(': ', ', ')}, load "${top_.case}".`),
      el('p', {class: 'legend'}, el('span', {}, el('i', {class: 'hand'}), 'formulas'), el('span', {}, el('i', {class: 'finite'}), 'finite elements'), el('span', {}, el('i', {class: 'limit'}), 'limit, 1')),
      el('ul', {class: 'pairs'}, el('li', {class: 'head'}, el('span', {class: 'name'}, 'Share of strength used'), el('span', {class: 'track none'}), el('span', {class: 'v'}, 'formulas'), el('span', {class: 'v'}, 'elements'), el('span', {class: 'case'}, 'load')), table.map(r => el('li', {}, el('span', {class: 'name'}, r.name), el('span', {class: 'track'}, limit.cloneNode(), r.hand === null ? null : dot('hand', r.hand), dot('finite', r.finite)),
        el('span', {class: 'v'}, r.hand === null ? '–' : r.hand.toFixed(2)), el('span', {class: 'v'}, r.finite.toFixed(2)), el('span', {class: 'case'}, r.case)))));
  }

  // ---- every target: how far each one is, why it is there, what would help

  const NEEDS = {claimed: 'a statement', estimated: 'an estimate', calculated: 'a calculation', tested: 'a test', quoted: 'a quote', certified: 'a certificate'};
  // How much of the target is reached. The line of the target is at 1; the scale ends at 2.
  function share(t, h) {
    const v = h.readings[t.id].value;
    if (v === null) return null;
    if (t.rule === 'is' || !t.value || !v) return ['met', 'on paper'].includes(h.status[t.id]) ? 1 : 0;
    return t.rule === '>=' ? v / t.value : t.value / v;
  }
  const rows = {}, spot = s => `${Math.max(0, Math.min(2, s)) * 50}%`, aimed = t => t.rule === 'is' ? 'yes' : `${t.rule === '>=' ? '≥' : '≤'} ${spec.show(t.value)}${unit(t)}`;

  function boardOnce() {
    $('key').replaceChildren(...Object.entries(SAY).map(([status, words]) => el('span', {}, mark(status), ` ${words}`)), el('span', {}, el('i', {class: 'cell aim'}), ' round: an aim, not a must'));
    $('targets').replaceChildren(...data.categories.map(c => el('section', {id: c.id}, el('h3', {}, c.title), el('p', {class: 'covers'}, `${c.covers}.`), targets.filter(t => t.category === c.id).map(t => {
      const r = rows[t.id] = {mark: el('span', {}), at: el('b', {}), track: el('span', {class: 'track'}), more: el('div', {class: 'more'})};
      r.row = el('details', {ontoggle: () => { if (r.row.open) more(t); }}, el('summary', {}, r.mark, el('span', {class: 'name'}, t.name, t.level === 'aim' ? el('small', {}, ' aim') : null), r.track, el('span', {class: 'at'}, r.at), el('span', {class: 'goal'}, t.rule === 'is' ? aimed(t) : `aim ${aimed(t)}`)), r.more);
      return r.row;
    }))));
  }

  function board() {
    $('strip').replaceChildren(...data.categories.map(c => {
      const own = targets.filter(t => t.category === c.id), cell = t => Object.assign(mark(house.status[t.id], t.level === 'aim', house.status[t.id] !== file().status[t.id] ? 'new' : ''), {title: `${t.name}: ${at(house, t)} (${SAY[house.status[t.id]]})`});
      return el('a', {class: 'group', href: '#' + c.id}, el('b', {}, c.title), el('span', {class: 'cells'}, own.map(cell)), el('span', {class: 'n'}, `${own.filter(t => house.status[t.id] === 'met').length} of ${own.length} met`));
    }));
    for (const t of targets) {
      const r = rows[t.id], status = house.status[t.id], s = share(t, house), old = share(t, file()), line = (name, left, right) => { const i = el('i', {class: name}); i.style.left = left; if (right) i.style.right = right; return i; };
      r.mark.replaceChildren(mark(status, t.level === 'aim', status !== file().status[t.id] ? 'new' : ''));
      r.at.textContent = at(house, t);
      r.track.replaceChildren(...[s === null ? null : line(`fill ${s > 2 ? 'past' : ''}`, '0', `${100 - Math.min(2, s) * 50}%`), s !== null && s < 1 ? line('short', spot(s), '50%') : null, line('line', '50%'), old !== null && s !== null && Math.abs(old - s) > 0.005 ? line('old', spot(old)) : null].filter(Boolean));
      if (r.row.open) more(t);
    }
  }

  function more(t) {
    const r = house.readings[t.id], status = house.status[t.id], was = file().status[t.id], view = views().find(v => v.id === t.id && able(v));
    const heads = Object.entries(r.detail).map(([head, list]) => [head, Object.entries(list).filter(([, v]) => v).map(([name, v]) => ({name, value: Math.abs(v), text: spec.show(v)})).sort((a, b) => b.value - a.value).slice(0, 14)]).filter(([, list]) => list.length);
    const task = `In portable-home, follow AGENTS.md. Work on one target, ${t.id}: ${low(t.name)}. It is ${SAY[was]}${was === 'unknown' ? '' : ` (${at(file(), t)})`}; the aim is ${aimed(t)}.\n\npython3 check.py ${now.id} --why ${t.id}`;
    rows[t.id].more.replaceChildren(el('div', {}, el('p', {}, el('b', {}, 'Why. '), t.why), t.hint ? el('p', {}, el('b', {}, 'Idea. '), t.hint) : null,
      el('p', {}, el('b', {}, 'Proof. '), `${status === 'unknown' ? 'None yet' : big(r.proof)}. The target asks for ${NEEDS[t.proof]}.`, r.note ? ` ${big(r.note)}.` : '', r.file ? ` See ${r.file}.` : ''), el('p', {}, el('b', {}, 'Source. '), links(t.source)),
      was === 'met' ? null : el('div', {class: 'hand-over'}, el('h4', {}, 'Hand it to a coding agent'), code(task))),
    heads.length ? el('div', {}, heads.map(([head, list]) => [el('h4', {}, big(head)), bars(list, {plain: true})]), view ? el('button', {type: 'button', onclick: () => { show(view.id); jump(); }}, 'Show it on the house') : null) : null);
  }

  // ---- the same house for other tools

  const written = v => typeof v === 'number' ? String(+v.toFixed(6)) : String(v), quoted = text => /[^\w.=#+-]/.test(text) ? `'${text}'` : text;
  function doors() {
    const list = Object.entries(every()), sets = list.length ? ` --set ${list.map(([path, v]) => quoted(`${path}=${written(v)}`)).join(' ')}` : '', id = now.id, ask = `python3 ask.py ${id}${sets}`, tables = {};
    for (const [path, v] of list) { const [table, key] = path.split('.'); (tables[table] = tables[table] || []).push(`${key} = ${typeof v === 'string' ? JSON.stringify(v) : written(v)}`); }
    const json = JSON.stringify({design: id, choices: Object.fromEntries(list)}, null, 1);
    const all = [
      ['Command line', 'Price, specification and targets as JSON. Further down the same for the parts list, the strength, and a 3D file that Pascal, Blender or a browser opens.', house.kit ? `${ask}\n${ask} --parts\n${ask} --prove\n${ask} --glb house.glb` : ask],
      ['AI agent', 'The server in .mcp.json gives an agent nine tools. Ask in plain words, or give calculate_house exactly this:', json],
      ['Python', 'home/api.py takes and gives plain data.', `from home import api\n\nhouse = api.calculate("${id}", ${JSON.stringify(Object.fromEntries(list)).replace(/true/g, 'True').replace(/false/g, 'False')})\nprint(house["price"]["won"])`],
      ['JavaScript', 'page/engine.js is one file without a library: every formula, in a browser or in Node.', `const design = Engine.settings.changed(designs["${id}"], ${JSON.stringify(Object.fromEntries(list))});\nconst kit = new Engine.kit.Kit(design);\nEngine.spec.specification(kit, world, Engine.spec.readings(design, world));`],
      ['Design file', 'Save it as designs/my-house.toml, and every tool knows it by the name my-house.', `extends = "${id}"\nname = "My house"\nabout = "What is special about it."\n${Object.entries(tables).map(([table, keys]) => `\n[${table}]\n${keys.join('\n')}\n`).join('')}`]];
    $('doors').replaceChildren(...all.map(([name], k) => el('button', {type: 'button', 'aria-pressed': String(k === now.door), onclick: () => { now.door = k; doors(); }}, name)));
    $('door').textContent = all[now.door][1];
    $('call').replaceChildren(code(all[now.door][2]));
  }

  // ---- everything again after a change: numbers and picture at once, the rest when the hand rests

  let later = 0;
  function rest() {
    notes(); money(); proof(); board(); doors();
    try { history.replaceState(null, '', `#${now.id}${changed() ? '?' + Object.entries(every()).map(([path, v]) => `${path}=${encodeURIComponent(written(v))}`).join('&') : ''}`); } catch { /* a page inside a page may not */ }
  }
  function refresh() {
    version++;
    solved = {};
    now.bent = false;
    top();
    Object.values(controls).forEach(c => c.sync());
    picture();
    clearTimeout(later);
    later = setTimeout(rest, 160);
  }
  function start(id) {
    stop();
    Object.assign(now, {id, name: null, step: 99});
    house = work(id, every());
    $('advice').textContent = '';
    panel(); refresh(); rest();
  }

  $('checks').replaceChildren(...data.site.map(s => el('li', {}, el('b', {}, `${s.name}. `), s.ask, s.source ? [' (', ...links(s.source), ')'] : null)));
  $('made').textContent = `Made by view.py on ${data.made}. A study, not a structural design: nothing here was built or tested, no maker has quoted, and no engineer has signed it.`;
  if (!Scene.works) $('told').textContent = 'This browser cannot draw in 3D. Everything else works.';
  // Choices come with the page (view.py --set) or with its address; one that does not fit is left out.
  const [name, query] = decodeURIComponent(location.hash.slice(1)).split('?'), given = designs[name] ? {design: name, choices: Object.fromEntries((query || '').split('&').filter(Boolean).map(pair => pair.split('=')))} : data.start;
  now.id = given.design;
  for (const [path, v] of Object.entries(given.choices)) {
    const s = settings.SETTINGS.find(s => s.path === path), option = s && s.options && s.options.find(o => String(o[0]) === String(v)), was = {...my().choices};
    try {
      if (!files[now.id].kit) continue;
      my().choices[path] = option ? option[0] : typeof v === 'string' && v !== '' && !isNaN(v) ? +v : v === 'true' || v === 'false' ? v === 'true' : v;
      work(now.id, my().choices);
    } catch { my().choices = was; }
  }
  boardOnce();
  Scene.turn(...LOOK_FROM.parts);
  start(now.id);
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => { picture(); });
  new MutationObserver(() => { picture(); }).observe(document.documentElement, {attributes: true, attributeFilter: ['data-theme']});
}
