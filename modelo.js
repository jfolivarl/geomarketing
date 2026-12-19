/* Motor de cálculo compartido por la memoria (index.html) y el visor (visor.html).
   Autor: Juan Felipe Olivar Londoño. En el repositorio, la rejilla de demostración se
   sustituye por las secciones censales que descarga el flujo de datos automático. */
/* Formato español siempre: punto de miles (también en 1.765) y coma decimal */
const nf = (v, d = 0) => { const [i, f] = Math.abs(Number(v)).toFixed(d).split('.'); return (Number(v) < 0 && Number(i + (f || '')) ? '−' : '') + i.replace(/\B(?=(\d{3})+(?!\d))/g, '.') + (f ? ',' + f : ''); };
const pct = v => nf(v * 100, 1) + ' %';
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
/* ============ Datos de demostración (rejilla sintética, semilla fija) ============
   En el repo se sustituyen por: ADRH del INE (renta), indicadores por sección del
   Ayuntamiento de Zaragoza (edad y hogares) y agencias registradas en Aragón Open Data. */
const LON0 = -0.885, LAT0 = 41.648, KX = 83300, KY = 111000, R = 450;
const ll = (x, y) => [LAT0 + y / KY, LON0 + x / KX];
let seed = 7; const rnd = () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const gs = (x, y, cx, cy, r) => Math.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (r * r));
const riverY = x => 900 + 320 * Math.sin(x / 2500);
const ZSEED = [[-300,300],[1500,1800],[-2000,1900],[-2600,-600],[-800,-2200],[1500,-1700],[3200,0],[4800,2200],[-4800,600],[-4200,-3200],[1200,-3800],[3600,-3400]];

const cells = [];
for (let r = -8; r <= 8; r++) for (let c = -10; c <= 10; c++){
  const x = c * Math.sqrt(3) * R + (r & 1 ? Math.sqrt(3) * R / 2 : 0), y = r * 1.5 * R;
  if ((x / 6800) ** 2 + (y / 4700) ** 2 > 1 + .15 * Math.sin(x / 1500 + y / 1100)) continue;
  if (Math.abs(y - riverY(x)) < 170) continue;
  const d = Math.hypot(x + 300, y - 300);
  const pop = Math.round(5200 * gs(x, y, -300, 300, 3400) + 900 + 700 * rnd());
  const p65 = .17 + .12 * gs(x, y, -300, 300, 2600) - .06 * gs(x, y, -3800, -3400, 2200) + .03 * rnd();
  const p0 = .12 + .09 * gs(x, y, -3800, -3400, 2200) + .05 * gs(x, y, 3800, 3000, 1800) + .02 * rnd();
  const p1 = .21 + .05 * gs(x, y, -1500, -600, 1500) + .02 * rnd();
  const renta = Math.round(13200 + 5600 * gs(x, y, -700, -1500, 2100) + 2200 * gs(x, y, -3600, -3200, 2000) - 2600 * gs(x, y, 3400, 400, 2300) + 1300 * (rnd() - .5));
  const hh = 2.15 + 3.2 * (p0 - .12) - 1.4 * (p65 - .17) + .1 * rnd();
  let z = 0, zd = 1e9; ZSEED.forEach((s, i) => { const k = Math.hypot(x - s[0], y - s[1]); if (k < zd){ zd = k; z = i; } });
  cells.push({id:cells.length + 1, x, y, pop, p0, p1, p65, p2:1 - p0 - p1 - p65, renta, hh, z, d});
}
/* Puntos de agencias de demostración (se generan siempre para que la rejilla sea idéntica en todos los sectores) */
const ag0 = [];
for (let i = 0; i < 32; i++){
  const a = rnd() * 6.283, k = i < 20 ? 1700 * Math.sqrt(rnd()) : 5200 * Math.sqrt(rnd());
  ag0.push({n:i + 1, x:-300 + k * Math.cos(a) * 1.2, y:300 + k * Math.sin(a) * .8, A:1, tipo:'agencia', name:'Agencia de viajes ' + (i + 1)});
}

/* ============ Datos reales (datos.js, generado por pipeline.py) ============
   Si existe, sustituye la rejilla de demostración por las teselas reales. */
const DATOS = (typeof window !== 'undefined' && window.DATOS && window.DATOS.teselas && window.DATOS.teselas.length) ? window.DATOS : null;
const DEMO_ON = !DATOS;
if (DATOS){ cells.length = 0; DATOS.teselas.forEach(t => cells.push({...t, d:0})); }
/* Río: polilíneas en metros locales */
const RIO = DATOS ? (DATOS.rio || []) : [Array.from({length:83}, (_, i) => { const x = -8200 + i * 200; return [x, riverY(x)]; })];
const FECHA_DATOS = DATOS ? DATOS.meta.generado : null;

/* ============ Modelo de demanda ============
   Probabilidad de viajar (Encuesta de Turismo de Residentes, INE, media nacional):
   por edad 16-34 78,8 %, 35-64 72,9 %, 65+ 53,3 %; por ingresos del hogar al mes
   <1.000 € 41,5 %, 1.000-1.499 56,8 %, 1.500-2.499 70,7 %, 2.500-3.499 83,6 %;
   el tramo de 3.500 € o más (88 %) es un supuesto. */
const pInc = m => m < 1000 ? .415 : m < 1500 ? .568 : m < 2500 ? .707 : m < 3500 ? .836 : .88;

/* ============ Sectores: cada estudio es una ficha de configuración ============ */
const SECTORES = {
  agencias:{
    nombre:'Agencias de viajes', ficha:'index.html#memoria',
    t:{uni:'viajeros', Uni:'Viajeros', comp:'agencias', compSg:'agencia', Comp:'Agencias de viajes', CompSg:'Agencia de viajes', sinFrase:'clientes que hoy compran online', demandaT:'Demanda de viajes', distTxt:'10 minutos a pie', cubreTxt:'a menos de 10 minutos a pie'},
    segs:{
      todos:{t:'Todos los perfiles', f:c => c.p1 * .788 + c.p2 * .729 + c.p65 * .533 + c.p0 * .729},
      mayores:{t:'Mayores de 65 (cruceros, circuitos)', f:c => c.p65 * .533},
      familias:{t:'Familias con niños', f:c => c.p0 * .729},
      jovenes:{t:'Jóvenes de 16 a 34 (escapadas)', f:c => c.p1 * .788}
    },
    renta:c => pInc(c.renta * c.hh / 12) / .707,
    comp:() => ag0, cubre:a => true, radio:800,
    cov:[[400, 'Agencia a menos de 5 min a pie'], [800, 'De 5 a 10 min'], [1200, 'De 10 a 15 min'], [1e9, 'Sin agencia a menos de 15 min']],
    trait:{p0:['Familias con niños', 'Paquetes familiares, parques temáticos, playa'], p1:['Jóvenes adultos', 'Escapadas, vuelos low cost, festivales'], p65:['Población mayor', 'Cruceros, circuitos culturales, balnearios'], renta:['Renta alta', 'Viajes a medida y de larga distancia'], hh:['Hogares grandes', 'Apartamentos y viajes en grupo']},
    how:{
      demanda:'Población de cada segmento × probabilidad de viajar por edad e ingresos del hogar, según la Encuesta de Turismo de Residentes del INE (media nacional). El tramo de 3.500 € o más al mes es un supuesto. Índice 100 = media de la ciudad.',
      comp:'Distancia en línea recta desde el centro de cada tesela a la agencia más cercana; 400, 800 y 1.200 m equivalen a unos 5, 10 y 15 minutos a pie. En el repositorio se calculará por la red de calles. Agencias: registro de la Dirección General de Turismo del Gobierno de Aragón.',
      perfiles:'Agrupa los barrios que se parecen en edad, renta y tamaño del hogar en cinco tipos. Así se sabe qué producto encaja en cada uno: cruceros y circuitos donde predominan los mayores, paquetes familiares donde hay muchos niños, escapadas donde viven jóvenes. Técnica: segmentación geodemográfica con k-means.',
      fuentes:'INE (renta y turismo de residentes), Ayuntamiento de Zaragoza (padrón por sección), Gobierno de Aragón (agencias) e IGN (direcciones de CartoCiudad).'
    }
  },
  peluqueria:{
    nombre:'Peluquería infantil', ficha:'index.html',
    t:{uni:'cortes', Uni:'Cortes', comp:'peluquerías infantiles', compSg:'peluquería', Comp:'Peluquerías', CompSg:'Peluquería', sinFrase:'familias que hoy van a una peluquería general o cortan en casa', demandaT:'Demanda de cortes', distTxt:'5 minutos en coche', cubreTxt:'a menos de 1,5 km'},
    /* Cortes al año por niño: supuestos orientativos (más frecuentes en edad escolar) */
    segs:{
      todos:{t:'Todos los niños de 0 a 12', f:c => (c.k012 ?? c.p0 * .81) * (.45 * 4 + .55 * 7)},
      peques:{t:'Primera infancia (0 a 5 años)', f:c => (c.k012 ?? c.p0 * .81) * .45 * 4},
      escolares:{t:'Escolares (6 a 12 años)', f:c => (c.k012 ?? c.p0 * .81) * .55 * 7}
    },
    renta:c => Math.min(1.5, Math.max(.6, (c.renta / 15000) ** .7)),
    comp:() => {
      let s2 = 11; const r2 = () => { s2 |= 0; s2 = s2 + 0x6D2B79F5 | 0; let t = Math.imul(s2 ^ s2 >>> 15, 1 | s2); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
      const tot = cells.reduce((a, c) => a + c.pop, 0), out = [];
      for (let i = 0; i < 60; i++){ let r = r2() * tot, c = cells[0]; for (const x of cells){ r -= x.pop; if (r <= 0){ c = x; break; } } out.push({n:i + 1, x:c.x + (r2() - .5) * 500, y:c.y + (r2() - .5) * 500, A:.6, tipo:'general', name:'Peluquería ' + (i + 1)}); }
      [[-400, 200], [1400, 1700], [-2300, -800]].forEach(([x, y], i) => out.push({n:61 + i, x, y, A:2.5, tipo:'infantil', name:'Peluquería infantil ' + (i + 1)}));
      return out;
    },
    cubre:a => a.tipo === 'infantil', radio:1500,
    cov:[[1000, 'Peluquería infantil a menos de 1 km'], [2000, 'De 1 a 2 km'], [3000, 'De 2 a 3 km'], [1e9, 'A más de 3 km']],
    trait:{p0:['Familias con niños', 'Zona de juegos, bono familiar y cortes los sábados'], p1:['Jóvenes adultos', 'Primer corte del bebé y packs padre e hijo'], p65:['Población mayor', 'Bonos regalo para abuelos y horario de mañana'], renta:['Renta alta', 'Peinados de comunión, fiestas y servicios premium'], hh:['Hogares grandes', 'Descuento por hermanos']},
    how:{
      demanda:'Niños de cada edad × cortes al año (unos 4 en primera infancia y 7 en edad escolar, supuestos orientativos), corregido por la renta del hogar: con más renta se va más a la peluquería y menos se corta en casa. Índice 100 = media de la ciudad.',
      comp:'Distancia en línea recta a la peluquería infantil más cercana. Las peluquerías generales también compiten, pero con menos atractivo para los niños. En el repositorio, peluquerías de OpenStreetMap y distancias por calles.',
      perfiles:'Agrupa los barrios que se parecen en edad, renta y tamaño del hogar en cinco tipos, y a cada uno le asigna el servicio que más encaja: bonos familiares donde hay muchos niños, peinados de comunión donde la renta es alta, descuentos por hermanos en hogares grandes. Técnica: segmentación geodemográfica con k-means.',
      fuentes:'INE (renta por sección censal), Ayuntamiento de Zaragoza (padrón por sección y edad), OpenStreetMap (peluquerías) e IGN (direcciones de CartoCiudad).'
    }
  }
};
const SECTOR = (typeof window !== 'undefined' && window.SECTOR) || 'agencias';
const CFG = SECTORES[SECTOR], T = CFG.t;
/* Supuestos alternativos, solo para el análisis de sensibilidad (carpeta analisis/). En la web no existen y no cambian nada. */
const SUP = (typeof window !== 'undefined' && window.SUPUESTOS) || {};
if (SUP.radio != null) CFG.radio = SUP.radio;
const ATRACTIVO = {agencia:1, infantil:2.5, general:.6, dentista:1};
const REAL_COMP = DATOS && DATOS.comp && DATOS.comp[SECTOR] && DATOS.comp[SECTOR].length ? DATOS.comp[SECTOR] : null;
const agencias = REAL_COMP ? REAL_COMP.map((a, i) => ({...a, n:i + 1, A:ATRACTIVO[a.tipo] || 1})) : CFG.comp();
const REAL_DIST = REAL_COMP && DATOS.dist && DATOS.dist[SECTOR] && DATOS.dist[SECTOR].length === cells.length ? DATOS.dist[SECTOR] : null;
cells.forEach((c, i) => {
  if (REAL_DIST && REAL_DIST[i] != null){ c.dist = REAL_DIST[i]; return; }
  let cand = agencias.filter(CFG.cubre); if (!cand.length) cand = agencias;
  c.dist = Math.min(...cand.map(a => Math.hypot(c.x - a.x, c.y - a.y)));
});
const SEG = CFG.segs;
const S = {seg:'todos', ind:'pop', k:3, beta:SUP.beta ?? 2, attr:1, newAg:null};
const viaj = c => c.pop * SEG[S.seg].f(c) * CFG.renta(c);
const xy = latlng => ({x:(latlng.lng - LON0) * KX, y:(latlng.lat - LAT0) * KY});
const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);

/* ============ Clasificación y colores ============ */
const PAL = {
  pob:['#223c59','#1d4f5e','#14808A','#3CC0CA','#a8e6ea'],
  ren:['#223c59','#3a4747','#76683f','#b8924a','#ecd08a'],
  dem:['#223c59','#1d5560','#14808A','#7fb98a','#D6AD55'],
  zon:['#223c59','#24496a','#2f6d94','#5b9cc4','#a9d0ea'],
  huf:['#1f3449','#3d3a52','#7a4e6b','#c2697a','#F28B82'],
  cl:['#3CC0CA','#D6AD55','#F28B82','#a99af2','#7fd18b']
};
const qbreaks = vals => { const s = [...vals].sort((a, b) => a - b); return [.2, .4, .6, .8].map(q => s[Math.floor(q * (s.length - 1))]); };
const cls = (v, br) => { const i = br.findIndex(b => v <= b); return i < 0 ? br.length : i; };
const RENTA_BR = [12000, 14000, 16000, 18000];
const IND = {
  pop:{t:'Población', v:c => c.pop, f:v => nf(v)},
  p65:{t:'Mayores de 65', v:c => c.p65, f:pct},
  p0:{t:'Menores de 16', v:c => c.p0, f:pct},
  hh:{t:'Personas por hogar', v:c => c.hh, f:v => nf(v, 2)}
};
const COV = CFG.cov.map(([d, t], i) => [d, ['#5b9cc4', '#2f6d94', '#24496a', '#D6AD55'][i], t]);
const GI = [[2.58, '#F28B82', 'Punto caliente (99 %)'], [1.96, '#b9646c', 'Punto caliente (95 %)'], [1.65, '#6e4556', 'Punto caliente (90 %)'], [-1.65, '#22384f', 'Sin patrón significativo'], [-1.96, '#1b5560', 'Punto frío (90 %)'], [-2.58, '#14808A', 'Punto frío (95 %)'], [-1e9, '#3CC0CA', 'Punto frío (99 %)']];
const HUF = [[.1, 'Residual (menos del 10 %)'], [.25, 'Disputada (10 – 25 %)'], [.5, 'Disputada (25 – 50 %)'], [.75, 'Dominante (50 – 75 %)'], [1.01, 'Dominante (más del 75 %)']];

/* ============ Segmentación geodemográfica (k-means, k = 5) ============ */
const VARS = ['p0', 'p1', 'p65', 'renta', 'hh'];
/* Con datos reales cada tesela pesa según su población (las teselas rurales casi vacías no deforman los grupos) */
const W = cells.map(c => DATOS ? Math.max(c.pop, 1) : 1), WT = W.reduce((a, b) => a + b, 0);
const st = VARS.map(v => { const m = cells.reduce((s, c, i) => s + c[v] * W[i], 0) / WT; return {m, s:Math.sqrt(cells.reduce((s, c, i) => s + W[i] * (c[v] - m) ** 2, 0) / WT) || 1}; });
const Z = cells.map(c => VARS.map((v, i) => (c[v] - st[i].m) / st[i].s));
const d2 = (a, b) => a.reduce((s, x, i) => s + (x - b[i]) ** 2, 0);
let cent = [Z[DATOS ? W.indexOf(Math.max(...W)) : 0]];
while (cent.length < 5){ const w = Z.map((z, i) => W[i] * Math.min(...cent.map(c => d2(z, c)))), t = w.reduce((a, b) => a + b, 0); let r = rnd() * t, i = 0; while ((r -= w[i]) > 0) i++; cent.push(Z[i]); }
for (let it = 0; it < 60; it++){
  Z.forEach((z, i) => { let b = 0, bd = 1e9; cent.forEach((c, k) => { const d = d2(z, c); if (d < bd){ bd = d; b = k; } }); cells[i].k = b; });
  cent = cent.map((c, k) => { const idx = Z.map((z, i) => i).filter(i => cells[i].k === k), wk = idx.reduce((s, i) => s + W[i], 0); return idx.length ? VARS.map((v, j) => idx.reduce((s, i) => s + Z[i][j] * W[i], 0) / wk) : c; });
}
const TRAIT = CFG.trait;
/* Nombre de cada tipo: su rasgo más marcado y, si coincide con otro, el segundo rasgo o el nivel de renta */
const MATIZ = {p0:'con niños', p1:'jóvenes', p65:'mayores', renta:'renta alta', hh:'hogares grandes'};
const PERF = cent.map((c, k) => {
  const tr = VARS.map((v, i) => [v, c[i]]).filter(t => t[0] !== 'hh' || c[0] < .5).sort((a, b) => b[1] - a[1]);
  const top = tr[0][0], rz = c[3];
  const renta = top !== 'renta' && rz > .5 ? 'renta alta' : rz < -.5 ? 'renta modesta' : '';
  return {k, top, tr, renta, name:TRAIT[top][0] + (renta ? ' · ' + renta : ''), prod:TRAIT[top][1], cs:cells.filter(x => x.k === k)};
});
PERF.forEach(p => {
  if (PERF.filter(q => q.name === p.name).length < 2) return;
  const sec = p.tr.find(t => t[0] !== p.top && t[0] !== 'renta' && t[1] > 0);
  p.name = TRAIT[p.top][0] + ' · ' + (sec ? MATIZ[sec[0]] : p.renta || (p.tr[1] ? MATIZ[p.tr[1][0]] : ''));
});
const seen = {}; PERF.forEach(p => { seen[p.name] = (seen[p.name] || 0) + 1; if (seen[p.name] > 1) p.name += ' (' + seen[p.name] + ')'; });

/* ============ Métodos ============ */
function getisOrd(){
  const x = cells.map(c => c.v), n = x.length, m = x.reduce((a, b) => a + b, 0) / n, s = Math.sqrt(x.reduce((a, b) => a + b * b, 0) / n - m * m);
  cells.forEach(c => {
    let sw = 0, swx = 0; cells.forEach((o, j) => { if (dist(c, o) <= 1000){ sw++; swx += x[j]; } });
    c.gi = (swx - m * sw) / (s * Math.sqrt((n * sw - sw * sw) / (n - 1)));
  });
}
function bestSites(){
  const covered = new Set(cells.filter(c => c.dist <= CFG.radio).map(c => c.id)), sites = [];
  for (let k = 0; k < S.k; k++){
    let best = null, bv = 0;
    cells.forEach(cand => { const v = cells.reduce((a, c) => a + (!covered.has(c.id) && dist(cand, c) <= CFG.radio ? c.v : 0), 0); if (v > bv){ bv = v; best = cand; } });
    if (!best) break;
    cells.forEach(c => { if (dist(best, c) <= CFG.radio && !covered.has(c.id)){ covered.add(c.id); c.site = k + 1; } });
    sites.push({...best, gain:bv, n:k + 1});
  }
  return sites;
}
const STORES = () => agencias.map(a => ({...a}));
function huff(stores){
  const sh = stores.map(() => 0);
  cells.forEach(c => {
    const u = stores.map(s => s.A * Math.max(dist(c, s) / 1000, .15) ** -S.beta), t = u.reduce((a, b) => a + b, 0);
    c.p = u.map(x => x / t); c.p.forEach((p, j) => sh[j] += p * c.v);
  });
  return sh;
}

/* Núcleo urbano: extensión que reúne el 95 % de la población (para encuadrar mapas sin los barrios rurales lejanos) */
const CORE = (() => { const q = (k, lo, hi) => { const s = [...cells].sort((a, b) => a[k] - b[k]), tot = s.reduce((a, c) => a + c.pop, 0); let acc = 0, a = null, b = null; for (const c of s){ acc += c.pop; if (a === null && acc >= tot * lo) a = c[k]; if (b === null && acc >= tot * hi) b = c[k]; } return [a, b]; }; const [x0, x1] = q('x', .025, .975), [y0, y1] = q('y', .025, .975); return {x0:x0 - R * 2, x1:x1 + R * 2, y0:y0 - R * 2, y1:y1 + R * 2}; })();
const zonas = DATOS ? DATOS.zonas.map((z, i) => ({i, name:z.name, cs:cells.filter(c => c.z === i), cx:z.cx, cy:z.cy})).filter(z => z.cs.length) : ZSEED.map((s, i) => { const cs = cells.filter(c => c.z === i); return {i, name:'Zona ' + (i + 1), cs, cx:cs.reduce((a, c) => a + c.x, 0) / cs.length, cy:cs.reduce((a, c) => a + c.y, 0) / cs.length}; });
const zonaDe = c => zonas.find(z => z.i === c.z) || {name:'—'};
const ranking = () => {
  const tot = cells.reduce((a, c) => a + c.v, 0), totPop = cells.reduce((a, c) => a + c.pop, 0);
  return zonas.map(z => { const v = z.cs.reduce((a, c) => a + c.v, 0), p = z.cs.reduce((a, c) => a + c.pop, 0); return {...z, v, p, share:v / tot, idx:v / p / (tot / totPop) * 100}; }).sort((a, b) => b.v - a.v);
};

