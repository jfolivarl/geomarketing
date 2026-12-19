/* Geomarketing · Tipologías de producto (solo agencias de viajes)
 *
 * 1) Afinidad: cada tesela tiene una mezcla de producto según su población
 *    (edad, niños, renta, población extranjera, tamaño del hogar). Pesos = supuestos
 *    razonados a partir de estadísticas públicas de turismo; se pueden calibrar con ventas reales.
 * 2) Cercanía según el transporte: tiempo = el menor entre ir a pie o en bus/tranvía.
 *    Cada producto tiene su «paciencia» (τ, minutos): por un gran viaje se cruza la ciudad,
 *    por un billete no.
 * 3) Huff por producto con opción online: captación de un local nuevo en cada tesela.
 */
const PROD = (() => {
  if (SECTOR !== 'agencias') return null;

  const LIST = [
    {k:'gran', ticket:6000, tl:'gran viaje', t:'Gran viaje', d:'Japón, Islandia, Egipto, circuitos a medida: de 8.000 a 20.000 € por viaje', base:.03, umbral:25000, por:'ps', w:{p2:.15, p65:.1, ext:-.1}, tau:10, on:.20, col:'#D6AD55'},
    {k:'crucero', ticket:2500, tl:'cruceros', t:'Cruceros', d:'Cruceros y circuitos organizados: de 2.000 a 5.000 € por persona', base:.05, umbral:19000, por:'ps', w:{p65:.55, p2:.2, p1:-.35}, tau:10, on:.25, col:'#5b9cc4'},
    {k:'disney', ticket:1200, tl:'Disney y parques', t:'Disney y parques', d:'Parques temáticos y paquetes familiares: de 3.000 a 6.000 € por familia', base:.04, umbral:40000, por:'hg', w:{k012:.85, hh:.2}, tau:8, on:.30, col:'#F28B82'},
    {k:'etnico', ticket:900, tl:'viaje étnico', t:'Viaje étnico', d:'Visitar a la familia en el país de origen', base:.10, w:{ext:1.1, renta:-.2}, tau:8, on:.35, col:'#7fd18b'},
    {k:'vuelo', ticket:200, tl:'solo vuelo y billetes', t:'Solo vuelo y billetes', d:'Billetes de avión, tren y autobús', base:.43, w:{p1:.5, ext:.4, renta:.1}, tau:4, on:.55, col:'#a99af2'},
    {k:'escapada', ticket:300, tl:'solo alojamiento y escapadas', t:'Solo alojamiento y escapadas', d:'Hotel, puentes y fines de semana', base:.35, umbral:13000, por:'ps', w:{p2:.3, p1:.2, k012:.1}, tau:5, on:.45, col:'#3CC0CA'}
  ];
  LIST.forEach(p => Object.assign(p, (SUP.productos || {})[p.k]));   /* análisis de sensibilidad; en la web no cambia nada */

  /* Población extranjera: dato real si viene; en la demostración, un patrón sintético */
  const HAS_EXT = cells.some(c => c.ext != null) || DEMO_ON;
  cells.forEach(c => {
    if (c.k012 == null) c.k012 = c.p0 * .75;
    if (c.ext == null) c.ext = HAS_EXT || !DEMO_ON ? null : Math.max(.03, .07 + .16 * gs(c.x, c.y, 3400, 400, 2300) + .06 * gs(c.x, c.y, 1500, -1700, 1600) - .04 * gs(c.x, c.y, -700, -1500, 2100));
  });
  const extMed = HAS_EXT ? cells.filter(c => c.ext != null).reduce((a, c) => a + c.ext * c.pop, 0) / cells.filter(c => c.ext != null).reduce((a, c) => a + c.pop, 0) : null;
  cells.forEach(c => { if (c.ext == null) c.ext = extMed ?? .1; });

  /* Variables estandarizadas (ponderadas por población) */
  const V = ['renta', 'p0', 'k012', 'p1', 'p2', 'p65', 'ext', 'hh'];
  const PW = cells.map(c => Math.max(c.pop, 1)), PT = PW.reduce((a, b) => a + b, 0);
  const ST = Object.fromEntries(V.map(v => { const m = cells.reduce((s, c, i) => s + c[v] * PW[i], 0) / PT; return [v, {m, s:Math.sqrt(cells.reduce((s, c, i) => s + PW[i] * (c[v] - m) ** 2, 0) / PT) || 1}]; }));
  const z = (c, v) => Math.max(-2.5, Math.min(2.5, (c[v] - ST[v].m) / ST[v].s));

  /* Poder adquisitivo: un producto caro no sube poco a poco con la renta; o se lo pueden permitir o no.
     Dentro de cada tesela se supone una distribución log-normal de la renta (σ = 0,55) y se calcula la parte de la
     población por encima del umbral de cada producto. El gran viaje, los cruceros y las escapadas se pagan por persona:
     el umbral va sobre la renta por persona (una familia numerosa con renta de hogar media no paga Japón para cinco).
     Disney se compra por familia: umbral sobre la renta del hogar. */
  const erf = x => { const t = 1 / (1 + .3275911 * Math.abs(x)), y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - .284496736) * t + .254829592) * t * Math.exp(-x * x); return x >= 0 ? y : -y; };
  const SIG = SUP.sigma ?? .55, hogar = c => c.renta * c.hh;
  const puede = (c, U, por) => { if (!U) return 1; const med = (por === 'hg' ? hogar(c) : c.renta) * Math.exp(-SIG * SIG / 2); return .5 * (1 - erf(Math.log(U / med) / (SIG * Math.SQRT2))); };
  const PUEDE_CITY = LIST.map(p => cells.reduce((a, c) => a + puede(c, p.umbral, p.por) * c.pop, 0) / cells.reduce((a, c) => a + c.pop, 0));

  /* Mezcla de producto por tesela y viajeros por producto */
  const viajT = c => c.pop * SEG.todos.f(c) * CFG.renta(c);
  cells.forEach(c => {
    c.puede = LIST.map(p => puede(c, p.umbral, p.por));
    const sc = LIST.map((p, i) => p.base * (c.puede[i] / PUEDE_CITY[i]) * Math.exp((SUP.afinidad ?? .75) * Object.entries(p.w).reduce((a, [v, w]) => a + w * z(c, v), 0)));
    const tot = sc.reduce((a, b) => a + b, 0), vt = viajT(c);
    c.sc = sc; c.mix = sc.map(s => s / tot);
    c.dp = c.mix.map(m => m * vt);
  });
  const CITY = LIST.map((p, i) => cells.reduce((a, c) => a + c.dp[i], 0));
  const CITYMIX = CITY.map(v => v / CITY.reduce((a, b) => a + b, 0));
  const SC_MED = LIST.map((p, i) => cells.reduce((a, c) => a + c.sc[i] * c.pop, 0) / cells.reduce((a, c) => a + c.pop, 0));
  cells.forEach(c => {
    c.idx = c.sc.map((v, i) => v / SC_MED[i] * 100);  /* afinidad absoluta: no depende de lo que se venda poco en la tesela */
    c.dom = c.idx.indexOf(Math.max(...c.idx));
  });

  /* Tiempo de viaje: a pie (80 m/min, rodeo 1,3) o en bus/tranvía (andar a la parada + 6 min de espera + 250 m/min, rodeo 1,2) */
  const HAS_PT = cells.some(c => c.dps != null);
  const dC = c => c.dps ?? 350, dA = a => a.dps ?? 250;
  const tiempo = (c, d, dpsDest) => Math.min(d * 1.3 / 80, dC(c) / 80 + 6 + d * 1.2 / 250 + dpsDest / 80);
  const T_AG = cells.map(c => agencias.map(a => tiempo(c, Math.hypot(c.x - a.x, c.y - a.y), dA(a))));

  /* Huff por producto. Una parte de cada producto se compra por internet (p.on, supuesto); el resto elige
     entre las agencias físicas según atractivo y tiempo, o no va a ninguna si todas quedan lejos (más de 1,5·τ) */
  const S_ = LIST.map(p => cells.map((c, ci) => agencias.reduce((a, ag, j) => a + (ag.A || 1) * Math.exp(-T_AG[ci][j] / p.tau), 0)));
  const O = LIST.map(p => Math.exp(-(SUP.noIr ?? 1.5)));
  function capta(pi, site){
    const p = LIST[pi];
    return cells.reduce((acc, c, ci) => {
      const a = Math.exp(-tiempo(c, Math.hypot(c.x - site.x, c.y - site.y), site.dps ?? dC(site)) / p.tau);
      return acc + c.dp[pi] * (1 - p.on) * a / (a + S_[pi][ci] + O[pi]);
    }, 0);
  }
  /* Parte que hoy no compra en ninguna agencia física: internet (supuesto) + quien la tiene demasiado lejos */
  const ONLINE = LIST.map((p, pi) => p.on + (1 - p.on) * cells.reduce((a, c, ci) => a + c.dp[pi] * O[pi] / (S_[pi][ci] + O[pi]), 0) / CITY[pi]);

  /* Mejores ubicaciones por producto: 3 teselas separadas al menos 1,5 km y donde vive su cliente (afinidad ≥ 100) */
  const BEST = {};
  function mejores(pi){
    if (BEST[pi]) return BEST[pi];
    const g = cells.filter(c => c.pop >= 300 && c.idx[pi] >= 100).map(c => ({c, v:capta(pi, c)})).sort((a, b) => b.v - a.v), out = [];
    for (const o of g){ if (out.every(s => Math.hypot(s.c.x - o.c.x, s.c.y - o.c.y) > 1500)) out.push(o); if (out.length === 3) break; }
    return BEST[pi] = out.map((o, i) => ({...o.c, n:i + 1, cap:o.v, share:o.v / CITY[pi]}));
  }
  /* Distancia a la que el atractivo de un local cae por debajo del 8 % (tiempo = 2,5·τ), a pie o en bus y tranvía */
  const alcance = p => Math.round(Math.max(p.tau * 2.5 * 80 / 1.3, Math.max(0, (p.tau * 2.5 - 350 / 80 - 6 - 250 / 80) * 250 / 1.2)) / 100) * 100;

  /* Facturación potencial en agencia física (€ al año): viajeros de cada producto × gasto medio por viajero
     (supuesto: gran viaje 6.000 €, crucero 2.500 €, Disney 1.200 €, étnico 900 €, escapada 300 €, billete 200 €)
     × parte que no se compra por internet. Es el criterio de «¿Dónde abrir?»: abarca todo el espectro de viajes. */
  const fact = c => c.dp.reduce((a, d, i) => a + d * LIST[i].ticket * (1 - LIST[i].on), 0);
  const FACT_CITY = cells.reduce((a, c) => a + fact(c), 0);
  return {LIST, CITY, CITYMIX, ONLINE, HAS_EXT, HAS_PT, PUEDE_CITY, FACT_CITY, mejores, alcance, capta, hogar, fact};
})();
