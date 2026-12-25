// Written by home/translate.py from home/*.py, catalog.toml and home/joints.json. Do not edit it: change those, then run python3 -m home.translate
// Engine.kit.Kit, Engine.spec.calculate, Engine.whole.House and so on are the Python functions of the same names.
const Engine = (() => {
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
const M = {};
M.catalog = {CATALOG: {"core":{"pressed PIR":{"about":"PIR foam pressed one panel at a time, with hard-foam edges and cam locks. Its price is counted from kilograms and hours, its strength from its density (home/stays_put.py).","made":"press","weeks":0.4,"creep":2.4},"PIR":{"about":"PIR foam from a continuous line: the ordinary cold-store panel, cut to length.","made":"line","core_density":40,"core_conductivity":0.022,"core_shear":70,"core_shear_modulus":2.0,"weeks":0.5,"wrinkle":117,"core_crush":80,"creep":2.4,"core_semi_noncombustible":true,"price_m2":14000,"price_mm":285,"source":["https://www.kiwa.com/495987/globalassets/germany/veroffentlichte-epds/epd-paneles-aislantes-peninsulares-221-en.pdf","https://storage.mtender.gov.md/get/fbeea2d6-023f-4d0e-9f22-d4fa3fe125ba-1730189044937","https://blog.hansungshowcase.kr/uretanpannel-gagyeok-2026nyeon-dangapyo-wanbyeok-bunseok-sigot-jeon-pildok"]},"wool":{"about":"Light mineral or glass wool from a continuous line. It does not burn, costs least and insulates least. The price is Korean glass wool; the strength is a European light mineral wool panel's.","made":"line","core_density":58,"core_conductivity":0.039,"core_shear":38,"core_shear_modulus":2.5,"weeks":0.7,"wrinkle":105,"core_crush":55,"creep":0.4,"core_semi_noncombustible":true,"price_m2":14000,"price_mm":100,"source":["https://www.ruukki.com/docs/default-source/b2b-documents/sandwich-panels/dop_32_mw_ala_-stainless_panels_20161010_en.pdf?sfvrsn=1637269805764270000","https://www.sintefcertification.no/product/download/6634","https://panel365.co.kr/"]},"fire-safe EPS":{"about":"Polystyrene foam treated to pass as semi-noncombustible. The cheapest foam. Its price and conductivity are makers' figures; its strength is an estimate until one of them shows a test.","made":"line","core_density":25,"core_conductivity":0.035,"core_shear":60,"core_shear_modulus":2.5,"weeks":0.4,"wrinkle":90,"core_crush":80,"creep":2.4,"core_semi_noncombustible":true,"price_m2":8400,"price_mm":160,"source":["https://panel365.co.kr/","https://view.asiae.co.kr/article/2021042009545388824"]}},"finish":{"channel_kg":2.5,"channel_steel":0.0015,"block":0.04,"block_density":200,"block_conductivity":0.045,"angle_kg":1.4,"end_angle_kg":2.1,"cap_kg":0.45,"cap_price":6000,"cut_hours":0.42,"rivets":24,"rivet_kn":0.77,"rivet_source":["https://publikationen.bibliothek.kit.edu/1000023526/1770941"],"plate_kg":1.3,"pin_kg":0.12,"corner_kg":0.16,"corner_hours":0.025,"corner_kn":7.7,"lip_kn":10.0,"lip_backed_kn":23.0,"link_kg":0.5,"link_corner_kg":0.22,"link_kn":10.8,"stud_kg":0.3,"stud_plate_kg":1.2,"stud_kn":42.0,"spring_price":3000},"rod":{"M10":{"area":58,"strength":11.136,"kg":0.62},"M10 strong":{"area":58,"strength":33.4,"kg":0.62},"M12 strong":{"area":84.3,"strength":48.5,"kg":0.89}},"minutes":{"rod":3,"link":1,"stud":2,"ridge_cap":15,"clip":0.5,"tie_across":5},"connect":{"plug":{"name":"Power: one 32 A plug","person_hours":0.2,"trade":false,"minutes_m":0.5,"price_m":8000},"hose":{"name":"Water: riser with a hose coupling, through the floor hatch","person_hours":0.5,"trade":false,"minutes_m":1,"price_m":12000},"drain":{"name":"Sewage: 100 mm drain with a rubber coupling, through the floor hatch","person_hours":0.7,"trade":false,"minutes_m":6,"price_m":9000},"pumped drain":{"name":"Sewage: pump box with a 32 mm hose, through the floor hatch","person_hours":0.4,"trade":false,"minutes_m":1,"price_m":4000,"price":700000},"split cooler":{"name":"Air conditioner: split unit, refrigerant pipes made up and filled on site","person_hours":4.0,"trade":true},"one-piece cooler":{"name":"Air conditioner: one-piece unit into its two sleeves","person_hours":0.6,"trade":false,"price":900000,"heat_pump":1.25,"source":["https://www.nyc.gov/assets/buildings/pdf/ECRIC_8.10.21_210.11(C)(4)_210.23(A)(2)_PTAC_Heat_Pump.pdf","https://images.greenbuildingadvisor.com/app/uploads/2021/04/29105703/HPAC-2.0-Technical-Specifications.pdf"]},"fan":{"name":"Fresh air: fan into its sleeve","person_hours":0.3,"trade":false,"price":350000,"price_recovery":1500000},"plug-in skirting":{"name":"Inside wiring: skirting duct with plug-in sockets and lights","person_hours":0.6,"trade":false,"price":450000,"source":["https://www.wieland-electric.com/en/home/wieland-prefab/"]},"wires in the panels":{"name":"Inside wiring: tubes in the panels, wires pulled on site","person_hours":10.0,"trade":true,"price":600000}},"window":{"better":400000,"less_sun":150000},"reach":{"cable":6.0,"volts_lost":0.03,"tap":12.0,"pipe":0.016,"bar_lost":100,"drain_fall":0.0125},"energy":{"degree_days":2700,"price_kwh":230,"season":2.5,"source":["https://dnublog.co.kr/2026/07/05/2026-%EC%A3%BC%ED%83%9D%EC%9A%A9-%EC%A0%84%EA%B8%B0%EC%9A%94%EA%B8%88-%EB%88%84%EC%A7%84%EA%B5%AC%EA%B0%84%EA%B3%BC-7%C2%B78%EC%9B%94-%EC%A0%81%EC%9A%A9-%EA%B8%B0%EC%A4%80/","https://www.newsis.com/view/NISX20261222_0003919816"]}}};
M.joint_table = {JOINTS: {"press":{"thickness":[0.06,0.08,0.1,0.125,0.15,0.175,0.2,0.25,0.3],"foam":[0.018,0.022,0.03,0.038,0.045],"for":[0.04,0.04,0.06],"wall":{"loss":[[0.0273,0.0222,0.01237,0.00299,-0.00486],[0.02111,0.01721,0.00961,0.00229,-0.0039],[0.01721,0.01405,0.00786,0.00186,-0.00325],[0.01397,0.01142,0.0064,0.0015,-0.00269],[0.01176,0.00962,0.0054,0.00126,-0.00229],[0.01016,0.00831,0.00467,0.00109,-0.002],[0.00893,0.00731,0.00411,0.00095,-0.00177],[0.0072,0.0059,0.00332,0.00077,-0.00144],[0.00603,0.00494,0.00278,0.00064,-0.00121]],"coldest":[[0.85694,0.85657,0.85561,0.85445,0.84387],[0.88931,0.88893,0.88792,0.8867,0.8778],[0.90985,0.90948,0.90849,0.90727,0.89961],[0.92686,0.92652,0.92557,0.92442,0.91793],[0.93848,0.93816,0.93728,0.93622,0.93059],[0.94694,0.94664,0.94583,0.94483,0.93987],[0.95336,0.95308,0.95232,0.95139,0.94696],[0.96245,0.96221,0.96155,0.96074,0.95709],[0.96858,0.96837,0.96778,0.96707,0.96396]]},"roof":{"loss":[[0.02802,0.02284,0.01277,0.0031,-0.00505],[0.02154,0.01758,0.00985,0.00236,-0.00402],[0.01749,0.01429,0.00802,0.0019,-0.00333],[0.01415,0.01158,0.0065,0.00153,-0.00274],[0.01189,0.00973,0.00547,0.00128,-0.00233],[0.01025,0.00839,0.00472,0.0011,-0.00203],[0.00901,0.00738,0.00415,0.00096,-0.00179],[0.00725,0.00594,0.00334,0.00077,-0.00145],[0.00606,0.00497,0.0028,0.00065,-0.00122]],"coldest":[[0.85694,0.85657,0.85561,0.85445,0.84387],[0.88931,0.88893,0.88792,0.8867,0.8778],[0.90985,0.90948,0.90849,0.90727,0.89961],[0.92686,0.92652,0.92557,0.92442,0.91793],[0.93848,0.93816,0.93728,0.93622,0.93059],[0.94694,0.94664,0.94583,0.94483,0.93987],[0.95336,0.95308,0.95232,0.95139,0.94696],[0.96245,0.96221,0.96155,0.96074,0.95709],[0.96858,0.96837,0.96778,0.96707,0.96396]]},"floor":{"loss":[[0.0245,0.0197,0.01073,0.00254,-0.00405],[0.01944,0.0157,0.00862,0.00202,-0.00339],[0.0161,0.01304,0.00719,0.00168,-0.0029],[0.01324,0.01076,0.00596,0.00138,-0.00245],[0.01124,0.00915,0.00508,0.00117,-0.00212],[0.00977,0.00796,0.00443,0.00102,-0.00186],[0.00863,0.00704,0.00393,0.0009,-0.00166],[0.00701,0.00572,0.0032,0.00073,-0.00137],[0.0059,0.00482,0.0027,0.00062,-0.00116]],"coldest":[[0.87851,0.87592,0.87081,0.86585,0.85343],[0.90536,0.90316,0.89873,0.89432,0.88375],[0.92257,0.92067,0.91677,0.91283,0.90367],[0.93695,0.93532,0.93194,0.92849,0.92067],[0.94682,0.94541,0.94244,0.93938,0.93257],[0.95405,0.95279,0.95014,0.9474,0.94137],[0.95955,0.95842,0.95603,0.95354,0.94813],[0.96737,0.96643,0.96443,0.96234,0.95786],[0.97266,0.97186,0.97014,0.96833,0.96452]]},"foot":{"loss":[[0.05025,0.04923,0.04757,0.04638,0.04567],[0.04917,0.04892,0.04847,0.04814,0.04796],[0.04976,0.05009,0.05061,0.05105,0.05139],[0.05056,0.05141,0.05284,0.05401,0.0549],[0.05088,0.0521,0.05418,0.05591,0.0572],[0.05095,0.05246,0.05504,0.05719,0.05881],[0.05068,0.05238,0.05533,0.0578,0.05967],[0.04961,0.05158,0.05502,0.05795,0.0602],[0.04814,0.05027,0.054,0.05722,0.05972]],"coldest":[[0.80859,0.79915,0.78072,0.76389,0.7503],[0.85098,0.84127,0.82288,0.80583,0.79197],[0.85865,0.84935,0.83175,0.81554,0.80234],[0.86351,0.85462,0.83814,0.82308,0.81085],[0.86777,0.85933,0.84377,0.82963,0.8182],[0.87165,0.86357,0.84879,0.83544,0.82469],[0.87552,0.86777,0.85369,0.84104,0.83089],[0.88286,0.87573,0.86288,0.85143,0.84228],[0.88962,0.88304,0.87124,0.86078,0.85245]]},"head or corner":{"loss":[[0.04684,0.04472,0.0405,0.03638,0.03288],[0.04878,0.04792,0.04607,0.0441,0.04233],[0.0504,0.05043,0.05023,0.04979,0.04925],[0.05184,0.0526,0.05377,0.05458,0.05506],[0.05246,0.0537,0.05576,0.05739,0.05855],[0.05267,0.05425,0.05695,0.05916,0.0608],[0.05243,0.05425,0.05739,0.06002,0.06199],[0.0513,0.05342,0.05712,0.06028,0.06271],[0.04972,0.05199,0.05599,0.05946,0.06216]],"coldest":[[0.74728,0.73893,0.7231,0.70827,0.69603],[0.83865,0.82706,0.80516,0.78475,0.76795],[0.83733,0.82639,0.80581,0.78669,0.77097],[0.83875,0.82832,0.80885,0.7909,0.77621],[0.84199,0.83195,0.81335,0.79635,0.78251],[0.84565,0.83593,0.8181,0.80192,0.78883],[0.84975,0.84037,0.82326,0.80784,0.79542],[0.85809,0.84938,0.83362,0.81957,0.80831],[0.8661,0.85801,0.84349,0.83061,0.82033]]}},"line":{"thickness":[0.06,0.08,0.1,0.125,0.15,0.175,0.2,0.25,0.3],"foam":[0.018,0.022,0.03,0.038,0.045],"wall":{"loss":[[0.0123,0.01331,0.01514,0.01672,0.01794],[0.00636,0.00688,0.00784,0.00869,0.00937],[0.00409,0.0044,0.00498,0.0055,0.00593],[0.00271,0.00289,0.00323,0.00354,0.0038],[0.00197,0.00209,0.0023,0.0025,0.00266],[0.00152,0.00159,0.00174,0.00187,0.00197],[0.00122,0.00127,0.00137,0.00145,0.00153],[0.00086,0.00088,0.00092,0.00096,0.00099],[0.00065,0.00066,0.00068,0.00069,0.0007]],"coldest":[[0.91013,0.89446,0.86495,0.83763,0.81534],[0.93561,0.92365,0.90078,0.8792,0.8613],[0.94931,0.93961,0.92091,0.90307,0.88812],[0.95983,0.95198,0.93674,0.92207,0.90968],[0.96666,0.96007,0.9472,0.93474,0.92416],[0.9715,0.96581,0.95467,0.94384,0.93461],[0.97509,0.97009,0.96027,0.95069,0.9425],[0.9801,0.97607,0.96813,0.96035,0.95367],[0.98342,0.98005,0.97338,0.96683,0.96119]]},"roof":{"loss":[[0.01254,0.01363,0.01561,0.01737,0.01874],[0.00645,0.007,0.00802,0.00894,0.00969],[0.00413,0.00446,0.00507,0.00563,0.00608],[0.00273,0.00292,0.00328,0.00361,0.00388],[0.00199,0.0021,0.00233,0.00254,0.00271],[0.00153,0.00161,0.00176,0.00189,0.002],[0.00123,0.00128,0.00138,0.00147,0.00155],[0.00086,0.00088,0.00093,0.00097,0.00101],[0.00065,0.00066,0.00068,0.0007,0.00071]],"coldest":[[0.91013,0.89446,0.86495,0.83763,0.81534],[0.93561,0.92365,0.90078,0.8792,0.8613],[0.94931,0.93961,0.92091,0.90307,0.88812],[0.95983,0.95198,0.93674,0.92207,0.90968],[0.96666,0.96007,0.9472,0.93474,0.92416],[0.9715,0.96581,0.95467,0.94384,0.93461],[0.97509,0.97009,0.96027,0.95069,0.9425],[0.9801,0.97607,0.96813,0.96035,0.95367],[0.98342,0.98005,0.97338,0.96683,0.96119]]},"floor":{"loss":[[0.01127,0.01199,0.0132,0.01414,0.01479],[0.00596,0.00636,0.00707,0.00765,0.00808],[0.00388,0.00413,0.00458,0.00496,0.00526],[0.0026,0.00275,0.00302,0.00326,0.00345],[0.0019,0.002,0.00218,0.00233,0.00245],[0.00147,0.00154,0.00166,0.00176,0.00184],[0.00119,0.00123,0.00131,0.00138,0.00143],[0.00084,0.00086,0.00089,0.00092,0.00095],[0.00064,0.00064,0.00066,0.00067,0.00067]],"coldest":[[0.91835,0.90426,0.87813,0.8544,0.83537],[0.94036,0.92935,0.90857,0.88927,0.87347],[0.95261,0.94358,0.92634,0.9101,0.89665],[0.9622,0.95482,0.94061,0.92707,0.91575],[0.96851,0.96227,0.95018,0.93858,0.9288],[0.97301,0.9676,0.95708,0.94693,0.93833],[0.97637,0.9716,0.96229,0.95327,0.9456],[0.98107,0.97721,0.96964,0.96226,0.95596],[0.98421,0.98097,0.97459,0.96834,0.96299]]},"foot":{"loss":[[0.21795,0.21495,0.20973,0.20543,0.20232],[0.07615,0.07843,0.08282,0.08702,0.09055],[0.06265,0.06534,0.07044,0.07522,0.07918],[0.06119,0.06408,0.06951,0.07454,0.07865],[0.05642,0.05946,0.06515,0.07039,0.07465],[0.05402,0.05708,0.06279,0.06804,0.07231],[0.05261,0.05567,0.06137,0.0666,0.07086],[0.05008,0.05311,0.05876,0.06393,0.06815],[0.04771,0.05069,0.05623,0.06133,0.0655]],"coldest":[[0.64401,0.63835,0.62765,0.61767,0.60948],[0.8443,0.83278,0.81129,0.79165,0.77578],[0.87098,0.86019,0.84001,0.8215,0.80649],[0.88027,0.87054,0.85237,0.83567,0.82209],[0.89181,0.88275,0.86586,0.85035,0.83775],[0.89893,0.89055,0.87495,0.86063,0.849],[0.90394,0.89616,0.88168,0.86842,0.85764],[0.91197,0.90511,0.89241,0.8808,0.87138],[0.91845,0.91229,0.90093,0.89058,0.88217]]},"head or corner":{"loss":[[0.25175,0.24872,0.24285,0.23723,0.23252],[0.07805,0.08009,0.08382,0.08714,0.08975],[0.06353,0.06607,0.07078,0.07506,0.07847],[0.06227,0.06514,0.07047,0.07534,0.07925],[0.05731,0.06037,0.06608,0.0713,0.07552],[0.05487,0.05798,0.06377,0.06908,0.07338],[0.05345,0.05657,0.06239,0.06773,0.07207],[0.05088,0.05398,0.05976,0.06508,0.06942],[0.04843,0.05148,0.05716,0.06241,0.06671]],"coldest":[[0.39089,0.38704,0.37958,0.37243,0.36643],[0.76235,0.74841,0.7223,0.69828,0.67877],[0.80349,0.78997,0.76469,0.74146,0.72259],[0.81466,0.80217,0.77889,0.75756,0.74026],[0.83149,0.81958,0.79748,0.77733,0.76104],[0.84151,0.83035,0.80972,0.79097,0.77583],[0.84848,0.83803,0.81877,0.80132,0.78727],[0.86,0.8507,0.83367,0.81834,0.80604],[0.86966,0.86126,0.84599,0.8323,0.82134]]}}}, solved() { throw new Error('this joint is not in the table: python3 check.py can solve it'); }};
// home/numbers.py in JavaScript: the two loops of the finite elements that have to be fast.
M.numbers = {
  zeros: n => new Float64Array(n),
  dot(a, i, b, j, n) {
    let s = 0, k = 0;
    for (; k + 3 < n; k += 4) s += a[i + k] * b[j + k] + a[i + k + 1] * b[j + k + 1] + a[i + k + 2] * b[j + k + 2] + a[i + k + 3] * b[j + k + 3];
    for (; k < n; k++) s += a[i + k] * b[j + k];
    return s;
  },
  add_scaled(a, i, b, factor) { for (let k = 0; k < b.length; k++) a[i + k] += factor * b[k]; },
};
M.reading = (() => {
  const RANK = ({"claimed": 0, "estimated": 1, "calculated": 2, "tested": 3, "quoted": 3, "certified": 3});
  class Reading {
    constructor(value, proof = "calculated", note = "", detail = null, file = "") {
      this.value = value;
      this.proof = proof;
      this.note = note;
      this.detail = detail == null ? ({}) : detail;
      this.file = file;
    }
  }
  return {RANK, Reading};
})();

M.joints = (() => {
  const {JOINTS, solved} = M.joint_table;
  const [STEEL, STAINLESS, GLASS_FIBRE, PLYWOOD, VINYL, SPONGE, PLASTIC] = [50, 17, 0.3, 0.13, 0.17, 0.05, 0.2];
  const BOARD = 0.022;
  const AIR = 0.335;
  function between(axis, value) {
    let at;
    at = 0;
    while (at < P.len(axis) - 2 && value > axis[at + 1]) {
      at += 1;
    }
    return [at, (value - axis[at]) / (axis[at + 1] - axis[at])];
  }
  function look(rows, i, a, j, b) {
    return (rows[i][j] * (1 - a) + rows[i + 1][j] * a) * (1 - b) + (rows[i][j + 1] * (1 - a) + rows[i + 1][j + 1] * a) * b;
  }
  function joint(panel, name, thickness, foam) {
    let family, t, i, a, j, b;
    family = "line";
    if (panel.made === "press") {
      family = "press";
      if (!P.same([panel.rail_width, panel.rail_conductivity, panel.skin_stop], JOINTS.press.for)) {
        return solved(panel, name, thickness, foam);
      }
    }
    t = JOINTS[family];
    [i, a] = between(t.thickness, thickness);
    [j, b] = between(t.foam, foam);
    return ({"loss": look(t[name].loss, i, a, j, b), "coldest": look(t[name].coldest, i, a, j, b)});
  }
  return {STEEL, STAINLESS, GLASS_FIBRE, PLYWOOD, VINYL, SPONGE, PLASTIC, BOARD, AIR, between, look, joint};
})();

M.kit = (() => {
  const ceil = Math.ceil;
  const floor = Math.floor;
  const pi = Math.PI;
  const sqrt = Math.sqrt;
  const {CATALOG} = M.catalog;
  const [STEEL, FOAM_BOARD] = [7850, 40];
  const PAINT = 0.04;
  const STRIP = 0.008;
  const BOARDS = 0.014;
  const DRY = 0.07;
  const NARROW = 0.3;
  const [FRAME_KG, SECOND_SKIN] = [1.85, 0.001];
  const GLAZING_KG = 40 / (0.85 * 1.25);
  const DOOR_KG = 42;
  const COVER_KG = 1.1;
  const TUBES = ({"50x50x2.3": [3.34, 15.9, 6.34, 4.252], "75x75x3.2": [7.01, 75.5, 20.1, 8.927], "100x100x3.2": [9.52, 187, 37.5, 12.13], "100x100x4.5": [13.1, 249, 49.9, 16.67], "125x125x3.2": [12.0, 376, 60.1, 15.33], "125x125x4.5": [16.6, 506, 80.9, 21.17]});
  const ON_SALE = ({"panel": ({"width": [0.6, 1.2], "wall": [0.05, 0.3], "roof": [0.05, 0.3], "floor": [0.05, 0.3], "skin": [0.0004, 0.001]}), "house": ({"length": [3.0, 14.0], "width": [3.0, 5.9], "wall": [2.0, 3.0], "clearance": [0.15, 1.0]}), "windows": ({"u": [0.7, 3.0], "sun": [0.25, 0.7], "opens": [0, 1], "shade": [0, 0.9]}), "door": ({"u": [0.7, 3.0]}), "services": ({"heat_recovery": [0, 0.9]}), "roof": ({"extra_board": [0, 0.2], "fall": [0.02, 0.6]}), "frame": ({"spacing": [0.9, 3.5]})});
  const FOAM_ON_SALE = ({"core_conductivity": [0.018, 0.045], "rail_conductivity": [0.03, 0.2], "rail_density": [100, 700]});
  const WAYS = ["power", "water", "sewage", "cooling", "air", "wiring"];
  const ANCHORS = ({"shaft": [0.06, 0.14], "wall": [0.003, 0.008], "helix": [0.1, 0.4], "length": [1.0, 3.5]});
  function named(table, name, what) {
    if (!P.has(table, name)) {
      throw new Error(`no ${what} is called ${name}; there are ${table.join(", ")}`);
    }
    return table[name];
  }
  function tube(size) {
    let kg, inertia, modulus, area;
    [kg, inertia, modulus, area] = named(TUBES, size, "steel tube (home/kit.py)");
    return ({"kg": kg, "inertia": inertia, "modulus": modulus, "area": area});
  }
  function within(where, values, limits, about) {
    let name, low, high;
    for ([name, [low, high]] of Object.entries(limits)) {
      if (P.has(values, name) && !(low <= values[name] && values[name] <= high)) {
        throw new Error(`${where}.${name} = ${P.format(values[name], "g")}: ${about} run from ${P.format(low, "g")} to ${P.format(high, "g")} (home/kit.py)`);
      }
    }
  }
  class Part {
    constructor(name, count, materials, fitted = false) {
      this.name = name;
      this.count = count;
      this.fitted = fitted;
      this.materials = materials;
      this.kg = P.sum(Object.values(materials));
    }
  }
  class Kit {
    constructor(design) {
      let table, limits, site, line, kind, way, house, role, core, frame, roof, pieces, walls, w, most, T, W, L;
      this.design = design;
      for ([table, limits] of Object.entries(ON_SALE)) {
        within(table, design[table], limits, "known products");
      }
      for (site of ["inland", "coast"]) {
        for (line of ["edge", "middle"]) {
          kind = design.anchors[site][line];
          within("anchors." + kind, design.anchors[kind], ANCHORS, "ground screws");
        }
      }
      for (way of P.each(WAYS)) {
        named(CATALOG.connect, design.services[way], "way to connect in catalog.toml");
      }
      named(({"posts": 1, "ties": 1}), design.roof.held_by, "way to hold the roof");
      house = design.house;
      this.panel = design.panel;
      this.cores = Object.fromEntries(["wall", "roof", "floor"].map((role) => [role, ({...named(CATALOG.core, this.panel[role + "_core"], "panel core in catalog.toml"), ...this.panel})]));
      for ([role, core] of Object.entries(this.cores)) {
        within("panel." + role + "_core", core, FOAM_ON_SALE, "known products");
      }
      this.pressed = this.cores.wall.made === "press";
      if (P.any(Object.values(this.cores).map((core) => !P.same(core.made === "press", this.pressed)))) {
        throw new Error("pressed panels and panels from the line do not fit each other");
      }
      [this.A, this.skin] = [this.panel.width, this.panel.skin];
      [this.W, this.L, this.H] = [house.width, house.length, house.wall];
      this.B = this.W / 2;
      [this.T, this.roof_T, this.floor_T] = [this.panel.wall, this.panel.roof, this.panel.floor];
      this.perimeter = 2 * (this.W + this.L);
      [frame, roof] = [design.frame, design.roof];
      this.fall = roof.fall;
      this.rise = this.fall * this.B;
      this.slope = this.fall > 0.05 ? this.B * sqrt(1 + this.fall ** 2) : this.B;
      this.tied = roof.held_by === "ties";
      if (P.truthy(this.tied) && this.fall < 0.15) {
        throw new Error("a roof held by ties needs a fall of 0.15 or more: flatter, the ties pull too hard");
      }
      this.pinned = roof.fixing === "pins";
      this.straight = house.corners === "straight";
      this.wall_rows = P.truthy(this.straight) ? [this.L, this.W - 2 * this.panel.wall] : [this.L - this.panel.wall, this.W - this.panel.wall];
      this.covered = P.or(this.fall < DRY, () => this.pressed);
      this.S = frame.spacing;
      [this.beam, this.post, this.tie, this.rod] = [tube(frame.beam), tube(frame.post), tube(frame.tie), named(CATALOG.rod, frame.rod, "rod in catalog.toml")];
      [this.beam_wide, this.post_wide, this.tie_wide] = ["beam", "post", "tie"].map((part) => P.int(frame[part].split("x")[0]) / 1000);
      this.seams = this.row(this.L);
      this.kinds = this._kinds();
      this.floor_panels = P.sum(P.each(this.kinds).filter((k) => k.role === "floor").map((k) => k.count));
      this.roof_panels = P.sum(P.each(this.kinds).filter((k) => k.role === "roof").map((k) => k.count));
      this.wall_panels = P.sum(P.each(this.kinds).filter((k) => k.role === "wall").map((k) => k.count));
      this.panels = this.floor_panels + this.roof_panels + this.wall_panels;
      this.rows = Math.floor(this.roof_panels / 2);
      [this.side, this.end] = P.each(this.wall_rows).map((long) => P.len(this.row(long)) - 1);
      this.stands = floor(this.L / this.S - 1e-06) + 2;
      this.posts = P.truthy(this.tied) ? 0 : P.truthy(frame.end_posts) ? this.stands : this.stands - 2;
      pieces = ceil(this.L / this.S - 1e-06);
      this.lines = P.truthy(this.tied) ? 3 : 4;
      this.tubes = this.lines * pieces;
      this.tube_metres = this.lines * this.L;
      this.across = P.truthy(this.tied) ? this.rows + (roof.fixing === "pins" ? 1 : -1) : 0;
      if (!P.has([1, 2], roof.rod_every_inland) || !P.has([1, 2], roof.rod_every_coast)) {
        throw new Error("roof.rod_every_inland and rod_every_coast are 1, a rod at every joint of the long walls, or 2, at every second one");
      }
      this.every = Object.fromEntries(["inland", "coast"].map((site) => [site, P.truthy(this.tied) || !P.truthy(this.pinned) ? 1 : roof["rod_every_" + site]]));
      this.ties = 2 * P.len(this.rod_joints()) + 2 * (this.end - 1);
      this.bolts = P.truthy(this.pinned) ? 0 : 4 * this.roof_panels + 2 * this.floor_panels;
      this.studs = P.truthy(this.pinned) && !P.truthy(this.tied) ? P.len(this.stud_joints()) : 0;
      walls = design.end_walls;
      this.links = P.truthy(walls.plates_inland) ? 2 * (this.end - 1) : 0;
      this.corner_plates = P.truthy(this.pinned) ? 2 * (this.roof_panels + this.floor_panels) : 0;
      if (P.truthy(this.pinned) && P.truthy(this.tied)) {
        this.corner_plates += 2 * this.roof_panels;
      }
      this.link_corners = P.truthy(walls.plates_inland) || P.truthy(walls.plates_coast) ? 4 * this.end : 0;
      this.locks = P.truthy(this.pressed) ? this.panels * this.panel.locks : 0;
      this.diagonals = P.truthy(design.end_walls.rods_inland) ? 4 : 0;
      this.railed = design.end_walls.squared_by === "rods";
      this.end_rail = tube(frame.end_rail);
      w = design.windows;
      this.windows = w.count === "auto" ? Math.max(2, this.side - 1) : w.count;
      if (w.width > this.A - 0.05 || w.sill + w.height > this.H - 0.1) {
        throw new Error(`a window of ${P.format(w.width, "g")} x ${P.format(w.height, "g")} m does not fit in a panel of ${P.format(this.A, "g")} x ${P.format(this.H, "g")} m`);
      }
      most = 2 * P.len(this.wide(this.row(this.wall_rows[0]), w.width));
      if (this.windows > most) {
        throw new Error(`${P.format(this.windows, ".0f")} windows do not fit: none may stand in a corner panel, which leaves ${most}`);
      }
      if (!P.truthy(this.wide(this.row(this.wall_rows[1]), design.door.width))) {
        throw new Error(`a door ${P.format(design.door.width, "g")} m wide does not fit between the corner panels of an end wall`);
      }
      [this.window_area, this.door_area] = [w.width * w.height, design.door.width * design.door.height];
      this.openings = this.windows + 1;
      this.opening_area = this.windows * this.window_area + this.door_area;
      [T, W, L] = [this.T, this.W, this.L];
      this.inside = (W - 2 * T) * (L - 2 * T);
      this.area_law = (W - T) * (L - T);
      this.height_side = this.H + 2 * STRIP - BOARDS;
      this.height_middle = this.height_side + this.rise;
      this.post_long = this.height_middle - 0.11;
      this.headroom = P.truthy(this.tied) ? this.height_side : this.height_middle - 0.1;
      this.volume = this.inside * (this.height_side + this.height_middle) / 2;
      this.gables = W * this.rise;
      this.wall_area = 2 * (W + L - 4 * T) * (this.H + 0.03) - this.opening_area + (this.rise > 0.1 ? this.gables : 0);
      this.joints = ({"wall": 2 * (this.side - 1 + this.end - 1) * this.H, "roof": L + (this.rows - 1) * W, "floor": L + (this.rows - 1) * W, "foot": this.perimeter - design.door.width, "head or corner": this.perimeter + 4 * this.H});
    }
    row(long) {
      let full, rest, out;
      full = floor(long / this.A + 1e-06);
      rest = long - full * this.A;
      out = P.range(full + 1).map((i) => i * this.A);
      if (rest > 0.005) {
        if (rest < NARROW) {
          out[out.length - 1] -= (this.A - rest) / 2;
        }
        out.push(long);
      }
      return out;
    }
    rod_joints(site = "inland") {
      return P.range(this.side + 1).filter((i) => P.has([0, this.side], i) || P.mod(i, this.every[site]) === 0);
    }
    stud_joints(site = "inland") {
      return P.range(this.rows + 1).filter((i) => P.has([0, this.rows], i) || this.every[site] === 1 || P.mod(i, 2) === 1);
    }
    wide(places, opening) {
      return P.range(1, P.len(places) - 2).filter((i) => places[i + 1] - places[i] > opening + 0.04);
    }
    _kinds() {
      let out, role, count, row, long, thick, places, widths, cut;
      out = [];
      for ([role, count, row, long, thick] of [["floor", 2, this.L, this.B, this.floor_T], ["roof", 2, this.L, this.slope, this.roof_T], ["wall", 2, this.wall_rows[0], this.H, this.T], ["wall", 2, this.wall_rows[1], this.H, this.T]]) {
        places = this.row(row);
        widths = P.range(P.len(places) - 1).map((i) => places[i + 1] - places[i]);
        cut = P.each(widths).filter((w) => w < this.A - 1e-06);
        out.push(({"role": role, "count": count * (P.len(widths) - P.len(cut)), "width": this.A, "long": long, "thick": thick, "cut": false}));
        if (P.truthy(cut)) {
          out.push(({"role": role, "count": count * P.len(cut), "width": cut.at(-1), "long": long, "thick": thick, "cut": true}));
        }
      }
      return out;
    }
    layout() {
      let out, more, side, end, late, early, wall, start, long, windows, joints, own, count, free, glazed, door, i;
      [out, more] = [[], Math.floor((this.windows + 1) / 2)];
      [side, end] = this.wall_rows;
      [late, early] = P.truthy(this.straight) ? [0.0, this.T] : [this.T, 0.0];
      for ([wall, start, long, windows] of [["right", 0.0, side, more], ["left", late, side, this.windows - more], ["near", early, end, 0], ["far", this.T, end, 0]]) {
        [joints, own] = [this.row(long), this.design.windows.width];
        [count, free] = [P.len(joints) - 1, this.wide(joints, own)];
        glazed = P.range(windows).map((i) => free[floor((i + 0.5) * P.len(free) / windows)]);
        door = wall === "far" ? this.wide(joints, this.design.door.width)[0] : -1;
        let end1;
        for (i = 0, end1 = count; i < end1; i += 1) {
          out.push(({"wall": wall, "start": start + joints[i], "width": joints[i + 1] - joints[i], "corner": P.has([0, count - 1], i), "opening": P.has(glazed, i) ? "window" : P.same(i, door) ? "door" : ""}));
        }
      }
      return out;
    }
    panel_materials(role, long, thick, wide) {
      let p, a, b, core, skin, f, out, rail, stop, skins, inner;
      [p, a, b] = [this.cores[role], wide, long];
      core = thick - 2 * this.skin;
      skin = this.skin * STEEL + PAINT;
      if (!P.truthy(this.pressed)) {
        f = CATALOG.finish;
        out = ({"line_panel": a * b * (2 * skin + core * p.core_density), "gaskets": 2 * (a + b) * 0.06});
        if (role === "wall") {
          return ({...out, "caps": 2 * a * f.cap_kg, "angles": 2 * a * f.angle_kg});
        }
        return ({...out, "angles": a * f.channel_kg, "rails": a * f.block * core * (f.block_density - p.core_density)});
      }
      [rail, stop] = [p.rail_width, p.skin_stop];
      skins = (a * b + (a - 2 * stop) * (b - 2 * stop)) * skin;
      inner = (a - 2 * rail) * (b - 2 * rail);
      return ({"skins": skins, "foam": inner * core * p.core_density, "rails": (a * b - inner) * core * p.rail_density + 2 * (a + b) * stop * 1.3, "locks": p.locks * 0.15, "gaskets": 2 * (a + b) * 2 * 0.06});
    }
    panel_kg(role = "wall") {
      let long, thick;
      [long, thick] = ({"wall": [this.H, this.T], "roof": [this.slope, this.roof_T], "floor": [this.B, this.floor_T]})[role];
      return P.sum(Object.values(this.panel_materials(role, long, thick, this.A)));
    }
    panel_load(role = "wall") {
      return this.panel_kg(role) / (this.A * ({"wall": this.H, "roof": this.slope, "floor": this.B})[role]);
    }
    window_panel_kg() {
      let w, cut;
      w = this.design.windows;
      cut = this.window_area * (2 * (this.skin * STEEL + PAINT) + (this.T - 2 * this.skin) * this.cores.wall.core_density);
      return this.panel_kg("wall") - cut + 0.75 * 2 * SECOND_SKIN * STEEL * 1.013 + 2 * (w.width + w.height) * FRAME_KG;
    }
    cover_kg() {
      return (this.W + 0.5) * (this.L + 0.5) * COVER_KG;
    }
    pieces_kg() {
      let out;
      out = ({"wall panel": this.panel_kg("wall"), "floor panel": this.panel_kg("floor"), "roof panel": this.panel_kg("roof"), "window panel, glass apart": this.window_panel_kg(), "window": this.window_area * GLAZING_KG, "door": DOOR_KG, "steel tube": this.S * this.beam.kg});
      if (P.truthy(this.railed)) {
        out["tube under an end wall"] = this.W * this.end_rail.kg + 3;
      }
      if (P.truthy(this.covered)) {
        out["roof cover, without its battens"] = this.cover_kg();
      }
      return out;
    }
    panel_total() {
      let out, k, material, kg;
      out = ({});
      for (k of P.each(this.kinds)) {
        for ([material, kg] of Object.entries(this.panel_materials(k.role, k.long, k.thick, P.truthy(this.pressed) ? this.A : k.width))) {
          out[material] = P.get(out, material, 0) + kg * k.count;
        }
      }
      return out;
    }
    parts() {
      let d, out, w, p, skin, frame, hole, core, own, metres;
      [d, out] = [this.design, []];
      [w, p, skin, frame] = [d.windows, this.cores.wall, this.skin * STEEL + PAINT, d.frame];
      hole = this.opening_area * 2 * skin;
      core = this.opening_area * (this.T - 2 * this.skin) * p.core_density;
      out.push(new Part("Panels", this.panels, this.panel_total()));
      out.push(new Part("less the openings in door and window panels", this.openings, P.truthy(this.pressed) ? ({"skins": -hole, "foam": -core}) : ({"line_panel": -hole - core}), true));
      out.push(new Part("Second skins and frames round the openings", this.openings, ({"second_skins": this.openings * 0.75 * 2 * SECOND_SKIN * STEEL * 1.013, "glass_fibre": this.openings * 2 * (w.width + w.height) * FRAME_KG}), true));
      if (this.rise > 0.1 && P.truthy(this.pinned)) {
        out.push(new Part("The end walls' panels follow the roof's slope", 0, ({"line_panel": this.gables * (2 * skin + this.T * p.core_density)})));
      } else if (this.rise > 0.1) {
        out.push(new Part("Triangles over the end walls", 4, ({"line_panel": this.gables * (2 * skin + this.T * p.core_density), "angles": 2 * this.W * 1.4})));
      }
      out.push(new Part("Steel tubes: base lines and middle beam", this.tubes, ({"steel": this.tube_metres * this.beam.kg + (this.tubes - this.lines) * 2.5})));
      if (P.truthy(this.posts)) {
        out.push(new Part("Posts", this.posts, ({"steel": this.posts * (this.post_long * this.post.kg + 4)})));
      }
      if (P.truthy(this.across)) {
        out.push(new Part("Ties across the eaves", this.across, ({"steel": this.across * (this.W * this.tie.kg + 2 * 1.2)})));
        out.push(new Part("Ridge hinge", ceil(this.L / this.A - 1e-06), ({"steel": this.L * 3.2})));
      }
      if (P.truthy(this.railed)) {
        out.push(new Part("Tubes under the end walls", 2, ({"steel": 2 * (this.W * this.end_rail.kg + 3)})));
      }
      if (!P.truthy(this.pressed)) {
        out.push(new Part("Channels along the outer sides of the end floor and roof panels", 8, ({"steel": 2 * (this.W + 2 * this.slope) * CATALOG.finish.channel_kg}), true));
      }
      own = CATALOG.finish;
      metres = 2 * this.perimeter + 4 * this.H;
      if (P.truthy(this.pressed)) {
        out.push(new Part("Glass-fibre strips at foot, head and corners", P.round(metres / this.B), ({"glass_fibre": metres * 1.5})));
      } else {
        out.push(new Part("Corner covers", 4, ({"steel": 4 * this.H * 1.2})));
        if (P.truthy(this.railed)) {
          out.push(new Part("The end walls' angles are taller", 0, ({"steel": 4 * this.wall_rows[1] * (own.end_angle_kg - own.angle_kg)})));
        }
      }
      if (P.truthy(this.pinned)) {
        out.push(new Part("Plates with pins over the rods, and pins on the base", this.ties, ({"steel": this.ties * own.plate_kg + 3 * (this.rows + 1) * own.pin_kg})));
        out.push(new Part("Corner plates in the panels", this.corner_plates + this.link_corners, ({"steel": this.corner_plates * own.corner_kg + this.link_corners * own.link_corner_kg}), true));
      } else {
        out.push(new Part("Eaves rail", P.round(this.perimeter / this.B), ({"steel": this.perimeter * 4.0})));
      }
      out.push(new Part("Upright rods", this.ties, ({"steel": this.ties * this.rod_kg()})));
      if (P.truthy(this.bolts)) {
        out.push(new Part("Bolts through floor and roof panels", this.bolts, ({"stainless": this.bolts * 0.16})));
      }
      if (P.truthy(this.links)) {
        out.push(new Part("Plates between the end walls' panels", this.links, ({"steel": this.links * own.link_kg})));
      }
      if (P.truthy(this.studs)) {
        out.push(new Part("Ridge studs with their plates", this.studs, ({"steel": this.studs * own.stud_plate_kg, "stainless": this.studs * own.stud_kg})));
      }
      if (P.truthy(d.end_walls.rods_inland)) {
        out.push(new Part("Diagonal rods in the end walls", 4, ({"steel": 4 * 3.5})));
      }
      if (P.truthy(this.covered)) {
        out.push(new Part("Roof cover with battens", 1, ({"cover": this.cover_kg(), "steel": this.perimeter * 0.5})));
      } else {
        out.push(new Part("Ridge cap and edge trims", ceil(this.L / 2.4 - 1e-06), ({"steel": this.L * (P.truthy(this.pinned) ? 2.6 : 4.7) + this.perimeter * 1.2})));
      }
      if (P.truthy(d.roof.extra_board)) {
        out.push(new Part("Foam board under the roof cover", ceil(this.W * this.L / 2.88), ({"board": this.W * this.L * d.roof.extra_board * FOAM_BOARD})));
      }
      if (P.truthy(this.pressed)) {
        out.push(new Part("Skirt and wedges", P.round(this.perimeter / this.B), ({"skins": this.perimeter * 0.25 * 5.6, "foam": 7})));
      }
      out.push(new Part("Loose floor boards", this.floor_panels, ({"plywood": this.inside * 7.8, "vinyl": this.inside * 2.6})));
      out.push(new Part("Windows, carried apart", this.windows, ({"glazing": this.windows * this.window_area * GLAZING_KG})));
      out.push(new Part("Door", 1, ({"glazing": DOOR_KG})));
      out.push(new Part("Service hatch in one floor panel", 1, ({"glass_fibre": 2.6, "foam": 0.8, "skins": 1.6}), true));
      if (P.truthy(d.services.riser_drains_itself)) {
        out.push(new Part("Valve that empties the water pipe", 1, ({"steel": 3})));
      }
      if (w.shade > 0) {
        out.push(new Part("Outside blinds", this.windows, ({"blinds": this.windows * 4.0 * this.blind()})));
      }
      if (P.truthy(d.fire.alarms) || P.truthy(d.fire.extinguishers)) {
        out.push(new Part("Smoke alarms and extinguishers", d.fire.alarms + d.fire.extinguishers, ({"fire": d.fire.alarms * 0.2 + d.fire.extinguishers * 5.5})));
      }
      return out;
    }
    rod_kg() {
      return this.design.frame.rod === "M10" ? 2.4 : (this.H + 0.5) * this.rod.kg + 0.7;
    }
    blind() {
      return this.design.windows.shade / 0.65;
    }
    kg() {
      return P.sum(P.each(this.parts()).map((p) => p.kg));
    }
    pieces() {
      return P.sum(P.each(this.parts()).filter((p) => !P.truthy(p.fitted)).map((p) => p.count)) + this.anchor_count();
    }
    anchor(site, line) {
      return this.design.anchors[this.design.anchors[site][line]];
    }
    anchor_count(site = "inland") {
      return 3 * this.stands + 4 * (this.design.anchors[site].at_corners - 1);
    }
    anchor_kg(site = "inland") {
      let middle;
      middle = this.stands;
      return middle * screw_kg(this.anchor(site, "middle")) + (this.anchor_count(site) - middle) * screw_kg(this.anchor(site, "edge"));
    }
    volume_packed() {
      let panels, gables;
      panels = P.sum(P.each(this.kinds).map((k) => k.count * (P.truthy(this.pressed) ? this.A : k.width) * k.long * (k.thick + 0.005)));
      gables = this.rise > 0.1 ? this.gables * this.T * 1.1 : 0;
      return panels + gables + this.tubes * this.S * 0.0105 + this.posts * 2.3 * 0.008 + this.across * this.W * 0.003 + this.inside * 0.016 + this.windows * this.window_area * 0.11 + this.door_area * 0.08 + this.perimeter * 3 * 0.13 * 0.02 + 0.4 + this.W * this.L * this.design.roof.extra_board;
    }
  }
  function screw_kg(a) {
    let shaft, helix;
    shaft = pi * (a.shaft - a.wall) * a.wall * a.length * STEEL;
    helix = pi / 4 * (a.helix ** 2 - a.shaft ** 2) * Math.max(0.006, a.helix / 50) * STEEL;
    return shaft + helix * P.get(a, "helices", 1) + 3.4;
  }
  return {STEEL, FOAM_BOARD, PAINT, STRIP, BOARDS, DRY, NARROW, FRAME_KG, SECOND_SKIN, GLAZING_KG, DOOR_KG, COVER_KG, TUBES, ON_SALE, FOAM_ON_SALE, WAYS, ANCHORS, named, tube, within, Part, Kit, screw_kg};
})();

M.stays_put = (() => {
  const hypot = Math.hypot;
  const pi = Math.PI;
  const sqrt = Math.sqrt;
  const {CATALOG} = M.catalog;
  const {SECOND_SKIN, STRIP} = M.kit;
  const {Reading} = M.reading;
  const G = 9.81;
  const [ON_WIND, ON_DEAD, ON_LIVE, HOLDING_DOWN] = [1.3, 1.2, 1.6, 0.9];
  const SAFETY = 1.25;
  const STEEL_TUBE = 325 / 1.1;
  const SCREW_TUBE = 235 / 1.1;
  const ZINC = 4e-05;
  const BOTH_SIDES = 1.3;
  const [INSIDE_SHUT, INSIDE_BROKEN] = [0.2, 0.65];
  const [TESTED_ROOF, TESTED_SPAN, TESTED_DEPTH] = [3.21, 2.26, 0.1245];
  const TESTED_RACKING = 2.817;
  const LOCK_KN = 1.1 / SAFETY;
  const [UNEVEN, UNEVEN_BOLT, UNEVEN_EDGE, UNEVEN_TIED, UNEVEN_LINK, UNEVEN_ROD, HINGE] = [1.3, 2.0, 1.75, 2.45, 1.36, 1.1, 1.1];
  const [UNEVEN_CUT, UNEVEN_CUT_FOOT] = [1.15, 1.08];
  const [UNEVEN_FAR, UNEVEN_PAIR] = [1.6, 1.05];
  const [AT_DOOR, BEAM_AT_DOOR] = [0.27, 1.25];
  const OVER_POSTS = 1.1;
  const GLASS_FIBRE = ({"thick": 0.005, "lip": 0.04, "young": 23000000.0, "bends": 240 / SAFETY / 1.25, "shears": 25 / SAFETY / 1.25});
  const BESIDE = 0.105;
  const PULLED = 2.6;
  const OVER_SCREW = 0.52;
  const GROWS = pi ** 2 / 18.6;
  const SLEEVE = 0.9;
  function gust_pressure(gust) {
    return 0.5 * 1.225 * gust * gust / 1000.0;
  }
  function bolt_in_skins(skin, diameter = 10.0) {
    let slender;
    slender = Math.max(1.8, Math.min(3.0, 4 - 0.1 * diameter / skin));
    return 2 * slender * diameter * skin * 330 * 0.6 / 1000.0;
  }
  function strength_of(core) {
    let density, stiffer;
    if (core.made !== "press") {
      return ({"skin": core.wrinkle / SAFETY, "core": core.core_shear / SAFETY, "shear": core.core_shear_modulus, "crush": core.core_crush / SAFETY, "weeks": core.weeks, "creep": core.creep});
    }
    density = core.core_density;
    if (!(38 <= density && density <= 60)) {
      throw new Error("panel.core_density: the strength formulas hold from 38 to 60 kg/m3");
    }
    stiffer = (density / 42) ** 1.9;
    return ({"skin": 0.5 * (210000000000.0 * 4000000.0 * 3000000.0) ** (1 / 3) / 1000000.0 * stiffer ** (2 / 3) / SAFETY, "core": 80 * (density / 42) ** 1.27 / SAFETY, "shear": 3.0 * stiffer, "crush": 105 * stiffer / SAFETY, "weeks": core.weeks, "creep": core.creep});
  }
  class Strength {
    constructor(kit, world) {
      let joints, own, t, lip, deep;
      [this.k, this.loads] = [kit, world.loads];
      this.foam = Object.fromEntries(Object.entries(kit.cores).map(([role, core]) => [role, strength_of(core)]));
      this.steel = kit.skin - ZINC;
      [this.depth, this.roof_depth, this.floor_depth] = [kit.T - kit.skin, kit.roof_T - kit.skin, kit.floor_T - kit.skin];
      this.panel_load = kit.panel_load("wall") * G / 1000.0;
      this.roof_load = kit.panel_load("roof") * G / 1000.0 + 0.03 + kit.design.roof.extra_board * 40 * G / 1000.0;
      this.floor_load = kit.panel_load("floor") * G / 1000.0 + 0.1;
      this.roof_span = kit.B - (P.truthy(kit.pressed) ? kit.T : 0.04);
      joints = kit.row(kit.wall_rows[1]);
      this.cut = P.and(P.any(P.range(kit.end).map((i) => joints[i + 1] - joints[i] < kit.A - 1e-06)), () => kit.railed);
      this.end_wall = (P.truthy(kit.railed) ? P.sum(P.range(kit.end).map((i) => (joints[i + 1] - joints[i]) ** 2)) / kit.A : kit.wall_rows[1]) - kit.A;
      own = CATALOG.finish;
      this.rivets = own.rivets * own.rivet_kn;
      [t, lip, deep] = [own.channel_steel, 0.04, kit.roof_T];
      this.edge = (t * deep ** 3 / 12 + 2 * lip * t * (deep / 2) ** 2) / (deep / 2) * 250000.0 / 1.1;
      this.edge_area = (deep + 2 * lip) * t;
      this.beside_door = kit.A - kit.design.door.width;
      this.jamb = this.beside_door * (this.steel + SECOND_SKIN) * 1000.0 * this.foam.wall.skin;
    }
    skin_share(role, load, span, depth) {
      return load * span ** 2 / 8 / (this.steel * depth) / 1000.0 / this.foam[role].skin;
    }
    core_share(role, load, span, depth) {
      return load * span / 2 / depth / this.foam[role].core;
    }
    wind(gust, site, broken) {
      let k, A, B, H, S, plain, Q, inside, out, span, beside, t, lip, deep, sheet, frame, helped, at_door, zone, corner_edge, middle, lee, near, lift_edge, lift_middle, every, tie, post, push, end_lift, by_rods, turning, weight, anchors, at_corner, under;
      [k, A, B, H, S] = [this.k, this.k.A, this.k.B, this.k.H, this.k.S];
      plain = gust_pressure(gust);
      Q = plain * ON_WIND;
      inside = P.truthy(broken) ? INSIDE_BROKEN : INSIDE_SHUT;
      out = ({});
      span = H - 0.03;
      out["Wall panel at a corner: skin"] = this.skin_share("wall", (1.2 + inside) * Q, span, this.depth);
      out["Wall panel at a corner: foam"] = this.core_share("wall", (1.2 + inside) * Q, span, this.depth);
      beside = A - k.design.windows.width;
      out["Panel strips beside a window: skin"] = 1.05 * Math.max(1.1, 0.8 + inside) * Q * A * span ** 2 / 8 / (beside * (this.steel + 0.001) * this.depth) / 1000.0 / this.foam.wall.skin;
      [t, lip, deep] = [GLASS_FIBRE.thick, GLASS_FIBRE.lip, k.T];
      sheet = this.beside_door * (this.steel + SECOND_SKIN) * this.depth;
      frame = 2 * GLASS_FIBRE.young * (t * deep ** 3 / 12 + 2 * lip * t * (deep / 2) ** 2);
      helped = 210000000.0 * sheet * this.depth / 2 / (210000000.0 * sheet * this.depth / 2 + frame);
      at_door = 1.05 * (0.8 + inside) * Q * A * span ** 2 / 8 * helped / sheet / 1000.0 / this.foam.wall.skin;
      zone = Math.min(k.L, 6.0);
      [corner_edge, ] = this.roof_lines(1.8, 0.7, inside, zone / 10);
      [, middle] = this.roof_lines(1.2, 0.7, inside, zone / 10);
      lee = Math.max(0, zone / 2 - B);
      near = lee - lee * lee / (2 * B);
      middle += (0.7 + inside) * near + (0.2 + inside) * (B / 2 - near);
      lift_edge = corner_edge * Q - HOLDING_DOWN * this.roof_load * B / 2;
      lift_middle = middle * Q - HOLDING_DOWN * (this.roof_load * B + (P.truthy(k.tied) ? 0 : 0.1));
      if (P.truthy(k.tied)) {
        lift_edge += lift_middle / 2;
      }
      [every, tie] = [k.every[site], lift_edge * A];
      post = P.truthy(k.tied) ? 0 : lift_middle * S;
      push = BOTH_SIDES * plain * (H / 2 + STRIP + k.roof_T + k.rise / 2) * k.L / 2;
      end_lift = Math.max(0, ((1.2 + inside) * Q - HOLDING_DOWN * this.roof_load) * A * A / 2);
      Object.assign(out, this.sideways(push, push * ON_WIND, k.design.end_walls["rods_" + site], k.design.end_walls["plates_" + site], end_lift, (1.2 + inside) * Q * H / 2, every));
      by_rods = "End walls, held square by their rods";
      if (every > 1 && P.has(out, by_rods)) {
        out[by_rods] += UNEVEN_ROD * Math.max(0, tie) / 2 / k.rod.strength;
      }
      out["Panel strips beside the door: skin"] = at_door + P.get(out, "Panel strips beside the door: skin", 0);
      turning = push * ON_WIND * (H + 0.3) / (k.W - k.T);
      weight = HOLDING_DOWN * (this.panel_load * H * (A + B) + this.floor_load * A * A + 0.1 * A);
      [anchors, at_corner] = [k.design.anchors, k.design.anchors[site].at_corners];
      out["Tie rod " + k.design.frame.rod] = tie * every / k.rod.strength;
      if (P.truthy(k.pinned)) {
        out["Steel edge of the roof, between two rods"] = Math.max(0, lift_edge) * A * A / (every === 1 ? 8 : 2) / this.edge;
        out["Rivets of the roof's steel edge"] = Math.max(0, lift_edge) / (2 * this.rivets);
        if (!P.truthy(k.tied)) {
          out["Ridge studs"] = Math.max(0, lift_middle) * A * every / CATALOG.finish.stud_kn;
        }
      }
      if (P.truthy(k.tied)) {
        out["Ties across the eaves, pressed"] = Math.max(0, lift_middle / 2 * B / k.rise * A) / this.tie_buckles();
      }
      out["Corner anchors, pulled"] = UNEVEN_ROD * (tie + turning - weight) / at_corner / (anchors[anchors[site].edge].pull_test / SAFETY);
      under = OVER_POSTS * post + (0.3 - inside) * Q * S * B - HOLDING_DOWN * (this.floor_load + 0.04) * S * B;
      out["Middle anchors, pulled"] = under / (anchors[anchors[site].middle].pull_test / SAFETY);
      out["Anchors, pushed sideways"] = this.anchors_bent(this.side(Q), site);
      return out;
    }
    side(Q) {
      let k;
      k = this.k;
      return BOTH_SIDES * Q * k.L * (k.design.house.clearance + 0.1 + k.floor_T + k.roof_T + k.height_side + (k.rise > 0.1 ? k.rise / 2 : 0));
    }
    sideways(plain, factored, diagonals, plates = 0, lift = 0, out_there = 0, every = 1) {
      let k, flow, out, pin, linked, pull;
      k = this.k;
      flow = factored / k.W;
      out = ({});
      if (P.truthy(k.pressed)) {
        out["Cam locks along the roof's seams"] = UNEVEN * flow * (1 - 2 * k.A / k.L) * k.slope / (k.panel.locks / 3 * LOCK_KN);
      }
      if (P.truthy(k.pinned)) {
        out["Rivets at the walls' heads and feet"] = (P.truthy(k.tied) ? UNEVEN_TIED : UNEVEN_EDGE) * hypot(factored / this.end_wall, out_there) * (every > 1 ? UNEVEN_FAR : 1) / this.rivets;
        pin = UNEVEN * (every > 1 ? UNEVEN_PAIR : P.truthy(this.cut) ? UNEVEN_CUT : 1) * every * hypot(flow * (1 - 2 * k.A / k.L) * k.B / 2, flow * k.A / 2);
        out["Pins at the roof panels' corners"] = pin / CATALOG.finish.corner_kn;
        out["Roof panel in a storm: skin"] = pin / (2 * this.steel * 1000.0 * BESIDE * this.foam.roof.skin);
        out["Steel edge of the roof, pulled by its pins"] = PULLED * pin / every * (k.roof_T / 2 / this.edge + 1.1 / 250000.0 / this.edge_area);
      } else {
        out["Roof bolts M10, sideways"] = UNEVEN_BOLT * hypot(flow * k.B / 2, flow * k.A / 2) / Math.min(58 * 0.6 * 700 / SAFETY / 1000.0, bolt_in_skins(this.steel * 1000.0));
      }
      if (P.truthy(diagonals)) {
        out["Diagonal rods M10 in the end walls"] = factored * hypot(3 * k.A, k.H) / (3 * k.A) / (58 * 0.9 * 800 / SAFETY / 1000.0);
      } else if (k.design.end_walls.squared_by === "rods") {
        linked = factored * k.H / this.end_wall * (P.truthy(plates) ? 0.45 : 0);
        pull = factored * k.H / this.end_wall * (P.truthy(this.cut) ? UNEVEN_CUT_FOOT : 1) - linked;
        if (P.truthy(plates)) {
          out["Pins between the end walls' panels"] = UNEVEN_LINK * linked / CATALOG.finish.link_kn;
        }
        out["End walls, held square by their rods"] = UNEVEN_ROD * (pull + lift) / k.rod.strength;
        out["Tubes under the end walls"] = (pull + lift) * LEVER / (k.end_rail.modulus * 0.001 * STEEL_TUBE);
        out["End wall panel's foot, pressed at a corner"] = (pull + SNUG / 2) / (this.steel * 1000.0 * PRESSED * this.foam.wall.skin);
        out["Panel strips beside the door: skin"] = AT_DOOR * pull / this.jamb;
      } else {
        out["End walls, held square by their panels"] = plain / this.end_wall / TESTED_RACKING;
      }
      return out;
    }
    tie_buckles() {
      return pi ** 2 * 205000000.0 * this.k.tie.inertia * 1e-08 / (this.k.W - 2 * this.k.T) ** 2 / 1.1;
    }
    roof_lines(edge_suction, suction, inside, edge) {
      let B, wall_edge, beam_edge;
      B = this.k.B;
      wall_edge = edge - edge ** 2 / (2 * B);
      beam_edge = edge - wall_edge;
      return [(edge_suction + inside) * wall_edge + (suction + inside) * (B / 2 - wall_edge), (edge_suction + inside) * beam_edge + (suction + inside) * (B / 2 - beam_edge)];
    }
    anchors_bent(push, site) {
      let k, stiff, edge, middle, whole;
      [k, stiff] = [this.k, (a) => a.shaft ** 4 - (a.shaft - 2 * a.wall) ** 4];
      [edge, middle] = [k.anchor(site, "edge"), k.anchor(site, "middle")];
      whole = (k.anchor_count(site) - k.stands) * stiff(edge) + k.stands * stiff(middle);
      return P.max([edge, middle].map((a) => this.anchor_bending(push * stiff(a) / whole, a)));
    }
    anchor_bending(push, a) {
      let d, inner, clay, moment;
      [d, inner] = [a.shaft, a.shaft - 2 * a.wall];
      clay = clay_for_pull(a, a.pull_test);
      moment = push * (this.k.design.house.clearance + 1.5 * d + 0.5 * push / (9 * clay * d));
      return moment / (pi / 32 * (d ** 4 - inner ** 4) / d * SCREW_TUBE * 1000.0);
    }
    snow(snow) {
      let k, B, S, load, out, on_wall, foot, thrust, more, end, line;
      [k, B, S] = [this.k, this.k.B, this.k.S];
      load = ON_DEAD * this.roof_load + ON_LIVE * snow;
      out = ({"Roof panel: skin": this.skin_share("roof", load, this.roof_span, this.roof_depth), "Roof panel: foam, for weeks": this.core_share("roof", load, this.roof_span, this.roof_depth) / this.foam.roof.weeks});
      if (!P.truthy(k.pressed)) {
        on_wall = load * (P.truthy(k.tied) ? B : B / 2);
        foot = on_wall + ON_DEAD * this.panel_load * k.H;
        out["Steel edge of the floor, under a wall"] = (foot + SNUG) / this.web(k.floor_T);
        out["Steel edge of the roof, on a wall"] = (GROWS * on_wall + SNUG) / this.web(k.roof_T);
        out["Long wall over the last ground screw"] = (foot * S / 2 + SNUG) / (this.steel * 1000.0 * OVER_SCREW * this.foam.wall.skin);
      }
      if (P.truthy(k.tied)) {
        thrust = load * B * B / 2 / k.rise;
        more = this.bulge(thrust);
        out["Roof panel: skin"] = out["Roof panel: skin"] * more + thrust / (2 * this.steel) / 1000.0 / this.foam.roof.skin;
        out["Roof panel: foam, for weeks"] *= more * HINGE;
        if (P.truthy(k.pinned)) {
          out["Pins that hand the thrust to the ties"] = UNEVEN * thrust * k.A / (2 * CATALOG.finish.lip_backed_kn);
        }
        out["Ties across the eaves, pulled"] = thrust * k.A / (k.tie.area * 0.0001 * STEEL_TUBE * 1000.0);
        out["Rivets that hand the thrust to the ties"] = thrust / (2 * this.rivets);
        out["Wall panel, pressed by the roof"] = (load * B + ON_DEAD * this.panel_load * k.H) / (2 * this.steel * 1000.0) / this.foam.wall.skin;
        return out;
      }
      if (!P.truthy(k.pressed) && !P.truthy(k.design.frame.end_posts)) {
        end = (load * B + ON_DEAD * 0.1) * S / 2;
        out["End wall under the middle beam's end"] = end / (this.steel * 1000.0 * 2 * PRESSED * this.foam.wall.skin);
        out["Strip beside the door, under the middle beam's end"] = BEAM_AT_DOOR * end / 2 / this.jamb;
      }
      if (P.truthy(k.pressed)) {
        out["Roof panel, against a tested one"] = (this.roof_load + snow) / (TESTED_ROOF * TESTED_SPAN / this.roof_span * this.roof_depth / TESTED_DEPTH);
      }
      line = load * B + ON_DEAD * 0.1;
      out["Middle beam"] = line * S * S / 8 / k.beam.modulus * 1000.0 / STEEL_TUBE;
      out["Middle post"] = OVER_POSTS * line * S / this.post_holds();
      return out;
    }
    bulge(thrust) {
      let foam, d, slides, holds;
      [foam, d] = [this.foam.roof, this.roof_depth];
      slides = foam.shear * 1000.0 * d / (1 + foam.creep);
      holds = 1 / (this.k.slope ** 2 / (pi ** 2 * 210000000.0 * this.steel * d ** 2 / 2) + 1 / slides);
      return 1 / (1 - Math.min(0.95, thrust / holds));
    }
    web(deep) {
      let t;
      t = CATALOG.finish.channel_steel;
      return pi ** 2 * 205000000.0 / (12 * 0.91) * (t / deep) ** 2 * t / 1.1;
    }
    post_holds() {
      let k, slender, phi;
      k = this.k;
      slender = k.post_long / sqrt(k.post.inertia / k.post.area) * 100 / pi * sqrt(325 / 205000.0);
      phi = 0.5 * (1 + 0.49 * (slender - 0.2) + slender ** 2);
      return Math.min(1, 1 / (phi + sqrt(phi ** 2 - slender ** 2))) * k.post.area * 0.0001 * STEEL_TUBE * 1000.0;
    }
    floor(people) {
      let k, B, S, load;
      [k, B, S] = [this.k, this.k.B, this.k.S];
      load = ON_DEAD * (this.floor_load + this.loads.fittings) + ON_LIVE * people;
      return ({"Floor panel: skin": this.skin_share("floor", load, B - 0.1, this.floor_depth), "Floor panel: foam": this.core_share("floor", load, B - 0.03, this.floor_depth), "Middle base tube": load * B * S * S / 8 / k.beam.modulus * 1000.0 / STEEL_TUBE});
    }
    quake(share_of_weight) {
      let k, fittings, total, low, upper, out;
      k = this.k;
      fittings = this.loads.fittings * k.inside;
      total = share_of_weight * (k.kg() * G / 1000.0 + fittings);
      low = k.floor_panels * k.panel_kg("floor") + k.tube_metres * 0.75 * k.beam.kg + k.inside * 10.4 + k.wall_panels * k.panel_kg("wall") / 2;
      upper = share_of_weight * (k.kg() - low) * G / 1000.0 / 2;
      out = this.sideways(upper, upper, k.design.end_walls.rods_inland, k.design.end_walls.plates_inland, 0, 0, k.every.inland);
      out["Anchors, pushed sideways"] = this.anchors_bent(total, "inland");
      return out;
    }
    anchor_pushes(snow) {
      let k, B, S, roof, floor, beam, wall;
      [k, B, S] = [this.k, this.k.B, this.k.S];
      roof = ON_DEAD * this.roof_load + ON_LIVE * snow;
      floor = ON_DEAD * (this.floor_load + this.loads.fittings) + 0.5 * this.loads.people;
      [beam, wall] = P.truthy(k.tied) ? [0, roof * B] : [roof * B + ON_DEAD * 0.1, roof * B / 2];
      return ({"middle": beam * S + floor * S * B + 0.3, "edge": (wall + floor * B / 2 + ON_DEAD * (this.panel_load * k.H + 0.1)) * S + 0.3});
    }
    softest_clay(snow, site = "inland") {
      let out, line, push, a;
      out = ({});
      for ([line, push] of Object.entries(this.anchor_pushes(snow))) {
        a = this.k.anchor(site, line);
        out[`${line} anchors, pulled to ${P.format(a.pull_test, "g")} kN in the test`] = clay_for_pull(a, a.pull_test);
        out[`${line} anchors, pressed with ${P.format(push, ".0f")} kN by the snow`] = push / (grip(a) + 9 * pi / 4 * (a.helix ** 2 + (P.get(a, "helices", 1) - 1) * (a.helix ** 2 - a.shaft ** 2)));
      }
      return out;
    }
    loose() {
      let k, weight, tall, side, up, rubbing, speed;
      k = this.k;
      weight = k.kg() * G / 1000.0;
      tall = k.floor_T + k.roof_T + k.height_side + k.rise / 2;
      [side, up] = [BOTH_SIDES * k.L * tall, (0.7 + INSIDE_SHUT) * k.L * k.W];
      rubbing = 0.4;
      speed = (q) => sqrt(q * 2000.0 / 1.225);
      return ({"slides": speed(rubbing * weight / (side + rubbing * up)), "tips over": speed(weight * k.W / 2 / (side * (k.design.house.clearance + tall / 2) + up * k.W / 2)), "lifts off": speed(weight / up)});
    }
    sag(snow) {
      let load, span, d, foam;
      [load, span, d, foam] = [this.roof_load + snow, this.roof_span, this.roof_depth, this.foam.roof];
      return (5 * load * span ** 4 / (384 * 210000000.0 * this.steel * d ** 2 / 2) + (load + this.roof_load * 3 + snow * foam.creep) * span ** 2 / 8 / (foam.shear * 1000.0 * d)) * 1000.0;
    }
    fall_left(snow) {
      let load, span, d, bends, slides;
      [load, span, d] = [this.roof_load + snow, this.roof_span, this.roof_depth];
      bends = 210000000.0 * this.steel * d ** 2 / 2;
      slides = this.foam.roof.shear * 1000.0 * d;
      return this.k.fall - load * span ** 3 / 24 / bends - (this.roof_load * 3 + snow * this.foam.roof.creep + load) * span / 2 / slides;
    }
  }
  const SNUG = 3.0;
  const LEVER = 0.2;
  const PRESSED = 0.27;
  function grip(a) {
    return pi * a.shaft * (a.length - SLEEVE);
  }
  function clay_for_pull(a, pull) {
    return pull / (grip(a) + 9 * pi / 4 * (a.helix ** 2 - a.shaft ** 2) * P.get(a, "helices", 1));
  }
  function highest(shares, top) {
    let low, high, mid;
    [low, high] = [0.0, top];
    for (let i1 = 0, end1 = 40; i1 < end1; i1 += 1) {
      mid = (low + high) / 2;
      if (P.max(Object.values(shares(mid))) <= 1) {
        low = mid;
      } else {
        high = mid;
      }
    }
    return low;
  }
  function read(kit, world) {
    let s, goal, out, site, at, whole, broken, both, limit, quake, clay;
    [s, goal] = [new Strength(kit, world), world.goal];
    out = ({});
    for (site of ["inland", "coast"]) {
      at = goal["gust_" + site];
      [whole, broken] = [s.wind(at, site, false), s.wind(at, site, true)];
      both = Object.fromEntries(P.each(broken).map((name) => [name, Math.max(whole[name], broken[name])]));
      limit = highest((gust) => ({"whole": P.max(Object.values(s.wind(gust, site, false))), "broken": P.max(Object.values(s.wind(gust, site, true)))}), 120);
      out["gust_" + site] = new Reading(limit, undefined, undefined, ({[`share of strength used at ${P.format(at, "g")} m/s, window broken`]: both}));
    }
    out.snow = new Reading(highest((load) => s.snow(load), 20), undefined, "parts above ground; the anchors are in soft_ground", ({[`share of strength used at ${P.format(goal.snow, ".1f")} kPa`]: s.snow(goal.snow)}));
    out.floor_load = new Reading(highest((load) => s.floor(load), 20), undefined, undefined, ({[`share of strength used at ${P.format(goal.floor_load, ".1f")} kPa`]: s.floor(goal.floor_load)}));
    quake = s.quake(world.loads.quake);
    out.quake = new Reading(P.max(Object.values(quake)), undefined, undefined, ({"share of strength used": quake}));
    clay = s.softest_clay(world.loads.snow);
    out.soft_ground = new Reading(P.max(Object.values(clay)), undefined, undefined, ({"clay strength needed, kPa": clay}));
    out.left_behind = new Reading(P.truthy(kit.design.anchors.leaves_nothing) ? 0 : 1, undefined, "by design: every anchor is unscrewed");
    return out;
  }
  return {G, ON_WIND, ON_DEAD, ON_LIVE, HOLDING_DOWN, SAFETY, STEEL_TUBE, SCREW_TUBE, ZINC, BOTH_SIDES, INSIDE_SHUT, INSIDE_BROKEN, TESTED_ROOF, TESTED_SPAN, TESTED_DEPTH, TESTED_RACKING, LOCK_KN, UNEVEN, UNEVEN_BOLT, UNEVEN_EDGE, UNEVEN_TIED, UNEVEN_LINK, UNEVEN_ROD, HINGE, UNEVEN_CUT, UNEVEN_CUT_FOOT, UNEVEN_FAR, UNEVEN_PAIR, AT_DOOR, BEAM_AT_DOOR, OVER_POSTS, GLASS_FIBRE, BESIDE, PULLED, OVER_SCREW, GROWS, SLEEVE, gust_pressure, bolt_in_skins, strength_of, Strength, SNUG, LEVER, PRESSED, grip, clay_for_pull, highest, read};
})();

M.weather = (() => {
  const asin = Math.asin;
  const cos = Math.cos;
  const exp = Math.exp;
  const pi = Math.PI;
  const radians = P.radians;
  const sin = Math.sin;
  const {CATALOG} = M.catalog;
  const {AIR, BOARD, PLYWOOD, STAINLESS, VINYL, joint} = M.joints;
  const {Reading} = M.reading;
  function layers(kit, role) {
    let thick, extra;
    thick = ({"wall": kit.T, "roof": kit.roof_T, "floor": kit.floor_T})[role];
    extra = ({"wall": 0, "roof": kit.design.roof.extra_board / BOARD, "floor": 0.012 / PLYWOOD + 0.002 / VINYL})[role];
    return ({"air": ({"wall": 0.13, "roof": 0.1, "floor": 0.17})[role] + 0.04, "foam": (thick - 2 * kit.skin) / kit.cores[role].core_conductivity, "extra": extra});
  }
  function u_values(kit) {
    return Object.fromEntries(["wall", "roof", "floor"].map((role) => [role, 1 / P.sum(Object.values(layers(kit, role)))]));
  }
  function joints(kit) {
    let T, R, F, p, wall, roof, floor;
    [T, R, F, p] = [kit.T, kit.roof_T, kit.floor_T, kit.cores.wall];
    [wall, roof, floor] = ["wall", "roof", "floor"].map((role) => kit.cores[role].core_conductivity);
    return ({"wall": joint(p, "wall", T, wall), "roof": joint(p, "roof", R, roof), "floor": joint(p, "floor", F, floor), "foot": joint(p, "foot", (T + F) / 2, (wall + floor) / 2), "head or corner": joint(p, "head or corner", (T + R) / 2, (wall + roof) / 2)});
  }
  function blocks(kit, u) {
    let own, out, role, parts, foam;
    if (P.truthy(kit.pressed)) {
      return 0.0;
    }
    [own, out] = [CATALOG.finish, 0.0];
    for (role of ["roof", "floor"]) {
      parts = layers(kit, role);
      foam = parts.foam * kit.cores[role].core_conductivity / own.block_conductivity;
      out += 2 * own.block * kit.L * (1 / (parts.air + foam + parts.extra) - u[role]);
    }
    return out;
  }
  function heat_loss(kit) {
    let d, u, j, frames, steep;
    [d, u, j] = [kit.design, u_values(kit), joints(kit)];
    frames = kit.windows * 2 * (d.windows.width + d.windows.height) + 2 * (d.door.width + d.door.height);
    steep = kit.slope / kit.B;
    return ({"walls": kit.wall_area * u.wall, "roof": kit.inside * steep * u.roof, "floor": kit.inside * u.floor, "windows and door": kit.windows * kit.window_area * d.windows.u + kit.door_area * d.door.u, "joints": P.sum(Object.entries(kit.joints).map(([name, metres]) => j[name].loss * metres)) + frames * 0.03 + blocks(kit, u) + (kit.bolts * 5.8e-05 / kit.T + kit.studs * 8.43e-05 / kit.roof_T) * STAINLESS});
  }
  function night(loss, volume, fan, recovery, world) {
    let w, degrees, air;
    w = world.winter;
    degrees = w.inside - w.outside;
    air = ({"fresh air": fan * AIR * (1 - recovery), "leaks": w.leaks * volume * AIR});
    return Object.fromEntries(Object.entries(({...loss, ...air})).map(([name, v]) => [name, v * degrees / 1000.0]));
  }
  function year(kit, world) {
    let e, serve, loss, heat;
    [e, serve] = [CATALOG.energy, kit.design.services];
    loss = P.sum(Object.values(heat_loss(kit))) + (serve.fan * (1 - serve.heat_recovery) + world.winter.leaks * kit.volume) * AIR;
    heat = loss * 24 * e.degree_days / 1000.0;
    return ({"loss": loss, "heat": heat, "won": heat / e.season * e.price_kwh, "won_heater": heat * e.price_kwh});
  }
  function sun_taken_in(colour) {
    let light, start, weight, v;
    if (P.len(colour) !== 7 || colour[0] !== "#") {
      throw new Error(`${colour} is no colour: write it as #rrggbb, for example #f6f7f7`);
    }
    light = 0.0;
    for ([start, weight] of [[1, 0.2126], [3, 0.7152], [5, 0.0722]]) {
      v = P.hex(colour.slice(start, start + 2), 16) / 255;
      light += weight * (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
    }
    return 0.95 - 0.7 * light;
  }
  function sun_on(hour, summer) {
    let tilt, turn, north, height, south, west;
    tilt = radians(23.45 * sin(2 * pi * (284 + summer.day) / 365));
    [turn, north] = [radians(15 * (hour - 12)), radians(summer.latitude)];
    height = asin(sin(north) * sin(tilt) + cos(north) * cos(tilt) * cos(turn));
    if (height <= 0.02) {
      return [0.0, [0.0, 0.0], 0.0];
    }
    south = sin(north) * cos(tilt) * cos(turn) - cos(north) * sin(tilt);
    west = cos(tilt) * sin(turn);
    return [height, [south, west], 1085 * exp(-0.207 / sin(height))];
  }
  function on_wall(hour, facing, summer) {
    let height, south, west, beam, square;
    [height, [south, west], beam] = sun_on(hour, summer);
    square = south * cos(radians(facing)) + west * sin(radians(facing));
    return beam * (Math.max(0.0, square) + 0.136 * 0.5 + 0.2 * 0.5 * (0.136 + sin(height)));
  }
  const KNOWN = ({});
  function july(summer) {
    let key, hours, mean, swing, turned, half, hour, height, beam;
    key = Object.values(summer).map((v) => `${P.format(v, "g")}`).join(" ");
    if (!P.has(KNOWN, key)) {
      hours = [];
      [mean, swing] = [(summer.hottest + summer.coolest) / 2, (summer.hottest - summer.coolest) / 2];
      let end1;
      for (turned = 0, end1 = 360; turned < end1; turned += 45) {
        let end2;
        for (half = 10, end2 = 41; half < end2; half += 1) {
          hour = half / 2;
          [height, , beam] = sun_on(hour, summer);
          hours.push([mean + swing * cos(2 * pi * (hour - 15) / 24), beam * (sin(height) + 0.136), P.range(4).map((side) => on_wall(hour, turned + 90 * side, summer))]);
        }
      }
      KNOWN[key] = hours;
    }
    return KNOWN[key];
  }
  function hot_day(shell, world) {
    let s, u, sun, walls, glass, inside, leaks, air, damp, people, wall_u, roof_u, wall_sun, roof_sun, warmed, most, at, hour, out, on_roof, on_sides, warm, total, side;
    [s, u, sun] = [world.summer, shell.u, shell.sun];
    [walls, glass] = [shell.walls, shell.glass];
    [inside, leaks] = [s.inside, world.winter.leaks * shell.volume];
    air = shell.fan * (1 - shell.recovery) + leaks;
    damp = (shell.fan + leaks) * 1.15 / 3600 * 2450000.0 * (s.damp_outside - s.damp_inside);
    people = s.people * s.heat_a_person + s.appliances;
    [wall_u, roof_u, wall_sun, roof_sun] = [u.wall, shell.roof * u.roof, sun.wall / 17, sun.roof / 17];
    warmed = shell.floor * u.floor + P.sum(glass) * u.window + air * AIR;
    [most, at] = [-1.0, null];
    for (hour of P.each(july(s))) {
      [out, on_roof, on_sides] = hour;
      warm = out - inside;
      total = warmed * Math.max(0.0, warm) + roof_u * Math.max(0.0, warm + roof_sun * on_roof - 4);
      let end3;
      for (side = 0, end3 = 4; side < end3; side += 1) {
        total += glass[side] * sun.glass * on_sides[side] + walls[side] * wall_u * Math.max(0.0, warm + wall_sun * on_sides[side]);
      }
      if (total > most) {
        [most, at] = [total, hour];
      }
    }
    [out, on_roof, on_sides] = at;
    warm = Math.max(0.0, out - inside);
    return ({"sun through glass": P.sum(P.range(4).map((side) => glass[side] * sun.glass * on_sides[side])), "walls": P.sum(P.range(4).map((side) => walls[side] * wall_u * Math.max(0.0, out - inside + wall_sun * on_sides[side]))), "roof": roof_u * Math.max(0.0, out - inside + roof_sun * on_roof - 4), "floor": shell.floor * u.floor * warm, "warmth through glass": P.sum(glass) * u.window * warm, "fresh air and leaks": air * AIR * warm + damp, "people and appliances": people});
  }
  function kit_shell(kit) {
    let d, w, more, glass, gable, walls;
    [d, w] = [kit.design, kit.design.windows];
    more = Math.floor((kit.windows + 1) / 2);
    glass = [more * kit.window_area, 0.0, (kit.windows - more) * kit.window_area, 0.0];
    gable = kit.rise > 0.1 ? kit.gables / 2 : 0;
    walls = [kit.L * kit.H - glass[0], kit.W * kit.H + gable - kit.door_area, kit.L * kit.H - glass[2], kit.W * kit.H + gable];
    return ({"walls": walls, "glass": glass, "roof": kit.inside * kit.slope / kit.B, "floor": kit.inside, "volume": kit.volume, "u": ({...u_values(kit), "window": w.u}), "sun": ({"wall": sun_taken_in(d.look.wall), "roof": sun_taken_in(d.look.roof), "glass": w.sun * (1 - w.shade)}), "fan": d.services.fan, "recovery": d.services.heat_recovery});
  }
  function read(kit, world) {
    let u, w, out, kw, hot, corners;
    [u, w] = [u_values(kit), world.winter];
    out = Object.fromEntries(Object.entries(u).map(([part, v]) => [`u_${part}`, new Reading(v)]));
    kw = night(heat_loss(kit), kit.volume, kit.design.services.fan, kit.design.services.heat_recovery, world);
    out.cold_night = new Reading(P.sum(Object.values(kw)), undefined, undefined, ({"kW": kw}));
    hot = hot_day(kit_shell(kit), world);
    out.hot_day = new Reading(P.sum(Object.values(hot)) / 1000.0, undefined, undefined, ({"kW at the worst hour": Object.fromEntries(Object.entries(hot).map(([k, v]) => [k, v / 1000.0]))}));
    corners = Object.fromEntries(Object.entries(joints(kit)).map(([name, j]) => [name, w.outside + (w.inside - w.outside) * j.coldest]));
    out.coldest_corner = new Reading(P.min(Object.values(corners)), undefined, "panel joints only, not the window frames", ({"°C behind furniture": corners}));
    out.airtight = new Reading(null, "claimed", "no test yet");
    out.rain = new Reading(null, "claimed", "no test yet");
    return out;
  }
  return {layers, u_values, joints, blocks, heat_loss, night, year, sun_taken_in, sun_on, on_wall, KNOWN, july, hot_day, kit_shell, read};
})();

M.services = (() => {
  const log = Math.log;
  const pi = Math.PI;
  const {CATALOG} = M.catalog;
  const {WAYS} = M.kit;
  const {Reading} = M.reading;
  function ways(services) {
    return P.each(WAYS).map((way) => CATALOG.connect[services[way]]);
  }
  function frost_hours(pipe, insulation, outside = -15.0, start = 5.0) {
    let inner, foam, around, resistance, loss, water;
    [inner, foam] = [pipe - 0.004, 0.035];
    around = 1 / (10 * pi * (pipe + 2 * insulation));
    resistance = log((pipe + 2 * insulation) / pipe) / (2 * pi * foam) + around;
    loss = -outside / resistance;
    water = pi / 4 * inner ** 2 * 1000;
    return (water * 4186 * start + water * 334000.0 * 0.2) / loss / 3600;
  }
  function voltage_lost(amps, metres, mm2, volts = 220) {
    return 2 * amps * metres * 0.0225 / mm2 / volts;
  }
  function pressure_lost(litres_a_minute, metres, inner) {
    let speed, friction;
    speed = litres_a_minute / 60000.0 / (pi / 4 * inner ** 2);
    friction = 0.316 / (speed * inner / 1.1e-06) ** 0.25;
    return friction * metres / inner * 1000 * speed ** 2 / 2 / 1000.0;
  }
  function reaches(amps, floor_height, depth = 0.0) {
    let r;
    r = CATALOG.reach;
    return ({"plug": r.volts_lost / voltage_lost(amps, 1.0, r.cable), "hose": r.bar_lost / pressure_lost(r.tap, 1.0, r.pipe), "drain": Math.max(0.0, floor_height - 0.15 + depth) / r.drain_fall, "pumped drain": 100.0});
  }
  function cost_of(way, metres, services) {
    let better;
    better = P.get(way, "price_recovery", 0) * Math.max(0.0, services.heat_recovery - 0.75);
    return [way.person_hours + P.get(way, "minutes_m", 0) * metres * 2 / 60, P.get(way, "price", 0) + better + P.get(way, "price_m", 0) * metres];
  }
  function hookup(services) {
    let hours, won, way;
    [hours, won] = [({}), ({})];
    for (way of P.each(ways(services))) {
      [hours[way.name], won[way.name]] = cost_of(way, services.reach, services);
    }
    return [hours, won];
  }
  function read(services, volume, night_kw, world) {
    let w, out, power, heating, trades, hours;
    [w, out] = [world.winter, ({})];
    power = P.get(CATALOG.connect[services.cooling], "heat_pump", w.heat_pump);
    heating = night_kw / power;
    out.amps = new Reading((heating + w.other_power) * 1000.0 / w.volts, undefined, undefined, ({"kW": ({"heat pump on the cold night": heating, "water heater, hob and the rest": w.other_power})}));
    trades = P.each(ways(services)).filter((way) => P.truthy(way.trade)).map((way) => way.name);
    out.trades = new Reading(P.len(trades), undefined, trades.join("; "));
    [hours, ] = hookup(services);
    out.hookup_hours = new Reading(P.sum(Object.values(hours)), "estimated", undefined, ({"person-hours": hours}));
    if (P.truthy(services.riser_drains_itself)) {
      out.frost = new Reading(168, undefined, "a week or more: the pipe is empty");
    } else {
      hours = Object.fromEntries([0, 20, 50, 100].map((mm) => [`with ${P.format(mm, "g")} mm of foam`, frost_hours(services.riser_pipe, mm / 1000.0, w.outside)]));
      out.frost = new Reading(frost_hours(services.riser_pipe, services.riser_insulation, w.outside), undefined, undefined, ({"hours until blocked": hours}));
    }
    out.fresh_air = new Reading(services.fan / volume, undefined, undefined, ({"m3 an hour": ({"fan": services.fan, "needed for half the room's air": volume / 2})}));
    return out;
  }
  return {ways, frost_hours, voltage_lost, pressure_lost, reaches, cost_of, hookup, read};
})();

M.fire = (() => {
  const {Reading} = M.reading;
  const [CLEAR, WIDE, HIGH, SILL] = [0.53, 0.51, 0.61, 1.12];
  const SASH = 0.05;
  function opening(windows) {
    return [(windows.width - 2 * SASH) * windows.opens, windows.opens > 0 ? windows.height - 2 * SASH : 0.0];
  }
  function read(design, cores, rooms, windows, doors = 1) {
    let out, fire, missing, w, h, fits;
    out = ({"core": new Reading(P.all(Object.values(cores).map((core) => core.core_semi_noncombustible)), "claimed", "asked of the maker")});
    fire = design.fire;
    missing = Math.max(0, rooms - fire.alarms) + Math.max(0, 1 - fire.extinguishers);
    out.fire_kit = new Reading(missing, undefined, undefined, ({"in the kit": ({"smoke alarms": fire.alarms, "extinguishers": fire.extinguishers, "rooms": rooms})}));
    [w, h] = opening(design.windows);
    fits = w * h >= CLEAR && w >= WIDE && h >= HIGH && design.windows.sill <= SILL;
    out.exits = new Reading(doors + (P.truthy(fits) ? windows : 0), undefined, undefined, ({"an open window, m": ({"clear width": w, "clear height": h, "sill": design.windows.sill})}));
    return out;
  }
  return {CLEAR, WIDE, HIGH, SILL, SASH, opening, read};
})();

M.moves = (() => {
  const ceil = Math.ceil;
  const floor = Math.floor;
  const {CATALOG} = M.catalog;
  const {Reading} = M.reading;
  function minutes_up(kit, world) {
    let m, own, pieces, base, out;
    [m, own] = [world.minutes, CATALOG.minutes];
    pieces = ceil(kit.perimeter / kit.B - 1e-06);
    base = Math.floor(kit.tubes * 3 / kit.lines) + (P.truthy(kit.railed) ? 2 : 0);
    out = ({"unload and sort": m.unload, "base tubes, levelled": m.level_base + m.base_rail * base, "floor panels": (m.floor_panel + (P.truthy(kit.pressed) ? 0 : own.clip)) * kit.floor_panels, "strips at foot and head": P.truthy(kit.pressed) ? 2 * m.strip * pieces : 0, "wall panels": m.wall_panel * kit.wall_panels + (kit.rise > 0.1 && !P.truthy(kit.pinned) ? m.wall_panel * 4 : 0), "posts and beam": m.post_or_beam * (kit.posts + (P.truthy(kit.tied) ? 0 : Math.floor(kit.tubes / kit.lines))) + own.tie_across * kit.across, "roof panels": m.roof_panel * kit.roof_panels});
    if (P.truthy(kit.pinned)) {
      out["ridge studs and cap"] = own.ridge_cap + own.stud * kit.studs;
      out["upright rods"] = m.tie * kit.diagonals + own.rod * kit.ties + own.link * kit.links;
    } else {
      out["through-bolts"] = m.bolt * kit.bolts;
      out["eaves rail and tie rods"] = m.tie * (pieces + kit.ties + kit.diagonals);
    }
    out["roof board"] = P.truthy(kit.design.roof.extra_board) ? m.roof_board * kit.W * kit.L : 0;
    out["roof cover"] = P.truthy(kit.covered) ? m.roof_cover : 0;
    out.skirt = P.truthy(kit.pressed) ? m.skirt * pieces : 0;
    out["windows and door"] = m.opening * kit.openings;
    out["floor boards, last checks"] = m.finish;
    return out;
  }
  function hours(kit, world) {
    let m, up, anchors;
    m = world.minutes;
    [up, anchors] = [P.sum(Object.values(minutes_up(kit, world))) / 60, m.screw * kit.anchor_count() / 60];
    return ({"up": up, "anchors in": anchors, "down": m.taking_down * up, "anchors out": m.screw_out * anchors});
  }
  function container(kit, world) {
    let t, long, across, along, stacks, thick, height, room;
    t = world.truck;
    long = P.max(P.each(kit.kinds).map((k) => k.long)) + 0.02;
    across = long <= t.door_width ? floor(t.container_length / kit.A) : 0;
    along = floor(t.container_length / long) * floor(t.door_width / kit.A);
    stacks = Math.max(1, across, along);
    thick = P.sum(P.each(kit.kinds).map((k) => k.count * (k.thick + 0.005)));
    height = ceil(kit.panels / stacks) * thick / kit.panels + 0.1;
    room = t.container_length * t.door_width * t.door_height;
    return ({[P.truthy(across) ? "panel length against the door's width" : "panel length against the container's"]: long / (P.truthy(across) ? t.door_width : t.container_length), "stack against the door's height": height / t.door_height, "volume, 85 % of the container used": kit.volume_packed() / (0.85 * room)});
  }
  function read(kit, world) {
    let heavy, out, h, steps, parts, box;
    heavy = kit.pieces_kg();
    out = ({"lift": new Reading(P.max(Object.values(heavy)), undefined, undefined, ({"kg": heavy})), "crane": new Reading(0, undefined, "roof panels go up on a hand-cranked lift")});
    [h, steps] = [hours(kit, world), Object.fromEntries(Object.entries(minutes_up(kit, world)).filter(([k, v]) => P.truthy(v)).map(([k, v]) => [k, v / 60]))];
    out.up_hours = new Reading(h.up + h["anchors in"], "estimated", undefined, ({"hours for two people": ({"anchors in": h["anchors in"], ...steps})}));
    out.down_hours = new Reading(h.down + h["anchors out"], "estimated", undefined, ({"hours for two people": ({"shell": h.down, "anchors out": h["anchors out"]})}));
    parts = ({"panels": P.sum(Object.values(kit.panel_total())), "tubes and posts": P.sum(P.each(kit.parts()).filter((p) => P.has(["Steel tubes: base lines and middle beam", "Posts", "Ties across the eaves"], p.name)).map((p) => p.kg))});
    out.load = new Reading(kit.kg() + kit.anchor_kg(), undefined, undefined, ({"kg": ({...parts, "everything else": kit.kg() - P.sum(Object.values(parts)), "anchors, inland": kit.anchor_kg()})}));
    box = container(kit, world);
    out.container = new Reading(P.max(Object.values(box)) <= 1, undefined, undefined, ({"share used": box}));
    out.rebuilds = new Reading(null, "claimed", "no test yet");
    return out;
  }
  return {minutes_up, hours, container, read};
})();

M.cost = (() => {
  const ceil = Math.ceil;
  const {CATALOG} = M.catalog;
  const {hours} = M.moves;
  const {Reading} = M.reading;
  const {hookup} = M.services;
  function line_panels(kit, prices) {
    let out, k, width, core, a_metre, wall;
    out = 0.0;
    for (k of P.each(kit.kinds)) {
      width = !P.truthy(k.cut) ? kit.A : kit.A * ceil(2 * k.width / kit.A - 1e-06) / 2;
      core = kit.cores[k.role];
      a_metre = core.price_m2 + core.price_mm * k.thick * 1000.0 + (kit.skin - 0.0005) * 2 * 7850 * prices.skins;
      out += k.count * width * k.long * a_metre;
    }
    wall = kit.cores.wall;
    return out + (kit.rise > 0.1 ? kit.gables * 1.3 * (wall.price_m2 + wall.price_mm * kit.T * 1000.0) : 0);
  }
  function shell(kit, world) {
    let p, k, own, materials, part, name, kg, fire, roof, w, glass, shaded, bought, work;
    [p, k, own] = [world.prices, kit, CATALOG.finish];
    materials = ({});
    for (part of P.each(k.parts())) {
      for ([name, kg] of Object.entries(part.materials)) {
        if (P.has(p, name)) {
          materials[name] = P.get(materials, name, 0) + kg * p[name];
        }
        if (name === "angles") {
          materials.steel = P.get(materials, "steel", 0) + kg * p.steel;
        }
        if (name === "caps") {
          materials["plastic caps"] = P.get(materials, "plastic caps", 0) + kg * own.cap_price;
        }
      }
    }
    if (!P.truthy(k.pressed)) {
      materials["panels from the line"] = line_panels(k, p);
      materials.foam = 0;
    }
    [fire, roof, w] = [k.design.fire, k.W * k.L * k.design.roof.extra_board, k.design.windows];
    glass = k.windows * k.window_area * (1.2 - w.u) + k.door_area * (1.2 - k.design.door.u);
    shaded = k.windows * k.window_area * Math.max(0.0, 0.5 - w.sun);
    bought = ({"windows and door": k.opening_area * p.opening + glass * CATALOG.window.better + shaded * CATALOG.window.less_sun, "roof cover": P.truthy(k.covered) ? (k.W + 0.5) * (k.L + 0.5) * p.roof_cover : 0, "roof board": roof * p.roof_board, "post heads, lift and cradles": k.posts * p.post_head + p.lift_and_cradles, "blinds": k.windows * p.blind * k.blind(), "valve that empties the water pipe": P.truthy(k.design.services.riser_drains_itself) ? p.drain_valve : 0, "alarms and extinguishers": fire.alarms * p.alarm + fire.extinguishers * p.extinguisher, "springs under the rods": P.truthy(k.pressed) ? 0 : k.ties * own.spring_price});
    work = ((P.truthy(k.pressed) ? 0.6 : own.cut_hours) * k.panels + 2.5 * k.openings + 12 + 0.5 * k.L / k.A + own.corner_hours * (k.corner_plates + 1.4 * k.link_corners)) * p.hour;
    return ({...materials, ...bought, "factory hours": work});
  }
  function standing(kit, world) {
    let p, inside, way, out;
    [p, inside] = [world.prices, shell(kit, world)];
    [, way] = hookup(kit.design.services);
    out = ({...Object.fromEntries(Object.entries(inside).filter(([name, v]) => P.truthy(v)).map(([name, v]) => [name, v * p.margin])), "anchors": p.anchors_fixed + p.anchor * kit.anchor_kg() + p.post_on_screw * kit.posts, "first delivery": p.first_delivery});
    if (P.truthy(P.sum(Object.values(way)))) {
      out["fan, wiring, cooler, pipes to the site's connections"] = P.sum(Object.values(way));
    }
    return out;
  }
  function coast_set(kit, world) {
    let k, p, own, least, walls, more, rods, studs, links, diagonals, screws, steel, heavier, won, minutes, pieces;
    [k, p, own, least, walls] = [kit, world.prices, CATALOG.finish, CATALOG.minutes, kit.design.end_walls];
    more = (count) => Math.max(0, count("coast") - count("inland"));
    rods = P.truthy(k.pinned) ? more((site) => 2 * P.len(k.rod_joints(site))) : 0;
    studs = P.truthy(k.studs) ? more((site) => P.len(k.stud_joints(site))) : 0;
    links = more((site) => 2 * (k.end - 1) * walls["plates_" + site]);
    [diagonals, screws] = [more((site) => 4 * walls["rods_" + site]), more((site) => k.anchor_count(site))];
    steel = rods * (k.rod_kg() + own.plate_kg) + studs * own.stud_plate_kg + links * own.link_kg + diagonals * 3.5;
    heavier = Math.max(0, k.anchor_kg("coast") - k.anchor_kg("inland"));
    won = (steel * p.steel + studs * own.stud_kg * p.stainless + rods * own.spring_price) * p.margin + heavier * p.anchor;
    minutes = rods * least.rod + studs * least.stud + links * least.link + diagonals * world.minutes.tie + screws * world.minutes.screw;
    pieces = ({"upright rods with their plates": rods, "ridge studs": studs, "plates between the end walls' panels": links, "diagonal rods": diagonals, "more ground screws": screws});
    return ({"pieces": Object.fromEntries(Object.entries(pieces).filter(([name, count]) => P.truthy(count)).map(([name, count]) => [name, count])), "kg": steel + studs * own.stud_kg + heavier, "won": won, "hours": minutes / 60});
  }
  const HEAPS = ({"Panels": ["panels from the line", "skins", "foam", "rails", "locks", "gaskets", "plastic caps", "glass_fibre", "second_skins"], "Windows and door": ["windows and door", "blinds"], "Tubes, rods, lift": ["steel", "stainless", "post heads, lift and cradles", "springs under the rods"], "Work in the factory": ["factory hours"], "Ground screws, tools, tests": ["anchors"], "Fan, wiring, cooler, pipes": ["fan, wiring, cooler, pipes to the site's connections"], "Floor boards": ["plywood", "vinyl"], "Roof cover": ["roof cover", "roof board"], "Alarms and valve": ["alarms and extinguishers", "valve that empties the water pipe"], "First delivery": ["first delivery"]});
  function heaps(kit, world) {
    let left, out, named;
    left = standing(kit, world);
    out = Object.fromEntries(Object.entries(HEAPS).map(([name, lines]) => [name, P.sum(P.each(lines).map((line) => P.get(left, line, 0)))]));
    named = Object.values(HEAPS).flatMap((lines) => P.each(lines).map((line) => line));
    out["Other parts"] = P.sum(Object.entries(left).filter(([line, v]) => !P.has(named, line)).map(([line, v]) => v));
    return Object.fromEntries(Object.entries(out).filter(([name, v]) => v > 0).map(([name, v]) => [name, v]));
  }
  function move(kit, world) {
    let p;
    p = world.prices;
    return ({"truck": p.truck, "screw driver": p.machine, "two people": 2 * P.sum(Object.values(hours(kit, world))) / 8 * p.day});
  }
  function month(price, one_move, world) {
    let n, i, repay;
    n = world.life;
    i = n.interest;
    repay = price * (P.truthy(i) ? i / (1 - (1 + i) ** -n.years) : 1 / n.years);
    return ({"the price, with interest": repay / 12, "repairs": n.repairs * price / 12, "moves": n.moves * one_move / n.years / 12});
  }
  function read_month(price, one_move, world) {
    let parts;
    parts = month(price, one_move, world);
    return new Reading(P.sum(Object.values(parts)) / 1000.0, "estimated", undefined, ({"thousand won a month": Object.fromEntries(Object.entries(parts).map(([k, v]) => [k, v / 1000.0]))}));
  }
  function read(kit, world) {
    let price, one_move, own, serve, ways, apart, million;
    [price, one_move, own, serve] = [standing(kit, world), move(kit, world), world.prices, kit.design.services];
    [, ways] = hookup(serve);
    apart = P.sum(["air", "cooling"].map((way) => ways[CATALOG.connect[serve[way]].name]));
    million = Object.fromEntries(P.sorted(price, (name) => -price[name], false).map((name) => [name, price[name] / 1000000.0]));
    return ({"price_m2": new Reading(P.sum(Object.values(price)) / 1000000.0 / kit.inside, "estimated", P.truthy(apart) ? `${P.format((P.sum(Object.values(price)) - apart) / 1000000.0 / kit.inside, ".3f")} without the fan and the air conditioner, which this category leaves out` : "", ({"million won in all": million})), "move_cost": new Reading(P.sum(Object.values(one_move)) / 1000000.0, "estimated", `${P.format((own.truck + own.machine) / 1000000.0, ".2f")} with your own hands`, ({"million won": Object.fromEntries(Object.entries(one_move).map(([k, v]) => [k, v / 1000000.0]))})), "month_cost": read_month(P.sum(Object.values(price)), P.sum(Object.values(one_move)), world)});
  }
  return {line_panels, shell, standing, coast_set, HEAPS, heaps, move, month, read_month, read};
})();

M.permission = (() => {
  const {Reading} = M.reading;
  function read(kit, world) {
    let signed;
    signed = kit.design.permission.engineer_signed;
    return ({"area_law": new Reading(kit.area_law), "room": new Reading(kit.inside), "headroom": new Reading(Math.min(kit.headroom, kit.height_side), undefined, undefined, ({"m": ({"at the long walls": kit.height_side, "in the middle": kit.height_middle, "under the ties or the middle beam": kit.headroom})})), "daylight": new Reading(kit.windows * kit.window_area / kit.inside), "engineer": new Reading(signed, P.truthy(signed) ? "claimed" : "calculated", P.truthy(signed) ? "" : "nobody has been asked yet")});
  }
  return {read};
})();

M.spec = (() => {
  const cost = M.cost;
  const fire = M.fire;
  const moves = M.moves;
  const permission = M.permission;
  const services = M.services;
  const stays_put = M.stays_put;
  const weather = M.weather;
  const {Kit} = M.kit;
  const {RANK, Reading} = M.reading;
  const [MET, PAPER, MISSED, UNKNOWN] = ["met", "on paper", "missed", "unknown"];
  function calculate(kit, world) {
    let design, out, part;
    [design, out] = [kit.design, ({})];
    for (part of [stays_put, weather, moves, cost, permission]) {
      Object.assign(out, part.read(kit, world));
    }
    Object.assign(out, fire.read(design, kit.cores, design.house.rooms, kit.windows));
    Object.assign(out, services.read(design.services, kit.volume, out.cold_night.value, world));
    return out;
  }
  function recorded(design, world) {
    let f, s, serve, kw, hot, out;
    [f, s, serve] = [design.facts, design.facts.summer, design.services];
    kw = weather.night(f.loss, f.volume, serve.fan, serve.heat_recovery, world);
    hot = weather.hot_day(({...s, "volume": f.volume, "fan": serve.fan, "recovery": serve.heat_recovery}), world);
    out = ({"cold_night": new Reading(P.sum(Object.values(kw)), undefined, undefined, ({"kW": kw})), "hot_day": new Reading(P.sum(Object.values(hot)) / 1000.0, undefined, undefined, ({"kW at the worst hour": Object.fromEntries(Object.entries(hot).map(([k, v]) => [k, v / 1000.0]))})), "month_cost": cost.read_month(f.price * 1000000.0, f.move * 1000000.0, world)});
    Object.assign(out, services.read(serve, f.volume, out.cold_night.value, world));
    return out;
  }
  function readings(design, world) {
    let out, name, given, old;
    out = design.kind === "kit" ? calculate(new Kit(design), world) : recorded(design, world);
    for ([name, given] of Object.entries(P.get(design, "reading", ({})))) {
      old = P.has(out, name) ? out[name] : new Reading(null);
      out[name] = new Reading(P.get(given, "value", old.value), given.proof, P.get(given, "note", old.note), old.detail, P.get(given, "file", ""));
    }
    return Object.fromEntries(P.each(world.goal).map((name) => [name, P.has(out, name) ? out[name] : new Reading(null, "claimed", "nobody has looked yet")]));
  }
  function reached(target, value) {
    if (target.rule === ">=") {
      return value >= target.value;
    }
    return target.rule === "<=" ? value <= target.value : P.same(value, target.value);
  }
  function judge(target, reading) {
    let enough;
    if (reading.value == null) {
      return UNKNOWN;
    }
    if (!P.truthy(reached(target, reading.value))) {
      return MISSED;
    }
    enough = RANK[reading.proof] >= RANK[target.proof] && (RANK[target.proof] < 3 || P.same(reading.proof, target.proof));
    return P.truthy(enough) ? MET : PAPER;
  }
  function show(value) {
    let size, whole;
    if (value == null) {
      return "?";
    }
    if (value === true || value === false) {
      return P.truthy(value) ? "yes" : "no";
    }
    [size, whole] = [Math.abs(value), P.round(value)];
    if (Math.abs(value - whole) < 1e-09 && size < 1000000.0) {
      return `${P.format(whole, ",")}`;
    }
    if (size >= 1000) {
      return `${P.format(value, ",.0f")}`;
    }
    if (size >= 100) {
      return `${P.format(value, ".0f")}`;
    }
    if (size >= 10) {
      return `${P.format(value, ".1f")}`;
    }
    return size >= 1 ? `${P.format(value, ".2f")}` : `${P.format(value, ".3f")}`;
  }
  function show_reading(target, reading) {
    let text, value;
    [text, value] = [show(reading.value), reading.value];
    if (value == null || value === true || value === false) {
      return text;
    }
    return P.same(text, show(target.value)) && !P.truthy(reached(target, value)) ? `${P.format(value, ".4g")}` : text;
  }
  function row(id, group, name, value, unit = "") {
    return ({"id": id, "group": group, "name": name, "value": value, "unit": unit});
  }
  function specification(kit, world, readings) {
    let k, of, won, warm, h, coast, cut, lengths;
    [k, of, won] = [kit, Object.fromEntries(Object.entries(readings).map(([name, reading]) => [name, reading.value])), cost.standing(kit, world)];
    [warm, h, coast] = [weather.year(k, world), moves.hours(k, world), cost.coast_set(k, world)];
    cut = P.sum(P.each(k.kinds).filter((kind) => P.truthy(kind.cut)).map((kind) => kind.count));
    lengths = Object.fromEntries(P.each(k.kinds).map((kind) => [`${kind.role} ${P.format(kind.long, ".3f")} ${P.format(kind.width, ".3f")} ${P.format(kind.thick, ".3f")}`, 1]));
    return [row("price", "Price", "Standing on its anchors", P.sum(Object.values(won)) / 1000000.0, "million won"), row("price_m2", "Price", "For each square metre inside", of.price_m2, "million won"), row("coast_set", "Price", "More for a site at the coast", coast.won / 1000000.0, "million won"), row("move_cost", "Price", "One move, with a paid crew", of.move_cost, "million won"), row("month_cost", "Price", "A month, over its life", of.month_cost, "thousand won"), row("heating", "Price", "Heating, a year", warm.won / 1000.0, "thousand won"), row("outside", "Size", "Outside", `${P.format(k.L, ".2f")} × ${P.format(k.W, ".2f")}`, "m"), row("inside", "Size", "Room inside", k.inside, "m²"), row("headroom", "Size", "Room height", of.headroom, "m"), row("kg", "Size", "Weight without its anchors", k.kg() / 1000.0, "t"), row("lift", "Size", "Heaviest piece", of.lift, "kg"), row("gust_inland", "Strength", "Gust, inland anchors", of.gust_inland, "m/s"), row("gust_coast", "Strength", "Gust, coast anchors", of.gust_coast, "m/s"), row("snow", "Strength", "Snow", of.snow, "kPa"), row("floor_load", "Strength", "People on the floor", of.floor_load, "kPa"), row("loss", "Warmth", "Heat lost a degree", warm.loss, "W/K"), row("cold_night", "Warmth", "Heater for −15 °C", of.cold_night, "kW"), row("hot_day", "Warmth", "Cooler for 35 °C and sun", of.hot_day, "kW"), row("coldest_corner", "Warmth", "Coldest corner at −15 °C", of.coldest_corner, "°C"), row("panels", "Work", "Panels", k.panels), row("shapes", "Work", "Different panel sizes", P.len(lengths)), row("cut", "Work", "Cut to a narrower width", cut), row("pieces", "Work", "Pieces to handle at a move", k.pieces()), row("up_hours", "Work", "Building it, two people", h.up + h["anchors in"], "h"), row("down_hours", "Work", "Taking it down, two people", h.down + h["anchors out"], "h"), row("coast_hours", "Work", "More at the coast, two people", coast.hours, "h"), row("hookup_hours", "Work", "Connecting power, water, sewage", of.hookup_hours, "person-hours"), row("amps", "Work", "Plug", of.amps, "A")];
  }
  return {MET, PAPER, MISSED, UNKNOWN, calculate, recorded, readings, reached, judge, show, show_reading, row, specification};
})();

M.settings = (() => {
  const ceil = Math.ceil;
  const {CATALOG} = M.catalog;
  const {ON_SALE, TUBES} = M.kit;
  function number(path, group, name, step, unit = "", factor = 1, low = null, high = null, about = "", more = null) {
    let table, key;
    [table, key] = path.split(".");
    if (low == null) {
      [low, high] = ON_SALE[table][key];
    }
    return ({"path": path, "group": group, "name": name, "kind": "range", "low": low, "high": high, "step": step, "unit": unit, "factor": factor, "about": about, "more": more});
  }
  function pick(path, group, name, options, about = "") {
    return ({"path": path, "group": group, "name": name, "kind": "options", "options": options, "about": about});
  }
  function colour(path, name) {
    return ({"path": path, "group": "Look", "name": name, "kind": "colour", "about": "The sun it takes in follows from it."});
  }
  const LINE_CORES = Object.entries(CATALOG.core).filter(([name, core]) => core.made === "line").map(([name, core]) => [name, name]);
  const EVERY = [[1, "every joint"], [2, "every second joint"]];
  const SETTINGS = [number("house.length", "Size", "Length", 0.01, "m", undefined, undefined, undefined, undefined, [1.0, "1 m more"]), number("house.width", "Size", "Width", 0.01, "m", undefined, undefined, undefined, undefined, [0.1, "10 cm more"]), number("house.wall", "Size", "Wall height", 0.01, "m", undefined, undefined, undefined, undefined, [0.1, "10 cm more"]), number("panel.wall", "Panels", "Wall thickness", 0.001, "mm", 1000, undefined, undefined, "The room keeps its width: the house grows outward.", [0.01, "10 mm more"]), number("panel.roof", "Panels", "Roof thickness", 0.001, "mm", 1000, undefined, undefined, undefined, [0.01, "10 mm more"]), number("panel.floor", "Panels", "Floor thickness", 0.001, "mm", 1000, undefined, undefined, undefined, [0.01, "10 mm more"]), number("panel.skin", "Panels", "Steel skins", 1e-05, "mm", 1000, undefined, undefined, undefined, [0.0001, "0.1 mm more"]), pick("panel.wall_core", "Panels", "Wall core", LINE_CORES), pick("panel.roof_core", "Panels", "Roof core", LINE_CORES), pick("panel.floor_core", "Panels", "Floor core", LINE_CORES), number("windows.width", "Windows", "Width", 0.01, "m", undefined, 0.4, 0.95, undefined, [0.05, "5 cm more"]), number("windows.height", "Windows", "Height", 0.01, "m", undefined, 0.4, 1.6, undefined, [0.1, "10 cm more"]), number("windows.count", "Windows", "How many", 1, undefined, undefined, 2, 12, undefined, [1, "one more"]), number("windows.opens", "Windows", "Share that opens", 0.01, "%", 100, undefined, undefined, "All of it: side-hung. Half: sliding. Nothing: fixed glass.", [-0.1, "10 % less"]), number("windows.u", "Windows", "Heat through the glass", 0.01, "W/m²K", undefined, undefined, undefined, undefined, [-0.1, "0.1 less"]), number("windows.sun", "Windows", "Sun the glass lets in", 0.01, "%", 100, undefined, undefined, undefined, [-0.05, "5 % less"]), number("windows.shade", "Windows", "Sun kept out by outside blinds", 0.01, "%", 100, undefined, undefined, undefined, [0.1, "10 % more"]), pick("roof.held_by", "Frame", "Roof held by", [["posts", "beam on posts"], ["ties", "ties across the eaves"]], "Ties need a fall of 15 % or more, and no post stands in the room."), number("roof.fall", "Frame", "Fall of the roof", 0.001, "%", 100, undefined, undefined, undefined, [0.01, "1 % more"]), number("frame.spacing", "Frame", "Between ground screws", 0.001, "m", undefined, undefined, undefined, undefined, [-0.2, "20 cm less"]), pick("frame.beam", "Frame", "Base tubes and middle beam", P.each(TUBES).filter((size) => size !== "50x50x2.3").map((size) => [size, size])), pick("frame.rod", "Frame", "Upright rods", P.each(CATALOG.rod).map((name) => [name, name])), pick("roof.rod_every_inland", "Frame", "Rods along the long walls, inland", EVERY, "Where a rod is left out, a stud at the ridge holds the roof instead. A roof held by ties always has one at every joint."), pick("roof.rod_every_coast", "Frame", "The same at the coast", EVERY, "The extra rods and studs belong to the coast set."), number("services.fan", "Services", "Fresh air", 1, "m³/h", undefined, 20, 60, undefined, [5, "5 m³/h more"]), number("services.heat_recovery", "Services", "Heat the fan gives back", 0.01, "%", 100, undefined, undefined, undefined, [0.05, "5 % more"]), number("services.reach", "Services", "Way to the site's connections", 0.5, "m", undefined, 0, 100, undefined, [10, "10 m more"]), pick("services.sewage", "Services", "Sewage", [["drain", "falls by itself"], ["pumped drain", "pumped"]]), pick("services.cooling", "Services", "Cooler", [["one-piece cooler", "one piece"], ["split cooler", "split"]]), pick("services.riser_drains_itself", "Services", "Water pipe empties itself", [[true, "yes"], [false, "no"]]), colour("look.wall", "Walls"), colour("look.roof", "Roof"), colour("look.door", "Door"), colour("look.frame", "Window frames")];
  function table_of(design, path) {
    let tables, name;
    tables = path.split(".");
    for (name of P.each(tables.slice(undefined, -1))) {
      design = design[name];
    }
    return [design, tables.at(-1)];
  }
  function value_of(design, path) {
    let table, key;
    [table, key] = table_of(design, path);
    return table[key];
  }
  const FIRST = ["panel.wall", "house.length"];
  function put(design, path, value) {
    let table, key, was, spans;
    [table, key] = table_of(design, path);
    was = table[key];
    table[key] = value;
    if (P.same(value, was)) {
      return;
    }
    if (path === "panel.wall" && design.house.corners === "straight") {
      design.house.width = P.round(design.house.width + 2 * (value - was), 4);
    }
    if (path === "house.length") {
      spans = ceil(value / design.frame.spacing - 0.001);
      design.frame.spacing = P.round(value / spans + 0.0004, 3);
    }
  }
  function changed(design, choices) {
    let out, path;
    out = copied(design);
    for (path of [...P.each(FIRST).filter((p) => P.has(choices, p)), ...P.each(choices).filter((p) => !P.has(FIRST, p))]) {
      put(out, path, choices[path]);
    }
    return out;
  }
  function copied(value) {
    if (P.is(value, "dict")) {
      return Object.fromEntries(Object.entries(value).map(([name, v]) => [name, copied(v)]));
    }
    return P.is(value, "list") ? P.each(value).map((v) => copied(v)) : value;
  }
  return {number, pick, colour, LINE_CORES, EVERY, SETTINGS, table_of, value_of, FIRST, put, changed, copied};
})();

M.best = (() => {
  const ceil = Math.ceil;
  const cost = M.cost;
  const fire = M.fire;
  const moves = M.moves;
  const services = M.services;
  const spec = M.spec;
  const weather = M.weather;
  const {CATALOG} = M.catalog;
  const {Kit} = M.kit;
  const {changed, copied, put, value_of} = M.settings;
  const {Strength} = M.stays_put;
  const ROOM = 1.0;
  const FIRM_GROUND = 55.0;
  const MISSES = ({"snow": "the snow", "floor_load": "the people on the floor", "quake": "the earthquake", "gust_inland broken": "the storm inland", "gust_inland whole": "the storm inland", "gust_coast broken": "the storm at the coast", "gust_coast whole": "the storm at the coast", "ground": "firm garden soil", "u_wall": "the law's insulation in the walls", "u_roof": "the law's insulation in the roof", "u_floor": "the law's insulation in the floor", "cold_night": "the cold night", "hot_day": "the hot day", "lift": "what two people can lift", "container": "a 20-foot container", "load": "a small truck's load", "area_law": "33 m² by the law's measure", "room": "room for two", "headroom": "the headroom", "daylight": "the daylight", "fresh_air": "the fresh air", "exits": "a second way out", "gust_inland": "the storm inland", "gust_coast": "the storm at the coast", "soft_ground": "soft ground", "coldest_corner": "dry corners in the cold", "amps": "one 32 A plug", "trades": "moving without a trade", "hookup_hours": "the hours to connect it", "frost": "the frost on the water pipe", "up_hours": "the hours to build it", "down_hours": "the hours to take it down", "price_m2": "the price of a square metre", "move_cost": "the price of a move", "month_cost": "the price of a month"});
  function over(value, limit) {
    return Math.max(0.0, value / limit - 1);
  }
  function under(value, limit) {
    return Math.max(0.0, 1 - value / limit);
  }
  function short_of(kit, world, sites = ["inland", "coast"]) {
    let k, goal, s, out, shares, site, broken, name, parts, u, serve, role, wide, high;
    [k, goal, s, out] = [kit, world.goal, new Strength(kit, world), ({})];
    shares = ({"snow": s.snow(goal.snow), "floor_load": s.floor(goal.floor_load), "quake": s.quake(world.loads.quake)});
    for (site of P.each(sites)) {
      for (broken of [true, false]) {
        shares[`gust_${site} ${P.truthy(broken) ? "broken" : "whole"}`] = s.wind(goal["gust_" + site], site, broken);
      }
    }
    for ([name, parts] of Object.entries(shares)) {
      out[name] = over(P.max(Object.values(parts)), ROOM);
    }
    out.ground = over(P.max(Object.values(s.softest_clay(world.loads.snow))), FIRM_GROUND);
    [u, serve] = [weather.u_values(k), k.design.services];
    for (role of ["wall", "roof", "floor"]) {
      out["u_" + role] = over(u[role], goal["u_" + role]);
    }
    out.cold_night = over(P.sum(Object.values(weather.night(weather.heat_loss(k), k.volume, serve.fan, serve.heat_recovery, world))), goal.cold_night);
    out.hot_day = over(P.sum(Object.values(weather.hot_day(weather.kit_shell(k), world))) / 1000.0, goal.hot_day);
    out.lift = over(P.max(Object.values(k.pieces_kg())), goal.lift);
    out.container = over(P.max(Object.values(moves.container(k, world))), 1.0);
    out.load = over(k.kg() + k.anchor_kg(), goal.load);
    [out.area_law, out.room] = [over(k.area_law, goal.area_law), under(k.inside, goal.room)];
    out.headroom = under(Math.min(k.headroom, k.height_side), goal.headroom);
    [out.daylight, out.fresh_air] = [under(k.windows * k.window_area / k.inside, goal.daylight), under(serve.fan / k.volume, goal.fresh_air)];
    [wide, high] = fire.opening(k.design.windows);
    out.exits = Math.max(under(wide * high, fire.CLEAR), under(wide, fire.WIDE), under(high, fire.HIGH));
    return Object.fromEntries(Object.entries(out).filter(([name, v]) => v > 1e-09).map(([name, v]) => [name, v]));
  }
  function figures(kit, world) {
    let h;
    h = moves.hours(kit, world);
    return ({"price": P.sum(Object.values(cost.standing(kit, world))) / 1000000.0 / kit.inside, "loss": weather.year(kit, world).loss / kit.inside, "hours": h.up + h["anchors in"] + h.down + h["anchors out"], "kg": (kit.kg() + kit.anchor_kg()) / kit.inside});
  }
  const AIMS = ({"price": "costs least", "loss": "is warmest", "hours": "goes up quickest", "kg": "is lightest"});
  const TURNS = [["panel.wall", 0.005], ["panel.roof", 0.005], ["panel.floor", 0.005], ["windows.shade", 0.05], ["roof.fall", [0.02, 0.07, 0.08, 0.1, 0.12, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5]], ["frame.beam", ["75x75x3.2", "100x100x3.2", "100x100x4.5", "125x125x3.2", "125x125x4.5"]], ["frame.post", ["50x50x2.3", "75x75x3.2", "100x100x3.2"]], ["frame.end_rail", ["50x50x2.3", "75x75x3.2"]], ["frame.rod", ["M10 strong", "M12 strong"]], ["roof.rod_every_inland", [1, 2]], ["end_walls.plates_inland", [0, 1]], ["end_walls.plates_coast", [0, 1]], ["anchors.inland.edge", ["short", "long"]], ["anchors.inland.middle", ["short", "long"]], ["anchors.coast.at_corners", [1, 2, 3]], ["anchors.inland.at_corners", [1, 2]]];
  function found_choices(file, found, choices = []) {
    let out, path, value, rest;
    out = ({});
    for (path of [...P.each(choices), "panel.wall_core", "panel.roof_core", "panel.floor_core", "frame.spacing", "house.width", ...P.each(TURNS).map((turn) => turn[0])]) {
      value = value_of(found, path);
      if (!P.same(value, value_of(file, path))) {
        out[path] = value;
      }
    }
    for (path of [...P.each(out)]) {
      rest = Object.fromEntries(Object.entries(out).filter(([name, value]) => !P.same(name, path)).map(([name, value]) => [name, value]));
      if (P.same(value_of(changed(file, rest), path), out[path])) {
        out = rest;
      }
    }
    return out;
  }
  function tried(design, changes) {
    let new_, path, value;
    new_ = copied(design);
    for ([path, value] of P.each(changes)) {
      put(new_, path, value);
    }
    try {
      return new Kit(new_);
    } catch {
      return null;
    }
  }
  function neighbours(design, turns, cores, world, keep = []) {
    let out, path, turn, now, spans, s, role, air, name, needs;
    out = [];
    for ([path, turn] of P.each(turns)) {
      if (P.has(keep, path)) {
        continue;
      }
      now = value_of(design, path);
      if (P.is(turn, "list")) {
        P.extend(out, P.each(turn).filter((v) => !P.same(v, now)).map((v) => [[path, v]]));
      } else {
        P.extend(out, [-8, -3, -1, 1, 3, 8].map((by) => [[path, P.round(now + by * turn, 4)]]));
      }
    }
    let end1;
    for (spans = 2, end1 = 7; spans < end1; spans += 1) {
      s = P.round(design.house.length / spans + 0.0004, 3);
      if ((1.2 <= s && s <= 3.5) && Math.abs(s - design.frame.spacing) > 0.002 && !P.has(keep, "frame.spacing")) {
        out.push([["frame.spacing", s]]);
      }
    }
    for ([role, air] of [["wall", 0.17], ["roof", 0.14], ["floor", 0.314]]) {
      for (name of P.each(cores)) {
        if (!P.same(name, design.panel[role + "_core"]) && !P.has(keep, "panel." + role + "_core") && !P.has(keep, "panel." + role)) {
          needs = (1 / world.goal["u_" + role] - air) * CATALOG.core[name].core_conductivity + 0.001;
          out.push([["panel." + role + "_core", name], ["panel." + role, ceil(needs * 200) / 200]]);
        }
      }
    }
    return out;
  }
  function search(design, aim, world, cores = [], sites = ["inland", "coast"], turns = TURNS, rounds = 60, pairs = true, weights = null, keep = []) {
    let worth, best, first, value, tries, found, steps, both, i, j, kit, v;
    worth = (kit) => {
      let of, miss, total, name, weight;
      [of, miss] = [figures(kit, world), short_of(kit, world, sites)];
      total = of[aim] / first[aim];
      for ([name, weight] of Object.entries(P.or(weights, () => ({})))) {
        total += weight * of[name] / first[name];
      }
      return total + 20 * P.sum(Object.values(miss)) + 0.02 * P.len(miss);
    };
    best = copied(design);
    first = figures(new Kit(best), world);
    [value, tries] = [worth(new Kit(best)), 0];
    for (let i2 = 0, end2 = rounds; i2 < end2; i2 += 1) {
      [found, steps] = [null, neighbours(best, turns, cores, world, keep)];
      for (both of [false, true]) {
        if (found == null && (P.truthy(pairs) || !P.truthy(both))) {
          let end3;
          for (i = 0, end3 = P.len(steps); i < end3; i += 1) {
            let end4;
            for (j = 0, end4 = P.truthy(both) ? i : 1; j < end4; j += 1) {
              if (P.truthy(both) && P.same(steps[i][0][0], steps[j][0][0])) {
                continue;
              }
              kit = tried(best, P.truthy(both) ? [...P.each(steps[i]), ...P.each(steps[j])] : steps[i]);
              tries += 1;
              if (kit != null) {
                v = worth(kit);
                if (v < value - 1e-06) {
                  [found, value] = [kit.design, v];
                }
              }
            }
          }
        }
      }
      if (found == null) {
        break;
      }
      best = found;
    }
    kit = new Kit(best);
    return ({"design": best, "figures": figures(kit, world), "misses": short_of(kit, world, sites), "tries": tries});
  }
  function work(kit, world) {
    let connect;
    [connect, ] = services.hookup(kit.design.services);
    return 2 * P.sum(Object.values(moves.hours(kit, world))) + P.sum(Object.values(connect));
  }
  function difference(design, changes, world, targets) {
    let now, new_, before, after, was, then;
    [now, new_] = [new Kit(design), tried(design, changes)];
    if (new_ == null) {
      return null;
    }
    [before, after] = [spec.readings(design, world), spec.readings(new_.design, world)];
    [was, then] = [P.each(targets).filter((t) => P.same(spec.judge(t, before[t.id]), spec.MISSED)).map((t) => t.id), P.each(targets).filter((t) => P.same(spec.judge(t, after[t.id]), spec.MISSED)).map((t) => t.id)];
    return ({"won": P.sum(Object.values(cost.standing(new_, world))) - P.sum(Object.values(cost.standing(now, world))), "loss": weather.year(new_, world).loss - weather.year(now, world).loss, "kg": new_.kg() - now.kg(), "work": work(new_, world) - work(now, world), "breaks": P.each(then).filter((name) => !P.has(was, name)), "mends": P.each(was).filter((name) => !P.has(then, name))});
  }
  const STEPS = [["10 mm more wall", "panel.wall", 0.01], ["10 mm more roof", "panel.roof", 0.01], ["10 mm more floor", "panel.floor", 0.01], ["better windows", "windows.u", -0.1], ["a better fan", "services.heat_recovery", 0.05]];
  function stand(kit, world, name = "") {
    let warm;
    warm = weather.year(kit, world);
    return ({"step": name, "loss": warm.loss, "price": P.sum(Object.values(cost.standing(kit, world))), "kg": Math.max(kit.panel_kg("wall"), kit.panel_kg("roof"), kit.panel_kg("floor")), "won": warm.won, "won_heater": warm.won_heater, "wall": kit.T, "roof": kit.roof_T, "floor": kit.floor_T, "window": kit.design.windows.u, "recovery": kit.design.services.heat_recovery});
  }
  function ladder(design, world) {
    let now, goal, kit, out, best, here, name, path, by, new_, there, saved;
    [now, goal] = [copied(design), world.goal];
    kit = new Kit(now);
    out = [stand(kit, world, "as it is")];
    while (P.len(out) < 200) {
      [best, here] = [null, out.at(-1)];
      for ([name, path, by] of P.each(STEPS)) {
        new_ = tried(now, [[path, P.round(value_of(now, path) + by, 4)]]);
        if (new_ == null || P.max(Object.values(new_.pieces_kg())) > goal.lift || P.max(Object.values(moves.container(new_, world))) > 1 || new_.kg() + new_.anchor_kg() > goal.load) {
          continue;
        }
        there = stand(new_, world, name);
        saved = here.loss - there.loss;
        if (saved > 1e-09 && (best == null || (there.price - here.price) / saved < best[0])) {
          best = [(there.price - here.price) / saved, there, new_.design];
        }
      }
      if (best == null) {
        break;
      }
      best[1].won_for_each = best[0];
      out.push(best[1]);
      now = best[2];
    }
    return out;
  }
  function worth_it(world, heater = false) {
    let e, n, a_year, i;
    [e, n] = [CATALOG.energy, world.life];
    a_year = 24 * e.degree_days / 1000.0 * e.price_kwh / (P.truthy(heater) ? 1 : e.season);
    i = n.interest;
    return a_year * (1 - (1 + i) ** -n.years) / i;
  }
  return {ROOM, FIRM_GROUND, MISSES, over, under, short_of, figures, AIMS, TURNS, found_choices, tried, neighbours, search, work, difference, STEPS, stand, ladder, worth_it};
})();

M.answers = (() => {
  const best = M.best;
  const services = M.services;
  const weather = M.weather;
  const {CATALOG} = M.catalog;
  const {INSIDE_BROKEN, G, Strength, gust_pressure} = M.stays_put;
  const WALL_CHECKS = ["Wall panel at a corner: skin", "Wall panel at a corner: foam", "Panel strips beside a window: skin", "Panel strips beside the door: skin", "Rivets at the walls' heads and feet", "Pins between the end walls' panels", "End walls, held square by their rods", "End walls, held square by their panels", "Diagonal rods M10 in the end walls", "Tubes under the end walls", "End wall panel's foot, pressed at a corner"];
  function bars_of(checks, names = null, prefix = "") {
    let out;
    out = Object.entries(checks).filter(([name, share]) => (names == null || P.has(names, name)) && share > 0.005).map(([name, share]) => ({"name": prefix + name, "value": share, "text": `${P.format(share, ".0%")}`}));
    return P.sorted(out, (bar) => -bar.value, false);
  }
  function used(share, whose = "its") {
    return `${P.format(share, ".0%")} of ${whose} strength` + (share <= 1 ? "" : " (too much)");
  }
  function tonnes(kn) {
    return `${P.format(kn, ".0f")} kN (the weight of ${P.format(kn / G, ".1f")} t)`;
  }
  function walls(k, world, s) {
    let goal, out, storm, bars, held, push, say, rods, more;
    [goal, out] = [world.goal, ({})];
    storm = s.wind(goal.gust_inland, "inland", true);
    bars = bars_of(storm, WALL_CHECKS);
    held = P.truthy(k.pinned) ? "steel rods pull the roof down on them" : "cam locks and rods hold them";
    out.short = `The panels stand on steel, and ${held}. In a ${P.format(goal.gust_inland, "g")} m/s gust the most loaded place uses ${used(bars[0].value)}.`;
    push = 1.3 * gust_pressure(goal.gust_inland) * (k.H / 2 + k.roof_T + k.rise / 2) * k.L / 2;
    say = [`Each wall panel is a shelf between floor and roof: two steel skins ${P.format((k.T - k.skin) * 1000.0, ".0f")} mm apart carry the bending, the core between them the shear.`, `The roof is one stiff plate. It hands half of the wind on the long walls, ${tonnes(push)}, to each end wall.`];
    if (P.truthy(k.railed)) {
      rods = 2 * P.len(k.rod_joints("coast")) + 2 * (k.end - 1);
      more = rods > k.ties ? `, ${rods} at the coast` : "";
      say.push(`There every panel would like to tip over its lower corner. The rod at its other edge holds it back: ${k.ties} rods in all${more}, each good for ${P.format(k.rod.strength, ".0f")} kN.`);
      say.push("Rivets and pins at the head and the foot keep the panels from sliding.");
    } else {
      say.push("There the panels are locked to each other and work as one wall.");
    }
    return ({...out, "id": "walls", "question": "How do the walls stand?", "say": say, "heading": "Share of strength used in the storm", "bars": bars.slice(undefined, 6), "limit": 1.0, "chart": null, "view": "gust_inland"});
  }
  function floor(k, world, s, readings) {
    let gust, push, count, loose, bent, limit, a, say, speeds;
    gust = world.goal.gust_inland;
    [push, count, loose] = [s.side(gust_pressure(gust)), k.anchor_count("inland"), s.loose()];
    [bent, limit] = [s.wind(gust, "inland", true)["Anchors, pushed sideways"], readings.gust_inland.value];
    a = k.anchor("inland", "edge");
    say = [`A ${P.format(gust, "g")} m/s gust pushes the house sideways with ${tonnes(push)}. ${count} ground screws share it, ${P.format(push / count, ".1f")} kN each, and use ${used(bent, "their")}.`, `If the house only stood on wet ground, it would slide at ${P.format(loose.slides, ".0f")} m/s, tip over at ${P.format(loose["tips over"], ".0f")} and lift off at ${P.format(loose["lifts off"], ".0f")}.`, `A screw is a steel tube ${P.format(a.shaft * 1000.0, ".0f")} mm thick and ${P.format(a.length, "g")} m long. Each one is pulled with ${P.format(a.pull_test, "g")} kN before the floor goes on, and comes out again when the house moves.`, "The floor panels lie on the steel tubes. " + (P.truthy(k.pinned) ? "Pins on the tubes hook into their steel edges, so none can slide off." : "Bolts hold them there.")];
    speeds = [["slides, if it only stood there", loose.slides], ["tips over, if it only stood there", loose["tips over"]], ["lifts off, if it only stood there", loose["lifts off"]], ["what it must stand", gust], ["what it stands with its screws", limit]];
    return ({"id": "floor", "question": "Why does the floor not slip?", "short": `It is screwed to the ground. Without its ${count} screws a ${P.format(loose.slides, ".0f")} m/s gust would push it away; with them it stands ${P.format(limit, ".0f")} m/s.`, "say": say, "heading": "Gusts, m/s", "bars": P.each(speeds).map(([name, v]) => ({"name": name, "value": v, "text": `${P.format(v, ".0f")}`})), "limit": null, "chart": null, "view": "gust_inland"});
  }
  function roof(k, world, s) {
    let goal, snow, storm, worst, left, sag, lift, weight, rods, say, bars;
    goal = world.goal;
    [snow, storm] = [s.snow(goal.snow), s.wind(goal.gust_inland, "inland", true)];
    [worst, left, sag] = [bars_of(snow), s.fall_left(goal.snow), s.sag(goal.snow)];
    [lift, weight] = [(0.7 + INSIDE_BROKEN) * gust_pressure(goal.gust_inland) * k.L * k.W, s.roof_load * k.L * k.W];
    rods = P.max(Object.entries(storm).filter(([name, v]) => name.startsWith("Tie rod") || name === "End walls, held square by their rods").map(([name, v]) => v));
    say = [`Rain: the roof falls ${P.format(k.fall * 100, ".0f")} cm in every metre. When ${P.format(goal.snow, "g")} kPa of snow has lain on it for weeks, its panels sag ${P.format(sag, ".0f")} mm and ${P.format(left * 100, ".1f")} cm in a metre are left at the eaves, ` + (left > 0.005 ? "so no water stands on it." : "so water would stand there."), `Snow: the core carries it across to the walls and the middle. It uses ${used(worst[0].value)}, counted for snow that lies for weeks, when foam holds only ${P.format(s.foam.roof.weeks, ".0%")} of what it holds for a minute.`, `Wind: a ${P.format(goal.gust_inland, "g")} m/s gust lifts the roof with ${tonnes(lift)}, and the roof weighs only ${P.format(weight / G, ".1f")} t. The upright rods hold the rest down and use ${used(rods, "their")}.`];
    say.push(P.truthy(k.tied) ? "A tube across the eaves at every joint keeps the two slopes from sliding apart." : `Down the middle a steel beam on ${k.posts} posts carries it` + (P.truthy(k.studs) ? ", and a steel stud at every seam holds it on the beam." : ", bolted on."));
    bars = [...P.each(bars_of(snow, null, "Snow. ").slice(undefined, 4)), ...P.each(bars_of(storm, ["Pins at the roof panels' corners", "Roof bolts M10, sideways", "Cam locks along the roof's seams", "Ridge studs", "End walls, held square by their rods"], "Storm. ").slice(undefined, 3))];
    return ({"id": "roof", "question": "How does the roof stand rain, snow and wind?", "short": `It falls to both sides, its core is thick enough for weeks of snow, and rods tie it to the ground. Under ${P.format(goal.snow, "g")} kPa of snow it uses ${used(worst[0].value)}.`, "say": say, "heading": "Share of strength used", "bars": bars, "limit": 1.0, "chart": null, "view": "snow"});
  }
  function warmth(k, world, readings) {
    let warm, parts, steps, air, first, last, pump, heater, most, say, rows, chart;
    [warm, parts, steps] = [weather.year(k, world), weather.heat_loss(k), best.ladder(k.design, world)];
    air = warm.loss - P.sum(Object.values(parts));
    [first, last] = [steps[0], steps.at(-1)];
    [pump, heater, most] = [best.worth_it(world), best.worth_it(world, true), world.goal];
    say = [`For every degree between inside and outside ${P.format(warm.loss, ".1f")} W go out. That is ${P.format(warm.heat, ",.0f")} kWh in a winter in Seoul: about ${P.format(warm.won / 1000.0, ",.0f")} thousand won with the heat pump, ${P.format(warm.won_heater / 1000.0, ",.0f")} with a plain heater.`];
    if (P.len(steps) > 1) {
      say.push(`The most that still fits: ${P.format(last.loss, ".1f")} W, ${P.format(1 - last.loss / first.loss, ".0%")} less, for ${P.format((last.price - first.price) / 1000000.0, ".1f")} million won more. Then a panel gets too heavy for two people or the container is full: walls ${P.format(last.wall * 1000.0, ".0f")} mm, roof ${P.format(last.roof * 1000.0, ".0f")}, floor ${P.format(last.floor * 1000.0, ".0f")}, windows ${P.format(last.window, "g")} W/m²K, a fan that gives back ${P.format(last.recovery, ".0%")}.`);
      say.push(`The cheapest next step is ${steps[1].step}: ${P.format(steps[1].won_for_each / 1000.0, ",.0f")} thousand won for each W. Over ${world.life.years} years a W saved is worth ${P.format(pump / 1000.0, ",.0f")} thousand won with the heat pump and ${P.format(heater / 1000.0, ",.0f")} with a plain heater. ` + (pump < steps[1].won_for_each && steps[1].won_for_each <= heater ? "So more insulation pays with a plain heater only." : steps[1].won_for_each <= pump ? "So this step pays for itself." : "So more insulation than this does not pay for itself."));
    }
    say.push(`Near every edge a slot cuts the inside skin, so no sheet of steel runs from the cold into the room. On the design night the coldest corner stays at ${P.format(readings.coldest_corner.value, ".1f")} °C. The law asks for ${P.format(most.u_wall, "g")}, ${P.format(most.u_roof, "g")} and ${P.format(most.u_floor, "g")} W/m²K in wall, roof and floor.`);
    rows = [...Object.entries(parts).map(([name, v]) => [name, v]), ["air", air]];
    chart = ({"x": "million won more", "y": "W for each degree", "lines": [({"name": "the cheapest steps, one after the other", "points": P.each(steps).map((p) => [(p.price - first.price) / 1000000.0, p.loss, p.step])})]});
    return ({"id": "warmth", "question": "How is the heat kept inside, and what is the most one can do?", "short": `${P.format(k.T * 1000.0, ".0f")} mm of ${k.panel.wall_core} in the walls, ${P.format(k.roof_T * 1000.0, ".0f")} in the roof, ${P.format(k.floor_T * 1000.0, ".0f")} in the floor. ${P.format(warm.loss, ".0f")} W go out for every degree.`, "say": say, "heading": "Where the heat goes, W for each degree", "bars": P.sorted(P.each(rows).map(([name, v]) => ({"name": name, "value": v, "text": `${P.format(v, ".1f")}`})), (bar) => -bar.value, false), "limit": null, "chart": chart, "view": "cold_night"});
  }
  function work(k, ways) {
    let s, out, name, way, hours;
    [s, out] = [k.design.services, []];
    for (name of P.each(ways)) {
      way = CATALOG.connect[name];
      [hours, ] = services.cost_of(way, s.reach, s);
      out.push(({"name": way.name, "value": hours, "text": `${P.format(hours, ".1f")} h`}));
    }
    return out;
  }
  function power(k, readings, far) {
    let s, amps, wires, own, say;
    [s, amps] = [k.design.services, readings.amps.value];
    wires = work(k, ["plug", "plug-in skirting", "wires in the panels"]);
    [own, ] = services.cost_of(CATALOG.connect[s.wiring], s.reach, s);
    say = [`The house draws ${P.format(amps, ".0f")} A on the coldest night. One cable of ${P.format(CATALOG.reach.cable, "g")} mm² with a plug brings that, up to ${P.format(far.plug, ".0f")} m from the site's box; beyond that the lights would dim.`, s.wiring === "plug-in skirting" ? "Inside, the sockets sit in a skirting duct whose pieces plug into each other, with a box of breakers beside the door. No wire runs in a panel, so a panel can stand anywhere." : "Inside, wires run in tubes in the panels. An electrician pulls them at every move.", "The site's own box and its earth rod are an electrician's work, once."];
    return ({"id": "power", "question": "How is electricity connected?", "short": `One plug outside, and ${P.format(own, ".1f")} person-hours inside.`, "say": say, "heading": "Person-hours at every move", "bars": wires, "limit": null, "chart": null, "view": "hookup_hours"});
  }
  function water(k, readings, far) {
    let s, hours, won, dry, say;
    s = k.design.services;
    [hours, won] = services.cost_of(CATALOG.connect[s.water], s.reach, s);
    dry = P.truthy(s.riser_drains_itself) ? "A valve lets the pipe run empty when the water stops, so frost finds nothing to burst." : `The pipe stands in ${P.format(s.riser_insulation * 1000.0, ".0f")} mm of foam. Without power it is blocked by ice after ${P.format(readings.frost.value, ".0f")} hours at −15 °C.`;
    say = ["One hose coupling in the floor hatch joins the house to the site's tap. Every pipe inside comes ready with kitchen and bathroom.", dry, `A ${P.format(CATALOG.reach.pipe * 1000.0, ".0f")} mm pipe brings ${P.format(CATALOG.reach.tap, "g")} litres a minute over ${P.format(far.hose, ".0f")} m before a bar of pressure is lost.`, `On the ground the pipe lies in foam with a heating cable. Each metre takes ${P.format(CATALOG.connect[s.water].minutes_m, "g")} minute for two people and ${P.format(CATALOG.connect[s.water].price_m, ",")} won once.`];
    return ({"id": "water", "question": "How does water come in?", "short": `Through one hose coupling: ${P.format(hours, ".1f")} person-hours.`, "say": say, "heading": "Person-hours at every move", "bars": work(k, [s.water]), "limit": null, "chart": null, "view": "hookup_hours"});
  }
  function sewage(k, far) {
    let s, lines, name, label, end, here, pump, hours, say;
    [s, lines] = [k.design.services, []];
    for ([name, label] of [["drain", "drain that falls by itself"], ["pumped drain", "pump and thin hose"]]) {
      end = Math.min(60.0, far[name]);
      lines.push(({"name": label, "points": P.range(13).map((i) => [end * i / 12, services.cost_of(CATALOG.connect[name], end * i / 12, s)[0], ""])}));
    }
    here = P.min(s.reach <= far.drain ? ["drain", "pumped drain"] : ["pumped drain"], (name) => services.cost_of(CATALOG.connect[name], s.reach, s)[0]);
    pump = CATALOG.connect["pumped drain"].price;
    [hours, ] = services.cost_of(CATALOG.connect[s.sewage], s.reach, s);
    say = [`A 100 mm pipe with a rubber coupling falls 1 in 80 to the site's sewer. From ${P.format(k.design.house.clearance, "g")} m above the ground that reaches ${P.format(far.drain, ".0f")} m, if the sewer's inlet lies at the ground.`, `A pump box under the floor and a 32 mm hose need no fall, reach ${P.format(far["pumped drain"], ".0f")} m and take less work for every metre. The pump costs ${P.format(pump, ",")} won and needs power.`, (P.truthy(s.reach) ? `With ${P.format(s.reach, "g")} m to the site's sewer the least work is the ` : "Right beside the site's sewer the least work is the ") + (here === "pumped drain" && s.reach < 2 ? "pump, by a little. " : here === "pumped drain" ? "pump. " : "pipe. ") + (s.sewage === "drain" && here === "pumped drain" ? `The kit takes the pipe all the same while it reaches: it needs no power, has nothing that wears out and costs ${P.format(pump, ",")} won less.` : ""), "Where no sewer is near, a tank or a small treatment plant is the site's part, with its own permit. It is not in the price."];
    return ({"id": "sewage", "question": "Where does the sewage go?", "short": `Out through the same hatch, ${s.sewage === "drain" ? "by its own fall" : "pumped through a thin hose"}: ${P.format(hours, ".1f")} person-hours.`, "say": say, "heading": "Person-hours at every move", "bars": work(k, ["drain", "pumped drain"]), "limit": null, "chart": ({"x": "metres to the sewer", "y": "person-hours", "lines": lines}), "view": "hookup_hours"});
  }
  function answers(kit, world, readings) {
    let s, far;
    s = new Strength(kit, world);
    far = services.reaches(readings.amps.value, kit.design.house.clearance);
    return [walls(kit, world, s), floor(kit, world, s, readings), roof(kit, world, s), warmth(kit, world, readings), power(kit, readings, far), water(kit, readings, far), sewage(kit, far)];
  }
  return {WALL_CHECKS, bars_of, used, tonnes, walls, floor, roof, warmth, work, power, water, sewage, answers};
})();

M.proof = (() => {
  const {Strength} = M.stays_put;
  const PAIRS = [["Wall panels: skin", ["Wall panel at a corner: skin", "End wall panel's foot, pressed at a corner", "Wall panel, pressed by the roof", "End wall under the middle beam's end", "Long wall over the last ground screw"], ["Wall panels: skin"]], ["Wall panels: foam", ["Wall panel at a corner: foam"], ["Wall panels: foam"]], ["Panels round the openings", ["Panel strips beside a window: skin", "Panel strips beside the door: skin", "Strip beside the door, under the middle beam's end"], ["Panels round the openings: skin", "Panels round the openings: foam"]], ["Rivets at the walls' heads and feet", ["Rivets at the walls' heads and feet"], ["Wall panels' heads, riveted", "Wall panels' feet, riveted"]], ["Pins between the end walls' panels", ["Pins between the end walls' panels"], ["Pins between the end walls' panels"]], ["Pins at the roof panels' corners", ["Pins at the roof panels' corners", "Pins that hand the thrust to the ties"], ["Pins at the roof panels' corners"]], ["Cam locks", ["Cam locks along the roof's seams"], ["Cam locks between the panels"]], ["Roof bolts", ["Roof bolts M10, sideways"], ["Roof bolts M10, sideways"]], ["Roof panels: skin", ["Roof panel: skin", "Roof panel in a storm: skin"], ["Roof panels: skin"]], ["Roof panels: foam", ["Roof panel: foam, for weeks"], ["Roof panels: foam"]], ["Floor panels: skin", ["Floor panel: skin"], ["Floor panels: skin"]], ["Floor panels: foam", ["Floor panel: foam"], ["Floor panels: foam"]], ["Middle beam", ["Middle beam"], ["Middle beam"]], ["Posts", ["Middle post"], ["Posts"]], ["Ties across the eaves", ["Ties across the eaves, pulled", "Ties across the eaves, pressed"], ["Ties across the eaves"]], ["Base tubes", ["Middle base tube"], ["Base tubes"]], ["Tubes under the end walls", ["Tubes under the end walls"], ["Tubes under the end walls"]], ["Upright rods", ["End walls, held square by their rods", "Tie rod"], ["Upright rods"]], ["Ridge studs", ["Ridge studs"], ["Ridge studs"]], ["Steel over the panels' edges", ["Steel edge of the roof, between two rods", "Steel edge of the roof, pulled by its pins", "Rivets of the roof's steel edge", "Rivets that hand the thrust to the ties", "Steel edge of the floor, under a wall", "Steel edge of the roof, on a wall"], ["Steel over the panels' edges"]], ["Ground screws, pulled", ["Corner anchors, pulled", "Middle anchors, pulled"], ["Ground screws, pulled"]], ["Ground screws, bent", ["Anchors, pushed sideways"], ["Ground screws, bent"]], ["Diagonal rods", ["Diagonal rods M10 in the end walls"], ["Diagonal rods"]], ["Eaves rail", [], ["Eaves rail"]], ["Frames round the openings", [], ["Glass-fibre frames round the openings"]], ["Angles at the walls' heads and feet", [], ["Angles at the walls' heads and feet"]]];
  function by_hand(kit, world, site) {
    let s, goal, out, checks, name, share, short;
    [s, goal, out] = [new Strength(kit, world), world.goal, ({})];
    for (checks of [s.wind(goal["gust_" + site], site, true), s.wind(goal["gust_" + site], site, false), s.snow(goal.snow), s.floor(goal.floor_load), s.quake(world.loads.quake)]) {
      for ([name, share] of Object.entries(checks)) {
        short = name.startsWith("Tie rod") ? "Tie rod" : name;
        out[short] = Math.max(P.get(out, short, 0.0), share);
      }
    }
    return out;
  }
  function side_by_side(hand, cases) {
    let out, name, checks, parts, most, at, case_, shares, part, mine;
    out = [];
    for ([name, checks, parts] of P.each(PAIRS)) {
      [most, at] = [0.0, ""];
      for ([case_, shares] of Object.entries(cases)) {
        for (part of P.each(parts)) {
          if (P.get(shares, part, 0.0) > most) {
            [most, at] = [shares[part], case_];
          }
        }
      }
      mine = P.each(checks).filter((c) => P.has(hand, c)).map((c) => hand[c]);
      if (most > 0.005 || P.truthy(mine)) {
        out.push(({"name": name, "hand": P.truthy(mine) ? P.max(mine) : null, "finite": most, "case": at}));
      }
    }
    return out;
  }
  return {PAIRS, by_hand, side_by_side};
})();

M.fem = (() => {
  const sqrt = Math.sqrt;
  const {add_scaled, dot} = M.numbers;
  const CORNERS = [[-1, -1], [1, -1], [1, 1], [-1, 1]];
  const GAUSS = 0.5773502691896258;
  const STEADY = 0.01;
  function cross(a, b) {
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  }
  function section(skin, core, shear, young = 210000000.0, poisson = 0.3) {
    let d, plane;
    d = core + skin;
    plane = young / (1 - poisson ** 2);
    return ({"skin": skin, "d": d, "poisson": poisson, "stretch": 2 * skin * plane, "bend": skin * d ** 2 / 2 * plane, "shear": shear * d ** 2 / core});
  }
  function rows_at(a, b, xi, eta) {
    let stretch, bend, shear, drill, i, p, q, dx, dy, at;
    [stretch, bend, shear, drill] = [P.range(3).map((_) => P.rep([0.0], 28)), P.range(3).map((_) => P.rep([0.0], 24)), P.range(2).map((_) => P.rep([0.0], 24)), P.rep([0.0], 24)];
    let end1;
    for (i = 0, end1 = 4; i < end1; i += 1) {
      [p, q] = CORNERS[i];
      [dx, dy, at] = [p * (1 + eta * q) / 2 / a, q * (1 + xi * p) / 2 / b, 6 * i];
      [stretch[0][at], stretch[1][at + 1], stretch[2][at], stretch[2][at + 1]] = [dx, dy, dy, dx];
      [bend[0][at + 4], bend[1][at + 3], bend[2][at + 4], bend[2][at + 3]] = [dx, -dy, dy, -dx];
      [drill[at], drill[at + 1], drill[at + 5]] = [dy / 2, -dx / 2, (1 + xi * p) * (1 + eta * q) / 4];
      [shear[0][at + 2], shear[0][at + 4]] = [p * (1 + eta * q) / 2 / a, (1 + eta * q) / 4];
      [shear[1][at + 2], shear[1][at + 3]] = [q * (1 + xi * p) / 2 / b, -(1 + xi * p) / 4];
    }
    [stretch[0][24], stretch[1][27], stretch[2][25], stretch[2][26]] = [-4 * xi / a, -4 * eta / b, -4 * eta / b, -4 * xi / a];
    return [stretch, bend, shear, drill];
  }
  function gather(K, rows, D, weight) {
    let n, i, j, factor, one, other, r, by, line, c;
    n = P.len(rows[0]);
    let end2;
    for (i = 0, end2 = P.len(rows); i < end2; i += 1) {
      let end3;
      for (j = 0, end3 = P.len(rows); j < end3; j += 1) {
        if (D[i][j] !== 0) {
          [factor, one, other] = [weight * D[i][j], rows[i], rows[j]];
          let end4;
          for (r = 0, end4 = n; r < end4; r += 1) {
            if (one[r] !== 0) {
              [by, line] = [factor * one[r], K[r]];
              let end5;
              for (c = 0, end5 = n; c < end5; c += 1) {
                line[c] += by * other[c];
              }
            }
          }
        }
      }
    }
  }
  function panel_stiffness(a, b, s) {
    let K, B, v, plane, stretch_D, bend_D, soft, xi, eta, stretch, bend, shear, drill, hidden, pivot, r, by, c;
    [K, B] = [P.range(28).map((_) => P.rep([0.0], 28)), P.range(24).map((_) => P.rep([0.0], 24))];
    v = s.poisson;
    plane = [[1, v, 0], [v, 1, 0], [0, 0, (1 - v) / 2]];
    [stretch_D, bend_D] = [P.each(plane).map((row) => P.each(row).map((x) => s.stretch * x)), P.each(plane).map((row) => P.each(row).map((x) => s.bend * x))];
    soft = [[0.02 * s.stretch * (1 - v) / 2]];
    for (xi of [-GAUSS, GAUSS]) {
      for (eta of [-GAUSS, GAUSS]) {
        [stretch, bend, shear, drill] = rows_at(a, b, xi, eta);
        gather(K, stretch, stretch_D, a * b / 4);
        gather(B, bend, bend_D, a * b / 4);
        gather(B, shear, [[s.shear, 0], [0, s.shear]], a * b / 4);
        gather(B, [drill], soft, a * b / 4);
      }
    }
    let end6;
    for (hidden = 27, end6 = 23; hidden > end6; hidden += -1) {
      pivot = K[hidden];
      let end7;
      for (r = 0, end7 = hidden; r < end7; r += 1) {
        by = K[r][hidden] / pivot[hidden];
        let end8;
        for (c = 0, end8 = hidden; c < end8; c += 1) {
          K[r][c] -= by * pivot[c];
        }
      }
    }
    return P.range(24).map((r) => P.range(24).map((c) => K[r][c] + B[r][c]));
  }
  function turned(K, axes) {
    let n, half;
    n = P.len(K);
    half = P.range(n).map((r) => P.range(n).map((c) => P.sum(P.range(3).map((k) => K[r][3 * Math.floor(c / 3) + k] * axes[k][P.mod(c, 3)]))));
    return P.range(n).map((r) => P.range(n).map((c) => P.sum(P.range(3).map((k) => half[3 * Math.floor(r / 3) + k][c] * axes[k][P.mod(r, 3)]))));
  }
  function beam_stiffness(long, s) {
    let K, EI, pull, twist, at, k, shift, turn, sign, freedoms, six, r, c;
    K = P.range(12).map((_) => P.rep([0.0], 12));
    [EI, pull, twist] = [s.young * s.inertia, s.young * s.area / long, s.young / 2.6 * s.twist / long];
    for ([at, k] of [[0, pull], [3, twist]]) {
      [K[at][at], K[at + 6][at + 6], K[at][at + 6], K[at + 6][at]] = [k, k, -k, -k];
    }
    for ([shift, turn, sign] of [[1, 5, 1], [2, 4, -1]]) {
      freedoms = [shift, turn, shift + 6, turn + 6];
      six = sign * 6 * EI / long ** 2;
      k = [[12 * EI / long ** 3, six, -12 * EI / long ** 3, six], [six, 4 * EI / long, -six, 2 * EI / long], [-12 * EI / long ** 3, -six, 12 * EI / long ** 3, -six], [six, 2 * EI / long, -six, 4 * EI / long]];
      let end9;
      for (r = 0, end9 = 4; r < end9; r += 1) {
        let end10;
        for (c = 0, end10 = 4; c < end10; c += 1) {
          K[freedoms[r]][freedoms[c]] = k[r][c];
        }
      }
    }
    return K;
  }
  class Structure {
    constructor() {
      [this.nodes, this.elements, this.springs] = [[], [], []];
      this.shapes = ({});
    }
    node(x, y, z) {
      this.nodes.push([x, y, z]);
      return P.len(this.nodes) - 1;
    }
    panel(corners, axes, a, b, s, about) {
      let name;
      name = `${P.format(a, ".5f")} ${P.format(b, ".5f")} ${P.format(s.skin, ".6f")} ${P.format(s.bend, ".3f")} ${P.format(s.shear, ".3f")} ` + P.each(axes).flatMap((axis) => P.each(axis).map((v) => `${P.format(v, ".6f")}`)).join(" ");
      if (!P.has(this.shapes, name)) {
        this.shapes[name] = turned(panel_stiffness(a, b, s), axes);
      }
      this.elements.push(({"kind": "panel", "at": corners, "K": this.shapes[name], "axes": axes, "a": a, "b": b, "s": s, "about": about}));
    }
    beam(i, j, s, about, off = null) {
      let p, q, along, long, x, y, size, axes, K, z, arm, line, start, more, c;
      [p, q] = [this.nodes[i], this.nodes[j]];
      along = P.range(3).map((k) => q[k] - p[k]);
      long = sqrt(P.sum(P.each(along).map((v) => v * v)));
      x = P.each(along).map((v) => v / long);
      y = Math.abs(x[2]) < 0.9 ? cross([0, 0, 1], x) : cross([1, 0, 0], x);
      size = sqrt(P.sum(P.each(y).map((v) => v * v)));
      y = P.each(y).map((v) => v / size);
      axes = [x, y, cross(x, y)];
      K = turned(beam_stiffness(long, s), axes);
      if (P.truthy(off)) {
        [x, y, z] = off;
        arm = [[0, z, -y], [-z, 0, x], [y, -x, 0]];
        for (line of P.each(K)) {
          for (start of [0, 6]) {
            more = P.range(3).map((c) => P.sum(P.range(3).map((r) => line[start + r] * arm[r][c])));
            let end11;
            for (c = 0, end11 = 3; c < end11; c += 1) {
              line[start + 3 + c] += more[c];
            }
          }
        }
        for (start of [0, 6]) {
          let end12;
          for (c = 0, end12 = 3; c < end12; c += 1) {
            add_scaled(K[start + 3 + c], 0, P.range(12).map((n) => P.sum(P.range(3).map((r) => K[start + r][n] * arm[r][c]))), 1.0);
          }
        }
      }
      this.elements.push(({"kind": "beam", "at": [i, j], "K": K, "axes": axes, "a": long, "s": s, "about": about, "off": off}));
    }
    spring(i, arm, j, other_arm, way, k, about, only = "", tight = 0.0) {
      let turn, other, freedoms, row, keep;
      [turn, other] = [cross(arm, way), cross(other_arm, way)];
      [freedoms, row] = [P.range(6).map((k) => 6 * i + k), [...P.each(way).map((v) => -v), ...P.each(turn).map((v) => -v)]];
      if (j >= 0) {
        P.extend(freedoms, P.range(6).map((k) => 6 * j + k));
        P.extend(row, way);
        P.extend(row, other);
      }
      keep = P.range(P.len(row)).filter((n) => Math.abs(row[n]) > 1e-12);
      this.springs.push(({"freedoms": P.each(keep).map((n) => freedoms[n]), "row": P.each(keep).map((n) => row[n]), "nodes": [i, j], "k": k, "about": about, "only": only, "tight": tight}));
      return P.len(this.springs) - 1;
    }
    number() {
      let n, near, group, i, j, seen, order, start, reached, mark, row, place, p;
      n = P.len(this.nodes);
      near = P.range(n).map((_) => ({}));
      for (group of [...P.each(this.elements).map((e) => e.at), ...P.each(this.springs).map((s) => P.each(s.nodes).filter((v) => v >= 0))]) {
        for (i of P.each(group)) {
          for (j of P.each(group)) {
            if (!P.same(i, j)) {
              near[i][`n${j}`] = j;
            }
          }
        }
      }
      near = P.each(near).map((there) => P.sorted(Object.values(there), (j) => P.len(near[j]), false));
      [seen, order] = [P.rep([false], n), []];
      while (P.len(order) < n) {
        start = P.min(P.range(n).filter((i) => !P.truthy(seen[i])), (i) => P.len(near[i]));
        for (let i13 = 0, end13 = 3; i13 < end13; i13 += 1) {
          [reached, mark] = [[start], P.rep([false], n)];
          mark[start] = true;
          for (i of P.each(reached)) {
            for (j of P.each(near[i])) {
              if (!P.truthy(mark[j])) {
                mark[j] = true;
                reached.push(j);
              }
            }
          }
          start = reached.at(-1);
        }
        seen[start] = true;
        row = [start];
        for (i of P.each(row)) {
          for (j of P.each(near[i])) {
            if (!P.truthy(seen[j])) {
              seen[j] = true;
              row.push(j);
            }
          }
        }
        P.extend(order, row);
      }
      place = P.rep([0], n);
      let end14;
      for (p = 0, end14 = n; p < end14; p += 1) {
        place[order[p]] = n - 1 - p;
      }
      return place;
    }
    assemble() {
      let place, size, spots, s, top, spot, low, v, e, K, m, c, j, column, first, r, n, k, row;
      place = this.number();
      [this.place, size] = [place, 6 * P.len(this.nodes)];
      spots = P.each(this.elements).map((e) => P.each(e.at).flatMap((n) => P.range(6).map((k) => 6 * place[n] + k)));
      for (s of P.each(this.springs)) {
        s.spots = P.each(s.freedoms).map((f) => 6 * place[Math.floor(f / 6)] + P.mod(f, 6));
      }
      top = P.each(P.range(size));
      for (spot of [...P.each(spots), ...P.each(this.springs).map((s) => s.spots)]) {
        low = P.min(spot);
        for (v of P.each(spot)) {
          top[v] = Math.min(top[v], low);
        }
      }
      [this.top, this.columns] = [top, P.range(size).map((j) => P.rep([0.0], j - top[j] + 1))];
      for ([e, spot] of P.zip(this.elements, spots)) {
        [K, m] = [e.K, P.len(spot)];
        let end15;
        for (c = 0, end15 = m; c < end15; c += 1) {
          j = spot[c];
          [column, first] = [this.columns[j], top[j]];
          let end16;
          for (r = 0, end16 = m; r < end16; r += 1) {
            if (spot[r] <= j) {
              column[spot[r] - first] += K[r][c];
            }
          }
        }
      }
      let end17;
      for (n = 0, end17 = P.len(this.nodes); n < end17; n += 1) {
        for (k of [3, 4, 5]) {
          this.columns[6 * n + k][this.columns[6 * n + k].length - 1] += STEADY;
        }
      }
      for (s of P.each(this.springs)) {
        [spot, row] = [s.spots, s.row];
        let end18;
        for (c = 0, end18 = P.len(spot); c < end18; c += 1) {
          j = spot[c];
          let end19;
          for (r = 0, end19 = P.len(spot); r < end19; r += 1) {
            if (spot[r] <= j) {
              this.columns[j][spot[r] - top[j]] += s.k * row[r] * row[c];
            }
          }
        }
      }
    }
    factor() {
      let top, columns, turned_round, j, column, t, i, start, pivot, was, by, number, s;
      this.assemble();
      [top, columns] = [this.top, this.columns];
      turned_round = [];
      let end20;
      for (j = 0, end20 = P.len(columns); j < end20; j += 1) {
        [column, t] = [columns[j], top[j]];
        let end21;
        for (i = t + 1, end21 = j; i < end21; i += 1) {
          start = Math.max(top[i], t);
          if (start < i) {
            column[i - t] -= dot(columns[i], start - top[i], column, start - t, i - start);
          }
        }
        pivot = column[j - t];
        let end22;
        for (i = t, end22 = j; i < end22; i += 1) {
          was = column[i - t];
          by = was * turned_round[i];
          pivot -= was * by;
          column[i - t] = by;
        }
        if (pivot <= 0) {
          throw new Error(`the structure is loose: node ${this.place.indexOf(Math.floor(j / 6))}, freedom ${P.mod(j, 6)}`);
        }
        column[j - t] = pivot;
        turned_round.push(1 / pivot);
      }
      this.turned_round = P.each(turned_round).map((v) => sqrt(v));
      let end23;
      for (number = 0, end23 = P.len(this.springs); number < end23; number += 1) {
        this.springs[number].number = number;
      }
      this.moody = P.each(this.springs).filter((s) => P.truthy(s.only));
      for (s of P.each(this.moody)) {
        [s.first, s.half] = [P.min(s.spots), this.forward(s.spots, s.row)];
      }
    }
    forward(spots, values) {
      let first, y, spot, value, j, t;
      [first, y] = [P.min(spots), P.rep([0.0], P.len(this.columns))];
      for ([spot, value] of P.zip(spots, values)) {
        y[spot] += value;
      }
      let end24;
      for (j = first + 1, end24 = P.len(y); j < end24; j += 1) {
        t = Math.max(this.top[j], first);
        if (t < j) {
          y[j] -= dot(this.columns[j], t - this.top[j], y, t, j - t);
        }
      }
      let end25;
      for (j = first, end25 = P.len(y); j < end25; j += 1) {
        y[j] *= this.turned_round[j];
      }
      return y;
    }
    backward(half) {
      let x, j, t;
      x = P.range(P.len(half)).map((j) => half[j] * this.turned_round[j]);
      let end26;
      for (j = P.len(x) - 1, end26 = 0; j > end26; j += -1) {
        t = this.top[j];
        if (t < j && x[j] !== 0) {
          add_scaled(x, t, this.columns[j].slice(undefined, -1), -x[j]);
        }
      }
      return x;
    }
    solve(loads) {
      let n, spots, values, node, forces, k, s, half, moody, shift, side, opened, before, rounds, pulls, open_ones, step, way, i, force, far, low, middle, x, shifts;
      [n, spots, values] = [P.len(this.columns), [], []];
      for ([node, forces] of P.each(loads)) {
        let end27;
        for (k = 0, end27 = 6; k < end27; k += 1) {
          if (forces[k] !== 0) {
            spots.push(6 * this.place[node] + k);
            values.push(forces[k]);
          }
        }
      }
      for (s of P.each(this.springs)) {
        if (s.tight !== 0) {
          P.extend(spots, s.spots);
          P.extend(values, P.each(s.row).map((v) => -s.tight * v));
        }
      }
      half = this.forward(spots, values);
      moody = this.moody;
      shift = P.each(moody).map((s) => dot(s.half, 0, half, 0, n));
      side = P.each(moody).map((s) => s.only === "pull" ? 1 : -1);
      [forces, opened, before, rounds] = [P.rep([0.0], P.len(moody)), [...P.each(shift)], [], 0];
      while (true) {
        pulls = P.zip(moody, opened).map(([s, v]) => s.tight + s.k * v);
        open_ones = P.range(P.len(moody)).filter((i) => side[i] * pulls[i] < -1e-08);
        if (rounds > 0 && P.same(open_ones, before)) {
          break;
        }
        rounds += 1;
        if (rounds > 100) {
          throw new Error("the joints do not settle");
        }
        [step, way] = [P.each(forces).map((v) => -v), P.rep([0.0], P.len(moody))];
        for ([i, force] of P.zip(open_ones, this.undo(open_ones, shift))) {
          step[i] += force;
        }
        let end28;
        for (i = 0, end28 = P.len(moody); i < end28; i += 1) {
          if (step[i] !== 0) {
            add_scaled(way, 0, this.influence(i), step[i]);
          }
        }
        far = 1.0;
        if (this.slope(1.0, side, forces, step, opened, way) > 1e-12) {
          [low, far] = [0.0, 1.0];
          for (let i29 = 0, end29 = 40; i29 < end29; i29 += 1) {
            middle = (low + far) / 2;
            if (this.slope(middle, side, forces, step, opened, way) > 0) {
              far = middle;
            } else {
              low = middle;
            }
          }
        }
        add_scaled(forces, 0, step, far);
        add_scaled(opened, 0, way, far);
        before = far === 1.0 ? open_ones : [-1];
      }
      let end30;
      for (i = 0, end30 = P.len(moody); i < end30; i += 1) {
        if (forces[i] !== 0) {
          add_scaled(half, 0, moody[i].half, forces[i]);
        }
      }
      x = this.backward(half);
      shifts = P.range(P.len(this.nodes)).map((i) => P.range(6).map((k) => x[6 * this.place[i] + k]));
      pulls = P.each(this.springs).map((s) => s.tight + s.k * P.sum(P.zip(s.row, s.spots).map(([r, spot]) => r * x[spot])));
      for (i of P.each(open_ones)) {
        pulls[moody[i].number] = 0.0;
      }
      return ({"shifts": shifts, "pulls": pulls, "open": P.len(open_ones), "rounds": rounds});
    }
    slope(far, side, forces, step, opened, way) {
      let out, i, s, pull;
      out = 0.0;
      let end31;
      for (i = 0, end31 = P.len(side); i < end31; i += 1) {
        s = this.moody[i];
        pull = s.tight + s.k * (opened[i] + far * way[i]);
        out += (forces[i] + far * step[i] - (side[i] * pull < 0 ? pull : 0.0)) * way[i];
      }
      return out;
    }
    influence(j) {
      let s, n, out, other, start;
      [s, n] = [this.moody[j], P.len(this.columns)];
      if (!P.has(s, "influence")) {
        out = [];
        for (other of P.each(this.moody)) {
          if (P.has(other, "influence")) {
            out.push(other.influence[j]);
          } else {
            start = Math.max(s.first, other.first);
            out.push(dot(other.half, start, s.half, start, n - start));
          }
        }
        s.influence = out;
      }
      return s.influence;
    }
    undo(open_ones, shift) {
      let m, moody, L, y, r, i, line, row, c, left;
      [m, moody, L, y] = [P.len(open_ones), this.moody, [], []];
      let end32;
      for (r = 0, end32 = m; r < end32; r += 1) {
        [i, line, row] = [open_ones[r], this.influence(open_ones[r]), []];
        let end33;
        for (c = 0, end33 = r; c < end33; c += 1) {
          row.push((-line[open_ones[c]] - dot(row, 0, L[c], 0, c)) / L[c][c]);
        }
        left = 1 / moody[i].k - line[i] - dot(row, 0, row, 0, r);
        if (left <= 1e-14) {
          throw new Error(`nothing holds this any more: ${moody[i].about}`);
        }
        row.push(sqrt(left));
        L.push(row);
        y.push((shift[i] + moody[i].tight / moody[i].k - dot(row, 0, y, 0, r)) / row[r]);
      }
      let end34;
      for (r = m - 1, end34 = -1; r > end34; r += -1) {
        y[r] /= L[r][r];
        if (r > 0) {
          add_scaled(y, 0, L[r].slice(undefined, -1), -y[r]);
        }
      }
      return y;
    }
    own(e, shifts) {
      let out, n, shift, turn, vector, axis;
      out = [];
      for (n of P.each(e.at)) {
        [shift, turn] = [shifts[n].slice(undefined, 3), shifts[n].slice(3)];
        if (e.kind === "beam" && P.truthy(e.off)) {
          shift = P.zip(shift, cross(turn, e.off)).map(([a, b]) => a + b);
        }
        for (vector of [shift, turn]) {
          for (axis of P.each(e.axes)) {
            out.push(P.sum(P.range(3).map((k) => axis[k] * vector[k])));
          }
        }
      }
      return out;
    }
    panel_forces(e, shifts) {
      let u, s, stretch, bend, shear, strain, v, plane;
      [u, s] = [this.own(e, shifts), e.s];
      [stretch, bend, shear, ] = rows_at(e.a, e.b, 0.0, 0.0);
      strain = [stretch, bend, shear].map((rows) => P.each(rows).map((row) => P.sum(P.range(24).map((n) => row[n] * u[n]))));
      v = s.poisson;
      plane = (D, x) => [D * (x[0] + v * x[1]), D * (v * x[0] + x[1]), D * (1 - v) / 2 * x[2]];
      return [plane(s.stretch, strain[0]), plane(s.bend, strain[1]), P.each(strain[2]).map((x) => s.shear * x)];
    }
    skin_stress(e, shifts) {
      let pull, moment, shear, s, out, side, x, y, xy, middle, radius;
      [pull, moment, shear] = this.panel_forces(e, shifts);
      [s, out] = [e.s, []];
      for (side of [1, -1]) {
        [x, y, xy] = P.range(3).map((k) => (pull[k] / (2 * s.skin) + side * moment[k] / (s.skin * s.d)) / 1000.0);
        [middle, radius] = [(x + y) / 2, sqrt(((x - y) / 2) ** 2 + xy ** 2)];
        out.push([Math.max(0.0, radius - middle), sqrt(x * x - x * y + y * y + 3 * xy * xy)]);
      }
      return [out, sqrt(shear[0] ** 2 + shear[1] ** 2) / s.d];
    }
    beam_forces(e, shifts) {
      let u, f;
      u = this.own(e, shifts);
      f = P.each(beam_stiffness(e.a, e.s)).map((row) => P.sum(P.zip(row, u).map(([k, v]) => k * v)));
      return ({"pull": f[6], "shears": [f[7], f[8]], "moments": [sqrt(f[4] ** 2 + f[5] ** 2), sqrt(f[10] ** 2 + f[11] ** 2)]});
    }
  }
  return {CORNERS, GAUSS, STEADY, cross, section, rows_at, gather, panel_stiffness, turned, beam_stiffness, Structure};
})();

M.whole = (() => {
  const ceil = Math.ceil;
  const hypot = Math.hypot;
  const pi = Math.PI;
  const sqrt = Math.sqrt;
  const {CATALOG} = M.catalog;
  const {Structure, section} = M.fem;
  const {STRIP} = M.kit;
  const {BOTH_SIDES, G, GLASS_FIBRE, HOLDING_DOWN, INSIDE_BROKEN, LOCK_KN, ON_DEAD, ON_LIVE, ON_WIND, SAFETY, SNUG, STEEL_TUBE, Strength, bolt_in_skins, gust_pressure} = M.stays_put;
  const ACROSS = [0, 0.5, 1];
  const QUARTERS = [0.25, 0.5, 0.25];
  const UP_A_WALL = [0, 0.1, 0.35, 0.65, 0.9, 1];
  const [HARD, FIRM, SOFT] = [200000.0, 20000.0, 4000.0];
  const SLIP = 1.0;
  const PIN = 5000.0;
  const LOOSE = 10.0;
  const LEG = 2000.0;
  const LOCK = 1500.0;
  const OUT = 0.02;
  const [SCREW_UP, GROUND] = [3000.0, 1000000.0];
  const OUTWARD = ({"left": [-1.0, 0.0, 0.0], "right": [1.0, 0.0, 0.0], "near": [0.0, 0.0, -1.0], "far": [0.0, 0.0, 1.0]});
  const TUBES = ({"ground screw": "Ground screws, bent", "base tube": "Base tubes", "middle beam": "Middle beam", "eaves rail": "Eaves rail", "tube under an end wall": "Tubes under the end walls", "edge channel": "Steel over the panels' edges", "wall angle": "Angles at the walls' heads and feet", "frame": "Glass-fibre frames round the openings"});
  function lines(cuts) {
    let out, v;
    out = [];
    for (v of P.sorted(cuts, undefined, false)) {
      if (!P.truthy(out) || v - out.at(-1) > 0.004) {
        out.push(v);
      }
    }
    return out;
  }
  function filled(cuts, widest) {
    let out, i, parts, j;
    out = [cuts[0]];
    let end1;
    for (i = 1, end1 = P.len(cuts); i < end1; i += 1) {
      parts = ceil((cuts[i] - cuts[i - 1]) / widest - 1e-06);
      let end2;
      for (j = 0, end2 = parts; j < end2; j += 1) {
        out.push(cuts[i - 1] + (cuts[i] - cuts[i - 1]) * (j + 1) / parts);
      }
    }
    return out;
  }
  function nearest(places, value) {
    return P.min(P.range(P.len(places)), (i) => Math.abs(places[i] - value));
  }
  function halves(places) {
    let last;
    last = P.len(places) - 1;
    return P.range(last + 1).map((i) => (places[Math.min(i + 1, last)] - places[Math.max(i - 1, 0)]) / 2);
  }
  const LOADS = ["storm", "storm, windows whole", "storm along the house", "snow", "snow on one side", "crowd", "earthquake across", "earthquake along"];
  class House {
    constructor(kit, world, site = "inland", change = null) {
      let k, base, tube, wall, parts, met;
      k = kit;
      [this.k, this.world, this.site, this.f] = [kit, world, site, new Structure()];
      this.strength = new Strength(kit, world);
      this.foam = this.strength.foam;
      this.steep = sqrt(1 + k.fall ** 2);
      [base, tube] = [k.design.house.clearance, k.beam_wide];
      [this.y_tube, this.y_floor] = [base + tube / 2, base + tube + k.floor_T / 2];
      this.y_foot = base + tube + k.floor_T + STRIP;
      this.y_head = this.y_foot + k.H;
      this.y_eaves = this.y_head + STRIP;
      this.rows = lines([...P.each(k.seams), ...P.range(k.rows).map((i) => (k.seams[i] + k.seams[i + 1]) / 2)]);
      this.seams = k.seams;
      this.wall_joints = ({});
      for (wall of P.each(OUTWARD)) {
        parts = P.each(k.layout()).filter((p) => P.same(p.wall, wall));
        this.wall_joints[wall] = lines([...P.each(parts).map((p) => p.start), parts.at(-1).start + parts.at(-1).width]);
      }
      met = P.truthy(k.straight) ? P.each(this.wall_joints.near).flatMap((v) => [v, k.W - v].filter((u) => 0.15 * k.B < u && u < 0.85 * k.B)) : [];
      this.net = filled(lines([0, 0.1 * k.B, 0.9 * k.B, k.B, ...P.each(met)]), 0.3 * k.B);
      [this.panels, this.watched, this.pins] = [[], [], []];
      this.base_tubes();
      this.floor();
      this.walls();
      this.roof();
      this.ridge();
      this.rods = [];
      if (P.truthy(k.pinned)) {
        this.plates_and_rods();
      } else {
        this.rails_and_rods();
      }
      this.diagonal_rods();
      if (P.truthy(change)) {
        change(this);
      }
      this.f.factor();
    }
    without(springs) {
      let n, s;
      for (n of P.each(springs)) {
        s = this.f.springs[n];
        [s.k, s.only, s.tight] = [0.001, "", 0.0];
      }
    }
    plate(role, name, corner, u, v, us, vs, hole = null) {
      let f, k, core, shear, s, normal, solid, used, at, cells, i, j, corners, a, b, middle, out;
      [f, k] = [this.f, this.k];
      [core, shear] = [({"wall": k.T, "roof": k.roof_T, "floor": k.floor_T})[role] - 2 * k.skin, this.foam[role].shear * 1000.0];
      s = section(this.strength.steel + (P.truthy(hole) ? 0.001 : 0), core, shear);
      normal = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
      solid = P.range(P.len(us) - 1).map((i) => P.range(P.len(vs) - 1).map((j) => !(P.truthy(hole) && (hole[0] < (us[i] + us[i + 1]) / 2 && (us[i] + us[i + 1]) / 2 < hole[1]) && (hole[2] < (vs[j] + vs[j + 1]) / 2 && (vs[j] + vs[j + 1]) / 2 < hole[3]))));
      used = (i, j) => P.any([i - 1, i].flatMap((a) => [j - 1, j].filter((b) => (0 <= a && a < P.len(us) - 1) && (0 <= b && b < P.len(vs) - 1)).map((b) => solid[a][b])));
      at = P.range(P.len(us)).map((i) => P.range(P.len(vs)).map((j) => P.truthy(used(i, j)) ? f.node(...P.range(3).map((n) => corner[n] + u[n] * us[i] + v[n] * vs[j])) : -1));
      cells = [];
      let end3;
      for (i = 0, end3 = P.len(us) - 1; i < end3; i += 1) {
        let end4;
        for (j = 0, end4 = P.len(vs) - 1; j < end4; j += 1) {
          [corners, a, b] = [[at[i][j], at[i + 1][j], at[i + 1][j + 1], at[i][j + 1]], us[i + 1] - us[i], vs[j + 1] - vs[j]];
          if (P.truthy(solid[i][j])) {
            f.panel(corners, [u, v, normal], a, b, s, role);
          }
          middle = P.range(3).map((n) => corner[n] + u[n] * (us[i] + a / 2) + v[n] * (vs[j] + b / 2));
          cells.push(({"corners": P.each(corners).filter((n) => n >= 0), "area": a * b, "middle": middle, "element": P.truthy(solid[i][j]) ? P.len(f.elements) - 1 : -1}));
        }
      }
      out = ({"role": role, "name": name, "at": at, "us": us, "vs": vs, "cells": cells, "normal": normal, "u": u, "hole": hole});
      this.panels.push(out);
      return out;
    }
    line(places, point, s, about) {
      let nodes, i;
      nodes = P.each(places).map((v) => this.f.node(...P.each(point(v))));
      let end5;
      for (i = 0, end5 = P.len(nodes) - 1; i < end5; i += 1) {
        this.f.beam(nodes[i], nodes[i + 1], s, about);
      }
      return ({"at": places, "nodes": nodes});
    }
    on(tube, value) {
      return tube.nodes[nearest(tube.at, value)];
    }
    join(i, j, point, stiff, about, up = 1, only = "") {
      let f, out, p, q, n, way;
      [f, out] = [this.f, [-1, -1, -1]];
      p = f.nodes[i];
      q = j >= 0 ? f.nodes[j] : point;
      let end6;
      for (n = 0, end6 = 3; n < end6; n += 1) {
        if (P.truthy(stiff[n])) {
          way = [0.0, 0.0, 0.0];
          way[n] = n === 1 ? up : 1.0;
          out[n] = f.spring(i, P.range(3).map((m) => point[m] - p[m]), j, P.range(3).map((m) => point[m] - q[m]), way, stiff[n], about, n === 1 ? only : "");
        }
      }
      return out;
    }
    channel(nodes, thick) {
      let t, lip, inertia, s, i;
      [t, lip] = [CATALOG.finish.channel_steel, 0.04];
      inertia = t * thick ** 3 / 12 + 2 * lip * t * (thick / 2) ** 2;
      s = ({"young": 205000000.0, "area": (thick + 2 * lip) * t, "inertia": inertia, "twist": 1e-09, "modulus": inertia / (thick / 2) * 1000000.0});
      let end7;
      for (i = 0, end7 = P.len(nodes) - 1; i < end7; i += 1) {
        this.f.beam(nodes[i], nodes[i + 1], s, "edge channel");
      }
    }
    channels(g, i, thick) {
      if (!P.truthy(this.k.pressed)) {
        this.channel(g.at[0], thick);
        if (i === 0) {
          this.channel(P.each(g.at).map((row) => row[0]), thick);
        }
        if (P.same(i, this.k.rows - 1)) {
          this.channel(P.each(g.at).map((row) => row[2]), thick);
        }
      }
    }
    seam(one, other, normal, across, metres) {
      let k, f, zero, along, i, j, long, locks, pulls;
      [k, f, zero] = [this.k, this.f, [0.0, 0.0, 0.0]];
      along = [normal[1] * across[2] - normal[2] * across[1], normal[2] * across[0] - normal[0] * across[2], normal[0] * across[1] - normal[1] * across[0]];
      for ([i, j, long] of P.zip(one, other, metres)) {
        if (i < 0 || j < 0) {
          continue;
        }
        f.spring(i, zero, j, zero, normal, SOFT * long, "seam");
        f.spring(i, zero, j, zero, across, FIRM * long, "seam", "press");
        if (P.truthy(k.pressed)) {
          locks = k.panel.locks / 3 * long / P.sum(metres);
          pulls = [f.spring(i, zero, j, zero, across, LOCK * locks, "seam", "pull"), f.spring(i, zero, j, zero, along, LOCK * locks, "seam")];
          this.watch("Cam locks between the panels", `${one[0]} ${other[0]}`, pulls, LOCK_KN * locks);
        } else {
          f.spring(i, zero, j, zero, along, SLIP * long, "seam");
        }
      }
    }
    watch(name, row, springs, holds) {
      this.watched.push(({"name": name, "row": row, "springs": springs, "holds": holds}));
    }
    rivets(name, row, slide, share) {
      let own;
      own = CATALOG.finish;
      if (!P.truthy(this.k.pressed)) {
        this.watch(name, row, [slide[0], slide[2]], own.rivets * own.rivet_kn * share);
      }
    }
    base_tubes() {
      let k, hollow, feet, more, corners, outer, side, x, anchors, cuts, line, a, inner, bends, area, shaft, z, i, foot, got, arm, way, both, end, rail, j, y, there;
      k = this.k;
      hollow = (t) => ({"young": 205000000.0, "area": t.area * 0.0001, "inertia": t.inertia * 1e-08, "twist": 1.6 * t.inertia * 1e-08, "modulus": t.modulus});
      [this.tube, this.under] = [hollow(k.beam), hollow(k.end_rail)];
      this.thin = ({"young": 205000000.0, "area": 0.00051, "inertia": 3e-07, "twist": 1e-08, "modulus": 7.5});
      feet = (wall) => P.each(k.layout()).filter((p) => P.same(p.wall, wall)).flatMap((p) => P.each(ACROSS).map((s) => p.start + s * p.width));
      this.stands = lines([k.T + 0.05, ...P.range(1, k.stands - 1).map((i) => i * k.S), k.L - k.T - 0.05]);
      more = P.range(1, k.design.anchors[this.site].at_corners);
      corners = [...P.each(more).map((i) => this.stands[0] + 0.45 * i), ...P.each(more).map((i) => this.stands.at(-1) - 0.45 * i)];
      outer = [...P.each(this.stands), ...P.each(corners)];
      [this.base, this.anchors] = [({}), []];
      for ([side, x, anchors] of [["left", 0.05, outer], ["middle", k.B, this.stands], ["right", k.W - 0.05, outer]]) {
        cuts = [...P.each(this.rows), ...P.each(anchors), ...P.each(side !== "middle" ? feet(side) : [])];
        line = this.line(lines(cuts), (z) => [x, this.y_tube, z], this.tube, "base tube");
        this.base[side] = line;
        a = k.anchor(this.site, side === "middle" ? "middle" : "edge");
        inner = a.shaft - 2 * a.wall;
        [bends, area] = [pi / 64 * (a.shaft ** 4 - inner ** 4), pi / 4 * (a.shaft ** 2 - inner ** 2)];
        shaft = ({"young": 205000000.0, "area": area, "inertia": bends, "twist": 2 * bends, "modulus": bends / (a.shaft / 2) * 1000000.0});
        for (z of P.each(anchors)) {
          i = this.on(line, z);
          foot = this.f.node(x, -1.5 * a.shaft - 0.25, z);
          this.f.beam(foot, i, shaft, "ground screw");
          got = this.join(foot, -1, this.f.nodes[foot], [GROUND, SCREW_UP, GROUND], "ground screw", -1);
          for ([arm, way] of [[[0.0, -1.0, 0.0], [1.0, 0.0, 0.0]], [[0.0, -1.0, 0.0], [0.0, 0.0, 1.0]], [[1.0, 0.0, 0.0], [0.0, 0.0, 1.0]]]) {
            got.push(this.f.spring(foot, arm, -1, arm, way, GROUND, "ground screw"));
          }
          this.anchors.push(({"side": side, "z": z, "a": a, "springs": got}));
        }
      }
      this.end_rail = ({});
      both = [...P.each(this.net), ...P.each(this.net).map((v) => k.W - v)];
      for ([end, z] of [["near", 0.03], ["far", k.L - 0.03]]) {
        if (P.truthy(k.railed)) {
          rail = this.line(lines([...P.each(feet(end)), ...P.each(both)]), (x) => [x, this.y_tube, z], this.under, "tube under an end wall");
          this.end_rail[end] = rail;
          for (side of P.each(this.base)) {
            j = P.item(this.base[side].nodes, end === "near" ? 0 : -1);
            for (y of [-0.04, 0.04]) {
              [x, , there] = this.f.nodes[j];
              this.join(this.on(rail, x), j, [x, this.y_tube + y, there], [HARD, HARD, HARD], "tube under an end wall");
            }
          }
        }
      }
    }
    floor() {
      let k, side, edge, way, before, i, z, wide, g, j, share, there, node, line, x, stiff;
      k = this.k;
      for ([side, edge, way] of [["left", 0.0, 1.0], ["right", k.W, -1.0]]) {
        before = null;
        let end8;
        for (i = 0, end8 = k.rows; i < end8; i += 1) {
          [z, wide] = [k.seams[i], k.seams[i + 1] - k.seams[i]];
          g = this.plate("floor", side, [edge, this.y_floor, z], [way, 0.0, 0.0], [0.0, 0.0, 1.0], this.net, P.each(ACROSS).map((s) => s * wide));
          let end9;
          for (j = 0, end9 = 3; j < end9; j += 1) {
            [share, there] = [wide * QUARTERS[j], z + g.vs[j]];
            for ([node, line, x, stiff] of [[g.at[0][j], this.base[side], edge + way * 0.05, HARD], [g.at.at(-1)[j], this.base.middle, k.B - way * 0.03, FIRM]]) {
              this.join(node, this.on(line, there), [x, this.y_tube + k.beam_wide / 2, there], [FIRM * share, stiff * share, FIRM * share], "floor on its tubes", -1);
            }
          }
          if (P.truthy(before)) {
            this.seam(P.each(before.at).map((row) => row[2]), P.each(g.at).map((row) => row[0]), [0.0, 1.0, 0.0], [0.0, 0.0, 1.0], halves(g.us));
          }
          this.channels(g, i, k.floor_T);
          before = g;
        }
      }
    }
    around(role, point) {
      let out, g, row, i, p;
      out = [];
      for (g of P.each(this.panels)) {
        if (P.same(g.role, role)) {
          for (row of P.each(g.at)) {
            for (i of P.each(row)) {
              p = this.f.nodes[i];
              out.push([hypot(p[0] - point[0], p[2] - point[2]), i]);
            }
          }
        }
      }
      return out;
    }
    closest(role, point) {
      let best, pair;
      best = [1000000000.0, -1];
      for (pair of P.each(this.around(role, point))) {
        if (pair[0] < best[0] - 1e-09) {
          best = pair;
        }
      }
      return best[1];
    }
    spot(wall, along, y, off = 0.0) {
      let k, half;
      [k, half] = [this.k, this.k.T / 2];
      return ({"left": [half - off, y, along], "right": [k.W - half + off, y, along], "near": [along, y, half - off], "far": [along, y, k.L - half + off]})[wall];
    }
    walls() {
      let k, cut, wall, before, long_wall, u, p, wide, us, vs, hole, o, low, high, own, g, one, first, other, there, a, b, heights, i;
      [k, cut] = [this.k, this.k.design];
      for (wall of P.each(OUTWARD)) {
        [before, long_wall] = [null, P.has(["left", "right"], wall)];
        u = P.truthy(long_wall) ? [0.0, 0.0, 1.0] : [1.0, 0.0, 0.0];
        for (p of P.each(k.layout()).filter((p) => P.same(p.wall, wall))) {
          [wide, us, vs, hole] = [p.width, P.each(ACROSS).map((s) => s * p.width), P.each(UP_A_WALL).map((s) => s * k.H), null];
          if (P.truthy(p.opening)) {
            o = p.opening === "window" ? cut.windows : cut.door;
            low = p.opening === "window" ? o.sill - STRIP : 0.0;
            high = low + o.height;
            hole = [(wide - o.width) / 2, (wide + o.width) / 2, low, high];
            own = [0.0, low, high, k.H];
            [us, vs] = [lines([0, hole[0], wide / 2, hole[1], wide]), lines([...P.each(own), ...P.each(vs).filter((v) => P.min(P.each(own).map((o) => Math.abs(v - o))) > 0.15)])];
          } else if (!P.truthy(long_wall) && !P.truthy(k.tied)) {
            us = lines([...P.each(us), ...[k.B - 0.15, k.B + 0.15].filter((x) => 0.05 < x - p.start && x - p.start < wide - 0.05).map((x) => x - p.start)]);
          }
          g = this.plate("wall", wall, this.spot(wall, p.start, this.y_foot), u, [0.0, 1.0, 0.0], us, vs, hole);
          g.start = p.start;
          if (P.truthy(hole)) {
            this.frame(g);
          }
          if (!P.truthy(k.pressed)) {
            this.angles(g, P.truthy(long_wall) || !P.truthy(k.railed) ? 0.06 : 0.12);
          }
          this.stand(g, wall);
          if (P.truthy(before)) {
            this.wall_seam(before, g);
            if (!P.truthy(long_wall) && P.truthy(k.design.end_walls["plates_" + this.site])) {
              this.link(before, g);
            }
          }
          before = g;
        }
      }
      for ([one, first, other, there] of P.each(P.truthy(k.straight) ? [["near", true, "left", true], ["near", false, "right", true], ["far", true, "left", false], ["far", false, "right", false]] : [["right", true, "near", false], ["near", true, "left", true], ["left", false, "far", true], ["far", false, "right", false]])) {
        [a, b] = [this.edge(one, first), this.edge(other, there)];
        heights = P.each(b).map((j) => this.f.nodes[j][1]);
        for (i of P.each(a)) {
          this.join(i, b[nearest(heights, this.f.nodes[i][1])], this.f.nodes[i], [SOFT / 2, 0, SOFT / 2], "corner");
        }
      }
    }
    link(a, b) {
      let high, i, j, got;
      high = this.y_foot + 0.65 * this.k.H;
      [i, j] = [a.at.at(-1), b.at[0]].map((edge) => P.min(P.each(edge).filter((n) => n >= 0), (n) => Math.abs(this.f.nodes[n][1] - high)));
      got = this.join(i, j, this.f.nodes[i], [PIN, PIN, 0], "plate between end wall panels");
      this.pins.push(({"name": "Pins between the end walls' panels", "springs": [got[0], got[1]], "holds": CATALOG.finish.link_kn}));
    }
    angles(g, tall) {
      let t, out, s, row, up, i, a, b;
      [t, out] = [0.0015, OUTWARD[g.name]];
      s = ({"young": 205000000.0, "area": (tall + 0.06) * t, "inertia": t * tall ** 3 / 12, "twist": 1e-10, "modulus": t * tall ** 2 / 6 * 1000000.0});
      for ([row, up] of [[0, tall / 2], [P.len(g.vs) - 1, -tall / 2]]) {
        let end10;
        for (i = 0, end10 = P.len(g.us) - 1; i < end10; i += 1) {
          [a, b] = [g.at[i][row], g.at[i + 1][row]];
          if (a >= 0 && b >= 0) {
            this.f.beam(a, b, s, "wall angle", [out[0] * this.k.T / 2, up, out[2] * this.k.T / 2]);
          }
        }
      }
    }
    frame(g) {
      let t, lip, deep, inertia, s, left, right, low, high, i, j, x, y;
      [t, lip, deep] = [GLASS_FIBRE.thick, GLASS_FIBRE.lip, this.k.T];
      inertia = t * deep ** 3 / 12 + 2 * lip * t * (deep / 2) ** 2;
      s = ({"young": GLASS_FIBRE.young, "area": (deep + 2 * lip) * t, "inertia": inertia, "twist": 1e-09, "modulus": inertia / (deep / 2) * 1000000.0});
      [left, right, low, high] = g.hole;
      let end11;
      for (i = 0, end11 = P.len(g.us); i < end11; i += 1) {
        let end12;
        for (j = 0, end12 = P.len(g.vs); j < end12; j += 1) {
          [x, y] = [g.us[i], g.vs[j]];
          if (j + 1 < P.len(g.vs) && (Math.abs(x - left) < 1e-06 || Math.abs(x - right) < 1e-06) && (low - 1e-06 <= y && y < high - 1e-06)) {
            this.f.beam(g.at[i][j], g.at[i][j + 1], s, "frame");
          }
          if (i + 1 < P.len(g.us) && (Math.abs(y - high) < 1e-06 || low > 0 && Math.abs(y - low) < 1e-06) && (left - 1e-06 <= x && x < right - 1e-06)) {
            this.f.beam(g.at[i][j], g.at[i + 1][j], s, "frame");
          }
        }
      }
    }
    edge(wall, first) {
      let there;
      there = P.each(this.panels).filter((g) => P.same(g.name, wall) && g.role === "wall");
      return P.truthy(first) ? there[0].at[0] : there.at(-1).at.at(-1);
    }
    wall_seam(a, b) {
      let one, other, across, heights, own;
      [one, other, across] = [a.at.at(-1), b.at[0], a.u];
      if (P.len(one) > P.len(other)) {
        [one, other, across] = [other, one, P.each(across).map((v) => -v)];
      }
      [heights, own] = [P.each(other).map((j) => this.f.nodes[j][1]), P.each(one).map((i) => this.f.nodes[i][1])];
      this.seam(one, P.each(own).map((y) => other[nearest(heights, y)]), a.normal, across, halves(own));
    }
    stand(g, wall) {
      let k, below, outer, inner, i, share, node, along, under, mate, slide;
      k = this.k;
      below = P.has(this.base, wall) ? this.base[wall] : P.get(this.end_rail, wall);
      [outer, inner] = P.truthy(k.pressed) ? [2 * FIRM, FIRM] : [HARD, SOFT * k.T / 2 / k.floor_T];
      for ([i, share] of P.zip(P.range(P.len(g.us)), halves(g.us))) {
        [node, along] = [g.at[i][0], g.start + g.us[i]];
        if (node < 0) {
          continue;
        }
        under = this.closest("floor", this.spot(wall, along, this.y_foot));
        mate = P.truthy(below) ? this.on(below, along) : under;
        this.join(node, mate, this.spot(wall, along, this.y_foot, k.T / 2), [0, (P.truthy(below) ? outer : FIRM) * share, 0], "wall foot, outer skin", -1, "press");
        this.join(node, under, this.spot(wall, along, this.y_foot, 0.01 - k.T / 2), [0, inner * share, 0], "wall foot, inner skin", -1, "press");
        slide = this.join(node, under, this.spot(wall, along, this.y_foot), [FIRM * share, 0, FIRM * share], "wall foot, sideways");
        this.rivets("Wall panels' feet, riveted", `${wall} ${P.format(g.start, ".2f")}`, slide, share);
      }
    }
    roof() {
      let k, side, edge, way, before, i, z, wide, g, outer, inner, wall, share, node, along, over, above, slide;
      k = this.k;
      for ([side, edge, way] of [["left", 0.0, 1.0], ["right", k.W, -1.0]]) {
        before = null;
        let end13;
        for (i = 0, end13 = k.rows; i < end13; i += 1) {
          [z, wide] = [k.seams[i], k.seams[i + 1] - k.seams[i]];
          g = this.plate("roof", side, [edge, this.y_eaves + k.roof_T / 2 * this.steep, z], [way / this.steep, k.fall / this.steep, 0.0], [0.0, 0.0, 1.0], P.each(this.net).map((s) => s * this.steep), P.each(ACROSS).map((s) => s * wide));
          if (P.truthy(before)) {
            this.seam(P.each(before.at).map((row) => row[2]), P.each(g.at).map((row) => row[0]), g.normal, [0.0, 0.0, 1.0], halves(g.us));
          }
          this.channels(g, i, k.roof_T);
          before = g;
        }
      }
      [outer, inner] = P.truthy(k.pressed) ? [2 * FIRM, FIRM] : [HARD, SOFT * k.T / 2 / k.roof_T];
      for (g of P.each(this.panels).filter((g) => g.role === "wall")) {
        wall = g.name;
        for ([i, share] of P.zip(P.range(P.len(g.us)), halves(g.us))) {
          [node, along] = [g.at[i].at(-1), g.start + g.us[i]];
          over = this.y_eaves + (P.has(this.base, wall) ? 0 : k.fall * Math.min(along, k.W - along));
          above = this.closest("roof", this.spot(wall, along, over));
          this.join(node, above, this.spot(wall, along, over, k.T / 2), [0, outer * share, 0], "wall head, outer skin", 1, "press");
          this.join(node, above, this.spot(wall, along, over, 0.01 - k.T / 2), [0, inner * share, 0], "wall head, inner skin", 1, "press");
          slide = this.join(node, above, this.spot(wall, along, this.y_head), [FIRM * share, 0, FIRM * share], "wall head, sideways");
          this.rivets("Wall panels' heads, riveted", `${wall} ${P.format(g.start, ".2f")}`, slide, share);
        }
      }
    }
    ridge() {
      let k, f, slopes, a, b, i, j, part, top, side, way, g, node, share, t, under, over, both, x, end, z, there, p, far, q, got, bend;
      [k, f] = [this.k, this.f];
      [this.beam, this.posts, this.studs] = [null, [], []];
      slopes = Object.fromEntries(["left", "right"].map((side) => [side, P.each(this.panels).filter((g) => g.role === "roof" && P.same(g.name, side))]));
      if (P.truthy(k.tied)) {
        for ([a, b] of P.zip(slopes.left, slopes.right)) {
          for ([i, j, part] of P.zip(a.at.at(-1), b.at.at(-1), QUARTERS)) {
            this.join(i, j, f.nodes[i], [FIRM * part, FIRM * part, FIRM * part], "ridge hinge");
          }
        }
        return;
      }
      top = this.y_eaves + k.rise;
      this.beam = this.line(lines([...P.each(this.rows), ...P.each(this.stands)]), (z) => [k.B, top - k.beam_wide / 2, z], this.tube, "middle beam");
      for ([side, way] of [["left", -1], ["right", 1]]) {
        for (g of P.each(slopes[side])) {
          let end14;
          for (j = 0, end14 = 3; j < end14; j += 1) {
            [node, share] = [g.at.at(-1)[j], g.vs.at(-1) * QUARTERS[j]];
            t = this.on(this.beam, f.nodes[node][2]);
            if (P.truthy(k.pinned)) {
              this.join(node, t, [k.B + way * 0.03, top, f.nodes[t][2]], [SLIP, FIRM * share, SLIP], "roof on the middle beam", -1, "press");
              continue;
            }
            under = this.join(node, t, [k.B + way * 0.03, top, f.nodes[t][2]], [FIRM / 2 * share, FIRM * share, FIRM / 2 * share], "roof on the middle beam", -1);
            over = this.join(node, t, [k.B + way * 0.03, top + k.roof_T, f.nodes[t][2]], [FIRM / 2 * share, 0, FIRM / 2 * share], "roof on the middle beam");
            both = 2 * bolt_in_skins(this.strength.steel * 1000.0) * QUARTERS[j];
            this.watch("Roof bolts M10, sideways", `${side} ${g.at[0][0]}`, [under[0], under[2], over[0], over[2]], both);
          }
        }
      }
      for (g of P.each(this.panels).filter((g) => g.role === "wall" && P.has(["near", "far"], g.name))) {
        let end15;
        for (i = 0, end15 = P.len(g.us); i < end15; i += 1) {
          x = g.start + g.us[i];
          if ((P.truthy(k.straight) ? 0.02 : 0.146) < Math.abs(x - k.B) && Math.abs(x - k.B) < 0.154 || Math.abs(x - k.B) < 0.004 && P.truthy(k.straight)) {
            end = P.item(this.beam.nodes, g.name === "near" ? 0 : -1);
            this.join(g.at[i].at(-1), end, this.spot(g.name, x, this.y_head), [FIRM / 2, HARD / 8, FIRM / 2], "end of the middle beam", 1, "press");
          }
        }
      }
      for (z of P.each(P.truthy(k.design.frame.end_posts) ? this.stands : this.stands.slice(1, -1))) {
        [i, j] = [this.on(this.base.middle, z), this.on(this.beam, z)];
        this.posts.push(this.join(i, j, f.nodes[j], [0, 205000000.0 * k.post.area * 0.0001 / k.post_long, 0], "post")[1]);
      }
      if (P.truthy(k.pinned)) {
        for (z of P.each(k.stud_joints(this.site)).map((i) => this.seams[i])) {
          there = Math.min(Math.max(z, 0.06), k.L - 0.06);
          [p, t] = [f.node(k.B, top + k.roof_T, there), this.on(this.beam, there)];
          for ([far, q] of P.each(this.around("roof", [k.B, 0.0, z]))) {
            if (far < 0.02) {
              got = this.join(p, q, [k.B, f.nodes[q][1], there], [PIN, 10000.0, PIN], "ridge plate", -1, "press");
              this.pins.push(({"name": "Pins at the roof panels' corners", "springs": [got[0], got[2]], "holds": CATALOG.finish.corner_kn}));
            }
          }
          bend = 12 * 193000000.0 * pi / 64 * 0.0103 ** 4 / k.roof_T ** 3;
          this.join(p, t, f.nodes[t], [bend, LOOSE, bend], "ridge stud");
          over = [0.0, 0.0, there - f.nodes[t][2]];
          this.studs.push(f.spring(p, [0.0, 0.0, 0.0], t, over, [0.0, -1.0, 0.0], 193000000.0 * 8.43e-05 / (k.roof_T + 0.1), "ridge stud", "pull", SNUG));
        }
      }
    }
    rod_places(wall) {
      let k, joints;
      [k, joints] = [this.k, this.wall_joints[wall]];
      return P.has(this.base, wall) ? lines([...P.each(k.rod_joints(this.site).slice(1, -1)).map((i) => joints[i]), 0.06, k.L - 0.06]) : joints.slice(1, -1);
    }
    rod_top(wall, v) {
      let k, high;
      k = this.k;
      high = this.y_eaves + k.roof_T * this.steep + (P.has(this.base, wall) ? 0 : k.fall * Math.min(v, k.W - v));
      return this.spot(wall, v, high, k.T / 2 + OUT);
    }
    rod(wall, v, i) {
      let f, k, below, j, p, q, stiff;
      [f, k] = [this.f, this.k];
      below = P.has(this.base, wall) ? this.base[wall] : P.get(this.end_rail, wall);
      j = P.truthy(below) ? this.on(below, v) : this.closest("floor", this.rod_top(wall, v));
      [p, q] = [f.nodes[i], f.nodes[j]];
      stiff = 205000000.0 * k.rod.area * 1e-06 / (this.y_eaves + k.roof_T - this.y_tube);
      this.rods.push(({"spring": f.spring(i, [0.0, 0.0, 0.0], j, [p[0] - q[0], 0.0, p[2] - q[2]], [0.0, -1.0, 0.0], stiff, "rod", "pull", SNUG), "wall": wall, "at": v}));
    }
    tie(i, j) {
      let arm;
      arm = [0.0, this.y_eaves - this.f.nodes[i][1], 0.0];
      this.ties.push(this.f.spring(i, arm, j, arm, [1.0, 0.0, 0.0], 205000000.0 * this.k.tie.area * 0.0001 / this.k.W, "tie across"));
    }
    plates_and_rods() {
      let k, f, tops, wall, normal, v, top, p, beside, far, q, got, y, i, j;
      [k, f] = [this.k, this.f];
      [this.ties, tops] = [[], ({})];
      for (wall of P.each(OUTWARD)) {
        normal = P.has(this.base, wall) ? 0 : 2;
        tops[wall] = [];
        for (v of P.each(this.rod_places(wall))) {
          top = this.rod_top(wall, v);
          p = f.node(...P.each(top));
          tops[wall].push(p);
          beside = P.sorted(P.each(this.around("roof", top)).filter((pair) => pair[0] < 0.2), undefined, false);
          for ([far, q] of P.each(beside)) {
            if (far < beside[0][0] + 0.02) {
              got = this.join(p, q, [top[0], f.nodes[q][1], top[2]], [PIN, 0, PIN], "plate over a rod");
              this.pins.push(({"name": "Pins at the roof panels' corners", "springs": [got[0], got[2]], "holds": CATALOG.finish[P.truthy(k.tied) && normal === 0 ? "lip_backed_kn" : "lip_kn"]}));
              this.join(p, q, this.spot(wall, v, top[1], k.T / 2 - 0.01), [0, 10000.0, 0], "plate over a rod", -1, "press");
              for (y of [0.0, -0.1]) {
                this.join(p, q, this.spot(wall, v, top[1] + y, k.T / 2), [normal === 0 ? LEG : 0, 0, normal === 2 ? LEG : 0], "plate over a rod");
              }
            }
          }
          this.join(p, this.closest("roof", top), top, [0, LOOSE, 0], "plate over a rod");
          this.rod(wall, v, p);
        }
      }
      if (P.truthy(k.tied)) {
        for ([i, j] of P.zip(tops.left, tops.right)) {
          this.tie(i, j);
        }
      }
    }
    rails_and_rods() {
      let k, f, rails, wall, axis, rods, net, rail, i, share, there, top, node, got, lip, part, v, one, other, far, j, z;
      [k, f] = [this.k, this.f];
      [rails, this.ties] = [({}), []];
      for (wall of P.each(OUTWARD)) {
        [axis, rods] = [P.has(this.base, wall) ? 2 : 0, this.rod_places(wall)];
        net = P.has(this.base, wall) ? this.rows : [...P.each(this.net), ...P.each(this.net).map((v) => k.W - v)];
        rail = this.line(lines([...P.each(rods), ...P.each(net)]), (v) => this.rod_top(wall, v), this.thin, "eaves rail");
        rails[wall] = rail;
        for ([i, share] of P.zip(P.range(P.len(rail.at)), halves(rail.at))) {
          there = rail.at[i];
          top = this.rod_top(wall, there);
          node = this.closest("roof", top);
          if (Math.abs(f.nodes[node][axis] - there) < 0.03) {
            got = this.join(rail.nodes[i], node, this.spot(wall, there, top[1], k.T / 2 - 0.01), [FIRM * share, HARD * share, FIRM * share], "eaves rail", -1, "press");
            lip = this.join(rail.nodes[i], node, this.spot(wall, there, top[1] - 0.1, k.T / 2), [axis === 0 ? 0 : FIRM * share, 0, axis === 2 ? 0 : FIRM * share], "eaves rail");
            if (P.has(this.base, wall)) {
              part = P.sum(P.each(k.seams).filter((seam) => seam < there - 0.01).map((seam) => 1));
              this.watch("Roof bolts M10, sideways", `${wall} eaves ${part}`, [got[0], got[2], lip[0], -1], 2 * bolt_in_skins(this.strength.steel * 1000.0) * share / k.A);
            }
          }
        }
        for (v of P.each(rods)) {
          this.rod(wall, v, this.on(rail, v));
        }
      }
      for ([one, other, far] of [["left", "near", false], ["right", "near", false], ["left", "far", true], ["right", "far", true]]) {
        [i, j] = [P.item(rails[one].nodes, P.truthy(far) ? -1 : 0), P.item(rails[other].nodes, one === "left" ? 0 : -1)];
        this.join(i, j, f.nodes[i], [HARD, HARD, HARD], "corner of the eaves rail");
      }
      if (P.truthy(k.tied)) {
        for (z of P.each(this.seams.slice(1, -1))) {
          this.tie(this.on(rails.left, z), this.on(rails.right, z));
        }
      }
    }
    diagonal_rods() {
      let k, f, long, wall, start, edge, low, high, n;
      [k, f] = [this.k, this.f];
      if (P.truthy(k.design.end_walls["rods_" + this.site])) {
        long = hypot(3 * k.A, k.H);
        for ([wall, start] of [["near", 0.0], ["far", k.W - 3 * k.A]]) {
          edge = (x, top) => P.min(P.each(this.panels).filter((g) => P.same(g.name, wall) && g.role === "wall").flatMap((g) => P.each(g.at).flatMap((row) => [P.truthy(top) ? row.at(-1) : row[0]].filter((i) => i >= 0).map((i) => [Math.abs(f.nodes[i][0] - x), i]))), (pair) => pair[0])[1];
          for ([low, high] of [[start, start + 3 * k.A], [start + 3 * k.A, start]]) {
            n = f.spring(edge(low, false), [0.0, 0.0, 0.0], edge(high, true), [0.0, 0.0, 0.0], [(high - low) / long, k.H / long, 0.0], 205000000.0 * 5.8e-05 / long, "diagonal rod", "pull");
            this.rods.push(({"spring": n, "wall": "diagonal", "at": low}));
          }
        }
      }
    }
    push(loads, node, x, y, z) {
      let name, forces;
      name = `n${node}`;
      if (!P.has(loads, name)) {
        loads[name] = [node, [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]];
      }
      forces = loads[name][1];
      forces[0] += x;
      forces[1] += y;
      forces[2] += z;
    }
    spread(loads, g, way, amount) {
      let beside, c, total, nodes, n;
      beside = P.range(P.len(g.us)).flatMap((i) => P.range(P.len(g.vs)).flatMap((j) => [g.at[i][j]].filter((n) => n >= 0 && P.truthy(g.hole) && (Math.abs(g.us[i] - g.hole[0]) < 1e-06 || Math.abs(g.us[i] - g.hole[1]) < 1e-06) && (g.hole[2] - 1e-06 <= g.vs[j] && g.vs[j] <= g.hole[3] + 1e-06))));
      for (c of P.each(g.cells)) {
        [total, nodes] = [amount(c.middle) * c.area, c.element >= 0 ? c.corners : beside];
        for (n of P.each(nodes)) {
          this.push(loads, n, way[0] * total / P.len(nodes), way[1] * total / P.len(nodes), way[2] * total / P.len(nodes));
        }
      }
    }
    weight(loads, factor, way = [0.0, -1.0, 0.0], fittings = 0.0) {
      let s, down, own, g, e, half, n;
      [s, down] = [this.strength, P.each(way).map((v) => v * factor)];
      own = ({"wall": s.panel_load, "roof": s.roof_load, "floor": s.floor_load + fittings});
      for (g of P.each(this.panels)) {
        this.spread(loads, g, down, (at) => own[g.role]);
      }
      for (e of P.each(this.f.elements)) {
        if (e.kind === "beam" && P.has(["base tube", "middle beam", "eaves rail", "tube under an end wall"], e.about)) {
          half = e.s.area * 7850 * G / 1000.0 * e.a / 2;
          for (n of P.each(e.at)) {
            this.push(loads, n, down[0] * half, down[1] * half, down[2] * half);
          }
        }
      }
    }
    on_roof(loads, left, right) {
      let g;
      for (g of P.each(this.panels)) {
        if (g.role === "roof") {
          this.spread(loads, g, [0.0, -1 / this.steep, 0.0], (at) => g.name === "left" ? left : right);
        }
      }
    }
    wind(loads, Q, inside, along = false) {
      let k, deep, first, last, g, front, share, up, lift, edge, role, high, nodes, i;
      k = this.k;
      deep = 0.6;
      [first, last] = P.truthy(along) ? ["near", "far"] : ["left", "right"];
      for (g of P.each(this.panels)) {
        if (g.role === "floor") {
          this.spread(loads, g, [0.0, -1.0, 0.0], (at) => Q * (inside - 0.3));
        } else if (g.role === "wall") {
          front = (at) => P.truthy(along) ? at[2] : at[0];
          share = P.same(g.name, first) ? 0.8 : P.same(g.name, last) ? -0.5 : null;
          this.spread(loads, g, OUTWARD[g.name], (at) => Q * (inside - (share != null ? share : front(at) < 1.2 ? -1.2 : -0.8)));
        } else {
          up = [(g.name === "left" ? -1 : 1) * k.fall / this.steep, 1 / this.steep, 0.0];
          lift = (at) => {
            let front, aside, outside;
            [front, aside] = P.truthy(along) ? [at[2], Math.min(at[0], k.W - at[0])] : [at[0], Math.min(at[2], k.L - at[2])];
            outside = front < deep ? aside < 1.5 ? 1.8 : 1.2 : front < 3.0 ? 0.7 : 0.2;
            return Q * (inside + outside);
          };
          this.spread(loads, g, up, lift);
        }
      }
      edge = Q * BOTH_SIDES * (P.truthy(along) ? k.W : k.L);
      for ([role, high] of [["floor", k.floor_T + k.beam_wide], ["roof", k.roof_T + (!P.truthy(along) ? k.rise / 2 : 0)]]) {
        nodes = P.each(this.panels).filter((g) => P.same(g.role, role)).flatMap((g) => P.each(g.at).flatMap((row) => P.each(row).map((i) => i)));
        for (i of P.each(nodes)) {
          this.push(loads, i, P.truthy(along) ? 0.0 : edge * high / P.len(nodes), 0.0, P.truthy(along) ? edge * high / P.len(nodes) : 0.0);
        }
      }
    }
    cases() {
      let goal, out, gust, fittings, people, Q, name, inside, along, loads, right, way;
      [goal, out] = [this.world.goal, []];
      [gust, fittings, people] = [goal["gust_" + this.site], this.world.loads.fittings, goal.floor_load];
      Q = gust_pressure(gust) * ON_WIND;
      for ([name, inside, along] of [["storm", INSIDE_BROKEN, false], ["storm, windows whole", -0.3, false], ["storm along the house", INSIDE_BROKEN, true]]) {
        loads = ({});
        this.weight(loads, HOLDING_DOWN);
        this.wind(loads, Q, inside, along);
        out.push(({"name": name, "loads": loads, "weeks": false}));
      }
      for ([name, right] of [["snow", 1.0], ["snow on one side", 0.5]]) {
        loads = ({});
        this.weight(loads, ON_DEAD, undefined, fittings);
        this.on_roof(loads, ON_LIVE * goal.snow, ON_LIVE * goal.snow * right);
        out.push(({"name": name, "loads": loads, "weeks": true}));
      }
      loads = ({});
      this.weight(loads, ON_DEAD, undefined, fittings + ON_LIVE / ON_DEAD * people);
      out.push(({"name": "crowd", "loads": loads, "weeks": false}));
      for ([name, way] of [["earthquake across", [1.0, 0.0, 0.0]], ["earthquake along", [0.0, 0.0, 1.0]]]) {
        loads = ({});
        this.weight(loads, 1.0, undefined, fittings);
        this.weight(loads, this.world.loads.quake, way, fittings);
        out.push(({"name": name, "loads": loads, "weeks": false}));
      }
      return out;
    }
    solve(case_) {
      let got;
      got = this.f.solve(P.each(Object.values(case_.loads)));
      return ({...got, "name": case_.name, "shares": this.shares(got, case_.weeks), "elements": this.used(got, case_.weeks), ...this.moved(got)});
    }
    used(got, weeks) {
      let out, load, more, e, foam, skins, core, hold, times, g, bands, c, cells, mean;
      out = [];
      load = ON_DEAD * this.strength.roof_load + ON_LIVE * this.world.goal.snow;
      more = P.truthy(this.k.tied) && P.truthy(weeks) ? this.strength.bulge(load * this.k.B ** 2 / 2 / this.k.rise) : 1;
      for (e of P.each(this.f.elements)) {
        if (e.kind === "beam") {
          out.push([0.0, 0.0]);
          continue;
        }
        foam = this.foam[e.about];
        [skins, core] = this.f.skin_stress(e, got.shifts);
        [hold, times] = [foam.core * (P.truthy(weeks) && e.about === "roof" ? foam.weeks : 1), e.about === "roof" ? more : 1];
        out.push([times * P.max(P.each(skins).map(([pressed, mises]) => Math.max(pressed / foam.skin, mises / (250 / 1.1)))), times * core / hold]);
      }
      for (g of P.each(this.panels)) {
        bands = ({});
        for (c of P.each(g.cells)) {
          if (!P.truthy(g.hole)) {
            P.setdefault(bands, `${P.format(c.middle[g.role === "wall" ? 1 : 0], ".3f")}`, []).push(c);
          }
        }
        for (cells of Object.values(bands)) {
          mean = P.sum(P.each(cells).map((c) => out[c.element][1] * c.area)) / P.sum(P.each(cells).map((c) => c.area));
          for (c of P.each(cells)) {
            out[c.element][1] = mean;
          }
        }
      }
      return out;
    }
    shares(got, weeks) {
      let k, pulls, out, note, used, g, who, c, e, name, springs, spring, pin, rows, w, row, x, y, carried, holds, a;
      [k, pulls, out] = [this.k, got.pulls, ({})];
      note = (name, share) => {
        out[name] = Math.max(P.get(out, name, 0.0), share);
      };
      used = this.used(got, weeks);
      for (g of P.each(this.panels)) {
        who = ({"floor": "Floor panels", "roof": "Roof panels", "wall": P.truthy(g.hole) ? "Panels round the openings" : "Wall panels"})[g.role];
        for (c of P.each(g.cells)) {
          if (c.element >= 0) {
            note(who + ": skin", used[c.element][0]);
            note(who + ": foam", used[c.element][1]);
          }
        }
      }
      for (e of P.each(this.f.elements)) {
        if (e.kind === "beam") {
          note(TUBES[e.about], this.tube_share(e, got.shifts));
        }
      }
      for ([name, springs] of P.each(this.straight_parts())) {
        for (spring of P.each(springs)) {
          note(name, this.pull_share(name, pulls[spring]));
        }
      }
      for (spring of P.each(this.studs)) {
        note("Ridge studs", pulls[spring] / CATALOG.finish.stud_kn);
      }
      for (pin of P.each(this.pins)) {
        note(pin.name, hypot(...P.each(pin.springs).map((n) => pulls[n])) / pin.holds);
      }
      rows = ({});
      for (w of P.each(this.watched)) {
        row = P.setdefault(rows, `${w.name}: ${w.row}`, [w.name, 0.0, 0.0, 0.0, 0.0]);
        [x, y] = [0, 1].map((part) => P.sum(P.each(P.slice(w.springs, part, undefined, 2)).filter((n) => n >= 0).map((n) => pulls[n])));
        row[1] += hypot(x, y);
        row[2] += w.holds;
        row[3] += x;
        row[4] += y;
      }
      for ([name, carried, holds, x, y] of Object.values(rows)) {
        note(name, (name.startsWith("Roof bolts") ? hypot(x, y) : carried) / holds);
      }
      for (a of P.each(this.anchors)) {
        note("Ground screws, pulled", Math.max(0.0, pulls[a.springs[1]]) / (a.a.pull_test / SAFETY));
      }
      return out;
    }
    tube_share(e, shifts) {
      let forces, s, about, pull, bend;
      [forces, s, about] = [this.f.beam_forces(e, shifts), e.s, e.about];
      [pull, bend] = [Math.abs(forces.pull) / s.area / 1000.0, P.max(forces.moments) / s.modulus * 1000.0];
      if (about === "frame") {
        return Math.max((pull + bend) / GLASS_FIBRE.bends, hypot(...P.each(forces.shears)) / (GLASS_FIBRE.thick * this.k.T * GLASS_FIBRE.shears * 1000.0));
      }
      if (about === "wall angle") {
        return pull / (250 / 1.1);
      }
      return (pull + bend) / (about === "edge channel" ? 250 / 1.1 : STEEL_TUBE);
    }
    straight_parts() {
      return [["Upright rods", P.each(this.rods).filter((rod) => rod.wall !== "diagonal").map((rod) => rod.spring)], ["Diagonal rods", P.each(this.rods).filter((rod) => rod.wall === "diagonal").map((rod) => rod.spring)], ["Ties across the eaves", this.ties], ["Posts", this.posts]];
    }
    pull_share(name, n) {
      let k;
      k = this.k;
      if (name === "Posts") {
        return Math.max(0.0, -n) / this.strength.post_holds();
      }
      if (name === "Ties across the eaves") {
        return n > 0 ? n / (k.tie.area * 0.0001 * STEEL_TUBE * 1000.0) : -n / this.strength.tie_buckles();
      }
      return n / (name === "Diagonal rods" ? CATALOG.rod["M10 strong"].strength : k.rod.strength);
    }
    bent(got, times) {
      let k, shifts, panels, sticks, half, wide, place, still, e, share, name, springs, n, i, j, p, q, arm;
      [k, shifts, panels, sticks] = [this.k, got.shifts, [], []];
      half = ({"wall": k.T / 2, "roof": k.roof_T / 2, "floor": k.floor_T / 2});
      wide = ({"ground screw": k.anchor(this.site, "edge").shaft / 2, "eaves rail": 0.015, "tube under an end wall": P.int(k.design.frame.end_rail.split("x")[0]) / 2000});
      place = (i, arm) => P.zip(this.f.nodes[i], arm, shifts[i]).map(([p, a, s]) => p + a + times * s);
      still = [0.0, 0.0, 0.0];
      for ([e, share] of P.zip(this.f.elements, got.elements)) {
        if (e.kind === "panel") {
          panels.push([({"wall": "Wall panel", "roof": "Roof panel", "floor": "Floor panel"})[e.about], P.each(e.at).map((i) => place(i, still)), e.axes[2], half[e.about], ...P.each(share)]);
        } else if (!P.has(["frame", "wall angle", "edge channel"], e.about)) {
          sticks.push([TUBES[e.about], place(e.at[0], still), place(e.at[1], still), P.get(wide, e.about, k.beam_wide / 2), this.tube_share(e, shifts)]);
        }
      }
      for ([name, springs] of P.each(this.straight_parts())) {
        for (n of P.each(springs)) {
          [i, j] = this.f.springs[n].nodes;
          [p, q] = [this.f.nodes[i], this.f.nodes[j]];
          arm = name === "Upright rods" ? [p[0] - q[0], 0.0, p[2] - q[2]] : still;
          sticks.push([name, place(i, still), place(j, arm), name.endsWith("rods") ? 0.008 : (name === "Posts" ? k.post_wide : k.tie_wide) / 2, Math.max(0.0, this.pull_share(name, got.pulls[n]))]);
        }
      }
      return ({"panels": panels, "sticks": sticks});
    }
    pushed(got, a) {
      let p;
      p = P.each(a.springs).map((n) => got.pulls[n]);
      return hypot(p[0] + p[3], p[2] + p[4] + p[5]);
    }
    moved(got) {
      let shift, sideways, down, g, row, ends, ups, aside;
      [shift, sideways, down] = [got.shifts, 0.0, ({"roof": 0.0, "floor": 0.0})];
      for (g of P.each(this.panels)) {
        if (g.role === "wall") {
          for (row of P.each(g.at)) {
            if (row[0] >= 0) {
              sideways = Math.max(sideways, hypot(P.item(shift, row.at(-1))[0] - shift[row[0]][0], P.item(shift, row.at(-1))[2] - shift[row[0]][2]));
            }
          }
        } else {
          ends = [P.min(P.each(g.at[0]).map((i) => shift[i][1])), P.min(P.each(g.at.at(-1)).map((i) => shift[i][1]))];
          down[g.role] = Math.max(down[g.role], (ends[0] + ends[1]) / 2 - P.min(P.each(g.at).flatMap((row) => P.each(row).map((i) => shift[i][1]))));
        }
      }
      ups = P.each(this.anchors).map((a) => got.pulls[a.springs[1]]);
      aside = P.each(this.anchors).map((a) => this.pushed(got, a));
      return ({"sideways": sideways * 1000.0, "roof": down.roof * 1000.0, "floor": down.floor * 1000.0, "pulled": Math.max(0.0, P.max(ups)), "pressed": Math.max(0.0, -P.min(ups)), "aside": P.max(aside)});
    }
  }
  return {ACROSS, QUARTERS, UP_A_WALL, HARD, FIRM, SOFT, SLIP, PIN, LOOSE, LEG, LOCK, OUT, SCREW_UP, GROUND, OUTWARD, TUBES, lines, filled, nearest, halves, LOADS, House};
})();

M.shape = (() => {
  const cos = Math.cos;
  const floor = Math.floor;
  const pi = Math.PI;
  const sin = Math.sin;
  const sqrt = Math.sqrt;
  const {CATALOG} = M.catalog;
  const {BOARDS, STRIP, Kit} = M.kit;
  const {hours, minutes_up} = M.moves;
  const [SNOW, PERSON] = [300, 75];
  const SITES = ["inland", "coast"];
  const WALLS = ["Wall panel", "Wall panel at a corner", "End wall panel", "End wall panel at a corner", "Window panel", "Door panel", "Corner post"];
  const SCREWS = ["Corner screw", "Edge screw", "Middle screw"];
  const DRAWN = ({"Panels": ["Floor panel", "Roof panel", ...P.each(WALLS.slice(undefined, 6))], "Steel tubes: base lines and middle beam": ["Base tube", "Middle base tube"], "Posts": ["Middle post", "Middle beam"], "Ties across the eaves": ["Tie across"], "Tubes under the end walls": ["Tube under an end wall"], "Channels along the outer sides of the end floor and roof panels": ["Steel edge"], "Corner covers": ["Corner cover"], "Eaves rail": ["Eaves rail"], "Plates with pins over the rods, and pins on the base": ["Plate over a rod"], "Plates between the end walls' panels": ["Plate between end wall panels"], "Ridge studs with their plates": ["Ridge stud"], "Upright rods": ["Upright rod"], "Bolts through floor and roof panels": [], "Diagonal rods in the end walls": ["Diagonal rod"], "Roof cover with battens": ["Roof cover"], "Ridge cap and edge trims": ["Ridge cap"], "Foam board under the roof cover": ["Foam board"], "Skirt and wedges": ["Skirt"], "Loose floor boards": ["Floor boards"], "Windows, carried apart": ["Window"], "Door": ["Door"], "Service hatch in one floor panel": ["Service hatch"], "Valve that empties the water pipe": ["Water pipe"], "Outside blinds": ["Outside blind"], "Smoke alarms and extinguishers": ["Smoke alarm", "Fire extinguisher"], "Triangles over the end walls": ["Triangle over an end wall"], "less the openings in door and window panels": [], "Second skins and frames round the openings": [], "Ridge hinge": [], "Glass-fibre strips at foot, head and corners": [], "The end walls' panels follow the roof's slope": [], "The end walls' angles are taller": [], "Corner plates in the panels": []});
  const LOOKS = ({"panel": "#f1ece1", "roof": "#f6f7f7", "wall": "#eceae4", "door": "#2f5d62", "frame": "#ffffff", "steel": "#66717d", "rod": "#2f3740", "screw": "#7a828b", "glass": "#7fb6dc", "blind": "#a7977b", "foam": "#f3c08f", "wood": "#c99b63", "skirt": "#8d949a", "pipe": "#a9744a", "drain": "#7b6f63", "white": "#fbfbf9", "red": "#c8452f", "snow": "#ffffff", "person": "#8d8579"});
  function colour(look, design) {
    let own;
    own = P.get(design, "look", ({}));
    return P.has(own, look) ? own[look] : P.has(LOOKS, look) ? LOOKS[look] : LOOKS.panel;
  }
  function part(name, stage, look, pieces, at = null, about = "", outline = null, only = "", view = "") {
    return ({"name": name, "stage": stage, "look": look, "pieces": pieces, "at": P.or(at, () => [[0, 0, 0]]), "about": about, "outline": P.or(outline, () => []), "only": only, "view": view});
  }
  const FACES = [[0, 4, 6, 2], [1, 3, 7, 5], [0, 1, 5, 4], [2, 6, 7, 3], [0, 2, 3, 1], [4, 5, 7, 6]];
  const EDGES = [[0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7]];
  function corners(s, at) {
    let lean, tops, out, z, top, end;
    if (P.len(s) === 5) {
      s = [s[0] - s[4], s[2], s[1] - s[4], s[0] + s[4], s[3], s[1] + s[4]];
    }
    [lean, tops, out] = [P.len(s) === 7 ? s[6] : 0.0, P.len(s) === 8 ? [s[6], s[7]] : [0.0, 0.0], []];
    for (z of [s[2], s[5]]) {
      for (top of [0, 1]) {
        for (end of [0, 1]) {
          out.push([(P.truthy(end) ? s[3] : s[0]) + at[0], (P.truthy(top) ? s[4] + tops[end] : s[1]) + (P.truthy(end) ? lean : 0.0) + at[1], z + at[2]]);
        }
      }
    }
    return out;
  }
  function faces(s, at) {
    let p, x, z, low, high, r, sides, ring, out, i, a, b;
    if (P.len(s) > 5) {
      p = corners(s, at);
      return P.each(FACES).map((face) => P.each(face).map((i) => p[i]));
    }
    [x, z, low, high, r] = [s[0] + at[0], s[1] + at[2], s[2] + at[1], s[3] + at[1], s[4]];
    sides = r > 0.09 ? 16 : 8;
    ring = P.range(sides + 1).map((i) => [x + r * sin(2 * pi * i / sides), z + r * cos(2 * pi * i / sides)]);
    out = [P.range(sides).map((i) => [ring[i][0], high, ring[i][1]]), P.range(sides).map((i) => [ring[sides - i][0], low, ring[sides - i][1]])];
    let end1;
    for (i = 0, end1 = sides; i < end1; i += 1) {
      [a, b] = [ring[i], ring[i + 1]];
      out.push([[a[0], low, a[1]], [b[0], low, b[1]], [b[0], high, b[1]], [a[0], high, a[1]]]);
    }
    return out;
  }
  function belongs(inland, coast, i) {
    let here, there;
    [here, there] = [P.has(inland, i), P.has(coast, i)];
    return P.truthy(here) && P.truthy(there) ? "" : P.truthy(here) ? "inland" : P.truthy(there) ? "coast" : "nowhere";
  }
  function pierced(box, along, opening) {
    let a0, a1, y0, y1, out, lo, hi, bottom, top, piece;
    [a0, a1, y0, y1] = opening;
    out = [];
    for ([lo, hi, bottom, top] of [[box[along], a0, box[1], box[4]], [a1, box[along + 3], box[1], box[4]], [a0, a1, box[1], y0], [a0, a1, y1, box[4]]]) {
      if (hi - lo > 1e-06 && top - bottom > 1e-06) {
        piece = [...P.each(box)];
        [piece[along], piece[along + 3], piece[1], piece[4]] = [lo, hi, bottom, top];
        out.push(piece);
      }
    }
    return out;
  }
  function filling(box, along, opening, depth) {
    let across, out, centre;
    [across, out] = [2 - along, [...P.each(box)]];
    centre = (box[across] + box[across + 3]) / 2;
    [out[along], out[along + 3], out[1], out[4]] = opening;
    [out[across], out[across + 3]] = [centre - depth / 2, centre + depth / 2];
    return out;
  }
  function framed(box, along, opening, wide = 0.05, proud = 0.012) {
    let a0, a1, y0, y1, outer, across;
    [a0, a1, y0, y1] = opening;
    [outer, across] = [[...P.each(box)], 2 - along];
    [outer[along], outer[along + 3], outer[1], outer[4]] = [a0, a1, y0, y1];
    [outer[across], outer[across + 3]] = [box[across] - proud, box[across + 3] + proud];
    return pierced(outer, along, [a0 + wide, a1 - wide, y0 + wide, y1 - wide]);
  }
  function person(arms = true) {
    let body;
    body = [[-0.16, 0, -0.07, -0.02, 0.82, 0.07], [0.02, 0, -0.07, 0.16, 0.82, 0.07], [-0.2, 0.82, -0.1, 0.2, 1.42, 0.1], [0, 0, 1.47, 1.72, 0.1]];
    return P.truthy(arms) ? [...P.each(body), [-0.29, 0.76, -0.06, -0.21, 1.4, 0.06], [0.21, 0.76, -0.06, 0.29, 1.4, 0.06]] : body;
  }
  class Drawing {
    constructor(kit, world) {
      let k, d;
      [k, d] = [kit, kit.design];
      [this.k, this.world, this.parts] = [kit, world, []];
      this.base = d.house.clearance;
      this.under = this.base + k.beam_wide;
      this.floor = this.under + k.floor_T;
      this.foot = this.floor + STRIP;
      this.head = this.foot + k.H;
      this.eaves = this.head + STRIP;
      this.thick = k.roof_T * sqrt(1 + k.fall ** 2);
      this.ridge = this.eaves + k.rise;
      this.slanted = P.and(k.pinned, () => k.rise > 0.01);
      this.stands = [k.T + 0.05, ...P.range(1, k.stands - 1).map((i) => i * k.S), k.L - k.T - 0.05];
      this.seams = k.seams;
      this.slopes = [[0.0, this.eaves, k.rise], [k.B, this.ridge, -k.rise]];
      [this.holes, this.free] = [[], []];
      this.ground();
      this.bottom();
      this.walls();
      this.middle();
      this.roof();
      this.holding();
      this.closing();
      this.services();
      this.guests();
    }
    add(name, stage, look, pieces, at = null, about = "", outline = null, only = "", view = "") {
      if (P.truthy(pieces) && (at == null || P.truthy(at))) {
        this.parts.push(part(name, stage, look, pieces, at, about, outline, only, view));
      }
    }
    ground() {
      let k, base, stands, edges, site, ends, extra, name, line, at, a;
      [k, base, stands] = [this.k, this.base, this.stands];
      edges = [0.05, k.W - 0.05];
      for (site of P.each(SITES)) {
        ends = P.each(edges).flatMap((x) => [stands[0], stands.at(-1)].map((z) => [x, 0, z]));
        let end2;
        for (extra = 1, end2 = k.design.anchors[site].at_corners; extra < end2; extra += 1) {
          P.extend(ends, P.each(edges).flatMap((x) => [stands[0] + 0.45 * extra, stands.at(-1) - 0.45 * extra].map((z) => [x, 0, z])));
        }
        for ([name, line, at] of [["Corner screw", "edge", ends], ["Edge screw", "edge", P.each(edges).flatMap((x) => P.each(stands.slice(1, -1)).map((z) => [x, 0, z]))], ["Middle screw", "middle", P.each(stands).map((z) => [k.B, 0, z])]]) {
          a = k.anchor(site, line);
          this.add(name, 1, "screw", [[0, 0, -a.length, base - 0.012, a.shaft / 2], [0, 0, 0.12 - a.length, 0.135 - a.length, a.helix / 2], [-0.08, base - 0.012, -0.08, 0.08, base, 0.08]], at, `${P.format(a.shaft * 1000.0, ".0f")} mm tube, ${P.format(a.length, "g")} m long. Pulled with ${a.pull_test} kN as a test before anything stands on it; it comes out again.`, undefined, site);
        }
      }
    }
    bottom() {
      let k, base, tube, i, start, end, name, xs, wide, about;
      [k, base, tube] = [this.k, this.base, this.k.beam_wide];
      let end3;
      for (i = 0, end3 = Math.floor(k.tubes / k.lines); i < end3; i += 1) {
        [start, end] = [i * k.S, Math.min(k.L, (i + 1) * k.S)];
        for ([name, xs] of [["Base tube", [0.05, k.W - 0.05]], ["Middle base tube", [k.B]]]) {
          this.add(name, 2, "steel", [[-tube / 2, base, start + 0.004, tube / 2, base + tube, end - 0.004]], P.each(xs).map((x) => [x, 0, 0]), `Steel tube ${k.design.frame.beam}, ${P.format((end - start) * k.beam.kg, ".0f")} kg.`);
        }
      }
      if (P.truthy(k.railed)) {
        wide = P.int(k.design.frame.end_rail.split("x")[0]) / 2000;
        this.add("Tube under an end wall", 2, "steel", [wide, k.L - wide].map((z) => [0.1, base + tube - 2 * wide, z - wide, k.W - 0.1, base + tube, z + wide]), undefined, `Steel tube ${k.design.frame.end_rail}. The end walls' rods hook on to it.`);
      }
      about = `${P.format(k.panel_kg("floor"), ".0f")} kg, ${P.format(k.floor_T * 1000.0, ".0f")} mm of ${k.panel.floor_core}.`;
      let end4;
      for (i = 0, end4 = k.rows; i < end4; i += 1) {
        this.add("Floor panel", 3, "panel", [[0, this.under, this.seams[i], k.B, this.floor, this.seams[i + 1]]], [0, k.B].map((x) => [x, 0, 0]), about);
      }
      if (!P.truthy(k.pressed)) {
        this.edge(3, this.under, this.floor, [[0.0, 0.0, 0.0], [k.B, 0.0, 0.0]], "Folded steel over the floor panels' outer edges. It hands the walls' load past the foam, and the pins hook into it.");
      }
    }
    edge(stage, low, high, slopes, about) {
      let k, t, lip, out, lean, x, up, rise;
      [k, t, lip] = [this.k, 0.004, 0.04];
      out = [[-t, low - t, -t, 0, high + t, k.L + t], [k.W, low - t, -t, k.W + t, high + t, k.L + t]];
      lean = slopes[0][2] / k.B;
      P.extend(out, [[0, high, -t, lip, high + t, k.L + t, lip * lean], [k.W - lip, high + lip * lean, -t, k.W, high + t + lip * lean, k.L + t, -lip * lean]]);
      for ([x, up, rise] of P.each(slopes)) {
        P.extend(out, [-t, k.L].map((z) => [x, low + up - t, z, x + k.B, high + up + t, z + t, rise]));
      }
      this.add("Steel edge", stage, "steel", out, undefined, about);
    }
    under_roof(box) {
      let k, up, cuts;
      k = this.k;
      if (!P.truthy(this.slanted) || Math.abs(box[4] - this.head) > 1e-06) {
        return [box];
      }
      up = (x) => k.fall * Math.min(x, k.W - x);
      cuts = box[0] + 0.001 < k.B && k.B < box[3] - 0.001 ? [box[0], k.B, box[3]] : [box[0], box[3]];
      return P.range(P.len(cuts) - 1).map((i) => [cuts[i], box[1], box[2], cuts[i + 1], box[4], box[5], up(cuts[i]), up(cuts[i + 1])]);
    }
    walls() {
      let k, T, w, door, plain, glazed, angles, p, wall, a, b, long_wall, window, near, box, along, middle, tall, out, low, o, hole, rim, narrow;
      [k, T, w, door] = [this.k, this.k.T, this.k.design.windows, this.k.design.door];
      [plain, glazed, angles] = [`${P.format(k.panel_kg("wall"), ".0f")} kg, ${P.format(T * 1000.0, ".0f")} mm of ${k.panel.wall_core}.`, `${P.format(k.window_panel_kg(), ".0f")} kg with its frame. The glass is carried apart.`, []];
      for (p of P.each(k.layout())) {
        [wall, a, b, long_wall, window] = [p.wall, p.start, p.start + p.width, P.has(["left", "right"], p.wall), p.opening === "window"];
        near = ({"left": 0.0, "right": k.W - T, "near": 0.0, "far": k.L - T})[wall];
        box = P.truthy(long_wall) ? [near, this.foot, a, near + T, this.head, b] : [a, this.foot, near, b, this.head, near + T];
        [along, middle] = [P.truthy(long_wall) ? 2 : 0, (a + b) / 2];
        if (!P.truthy(k.pressed)) {
          [tall, out] = [!P.truthy(long_wall) && P.truthy(k.railed) ? 0.12 : 0.06, near === 0 ? near - 0.003 : near + T];
          for (low of [this.foot, this.head - tall]) {
            angles.push(P.truthy(long_wall) ? [out, low, a + 0.01, out + 0.003, low + tall, b - 0.01] : [a + 0.01, low, out, b - 0.01, low + tall, out + 0.003]);
          }
        }
        if (P.truthy(p.opening)) {
          [o, low] = [P.truthy(window) ? w : door, P.truthy(window) ? this.floor + w.sill : this.foot];
          hole = [middle - o.width / 2, middle + o.width / 2, low, (P.truthy(window) ? low : this.floor) + o.height];
          rim = P.truthy(long_wall) ? [near, hole[2], hole[0], near + T, hole[3], hole[1]] : [hole[0], hole[2], near, hole[1], hole[3], near + T];
          this.add(P.truthy(window) ? "Window panel" : "Door panel", 4, "wall", P.truthy(long_wall) ? pierced(box, along, hole) : P.each(pierced(box, along, hole)).flatMap((piece) => P.each(this.under_roof(piece)).map((q) => q)), undefined, P.truthy(window) ? glazed : "The door is hung in it at the end.", P.truthy(long_wall) ? [box, rim] : [...P.each(this.under_roof(box)), rim]);
          this.holes.push(({"kind": p.opening, "box": box, "along": along, "hole": hole, "wall": wall}));
          continue;
        }
        narrow = p.width > k.A - 0.001 ? "" : ` This one is cut to ${P.format(p.width, ".2f")} m, so that the wall ends at the corner.`;
        this.add((P.truthy(long_wall) ? "Wall panel" : "End wall panel") + (P.truthy(p.corner) ? " at a corner" : ""), 4, "wall", P.truthy(long_wall) ? [box] : this.under_roof(box), undefined, plain + narrow);
        if (P.truthy(long_wall) && !P.truthy(p.corner)) {
          this.free.push([near, a, b]);
        }
      }
      this.add("Steel angle", 4, "steel", angles, undefined, `${CATALOG.finish.rivets} rivets a metre on the panel's outer skin. Pins go through it into the floor's and the roof's steel edge.`);
      if (k.rise > 0.1 && !P.truthy(k.pinned)) {
        for (near of [0.0, k.L - T]) {
          this.add("Triangle over an end wall", 4, "wall", [[0, this.head, near, k.B, this.head + 0.005, near + T, 0, k.rise], [k.B, this.head, near, k.W, this.head + 0.005, near + T, k.rise, 0]]);
        }
      }
    }
    middle() {
      let k, ridge, tube, wide, tie, pieces, held, ends, i;
      [k, ridge, tube, wide, tie] = [this.k, this.ridge, this.k.beam_wide, this.k.post_wide / 2, this.k.tie_wide];
      if (P.truthy(k.tied)) {
        pieces = P.each(this.seams.slice(1, -1)).map((z) => [-0.03, this.eaves - tie, z - tie / 2, k.W + 0.03, this.eaves, z + tie / 2]);
        if (P.truthy(k.pinned)) {
          P.extend(pieces, [-0.02 - tie, k.L + 0.02].map((z) => [-0.03, this.eaves - tie, z, k.W + 0.03, this.eaves, z + tie]));
        }
        this.add("Tie across", 5, "steel", pieces, undefined, `Steel tube ${k.design.frame.tie}, ${P.format(k.W * k.tie.kg, ".0f")} kg. It keeps the two slopes from sliding apart.`);
        return;
      }
      held = P.truthy(k.design.frame.end_posts) ? this.stands : this.stands.slice(1, -1);
      this.add("Middle post", 5, "steel", [[-wide, this.floor, -wide, wide, ridge - tube, wide]], P.each(held).map((z) => [k.B, 0, z]), `Steel tube ${k.design.frame.post}, ${P.format(k.post_long, ".2f")} m. It brings the roof's snow down to a screw.`);
      ends = P.truthy(k.design.frame.end_posts) ? "" : " Its ends lie in pockets of the end walls.";
      let end5;
      for (i = 0, end5 = Math.floor(k.tubes / k.lines); i < end5; i += 1) {
        this.add("Middle beam", 5, "steel", [[k.B - tube / 2, ridge - tube, Math.max(0.04, i * k.S), k.B + tube / 2, ridge, Math.min(k.L - 0.04, (i + 1) * k.S)]], undefined, `Steel tube ${k.design.frame.beam}, the same as the base.${ends}`);
      }
    }
    roof() {
      let k, about, x, y, up, i, top, inland, coast, where, z, lean, wide;
      k = this.k;
      about = `${P.format(k.panel_kg("roof"), ".0f")} kg, ${P.format(k.roof_T * 1000.0, ".0f")} mm of ${k.panel.roof_core}. It falls ${P.format(k.rise * 100, ".0f")} cm from the middle to the wall.`;
      for ([x, y, up] of P.each(this.slopes)) {
        let end6;
        for (i = 0, end6 = k.rows; i < end6; i += 1) {
          this.add("Roof panel", 6, "roof", [[x, y, this.seams[i], x + k.B, y + this.thick, this.seams[i + 1], up]], undefined, about);
        }
      }
      if (!P.truthy(k.pressed)) {
        this.edge(6, this.eaves, this.eaves + this.thick, [[0.0, 0.0, k.rise], [k.B, k.rise, -k.rise]], "Folded steel over the roof panels' outer edges. The plates over the rods hook into it.");
      }
      top = this.ridge + this.thick;
      if (P.truthy(k.studs)) {
        [inland, coast] = [k.stud_joints("inland"), k.stud_joints("coast")];
        let end7;
        for (i = 0, end7 = P.len(this.seams); i < end7; i += 1) {
          [where, z] = [belongs(inland, coast, i), Math.min(Math.max(this.seams[i], 0.06), k.L - 0.06)];
          if (where !== "nowhere") {
            this.add("Ridge stud", 6, "steel", [[k.B - 0.08, top + 0.004, z - 0.08, k.B + 0.08, top + 0.01, z + 0.08]], undefined, "Stainless M12 on the middle beam. Its plate has a pin for each roof panel that meets there: they keep the roof one stiff plate.", undefined, where);
          }
        }
      }
      if (!P.truthy(k.covered)) {
        [lean, wide] = [k.fall, 0.17];
        this.add("Ridge cap", 6, "roof", [[k.B - wide, top - wide * lean + 0.03, -0.006, k.B, top - wide * lean + 0.034, k.L + 0.006, wide * lean], [k.B, top + 0.03, -0.006, k.B + wide, top + 0.034, k.L + 0.006, -wide * lean]], undefined, "Folded steel over the ridge, clicked on over the studs.");
      }
    }
    holding() {
      let k, r, low, name, layout, inland, coast, about, wall, starts, long_wall, at, i, v, where, out, top, x, z, way, a, b, walls, both, crossing, site, high, y, t;
      [k, r] = [this.k, Math.max(0.006, sqrt(this.k.rod.area / pi) / 1000.0)];
      [low, name, layout] = [this.base + k.beam_wide / 2, k.design.frame.rod, k.layout()];
      [inland, coast] = [k.rod_joints("inland"), k.rod_joints("coast")];
      about = `${name.split(" ")[0]} steel${name.endsWith("strong") ? ", class 8.8" : ""}, from the eaves to the base. It holds the roof down in a storm` + (P.truthy(k.railed) ? " and keeps the walls from tipping." : ".");
      for (wall of ["left", "right", "near", "far"]) {
        [starts, long_wall] = [P.each(layout).filter((p) => P.same(p.wall, wall)).map((p) => p.start), P.has(["left", "right"], wall)];
        at = P.truthy(long_wall) ? [0.06, ...P.each(starts.slice(1)), k.L - 0.06] : starts.slice(1);
        let end8;
        for (i = 0, end8 = P.len(at); i < end8; i += 1) {
          [v, where] = [at[i], P.truthy(long_wall) ? belongs(inland, coast, i) : ""];
          if (where === "nowhere") {
            continue;
          }
          out = P.has(["left", "near"], wall) ? -0.02 : (P.truthy(long_wall) ? k.W : k.L) + 0.02;
          top = this.eaves + this.thick + (!P.truthy(long_wall) ? k.fall * Math.min(v, k.W - v) : 0);
          [x, z, way] = [P.truthy(long_wall) ? out : v, P.truthy(long_wall) ? v : out, out < 0 ? 1 : -1];
          this.add("Upright rod", 7, "rod", [[x, z, low, top + 0.02, r]], undefined, about, undefined, where);
          if (P.truthy(k.pinned)) {
            [a, b] = [Math.min(-0.02 * way, 0.1 * way), Math.max(-0.02 * way, 0.1 * way)];
            this.add("Plate over a rod", 7, "steel", [P.truthy(long_wall) ? [x + a, top + 0.004, z - 0.05, x + b, top + 0.012, z + 0.05] : [x - 0.05, top + 0.004, z + a, x + 0.05, top + 0.012, z + b]], undefined, "Folded steel, 5 mm. Two pins go into the steel edges of the two roof panels beside it, so they cannot slide along each other. One nut on disc springs keeps it tight.", undefined, where);
          }
        }
      }
      [walls, both] = [k.design.end_walls, P.and(k.design.end_walls.plates_inland, () => k.design.end_walls.plates_coast)];
      crossing = [[0.0, -0.05], [k.W - 3 * k.A, k.L + 0.032]].flatMap(([x, z]) => [[this.foot, k.H], [this.head, -k.H]].map(([y, up]) => [x, y, z, x + 3 * k.A, y + 0.018, z + 0.018, up]));
      for (site of P.each(SITES)) {
        if (P.truthy(walls["plates_" + site]) && !(P.truthy(both) && site === "coast")) {
          high = this.foot + 0.65 * k.H;
          this.add("Plate between end wall panels", 7, "steel", P.each(layout).filter((p) => p.wall === "near" && p.start > k.A).flatMap((p) => [-0.009, k.L + 0.003].map((z) => [p.start - 0.09, high - 0.03, z, p.start + 0.09, high + 0.03, z + 0.006])), undefined, "Two pins across a joint of an end wall: its panels then tip together, not one by one.", undefined, P.truthy(both) ? "" : site);
        }
        if (P.truthy(walls["rods_" + site])) {
          this.add("Diagonal rod", 7, "rod", crossing, undefined, "M10 steel rod across three panels of an end wall. At the door's end it crosses the door: not solved yet.", undefined, site);
        }
      }
      if (!P.truthy(k.pinned)) {
        [y, t] = [this.eaves - 0.07, this.thick];
        this.add("Eaves rail", 7, "steel", [[-0.03, y, -0.03, 0, this.eaves + t, k.L + 0.03], [k.W, y, -0.03, k.W + 0.03, this.eaves + t, k.L + 0.03], ...[-0.03, k.L].flatMap((z) => P.each(this.slopes).map(([x, start, up]) => [x, start - 0.07, z, x + k.B, start + t, z + 0.03, up]))], undefined, "Folded steel. The upright rods hang on it.");
      }
    }
    closing() {
      let k, d, own, over, board, low, lean, high, pieces, t, wide, x, z, a, b, opens, hole, box, along, gap, hang, under;
      [k, d, own, over] = [this.k, this.k.design, this.k.design.windows, 0.05];
      board = d.roof.extra_board;
      if (P.truthy(board)) {
        this.add("Foam board", 8, "foam", P.each(this.slopes).map(([x, y, up]) => [x, y + this.thick, 0, x + k.B, y + this.thick + board, k.L, up]), undefined, `${P.format(board * 1000.0, ".0f")} mm of foam board under the roof cover.`);
      }
      if (P.truthy(k.covered)) {
        [low, lean] = [this.eaves + this.thick + board, k.rise / k.B];
        this.add("Roof cover", 8, "roof", [[-over, low - over * lean, -over, k.B, low - over * lean + 0.012, k.L + over, k.rise + over * lean], [k.B, low + k.rise, -over, k.W + over, low + k.rise + 0.012, k.L + over, -k.rise - over * lean]], undefined, "One sheet over the whole roof, held by battens at the edges.");
      }
      if (P.truthy(k.pressed)) {
        [low, high] = [this.base, this.base + 0.25];
        this.add("Skirt", 8, "skirt", [[-0.012, low, -0.012, 0, high, k.L + 0.012], [k.W, low, -0.012, k.W + 0.012, high, k.L + 0.012], [0, low, -0.012, k.W, high, 0], [0, low, k.L, k.W, high, k.L + 0.012]], undefined, "Folded steel round the foot, against rain and wind under the wall.");
      } else {
        [pieces, t, wide] = [[], 0.006, 0.09];
        for ([x, z] of [[0.0, 0.0], [k.W, 0.0], [0.0, k.L], [k.W, k.L]]) {
          [a, b] = [x === 0 ? [x - t, x] : [x, x + t], z === 0 ? [z - t, z] : [z, z + t]];
          pieces.push([a[0], this.foot, z === 0 ? z : z - wide, a[1], this.head, z === 0 ? z + wide : z]);
          pieces.push([x === 0 ? x : x - wide, this.foot, b[0], x === 0 ? x + wide : x, this.head, b[1]]);
        }
        this.add("Corner cover", 8, "wall", pieces, undefined, "Folded steel over the corner's seam.");
      }
      opens = own.opens >= 1 ? "It swings open." : own.opens <= 0 ? "The glass is fixed." : `${P.format(own.opens, ".0%")} of its width opens.`;
      for (hole of P.each(this.holes)) {
        [box, along, gap] = [hole.box, hole.along, hole.hole];
        if (hole.kind === "window") {
          this.add("Window", 8, "glass", [filling(box, along, gap, 0.04)], undefined, `${P.format(own.width, "g")} × ${P.format(own.height, "g")} m, ${P.format(own.u, "g")} W/m²K. ${opens}`);
          this.add("Window", 8, "frame", framed(box, along, gap));
          if (own.shade > 0) {
            [x, hang] = [hole.wall === "left" ? -0.07 : k.W + 0.05, Math.min(1.0, k.blind())];
            this.add("Outside blind", 8, "blind", [[x, gap[3] + 0.06 - hang * (own.height + 0.1), gap[0] - 0.02, x + 0.02, gap[3] + 0.06, gap[1] + 0.02]], undefined, `It keeps ${P.format(own.shade, ".0%")} of the sun out.`);
          }
        } else {
          this.add("Door", 8, "door", [filling(box, along, gap, 0.05)], undefined, `${P.format(d.door.width, "g")} × ${P.format(d.door.height, "g")} m.`);
          this.add("Door", 8, "frame", framed(box, along, gap));
        }
      }
      this.add("Floor boards", 8, "wood", [[k.T, this.floor, k.T, k.W - k.T, this.floor + BOARDS, k.L - k.T]], undefined, "Loose plywood with vinyl on it.");
      under = this.eaves + k.rise / 2;
      if (P.truthy(d.fire.alarms)) {
        this.add("Smoke alarm", 8, "white", [[k.B / 2, k.L / 2, under - 0.04, under, 0.06]], undefined, "One in every room.");
      }
      if (P.truthy(d.fire.extinguishers)) {
        this.add("Fire extinguisher", 8, "red", [[k.W - k.T - 0.3, k.L - k.T - 0.2, this.floor + BOARDS, this.floor + 0.5, 0.075]], undefined, "Beside the door.");
      }
    }
    services() {
      let k, s, low, x, z, bottom, t, a, b, near, v, inside, face, away;
      [k, s, low] = [this.k, this.k.design.services, this.floor + BOARDS];
      [x, z, bottom] = [k.T + 0.55, k.A * 1.5, this.under - 0.012];
      this.add("Service hatch", 3, "white", [[x - 0.2, bottom, z - 0.17, x + 0.2, this.under, z + 0.17]], undefined, "Glass fibre, set into one floor panel in the factory. Water, sewage and power come in here: no panel is cut on site.");
      this.add("Water pipe", 8, "pipe", [[x - 0.1, z, -0.6, bottom, s.riser_pipe / 2 + s.riser_insulation]], undefined, P.truthy(s.riser_drains_itself) ? "One hose coupling. A valve empties the pipe by itself before it can freeze." : "One hose coupling, foam round the pipe. Without power it freezes in a long winter night.");
      if (s.sewage === "drain") {
        this.add("Drain", 8, "drain", [[x + 0.1, z, -0.6, bottom, 0.05]], undefined, "100 mm, joined with a rubber coupling. It falls 1 in 80 to the sewer by itself.");
      } else {
        this.add("Drain", 8, "drain", [[x + 0.0, 0.0, z - 0.2, x + 0.4, 0.3, z + 0.2], [x + 0.1, z, 0.3, bottom, 0.05], [x + 0.36, z, -0.4, 0.05, 0.02]], undefined, "A pump box under the floor and a thin hose: it needs no fall.");
      }
      this.add("Power cable", 8, "red", [[x, z + 0.12, -0.05, bottom, 0.016]], undefined, "One cable with a 32 A plug.");
      [t, a, b] = [0.022, k.T, k.L - k.T];
      if (s.wiring === "plug-in skirting") {
        this.add("Skirting with sockets", 8, "white", [[k.T, low, a, k.T + t, low + 0.09, b], [k.W - k.T - t, low, a, k.W - k.T, low + 0.09, b], [k.T + t, low, a, k.W - k.T - t, low + 0.09, a + t]], undefined, "A skirting duct whose pieces plug into each other, with sockets in it. No wire runs in any panel.");
      } else {
        this.add("Sockets", 8, "white", [0.2, 0.5, 0.8].map((v) => [k.T, low + 0.3, v * k.L - 0.04, k.T + 0.012, low + 0.38, v * k.L + 0.04]), undefined, "Wires run in tubes in the panels: an electrician pulls them on site.");
      }
      if (P.truthy(this.free)) {
        [near, a, b] = this.free.at(-1);
        [v, inside, face] = [(a + b) / 2, near === 0 ? near + k.T : near - 0.18, near === 0 ? 0.0 : k.W];
        if (s.cooling === "one-piece cooler") {
          this.add("Air conditioner", 8, "white", [[inside, low + 0.15, v - 0.48, inside + 0.18, low + 0.7, v + 0.48], ...[v - 0.3, v + 0.3].map((u) => [face - 0.01, low + 0.5, u - 0.08, face + 0.01, low + 0.66, u + 0.08])], undefined, "One piece on the inside of the wall, with two sleeves of 150 mm through the panel. Nobody has to fill refrigerant.");
        } else {
          away = near === 0 ? -0.45 : k.W + 0.1;
          this.add("Air conditioner", 8, "white", [[inside, this.head - 0.45, v - 0.4, inside + 0.18, this.head - 0.15, v + 0.4], [away, 0.05, v - 0.4, away + 0.35, 0.65, v + 0.4]], undefined, "Two units. A fitter makes up and fills the pipes between them at every move.");
        }
        [near, a, b] = this.free[0];
        v = (a + b) / 2;
        this.add("Fan", 8, "white", [[near - 0.03, this.head - 0.42, v - 0.11, near + k.T + 0.03, this.head - 0.2, v + 0.11]], undefined, `${P.format(s.fan, "g")} m³ of fresh air an hour. It gives back ${P.format(s.heat_recovery, ".0%")} of the heat.`);
      }
    }
    guests() {
      let k, goal, deep, people, lift, front, spots;
      [k, goal] = [this.k, this.world.goal];
      [deep, people] = [goal.snow * 1000.0 / 9.81 / SNOW, P.round(goal.floor_load * 1000.0 / 9.81 / PERSON * k.A * k.B)];
      lift = this.thick + k.design.roof.extra_board + 0.04;
      this.add("Snow", 0, "snow", P.each(this.slopes).map(([x, y, up]) => [x, y + lift, 0, x + k.B, y + lift + deep, k.L, up]), undefined, `${P.format(deep, ".1f")} m of old, settled snow.`, undefined, undefined, "snow");
      front = Math.floor(people / 2);
      spots = [...P.range(front).map((i) => [k.B * (i + 0.5) / front, k.A * 0.27]), ...P.range(people - front).map((i) => [k.B * (i + 0.5) / (people - front), k.A * 0.73])];
      this.add("Person", 0, "person", person(false), [0, k.B].flatMap((x) => P.range(floor(k.L / k.A + 1e-06)).flatMap((i) => P.each(spots).map(([a, b]) => [x + a, this.floor, i * k.A + b]))), `That much is ${people} people on every floor panel, ${people * k.floor_panels} in all.`, undefined, undefined, "floor_load");
      this.add("Person", 0, "person", person(), [[k.B + 0.5, 0, k.L + 1.6], [k.B + 1.4, 0, k.L + 1.9]], "1.72 m tall, for scale.", undefined, undefined, "parts");
    }
  }
  function recorded(drawing) {
    let out, p, at, about, box, along, hole, kind;
    out = [];
    for (p of P.each(drawing.part)) {
      [at, about] = [P.get(p, "at", [[0, 0, 0]]), P.get(p, "about", "")];
      if (P.has(p, "opening")) {
        [box, along, hole, kind] = [p.box, p.along, p.opening, p.fill];
        out.push(part(p.name, p.stage, p.look, pierced(box, along, hole), at, about, [box]));
        out.push(part(kind, p.stage, kind === "Door" ? "door" : "glass", [filling(box, along, hole, 0.04)], at));
        out.push(part(kind, p.stage, "frame", framed(box, along, hole), at));
      } else {
        out.push(part(p.name, p.stage, p.look, p.pieces, at, about));
      }
    }
    if (P.has(drawing, "people")) {
      out.push(part("Person", 0, "person", person(), drawing.people, "1.72 m tall, for scale.", undefined, undefined, "parts"));
    }
    return out;
  }
  function parts(design, world) {
    if (design.kind === "kit") {
      return new Drawing(new Kit(design), world).parts;
    }
    return P.has(design, "drawing") ? recorded(design.drawing) : [];
  }
  function stages(design, world) {
    let k, took, lines;
    if (design.kind !== "kit") {
      return P.has(design, "drawing") ? P.each(design.drawing.stage).map((s) => ({"name": s.name, "about": s.about, "hours": null})) : [];
    }
    k = new Kit(design);
    took = Object.fromEntries(Object.entries(minutes_up(k, world)).map(([name, v]) => [name, v / 60]));
    took["anchors in"] = hours(k, world)["anchors in"];
    lines = [["Ground screws", `Three lines of screws, one every ${P.format(k.S, ".2f")} m. Nothing is dug, nothing is poured.`, ["unload and sort", "anchors in"]], ["Base tubes", "Three lines of steel tube on the screws, levelled" + (P.truthy(k.railed) ? ", and one tube under each end wall." : "."), ["base tubes, levelled"]], ["Floor", "Floor panels across the tubes, two abreast." + (P.truthy(k.pinned) ? " Pins on the tubes put each one in its place." : ""), ["floor panels"]], ["Walls", "The wall panels stand on the floor's edge" + (P.truthy(k.pinned) ? ". They come with their caps and steel angles." : ", on a strip. One narrower panel in each wall turns the corner."), ["strips at foot and head", "wall panels"]], [P.truthy(k.tied) ? "Ties across the eaves" : "Posts and beam", P.truthy(k.tied) ? "A steel tube across the house at every joint. No post stands in the room." : "Posts down the middle and a beam on them, of the same tube as the base.", ["posts and beam"]], ["Roof", `Roof panels, wound up with a hand-cranked lift. They fall ${P.format(k.rise * 100, ".0f")} cm from the middle to both sides.` + (P.truthy(k.studs) ? " Studs and a cap close the ridge." : ""), ["roof panels", "ridge studs and cap"]], [P.truthy(k.pinned) ? "Rods" : "Bolts and rods", P.truthy(k.pinned) ? "Upright rods, one nut each. They hold the roof down and the walls square." + (k.ties < 2 * P.len(k.rod_joints("coast")) + 2 * (k.end - 1) ? " A windy site gets one at every joint." : "") : "Bolts through roof and floor, an eaves rail, and a rod down to the base at every wall joint.", ["upright rods", "through-bolts", "eaves rail and tie rods"]], ["Windows, door, connections", (P.truthy(k.pressed) ? "One roof cover in one piece, the skirt, windows" : "Windows") + ", door and loose floor boards. Water, sewage and power come in through the hatch.", ["roof board", "roof cover", "skirt", "windows and door", "floor boards, last checks"]]];
    return P.each(lines).map(([name, about, own]) => ({"name": name, "about": about, "hours": P.sum(P.each(own).map((line) => P.get(took, line, 0)))}));
  }
  const ENDS = ["End wall panel", "End wall panel at a corner", "Door panel"];
  const CORNERS = ["Wall panel at a corner", "End wall panel at a corner"];
  const STORM = ({"Wall panel at a corner: skin": CORNERS, "Wall panel at a corner: foam": CORNERS, "Panel strips beside a window: skin": ["Window panel"], "Panel strips beside the door: skin": ["Door panel"], "Cam locks along the roof's seams": ["Roof panel"], "Rivets at the walls' heads and feet": ["Steel angle"], "Pins at the roof panels' corners": ["Ridge stud", "Plate over a rod"], "Roof bolts M10, sideways": ["Roof panel"], "Roof panel in a storm: skin": ["Roof panel"], "Diagonal rods M10 in the end walls": ["Diagonal rod"], "Pins between the end walls' panels": ["Plate between end wall panels"], "End walls, held square by their rods": ["Upright rod"], "End walls, held square by their panels": ENDS, "Tubes under the end walls": ["Tube under an end wall"], "End wall panel's foot, pressed at a corner": ENDS, "Steel edge of the roof, between two rods": ["Steel edge"], "Steel edge of the roof, pulled by its pins": ["Steel edge"], "Rivets of the roof's steel edge": ["Steel edge"], "Ridge studs": ["Ridge stud"], "Ties across the eaves, pressed": ["Tie across"], "Corner anchors, pulled": ["Corner screw"], "Middle anchors, pulled": ["Middle screw"], "Anchors, pushed sideways": SCREWS, "Tie rod": ["Upright rod"]});
  const SNOWED = ({"Roof panel: skin": ["Roof panel"], "Roof panel: foam, for weeks": ["Roof panel"], "Roof panel, against a tested one": ["Roof panel"], "Pins that hand the thrust to the ties": ["Plate over a rod"], "Ties across the eaves, pulled": ["Tie across"], "Rivets that hand the thrust to the ties": ["Steel edge"], "Wall panel, pressed by the roof": WALLS, "Long wall over the last ground screw": WALLS, "Steel edge of the floor, under a wall": ["Steel edge"], "Steel edge of the roof, on a wall": ["Steel edge"], "End wall under the middle beam's end": ENDS, "Strip beside the door, under the middle beam's end": ["Door panel"], "Middle beam": ["Middle beam"], "Middle post": ["Middle post"]});
  const CROWD = ({"Floor panel: skin": ["Floor panel"], "Floor panel: foam": ["Floor panel"], "Middle base tube": ["Middle base tube"]});
  const HEAT = ({"panels": [...P.each(WALLS), "Roof panel", "Floor panel"], "walls": WALLS, "roof": ["Roof panel"], "floor": ["Floor panel"], "windows and door": ["Window", "Door"], "sun through glass": ["Window"], "warmth through glass": ["Window"], "fresh air": ["Fan"], "fresh air and leaks": ["Fan"]});
  const WIRES = ({"power": ["Power cable"], "water": ["Water pipe"], "sewage": ["Drain"], "cooling": ["Air conditioner"], "air": ["Fan"], "wiring": ["Skirting with sockets", "Sockets"]});
  function drawn_for(links, label) {
    return P.get(links, label.startsWith("Tie rod") ? "Tie rod" : label, []);
  }
  function views(design, world) {
    let goal, w, s, loads, ways, roof, denser, skin, shell, storm;
    [goal, w, s, loads, ways] = [world.goal, world.winter, world.summer, world.loads, design.services];
    roof = P.get(design, "roof", ({}));
    denser = P.get(roof, "fixing") === "pins" && P.get(roof, "held_by") === "posts" && P.get(roof, "rod_every_inland") === 2 && P.get(roof, "rod_every_coast") === 1;
    skin = ["Roof cover", "Foam board", "Skirt", "Ridge cap", "Corner cover"];
    shell = [...P.each(WALLS), ...P.each(skin), "Window", "Door", "Eaves rail", "Outside blind", "Steel angle", "Fan", "Air conditioner", "Upright rod", "Triangle over an end wall", "Plate between end wall panels", "Skirting with sockets", "Floor boards"];
    storm = "with a window broken. The wind pushes on a long wall, sucks at the roof and presses from inside.";
    return [({"id": "parts", "name": "Parts", "scale": "", "set": "inland", "links": ({}), "bare": [], "about": ""}), ({"id": "gust_inland", "name": "Storm", "scale": "share", "set": "inland", "links": STORM, "bare": skin, "case": "storm", "about": `A ${P.format(goal.gust_inland, "g")} m/s gust ${storm}`}), ({"id": "gust_coast", "name": "Sea storm", "scale": "share", "set": "coast", "links": STORM, "bare": skin, "case": "storm", "about": `A ${P.format(goal.gust_coast, "g")} m/s gust ${storm} The coast set has longer screws, more of them at the corners${P.truthy(denser) ? " and a rod at every joint" : ""}.`}), ({"id": "snow", "name": "Snow", "scale": "share", "set": "inland", "links": SNOWED, "bare": shell, "case": "snow", "about": `${P.format(goal.snow, "g")} kPa of snow: ${P.format(goal.snow * 1000.0 / 9.81 / SNOW, ".1f")} m of old, settled snow that lies for weeks.`}), ({"id": "floor_load", "name": "Crowd", "scale": "share", "set": "inland", "links": CROWD, "bare": [...P.each(shell), "Roof panel", "Middle beam", "Middle post", "Tie across", "Ridge stud", "Plate over a rod"], "case": "crowd", "about": `${P.format(goal.floor_load, "g")} kPa of people, and ${P.format(loads.fittings, "g")} of kitchen, bathroom and furniture.`}), ({"id": "quake", "name": "Earthquake", "scale": "share", "set": "inland", "links": STORM, "bare": skin, "case": "earthquake across", "about": `${P.format(loads.quake, ".0%")} of the house's weight pushes it sideways.`}), ({"id": "cold_night", "name": "Cold night", "scale": "kW", "set": "inland", "links": HEAT, "bare": [...P.each(skin), "Eaves rail"], "about": `${w.inside} °C inside, −${-w.outside} °C outside: where the heat goes.`}), ({"id": "hot_day", "name": "Hot day", "scale": "kW", "set": "inland", "links": HEAT, "bare": [...P.each(skin), "Eaves rail"], "about": `${s.hottest} °C, a clear July sky, the house turned the worst way to the sun: where the heat comes from.`}), ({"id": "hookup_hours", "name": "Connections", "scale": "hours", "set": "inland", "links": Object.fromEntries(Object.entries(WIRES).map(([way, names]) => [CATALOG.connect[ways[way]].name, names])), "bare": [...P.each(WALLS), ...P.each(skin), "Roof panel", "Steel angle", "Steel edge", "Window", "Door", "Upright rod", "Plate over a rod", "Floor boards", "Outside blind", "Eaves rail"], "about": "Everything that has to be connected at a move, and the work it takes."})];
  }
  return {SNOW, PERSON, SITES, WALLS, SCREWS, DRAWN, LOOKS, colour, part, FACES, EDGES, corners, faces, belongs, pierced, filling, framed, person, Drawing, recorded, parts, stages, ENDS, CORNERS, STORM, SNOWED, CROWD, HEAT, WIRES, drawn_for, views};
})();

return M;
})();
if (typeof module !== 'undefined') module.exports = Engine;
