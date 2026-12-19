/* Visor de geomarketing · lógica compartida; el sector lo fija window.SECTOR antes de cargar modelo.js */
{
const $ = id => document.getElementById(id);
const isMob = () => matchMedia('(max-width:700px), (max-height:500px)').matches;

/* ============ Menú ============ */
const SECTIONS = [['conclusion','¿Dónde abrir?'],['poblacion','Población'],['renta','Renta'],['perfiles','Perfiles de barrio'],['demanda', T.demandaT],...(typeof PROD !== 'undefined' && PROD ? [['productos', 'Productos']] : []),['puntos-calientes','Puntos calientes'],['competencia','Competencia'],['ubicaciones','Mejores ubicaciones'],['simulador','Simulador de apertura'],['zonas','Zonas para campañas'],['geocodificador','Geocodificador']];
const menu = $('menu');
menu.innerHTML = SECTIONS.map(([id, t]) => `<li><a href="#${id}" data-id="${id}">${t}</a></li>`).join('');
/* Flechas: pasan a la sección anterior o siguiente y la marcan en el menú */
const arrows = () => { const i = SECTIONS.findIndex(s => s[0] === active); $('prev').hidden = $('next').hidden = false; $('prev').disabled = i <= 0; $('next').disabled = i >= SECTIONS.length - 1; };
const step = d => { const i = SECTIONS.findIndex(s => s[0] === active), n = SECTIONS[i + d]; if (n) location.hash = n[0]; };
$('prev').onclick = () => step(-1); $('next').onclick = () => step(1);
menu.addEventListener('scroll', arrows, {passive:true}); addEventListener('resize', arrows);
menu.addEventListener('keydown', e => { if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return; const a = [...menu.querySelectorAll('a')], n = a[a.indexOf(document.activeElement) + (e.key === 'ArrowRight' ? 1 : -1)]; if (n){ e.preventDefault(); n.focus(); n.scrollIntoView({inline:'center', block:'nearest'}); } });

/* ============ Mapa y controles ============ */
const map = L.map('map', {zoomControl:false, attributionControl:false, minZoom:10, maxZoom:17, zoomSnap:.5});
L.control.attribution({position:isMob() ? 'bottomleft' : 'bottomright', prefix:'<strong>Autor: Juan Felipe Olivar Londoño</strong> · ' + (DEMO_ON ? 'Datos de demostración' : 'Datos: INE, Ayto. de Zaragoza, Gobierno de Aragón, IGN y OSM · ' + FECHA_DATOS) + ' · Cálculos en EPSG:25830 · Leaflet'}).addTo(map);
L.control.zoom({position:'topleft', zoomInTitle:'Acercar', zoomOutTitle:'Alejar'}).addTo(map);
const control = (pos, cl, build) => new (L.Control.extend({onAdd(){ const d = L.DomUtil.create('div', cl); build(d); L.DomEvent.disableClickPropagation(d); L.DomEvent.disableScrollPropagation(d); return d; }}))({position:pos}).addTo(map);
control('topleft', 'leaflet-bar', d => { d.innerHTML = '<a href="#" role="button" title="Ver toda la ciudad" aria-label="Ver toda la ciudad"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/></svg></a>'; d.firstChild.onclick = e => { e.preventDefault(); fitAll(); }; });
control('topleft', 'infow', d => { d.innerHTML = '<button class="infob" id="infoB" aria-expanded="false" aria-controls="infoP" aria-label="Información de esta sección" title="Información">i</button>'; });
control('topleft', 'legwrap', d => { d.innerHTML = '<div class="legend collapsed"><button class="legend-header" id="legHead" aria-expanded="false"><span>Leyenda</span><span class="x" aria-hidden="true">×</span></button><div class="legend-content" id="legend"></div></div>'; });
L.control.scale({position:'bottomleft', imperial:false, maxWidth:150}).addTo(map);
/* Al imprimir, el mapa cambia de tamaño: se recoloca para que salga entero */
addEventListener('beforeprint', () => map.invalidateSize({animate:false}));
addEventListener('afterprint', () => map.invalidateSize({animate:false}));
control('bottomleft', 'm-norte', d => { d.setAttribute('role', 'img'); d.setAttribute('aria-label', 'Norte arriba'); d.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path class="lleno" d="M12 2.5l4 9.5-4-2-4 2z"/><path d="M9.5 21.5v-6l5 6v-6"/></svg>'; });
$('legHead').onclick = () => { const c = $('legHead').parentElement.classList.toggle('collapsed'); $('legHead').setAttribute('aria-expanded', !c); fitLegend(); };

const hexPoly = c => { const p = []; for (let i = 0; i < 6; i++){ const a = Math.PI / 180 * (60 * i + 30); p.push(ll(c.x + R * Math.cos(a), c.y + R * Math.sin(a))); } return p; };
const hexes = L.featureGroup(cells.map(c => { const l = L.polygon(hexPoly(c), {color:'#0c1925', weight:1.2, fillOpacity:.95}); l.cell = c; return l; })).addTo(map);
const RIO_L = RIO.map(l => l.map(([x, y]) => ll(x, y))), RIO_MAIN = RIO.length ? RIO.reduce((a, b) => b.length > a.length ? b : a) : null, RIO_LBL = RIO_MAIN && RIO_MAIN[Math.floor(RIO_MAIN.length * .62)];
const RIVER = L.layerGroup([...RIO_L.map(l => L.polyline(l, {color:'#24507a', weight:7, opacity:.95, interactive:false})), ...(RIO_LBL ? [L.marker(ll(RIO_LBL[0], RIO_LBL[1] + 10), {interactive:false, icon:L.divIcon({className:'', iconSize:[0, 0]})}).bindTooltip('Río Ebro', {permanent:true, direction:'center', className:'rio'})] : [])]).addTo(map);
const fitAll = () => map.fitBounds(L.latLngBounds(ll(CORE.x0, CORE.y0), ll(CORE.x1, CORE.y1)), {paddingTopLeft:isMob() ? [10, 110] : [70, 20], paddingBottomRight:[20, 40]});
new ResizeObserver(() => { map.invalidateSize(); fitLegend(); }).observe(map.getContainer());

/* Bordes de conjuntos de teselas: lados que no comparten con otra tesela del conjunto, unidos en líneas continuas */
const HW = Math.sqrt(3) * R / 2, HH = 1.5 * R, NB = [[1, 1], [-1, 1], [-2, 0], [-1, -1], [1, -1], [2, 0]];
const ijOf = c => [Math.round(c.x / HW), Math.round(c.y / HH)], KEY = (i, j) => i + ',' + j;
const CELLK = new Map(cells.map(c => [KEY(...ijOf(c)), c]));
const vert = (c, k) => { const a = Math.PI / 180 * (30 + 60 * k); return [Math.round(c.x + R * Math.cos(a)), Math.round(c.y + R * Math.sin(a))]; };
function chain(segs){
  const ends = new Map(), used = new Set(), out = [], pk = p => p[0] + ',' + p[1];
  segs.forEach((s, i) => [0, 1].forEach(e => { const k = pk(s[e]); (ends.get(k) || ends.set(k, []).get(k)).push(i); }));
  segs.forEach((s, i) => {
    if (used.has(i)) return; used.add(i); const line = [s[0], s[1]];
    for (const dir of [1, 0]) for (;;){
      const tip = dir ? line[line.length - 1] : line[0], n = (ends.get(pk(tip)) || []).find(j => !used.has(j)); if (n == null) break;
      used.add(n); const q = segs[n], nx = pk(q[0]) === pk(tip) ? q[1] : q[0]; dir ? line.push(nx) : line.unshift(nx);
    }
    out.push(line.map(p => ll(p[0], p[1])));
  });
  return out;
}
/* Límites de zona: lados entre teselas de zonas distintas y borde exterior */
const ZLIM_L = (() => { const segs = []; cells.forEach(c => { const [i, j] = ijOf(c); NB.forEach(([di, dj], k) => { const n = CELLK.get(KEY(i + di, j + dj)); if (!n || (n.z !== c.z && c.id < n.id)) segs.push([vert(c, k), vert(c, k + 1)]); }); }); return chain(segs); })();
/* Leyenda: alto ajustado al hueco real del mapa, para que el scroll llegue al final */
function fitLegend(){
  const lg = document.querySelector('.legend'); if (!lg) return;
  const m = map.getContainer().getBoundingClientRect(), t = lg.getBoundingClientRect().top;
  const r = lg.getBoundingClientRect(), z = lg.offsetHeight ? r.height / lg.offsetHeight : 1; /* en tele los controles van ampliados con zoom */
  lg.style.maxHeight = Math.max(160, (m.bottom - t - (isMob() ? 64 : 76 * z)) / z) + 'px';
}
addEventListener('resize', fitLegend);

const sph = (d, fill = '#e8eef4', ring = '#0b1722') => `<svg width="${d}" height="${d}" viewBox="0 0 100 100"><circle cx="50" cy="50" r="45" fill="${fill}" stroke="${ring}" stroke-width="8"/></svg>`;
const numIcon = (n, d = 30) => L.divIcon({className:'', iconSize:[d, d], html:`<svg width="${d}" height="${d}" viewBox="0 0 100 100" style="filter:drop-shadow(0 1px 3px rgba(0,0,0,.6))"><circle cx="50" cy="50" r="44" fill="#fff" stroke="#fff" stroke-width="8"/><circle cx="50" cy="50" r="36" fill="none" stroke="#0b1722" stroke-opacity=".18" stroke-width="2"/><text x="50" y="53" text-anchor="middle" dominant-baseline="middle" font-size="46" font-weight="700" font-family="Roboto,Arial" fill="#0b1722">${n}</text></svg>`});
const agLayer = L.markerClusterGroup({showCoverageOnHover:false, maxClusterRadius:45,
  iconCreateFunction:cl => { const n = cl.getChildCount(), d = n < 10 ? 34 : 44; return L.divIcon({className:'', iconSize:[d, d], html:esfSVG(d, n)}); }});
/* Agencia: esfera turquesa sobria con volumen (degradado radial) y borde blanco fino */
const esfSVG = (d = 22, n = '') => `<svg width="${d}" height="${d}" viewBox="0 0 100 100" aria-hidden="true" style="filter:drop-shadow(0 1px 2px rgba(0,0,0,.55))"><circle cx="50" cy="50" r="46" fill="url(#esfOro)" fill-opacity=".85" stroke="#fff" stroke-opacity=".9" stroke-width="4"/>${n !== '' ? `<text x="50" y="52" text-anchor="middle" dominant-baseline="middle" font-size="42" font-weight="700" font-family="Roboto,Arial" fill="#0b1722">${n}</text>` : ''}</svg>`;
const pinSVG = esfSVG;
const pinIcon = d => L.divIcon({className:'', iconSize:[d, d], html:esfSVG(d)});
agLayer.addLayers(agencias.map(a => L.marker(ll(a.x, a.y), {icon:pinIcon(a.tipo === 'general' ? 14 : 24), keyboard:false}).bindPopup(`<strong>${esc(a.name)}</strong><br><span style="color:#9fb0c0">Punto de demostración</span>`)));
const agPlain = L.layerGroup(agencias.map(a => L.marker(ll(a.x, a.y), {interactive:false, keyboard:false, icon:pinIcon(a.tipo === 'general' ? 11 : 18)})));
map.createPane('sitios').style.zIndex = 660; /* ubicaciones propuestas por encima de los nombres de zona */
const siteLayer = L.layerGroup(), zLabels = L.layerGroup(), geoLayer = L.layerGroup().addTo(map);
let newMarker = null;

function popup(c){
  const rows = [['Zona', zonaDe(c).name], ['Perfil', PERF[c.k].name], ['Población', nf(c.pop)], ['Menores de 16', pct(c.p0)], ['De 16 a 34', pct(c.p1)], ['De 35 a 64', pct(c.p2)], ['Mayores de 65', pct(c.p65)], ['Personas por hogar', nf(c.hh, 2)], ['Renta por persona', nf(c.renta) + ' €'], [(SECTOR === 'peluqueria' ? 'Peluquería infantil' : 'Agencia') + ' más cercana', nf(c.dist) + ' m'], [T.Uni + ' estimados', nf(c.v)]];
  if (c.gi != null) rows.push(['Gi* (puntuación z)', nf(c.gi, 2)]);
  if (c.ext != null && PRODON) rows.splice(8, 0, ['Población extranjera', pct(c.ext)]);
  const mix = PRODON ? `<b style="display:block;margin-top:8px">Qué vender aquí</b><table>${PROD.LIST.map((p, i) => [p, i]).sort((a, b) => c.idx[b[1]] - c.idx[a[1]]).map(([p, i]) => `<tr><th scope="row"><span class="box" style="background:${p.col};width:10px;height:10px"></span> ${esc(p.t)}</th><td>${nf(c.mix[i] * 100)} % · índice ${nf(c.idx[i])}</td></tr>`).join('')}</table>` : '';
  return `<strong>Celda ${c.id}</strong><br><span style="color:#9fb0c0">${esc(SEG[S.seg].t)}</span><table>${rows.map(r => `<tr><th scope="row">${r[0]}</th><td>${esc(r[1])}</td></tr>`).join('')}</table>${mix}`;
}

/* ============ Secciones ============ */
const box = c => `<span class="box" style="background:${c}"></span>`;
const ramp = (pal, labels) => `<table>${pal.map((c, i) => `<tr><td style="width:30px">${box(c)}</td><td>${esc(labels[i])}</td></tr>`).join('')}</table>`;
const brLabels = (br, f) => [`Hasta ${f(br[0])}`, `${f(br[0])} – ${f(br[1])}`, `${f(br[1])} – ${f(br[2])}`, `${f(br[2])} – ${f(br[3])}`, `Más de ${f(br[3])}`];
const radios = (name, obj, cur) => Object.entries(obj).map(([k, o]) => `<label><input type="radio" name="${name}" value="${k}" ${k === cur ? 'checked' : ''}> ${esc(o.t)}</label>`).join('');
const segPick = () => `<h3>Segmento</h3>${radios('seg', SEG, S.seg)}`;
const kpi = items => `<div class="kpis">${items.map(([v, t]) => `<div><b>${v}</b><span>${t}</span></div>`).join('')}</div>`;
const HOW = {}; const how = t => { HOW[active] = t; return ''; };
const DEMO = '';
const PRODON = typeof PROD !== 'undefined' && !!PROD;
const PI = () => PROD.LIST.findIndex(p => p.k === S.prod);
const eur = v => v >= 1e6 ? nf(v / 1e6, 1) + ' M€' : nf(Math.round(v / 1000)) + ' mil €';
if (PRODON) S.prod = 'mezcla';
const rankTable = (rk, n) => `<table class="rank"><tr><td><b>#</b></td><td><b>Zona</b></td><td class="n"><b>${T.Uni}</b></td><td class="n"><b>Índice</b></td></tr>${rk.slice(0, n).map((z, i) => `<tr><td>${i + 1}</td><td>${esc(z.name)}</td><td class="n">${nf(z.v)}</td><td class="n">${nf(z.idx)}</td></tr>`).join('')}</table>`;
const totV = () => cells.reduce((a, c) => a + c.v, 0);

let BR = [], RK = [], SITES = [], HUFF = null, CONC = null;
const SEC = {
  conclusion:{
    prep:() => {
      const k = S.k, seg = S.seg; S.k = 3; S.seg = 'todos'; cells.forEach(c => { c.v = PRODON ? PROD.fact(c) : viaj(c); c.site = 0; });
      SITES = bestSites(); S.k = k;
      const base = STORES(), after = huff([...base, {...SITES[0], A:1}]);
      CONC = {cap:after[after.length - 1], share:after[after.length - 1] / totV(), s:SITES[0]};
      S.seg = seg;
    }, sites:true, conc:true,
    style:c => ({fillColor:c.site === 1 ? '#D6AD55' : c.site ? '#7a6635' : '#223c59', ...(c.site === 1 ? {color:'#F3DCA0', weight:1.6, opacity:1} : {})}),
    legend:() => `<h3>Dónde abrir</h3><table><tr><td style="width:30px">${box('#D6AD55')}</td><td>Área ${T.cubreTxt} de la ubicación recomendada</td></tr><tr><td>${box('#7a6635')}</td><td>Áreas de las alternativas 2 y 3</td></tr></table>${how(`Responde a la pregunta principal del estudio. La ubicación 1 es la tesela que, con una ${T.compSg} nueva, llegaría a más ${PRODON ? 'facturación potencial' : T.uni} que hoy no tiene ninguna ${T.cubreTxt}: se elige con un modelo de máxima cobertura.${PRODON ? ' La facturación potencial suma todos los productos (gran viaje, cruceros, Disney, étnico, escapadas y billetes): viajeros de cada producto por su gasto medio, sin la parte que se compra por internet. Así pesan igual un barrio con muchos viajeros y uno con menos pero con más poder adquisitivo.' : ''} Después, el modelo de Huff estima qué parte del mercado se quedaría frente a la competencia que ya existe. Las ubicaciones 2 y 3 son las siguientes mejores, sin pisar el área de la primera.`)}`
  },
  poblacion:{
    prep:() => { BR = qbreaks(cells.map(IND[S.ind].v)); },
    style:c => ({fillColor:PAL.pob[cls(IND[S.ind].v(c), BR)]}),
    legend:() => `<h3>Indicador</h3>${radios('ind', IND, S.ind)}${ramp(PAL.pob, brLabels(BR, IND[S.ind].f))}<small>Cinco clases con el mismo número de celdas (cuantiles).</small>${how('Indicadores del padrón municipal por sección censal (Espacio de Datos del Ayuntamiento de Zaragoza): estructura de edad, hogares y personas por hogar.')}${DEMO}`
  },
  renta:{
    style:c => ({fillColor:PAL.ren[cls(c.renta, RENTA_BR)]}),
    legend:() => `<h3>Renta neta media por persona</h3>${ramp(PAL.ren, brLabels(RENTA_BR, v => nf(v) + ' €'))}${how('Atlas de Distribución de Renta de los Hogares (INE), elaborado con datos fiscales y publicado por sección censal. La última edición corresponde al año 2024.')}${DEMO}`
  },
  perfiles:{
    style:c => ({fillColor:PAL.cl[c.k]}),
    legend:() => `<h3>Tipos de barrio</h3><table class="rank">${PERF.map(p => { const pop = p.cs.reduce((a, c) => a + c.pop, 0), v = p.cs.reduce((a, c) => a + c.v, 0), r = p.cs.reduce((a, c) => a + c.renta * c.pop, 0) / pop; return `<tr><td style="width:28px">${box(PAL.cl[p.k])}</td><td><b>${esc(p.name)}</b><br><span class="sub">${nf(pop)} hab · ${nf(r)} €/pers. · ${nf(v / pop * 1000)} ${T.uni} por 1.000 hab</span><br><span class="sub">Producto: ${esc(p.prod)}</span></td></tr>`; }).join('')}</table>${how(CFG.how.perfiles)}${DEMO}`
  },
  demanda:{
    prep:() => { BR = qbreaks(cells.map(c => c.v)); RK = ranking(); }, labels:true,
    style:c => ({fillColor:PAL.dem[cls(c.v, BR)]}),
    legend:() => `${kpi([[nf(totV()), `${T.uni} estimados`], [nf(totV() / cells.reduce((a, c) => a + c.pop, 0) * 1000), 'por 1.000 habitantes']])}${segPick()}<h3>${T.Uni} estimados por tesela</h3>${ramp(PAL.dem, brLabels(BR, v => nf(v)))}<h3>Las 5 mejores zonas</h3>${rankTable(RK, 5)}${how(CFG.how.demanda)}${DEMO}`
  },
  productos:{
    prep:() => {
      cells.forEach(c => { c.site = 0; });
      if (S.prod === 'mezcla'){ SITES = []; return; }
      const pi = PI(), p = PROD.LIST[pi];
      SITES = PROD.mejores(pi).map(o => ({...o, txt:`${nf(o.cap)} viajeros de ${p.tl} al año (${nf(o.share * 100, 1)} % de la ciudad)`}));
      SITES.forEach(o => { const c = cells.find(x => x.id === o.id); if (c) c.site = o.n; });
    },
    get sites(){ return S.prod !== 'mezcla'; },
    get agPlain(){ return S.prod !== 'mezcla'; },
    style:c => {
      if (S.prod === 'mezcla') return {fillColor:PROD.LIST[c.dom].col, fo:Math.min(1, .45 + (c.idx[c.dom] - 100) / 60)};
      const i = c.idx[PI()];
      return {fillColor:PAL.zon[cls(i, [80, 95, 105, 120])], ...(c.site === 1 ? {color:'#F3DCA0', weight:1.6, opacity:1} : {})};
    },
    legend:() => {
      const pick = `<h3>Producto</h3><label><input type="radio" name="prod" value="mezcla" ${S.prod === 'mezcla' ? 'checked' : ''}> Qué vender en cada zona</label>${PROD.LIST.map(p => `<label><input type="radio" name="prod" value="${p.k}" ${S.prod === p.k ? 'checked' : ''}> ${box(p.col)} ${esc(p.t)}</label>`).join('')}`;
      const aviso = (PROD.HAS_EXT ? '' : '<small>Sin dato de población extranjera por sección: el viaje étnico usa la media de la ciudad.</small>') + (PROD.HAS_PT ? '' : '<small>Sin paradas de bus y tranvía: se supone una parada a 350 m de cada tesela.</small>');
      const HOWP = `Cada tesela tiene una mezcla de producto según quién vive en ella: edad, niños de 0 a 12 años, población extranjera, tamaño del hogar y, sobre todo, poder adquisitivo. Los productos caros no suben poco a poco con la renta: se calcula qué parte de la población de cada tesela supera el umbral de cada producto: 25.000 € netos por persona para un gran viaje de 8.000 a 20.000 €, 19.000 € para cruceros y 13.000 € para escapadas, que se pagan por persona; para Disney, que se compra por familia, 40.000 € por hogar. Así, un barrio de familias numerosas con renta por persona media no sale como cliente de gran viaje. Las ubicaciones propuestas solo se buscan donde el producto tiene afinidad de 100 o más. Los pesos son supuestos razonados con estadísticas públicas de turismo y se pueden ajustar con ventas reales por código postal. La cercanía se mide en tiempo, el menor entre ir a pie (80 m/min) o en bus o tranvía (andar a la parada, 6 min de espera y 250 m/min). Cada producto tiene su «paciencia»: por un gran viaje o un crucero la gente cruza la ciudad; por un billete compra en la agencia de al lado o por internet. Con eso, un modelo de Huff por producto, con la compra online como alternativa, estima cuántos viajeros captaría un local nuevo en cada tesela.`;
      if (S.prod === 'mezcla') return `${pick}<h3>Producto con más afinidad</h3><table>${PROD.LIST.map((p, i) => `<tr><td style="width:30px">${box(p.col)}</td><td>${esc(p.t)}<br><span class="sub">${nf(PROD.CITYMIX[i] * 100)} % de los viajeros de la ciudad · ${nf(cells.filter(c => c.dom === i).length)} teselas</span></td></tr>`).join('')}</table><small>Color más intenso: más por encima de la media de la ciudad. Toca una tesela para ver su mezcla.</small>${aviso}${how(HOWP)}`;
      const pi = PI(), p = PROD.LIST[pi];
      return `${pick}${kpi([[nf(PROD.CITY[pi]), 'viajeros en la ciudad'], [nf(PROD.ONLINE[pi] * 100) + ' %', 'hoy no compra en agencia física'], ['≈ ' + nf(PROD.alcance(p) / 1000, 1) + ' km', 'hasta dónde se desplazan']])}<p class="sub">${esc(p.d)}.${p.umbral ? ` Pueden permitírselo el ${nf(PROD.PUEDE_CITY[pi] * 100)} % de la población de la ciudad (renta neta ${p.por === 'hg' ? 'del hogar' : 'por persona'} de ${nf(p.umbral)} € o más).` : ''}</p><h3>Afinidad (100 = media de la ciudad)</h3>${ramp(PAL.zon, ['Menos de 80', '80 – 95', '95 – 105', '105 – 120', 'Más de 120'])}<h3>Dónde abrir para ${esc(p.tl)}</h3><table class="rank">${SITES.map(o => `<tr><td style="width:30px">${numIcon(o.n, 22).options.html}</td><td>${esc(zonaDe(o).name)} · celda ${o.id}</td><td class="n">${nf(o.cap)}</td></tr>`).join('')}</table><small>Viajeros al año que captaría un local nuevo, frente a la competencia actual. Se supone que el ${nf(p.on * 100)} % de este producto se compra por internet.</small>${aviso}${how(HOWP)}`;
    }
  },
  'puntos-calientes':{
    prep:getisOrd,
    style:c => ({fillColor:GI.find(g => c.gi >= g[0])[1]}),
    legend:() => { const hot = cells.filter(c => c.gi >= 1.96), p = hot.reduce((a, c) => a + c.pop, 0); return `${kpi([[nf(hot.length), 'celdas calientes (95 %)'], [nf(p), 'habitantes en ellas']])}${segPick()}<h3>Concentración de la demanda</h3>${ramp(GI.map(g => g[1]), GI.map(g => g[2]))}${how(`Estadístico Gi* de Getis-Ord sobre los ${T.uni} estimados, con vecindad de 1 km. Un punto caliente no es solo una celda con mucha demanda: es una celda rodeada de celdas que también la tienen, con significación estadística. Indica dónde concentrar publicidad exterior o eventos.`)}${DEMO}`; }
  },
  competencia:{
    agencias:true,
    style:c => ({fillColor:COV.find(k => c.dist <= k[0])[1]}),
    legend:() => { const sin = cells.filter(c => c.dist > CFG.cov[2][0]), p = sin.reduce((a, c) => a + c.pop, 0), v = sin.reduce((a, c) => a + c.v, 0); return `${kpi([[nf(agencias.length), T.comp === 'agencias' ? 'agencias' : 'peluquerías'], [nf(p), 'hab. en la última franja']])}<h3>Distancia a la ${T.compSg} ${SECTOR === 'peluqueria' ? 'infantil ' : ''}más cercana</h3><table>${COV.map(k => `<tr><td style="width:30px">${box(k[1])}</td><td>${k[2]}</td></tr>`).join('')}</table><p><label><input type="checkbox" id="agOn" checked> ${pinSVG(16)} ${T.Comp}</label></p><small>En las zonas de la última franja hay unos <b>${nf(v)}</b> ${T.uni} estimados: ${T.sinFrase}.</small>${how(CFG.how.comp)}${DEMO}`; }
  },
  ubicaciones:{
    prep:() => { cells.forEach(c => { c.site = 0; }); SITES = bestSites(); BR = qbreaks(cells.map(c => c.v)); }, agPlain:true, sites:true,
    style:c => c.site ? {fillColor:'#D6AD55', fillOpacity:.9} : c.dist <= CFG.radio ? {fillColor:'#2b4258'} : {fillColor:PAL.dem[cls(c.v, BR)]},
    legend:() => { const unc = cells.filter(c => c.dist > CFG.radio).reduce((a, c) => a + c.v, 0), g = SITES.reduce((a, s) => a + s.gain, 0); return `${kpi([[nf(g), `${T.uni} nuevos cubiertos`], [nf(g / unc * 100) + ' %', `de la demanda sin ${T.compSg}`]])}${segPick()}<h3>Número de locales</h3><div class="seg">${[1, 2, 3, 4, 5].map(k => `<button data-k="${k}" aria-pressed="${k === S.k}">${k}</button>`).join('')}</div><h3>Ubicaciones propuestas</h3><table class="rank">${SITES.map(s => `<tr><td style="width:30px">${numIcon(s.n, 22).options.html}</td><td>${esc(zonaDe(s).name)} · celda ${s.id}</td><td class="n">${nf(s.gain)}</td></tr>`).join('')}</table><button class="btn" id="toSim">Probar la n.º 1 en el simulador</button><h3>Leyenda</h3><table><tr><td style="width:30px">${box('#D6AD55')}</td><td>Cubierto por un local propuesto</td></tr><tr><td>${box('#2b4258')}</td><td>Ya cubierto por la competencia</td></tr><tr><td>${box(PAL.dem[3])}</td><td>Demanda sin cubrir (más claro, más ${T.uni})</td></tr></table>${how(`Modelo de máxima cobertura (Church y ReVelle) resuelto con un algoritmo voraz: en cada paso elige la tesela que cubre más ${T.uni} todavía sin un local especializado ${T.cubreTxt}. Es lo que en el sector se llama análisis de espacios en blanco.`)}${DEMO}`; }
  },
  simulador:{
    agPlain:true,
    prep:() => {
      const base = STORES(), before = huff(base);
      if (!S.newAg){ HUFF = {before}; cells.forEach(c => { c.pn = null; }); return; }
      const after = huff([...base, {...S.newAg, A:S.attr, name:'Nueva ' + T.compSg}]);
      cells.forEach(c => { c.pn = c.p[c.p.length - 1]; });
      const loss = base.map((s, j) => ({name:s.name, d:before[j] - after[j], pc:(before[j] - after[j]) / before[j]})).sort((a, b) => b.d - a.d);
      HUFF = {cap:after[after.length - 1], share:after[after.length - 1] / totV(), loss, avg:totV() / (base.length + 1)};
    },
    style:c => c.pn == null ? {fillColor:'#1f3449'} : {fillColor:PAL.huf[HUF.findIndex(h => c.pn < h[0])]},
    legend:() => !S.newAg ? `<h3>Abre una ${T.compSg} virtual</h3><p>Toca el mapa donde quieras abrirla. Después puedes arrastrarla para comparar ubicaciones.</p>${segPick()}${how(`Modelo gravitacional de Huff: la probabilidad de que los ${T.uni} de una tesela elijan un local crece con su atractivo y baja con la distancia elevada a β. Sumando sobre todas las teselas se obtienen los clientes esperados y la cuota de mercado de cada local.`)}${DEMO}`
      : `${kpi([[nf(HUFF.cap), `${T.uni} captados`], [nf(HUFF.share * 100, 1) + ' %', 'cuota de mercado'], [nf(HUFF.cap / HUFF.avg * 100), `índice vs. ${T.compSg} media`]])}${segPick()}<h3>Parámetros</h3><label class="rng">Atractivo de la nueva <b>${nf(S.attr, 1)}</b><input type="range" id="attr" min="0.5" max="3" step="0.5" value="${S.attr}"></label><small>1 = igual que una ${T.compSg} media; 2 = el doble (más grande, mejor marca o escaparate).</small><label class="rng">Fricción de la distancia (β) <b>${nf(S.beta, 1)}</b><input type="range" id="beta" min="1" max="3" step="0.5" value="${S.beta}"></label><small>Más alto = el cliente va al local más cercano; más bajo = se desplaza más.</small><h3>Probabilidad de elegir la nueva</h3>${ramp(PAL.huf, HUF.map(h => h[1]))}<h3>Canibalización: quién pierde clientes</h3><table class="rank">${HUFF.loss.slice(0, 5).map(l => `<tr><td>${esc(l.name)}</td><td class="n">−${nf(l.d)}</td><td class="n">−${nf(l.pc * 100, 1)} %</td></tr>`).join('')}</table><button class="btn ghost" id="clear">Quitar la ${T.compSg}</button>${how(`Modelo de Huff (1963): P = A·d^−β / Σ A·d^−β. Los locales existentes tienen atractivo ${SECTOR === 'peluqueria' ? '2,5 las infantiles y 0,6 las generales' : '1'}. En el repositorio se podrá calibrar β y usar distancias por calles.`)}${DEMO}`
  },
  zonas:{
    prep:() => { RK = ranking(); }, labels:true,
    style:c => ({fillColor:PAL.zon[cls(RK.find(z => z.i === c.z).idx, [80, 95, 105, 120])]}),
    legend:() => `${segPick()}<h3>Índice de potencial por zona</h3>${ramp(PAL.zon, ['Menos de 80', '80 – 95', '95 – 105', '105 – 120', 'Más de 120'])}<h3>Ranking para campañas</h3>${rankTable(RK, 12)}<button class="btn" id="copy">Copiar listado</button><small id="copyMsg"></small>${how('Cada zona equivaldrá a un código postal: las secciones censales se asignan al código postal de la mayoría de sus portales (direcciones de CartoCiudad). Índice 100 = media de la ciudad; por encima, más demanda de este perfil por habitante. Sirve para segmentar anuncios en redes y buzoneo.')}${DEMO}`
  },
  geocodificador:{
    style:() => ({fillColor:'#22384f', fillOpacity:.8}),
    legend:() => `<h3>Direcciones, una por línea</h3><textarea id="dirs" aria-label="Direcciones">Paseo de la Independencia 24, Zaragoza
Calle Alfonso I 10, Zaragoza
Avenida Goya 50, Zaragoza</textarea><button class="btn" id="geo">Geocodificar</button><div id="geoOut"></div>${how('Geocodificador de CartoCiudad (Instituto Geográfico Nacional): oficial y gratuito, devuelve coordenadas, código postal y si encontró el portal exacto o solo la calle. Funcionará en la versión publicada en GitHub Pages; esta vista previa no puede conectarse a servicios externos.')}`
  }
};

let active = null, OPAC = .78, CONCMIN = false, CONCFIT = false;
const ring = L.layerGroup();
['conc', 'concMin'].forEach(id => { L.DomEvent.disableClickPropagation($(id)); L.DomEvent.disableScrollPropagation($(id)); });
function restyle(){ const sec = SEC[active]; hexes.eachLayer(l => { const o = {color:'#ffffff', weight:.6, opacity:.75, fo:1, ...sec.style(l.cell)}; o.fillOpacity = o.fo * OPAC; delete o.fo; l.setStyle(o); }); }
function render(){
  const sec = SEC[active];
  cells.forEach(c => { c.v = viaj(c); });
  sec.prep?.();
  restyle();
  zLabels.clearLayers();
  if (sec.labels){ RK.forEach((z, i) => L.marker(ll(z.cx, z.cy), {interactive:false, keyboard:false, icon:L.divIcon({className:'', iconSize:[0, 0]})}).bindTooltip(`${i + 1}. ${esc(z.name)}`, {permanent:true, direction:'center', className:'lbl'}).addTo(zLabels)); zLabels.addTo(map); }
  else map.removeLayer(zLabels);
  sec.agencias ? agLayer.addTo(map) : map.removeLayer(agLayer);
  sec.agPlain ? agPlain.addTo(map) : map.removeLayer(agPlain);
  siteLayer.clearLayers();
  if (sec.sites){ SITES.forEach(s => L.marker(ll(s.x, s.y), {icon:numIcon(s.n), pane:'sitios'}).bindPopup(`<strong>Ubicación propuesta ${s.n}</strong><br>${esc(zonaDe(s).name)}<br>${s.txt || (active === 'conclusion' && PRODON ? `${eur(s.gain)} al año de facturación potencial ${T.cubreTxt}` : `${nf(s.gain)} ${T.uni} nuevos ${T.cubreTxt}`)}`).addTo(siteLayer)); siteLayer.addTo(map); }
  else map.removeLayer(siteLayer);
  apartaNombres(!!sec.sites);
  if (newMarker) active === 'simulador' ? newMarker.addTo(map) : map.removeLayer(newMarker);
  ring.clearLayers();
  if (sec.conc && CONC){
    const s = CONC.s; L.circle(ll(s.x, s.y), {radius:CFG.radio, color:'#D6AD55', weight:2, dashArray:'6 6', fill:false, interactive:false}).addTo(ring); ring.addTo(map);
    $('conc').innerHTML = `<div class="k">Conclusión del estudio<button id="concX" aria-label="Minimizar la conclusión">×</button></div><h2>Abrir en ${esc(zonaDe(s).name)}</h2><p>${PRODON ? `Es la ubicación con más facturación potencial sin una agencia ${T.cubreTxt}: <b>${eur(s.gain)} al año</b>, sumando todo tipo de viajes.` : `Es la ubicación con más ${T.uni} sin una ${T.compSg}${SECTOR === 'peluqueria' ? ' infantil' : ''} ${T.cubreTxt}: <b>${nf(s.gain)}</b>.`} Un local ahí se quedaría con el <b>${nf(CONC.share * 100, 1)} %</b> del mercado (la media por local es del ${nf(100 / (agencias.length + 1), 1)} %). <span class="alt"> Alternativas: ${SITES.slice(1).map(x => `${esc(zonaDe(x).name)} (celda ${x.id})`).join(' y ')}.</span>${PRODON ? (() => { const c = cells.find(x => x.id === s.id); if (!c) return ''; const top = PROD.LIST.map((p, i) => [p, c.idx[i]]).sort((a, b) => b[1] - a[1]).slice(0, 2); return ` Qué vender allí: <b>${top.map(([p, v]) => `${esc(p.tl)} (índice ${nf(v)})`).join(' y ')}</b>.`; })() : ''}</p><div class="acc"><button class="pri" id="concSim">Probar en el simulador</button><a href="#poblacion">Ver de dónde sale</a></div>`;
    if (!CONCMIN){ $('conc').hidden = false; $('concMin').hidden = true; } else { $('conc').hidden = true; $('concMin').hidden = false; }
    $('concX').onclick = () => { CONCMIN = true; $('conc').hidden = true; $('concMin').hidden = false; };
    if (!CONCFIT){ CONCFIT = true; requestAnimationFrame(() => map.fitBounds(L.latLngBounds(ll(s.x - 1500, s.y - 1500), ll(s.x + 1500, s.y + 1500)), {paddingTopLeft:isMob() ? [10, 60] : [70, 20], paddingBottomRight:[10, ($('conc').hidden ? 0 : $('conc').offsetHeight) + (isMob() ? 110 : 60)]})); }
    $('concSim').onclick = () => { location.hash = 'simulador'; setTimeout(() => placeNew(L.latLng(ll(s.x, s.y))), 0); };
  } else { $('conc').hidden = true; $('concMin').hidden = true; map.removeLayer(ring); }
  $('legend').innerHTML = sec.legend() + `<label class="rng" style="margin-top:12px;border-top:1px solid var(--line);padding-top:10px">Opacidad de las teselas <b id="opv">${nf(OPAC * 100)} %</b><input type="range" id="opac" min="10" max="100" step="1" value="${Math.round(OPAC * 100)}" aria-label="Opacidad de las teselas"></label>`; infoFill(); fitLegend();
}
function go(id){
  if (!SEC[id]) id = 'conclusion';
  const wasConc = active === 'conclusion';
  active = id; map.closePopup();
  autoCapas(id);
  if (wasConc && id !== 'conclusion') setTimeout(fitAll, 0);
  if (id === 'conclusion') CONCFIT = false;
  document.querySelectorAll('#menu a').forEach(a => { if (a.dataset.id === id){ a.setAttribute('aria-current', 'page'); a.scrollIntoView({inline:'center', block:'nearest'}); } else a.removeAttribute('aria-current'); });
  setTimeout(arrows, 400);
  document.title = SECTIONS.find(s => s[0] === id)[1] + ' · ' + CFG.nombre;
  map.getContainer().classList.toggle('pick', id === 'simulador');
  render();
}


/* ============ Ficha del estudio, capas y situación ============ */
const DEMOTXT = '<div class="demo"><b>Datos de demostración.</b> Rejilla sintética sobre Zaragoza; el repositorio la sustituye por las secciones censales con datos del INE y del Ayuntamiento.</div>';
const HEXSVG = '<svg viewBox="0 0 100 92" aria-hidden="true"><g fill="none" stroke="#3CC0CA" stroke-width="1.3" opacity=".55"><path d="M86.4 53.0 L74.2 60.0 L62.1 53.0 L62.1 39.0 L74.2 32.0 L86.4 39.0Z"/><path d="M74.2 74.0 L62.1 81.0 L50.0 74.0 L50.0 60.0 L62.1 53.0 L74.2 60.0Z"/><path d="M50.0 74.0 L37.9 81.0 L25.8 74.0 L25.8 60.0 L37.9 53.0 L50.0 60.0Z"/><path d="M37.9 53.0 L25.8 60.0 L13.6 53.0 L13.6 39.0 L25.8 32.0 L37.9 39.0Z"/><path d="M50.0 32.0 L37.9 39.0 L25.8 32.0 L25.8 18.0 L37.9 11.0 L50.0 18.0Z"/><path d="M74.2 32.0 L62.1 39.0 L50.0 32.0 L50.0 18.0 L62.1 11.0 L74.2 18.0Z"/></g><path d="M62.1 53.0 L50.0 60.0 L37.9 53.0 L37.9 39.0 L50.0 32.0 L62.1 39.0Z" fill="#14808A" fill-opacity=".45" stroke="#3CC0CA" stroke-width="1.6"/><path d="M62.1 39.0V53.0" stroke="#D6AD55" stroke-width="2.6"/><text x="50" y="49" fill="#D6AD55" font-size="8.5" font-weight="700" text-anchor="middle" font-family="Roboto,Arial">450 m</text></svg>';
let ITAB = 'capa';
function infoFill(){
  const t = SECTIONS.find(s => s[0] === active)[1];
  const P = {
    capa:`<p>${HOW[active] || ''}</p>`,
    teselas:`<div class="hexfig">${HEXSVG}<p style="margin:0"><b>450 m de lado</b>, unos 0,53 km²: un barrio que se recorre a pie en 10 minutos.</p></div><p>Todas iguales y con seis vecinas a la misma distancia: comparables entre sí y más fiables para medir vecindad y distancias que las secciones censales.</p>`,
    fuentes:`<p>${CFG.how.fuentes}</p>${DATOS ? `<p style="font-size:12.5px;color:var(--muted)">${DATOS.meta.fuentes.map(f => `${f.estado === 'ok' ? '✓' : '✗'} ${esc(f.nombre)}: ${esc(f.detalle)}`).join('<br>')}${DATOS.meta.avisos.length ? '<br>' + DATOS.meta.avisos.map(esc).join('<br>') : ''}</p>` : ''}`
  };
  $('infoP').innerHTML = `<div class="ph"><h4>${esc(t)}</h4><button id="infoX" aria-label="Cerrar la información">×</button></div>
  <div class="itabs" role="tablist">${[['capa', 'Esta capa'], ['teselas', 'Teselas'], ['fuentes', 'Fuentes']].map(([k, l]) => `<button role="tab" data-it="${k}" aria-selected="${ITAB === k}">${l}</button>`).join('')}</div>
  <div class="ipane" role="tabpanel">${P[ITAB]}</div>
  <div class="ifoot"><small>${DEMO_ON ? 'Datos de demostración en esta versión.' : `Datos reales actualizados el ${FECHA_DATOS}.`}</small><a class="full" style="margin:0" href="${CFG.ficha}">${SECTOR === 'agencias' ? 'Memoria completa' : 'Volver a la ficha'}</a></div>`;
  $('infoX').onclick = () => toggleInfo(false);
  $('infoP').querySelectorAll('[data-it]').forEach(b => b.onclick = () => { ITAB = b.dataset.it; infoFill(); });
}
function toggleInfo(o){ $('infoP').classList.toggle('open', o); $('infoB').setAttribute('aria-expanded', o); if (o){ const lg = $('legHead').parentElement; if (!lg.classList.contains('collapsed')) $('legHead').click(); } }
$('infoB').onclick = () => toggleInfo(!$('infoP').classList.contains('open'));
$('legHead').addEventListener('click', () => { if (!$('legHead').parentElement.classList.contains('collapsed')) toggleInfo(false); });
addEventListener('keydown', e => { if (e.key === 'Escape') toggleInfo(false); });
/* Capas base, las mismas de «Mis viajes» y «Mi ruta» más el mapa del IGN (se cargan desde los servidores de cada proveedor) */
const ESRI = 'https://server.arcgisonline.com/ArcGIS/rest/services/', ESRI_A = '© Esri', OSM_A = '© OpenStreetMap';
const IGN = (srv, capa) => `https://www.ign.es/wmts/${srv}?service=WMTS&request=GetTile&version=1.0.0&layer=${capa}&style=default&tilematrixset=GoogleMapsCompatible&format=image/jpeg&TileMatrix={z}&TileRow={y}&TileCol={x}`;
const azul = (base, ref, atr) => L.layerGroup([L.tileLayer(ESRI + base + '/MapServer/tile/{z}/{y}/{x}', {maxNativeZoom:16, maxZoom:19, className:'capa-azul', attribution:atr}), L.tileLayer(ESRI + 'Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}', {maxNativeZoom:16, maxZoom:19, className:'capa-azul'})]);
const BASES = {
  'Azul oscuro':azul('Canvas/World_Dark_Gray_Base', 0, ESRI_A + ', HERE, Garmin · ' + OSM_A),
  'Callejero':L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {maxZoom:19, attribution:OSM_A}),
  'Mapa del IGN':L.tileLayer(IGN('ign-base', 'IGNBaseTodo'), {maxNativeZoom:17, maxZoom:19, attribution:'© Instituto Geográfico Nacional'}),
  /* Satélite: ortofoto PNOA del IGN; debajo, la imagen de Esri por si alguna tesela del IGN tarda o falla */
  'Satélite':L.layerGroup([L.tileLayer(ESRI + 'World_Imagery/MapServer/tile/{z}/{y}/{x}', {maxNativeZoom:18, maxZoom:19, attribution:'Imágenes ' + ESRI_A + ', Maxar'}), L.tileLayer(IGN('pnoa-ma', 'OI.OrthoimageCoverage'), {maxNativeZoom:19, maxZoom:19, attribution:'PNOA © Instituto Geográfico Nacional'})])
};
const SAT = 'Satélite', OSC = 'Azul oscuro';
let BASE = OSC, BASEON = true, BASE_USER = false, ZON_USER = false;
BASES[BASE].addTo(map);
const zNames = L.layerGroup(zonas.map(z => { const m = L.marker(ll(z.cx, z.cy), {interactive:false, keyboard:false, icon:L.divIcon({className:'', iconSize:[0, 0]})}).bindTooltip(esc(z.name), {permanent:true, direction:'center', className:'lbl'}); m.z = z; return m; }));
/* Nombre de zona apartado si cae encima de una ubicación propuesta */
const apartaNombres = on => zNames.eachLayer(m => { const t = m.getTooltip(), near = on && SITES.find(s => Math.hypot(s.x - m.z.cx, s.y - m.z.cy) < 700); t.options.offset = near ? [0, m.z.cy >= near.y ? -30 : 30] : [0, 0]; if (m.isTooltipOpen()) t.update(); });  /* se aparta hacia el lado contrario a la ubicación */
const ZONAS = L.layerGroup([L.polyline(ZLIM_L, {color:'#fff', weight:1.4, opacity:.8, interactive:false}), zNames]);
const CAPAS = L.control.layers(BASES, {'Zonas (límites y nombres)':ZONAS, 'Rejilla de análisis':hexes, 'Río Ebro':RIVER, [T.Comp]:agPlain}, {collapsed:true, position:'topright'}).addTo(map);
/* Solo cuenta como elección del usuario lo que se toca en el selector de capas */
let UCLK = false;
CAPAS.getContainer().addEventListener('click', () => { UCLK = true; setTimeout(() => { UCLK = false; }); }, true);
map.on('baselayerchange', e => { BASE = e.name; BASEON = e.name !== 'Sin fondo'; if (UCLK) BASE_USER = true; if (active) render(); });
map.on('overlayadd overlayremove', e => { if (UCLK && e.layer === ZONAS) ZON_USER = true; });
/* Fondo y zonas automáticos por sección (si el usuario no los ha cambiado): ortofoto con zonas en la conclusión, azul oscuro en el resto */
function autoCapas(id){
  const want = id === 'conclusion' ? SAT : OSC;
  if (!BASE_USER && want !== BASE){ map.removeLayer(BASES[BASE]); BASES[want].addTo(map); BASE = want; BASEON = true; }
  if (!ZON_USER) id === 'conclusion' ? ZONAS.addTo(map) : map.removeLayer(ZONAS);
}
/* Mapa de situación */
control('topright', 'locwrap', d => {
  d.innerHTML = `<div class="loc"><div class="loc-h"><span>Situación</span><button aria-label="Cerrar el mapa de situación">×</button></div><svg viewBox="0 0 200 151" role="img" aria-label="Situación de Zaragoza en Aragón y en España"><path d="M66.3 14.0 67.1 14.9 66.9 16.1 68.5 18.0 72.6 17.3 74.0 18.9 75.5 19.2 75.7 21.0 76.8 20.8 76.3 21.9 77.9 22.8 78.8 21.5 79.2 22.8 81.4 22.1 81.3 20.8 79.9 20.4 81.1 19.5 79.8 20.2 79.1 19.5 81.0 16.8 82.2 16.9 83.8 15.1 86.7 16.0 89.4 14.7 90.9 15.2 90.4 16.2 91.1 16.6 91.0 17.8 90.5 18.0 93.2 19.5 91.7 20.2 89.8 19.3 89.0 20.7 90.1 21.6 91.3 20.4 90.9 22.9 92.3 22.7 95.0 25.0 91.8 25.0 92.1 25.9 91.1 26.8 91.9 27.0 91.6 27.8 92.3 28.6 92.2 30.0 91.5 29.1 92.1 30.2 91.4 30.3 91.7 32.3 91.1 33.1 92.5 35.2 93.9 35.1 94.6 36.6 96.7 34.5 97.1 34.9 96.5 36.6 98.9 36.8 99.8 34.7 102.6 34.1 103.2 35.1 105.2 35.0 104.8 35.5 105.5 37.5 107.5 38.3 109.1 37.4 109.6 39.5 109.1 40.6 110.0 42.3 108.1 44.2 107.1 44.1 107.9 47.7 106.6 48.1 105.6 47.0 104.7 48.6 105.0 51.8 106.3 52.5 106.4 53.7 105.2 53.0 101.1 54.1 99.5 52.2 98.7 52.4 98.7 51.0 96.9 50.1 95.5 50.4 94.5 49.2 92.1 50.1 90.1 49.6 89.4 50.4 87.1 50.1 87.3 51.2 84.3 52.4 82.0 55.2 80.2 56.0 79.2 59.1 77.8 59.0 76.5 61.0 76.6 62.1 74.8 62.0 74.4 66.0 72.9 66.1 72.5 67.7 71.2 67.3 70.9 69.5 69.7 69.9 69.0 68.4 67.5 68.5 65.8 71.0 64.7 71.5 64.5 70.6 62.4 72.0 60.3 71.6 59.6 70.5 59.9 68.7 57.2 69.9 55.0 68.2 53.6 68.3 53.5 67.0 51.1 68.2 49.2 67.0 49.8 66.3 49.1 65.4 47.5 64.6 43.2 67.2 42.4 68.6 38.8 68.9 38.6 68.1 39.7 66.8 38.7 65.2 39.5 64.1 38.8 63.1 39.5 61.4 39.0 59.7 39.4 57.9 37.6 54.6 39.3 54.5 41.6 50.6 43.7 50.3 45.2 48.1 46.2 48.1 48.0 44.6 46.4 43.0 43.0 42.6 42.7 41.5 43.4 39.1 42.7 38.9 42.6 37.5 40.9 38.0 39.6 37.0 38.8 37.8 36.8 37.3 37.2 36.3 36.1 35.4 38.3 32.7 39.6 32.8 40.4 30.2 38.8 29.4 39.1 27.7 35.5 27.4 36.0 25.1 36.6 25.0 36.0 24.0 38.5 22.3 38.4 20.7 39.2 20.8 38.8 20.0 39.8 20.5 43.8 19.9 44.6 19.5 44.0 18.5 45.6 17.3 47.5 18.2 47.7 17.5 48.8 18.0 49.6 17.0 51.1 17.2 51.9 18.5 53.5 19.1 55.0 17.3 57.8 18.0 59.6 16.6 63.4 16.5 63.7 15.0 64.8 15.2 66.3 14.0ZM95.4 22.3 99.2 22.7 98.5 24.0 99.7 24.2 99.8 24.9 96.2 24.5 94.8 23.2 95.4 22.3ZM145.3 21.0 150.4 22.3 151.6 23.7 154.3 23.5 155.5 25.7 155.1 26.9 155.9 27.4 155.2 27.9 155.7 28.8 159.5 27.5 162.5 28.4 163.6 30.4 167.0 28.7 170.9 30.7 172.8 30.5 172.9 29.3 176.7 27.9 179.9 28.8 179.8 30.1 182.0 30.9 181.2 32.4 179.8 31.9 179.0 33.0 179.2 34.4 180.5 35.5 180.8 37.7 180.0 39.2 176.5 42.0 167.1 46.7 165.0 49.8 149.1 54.4 145.1 58.8 147.5 60.0 147.4 60.8 144.6 63.2 143.6 62.9 145.7 61.8 143.7 62.1 142.5 63.9 141.5 63.6 137.5 59.8 139.1 58.4 138.6 57.3 139.3 55.7 138.0 52.8 140.6 50.8 140.5 48.7 139.7 47.9 140.0 46.3 141.5 45.2 141.2 44.1 140.1 44.1 139.8 42.6 143.8 39.1 143.1 37.9 144.5 36.7 146.0 30.8 144.9 27.8 145.6 27.5 146.0 25.5 145.1 25.2 144.3 22.9 144.5 21.3 145.3 21.0ZM119.0 96.6 120.8 98.3 121.1 99.8 120.9 101.2 119.8 102.3 119.9 104.0 121.6 105.2 120.6 107.8 120.8 108.9 124.6 113.6 123.1 115.6 125.0 117.0 124.7 114.3 125.5 117.1 122.3 118.5 121.2 117.6 119.6 118.9 116.5 118.4 114.7 119.8 114.3 120.9 112.3 121.8 110.7 120.6 109.7 120.7 106.9 116.3 107.4 112.7 104.6 112.4 102.2 109.8 102.4 109.1 106.4 104.7 108.3 104.8 110.6 103.3 111.7 104.6 113.3 104.3 114.4 103.4 114.1 100.5 115.2 97.9 119.0 96.6ZM93.0 25.0 95.0 25.1 95.5 26.6 96.6 25.3 97.5 25.8 97.1 27.3 97.9 27.9 99.9 27.2 99.8 27.8 105.5 29.1 105.8 30.4 107.4 30.3 108.8 32.1 111.5 33.2 111.6 34.0 109.4 34.0 108.3 35.7 109.1 37.4 107.5 38.3 105.4 37.5 104.8 35.5 105.2 34.9 103.2 35.1 102.6 34.1 99.8 34.7 98.9 36.8 96.5 36.6 97.1 34.9 96.7 34.5 94.5 36.6 93.9 35.2 92.5 35.2 91.1 33.1 91.7 32.3 91.4 30.3 92.1 30.2 91.5 29.1 92.2 30.0 92.3 28.6 91.6 27.8 91.9 27.0 91.1 26.8 92.1 25.9 91.8 25.0 93.0 25.0ZM180.5 74.3 178.6 75.3 179.0 76.2 180.3 75.6 179.2 76.6 179.4 77.5 181.0 78.5 182.4 77.4 184.2 78.8 180.7 85.3 178.4 87.0 176.9 85.3 174.5 85.3 173.5 83.2 173.9 82.5 172.8 81.6 171.0 82.3 170.7 83.5 169.8 82.1 168.8 82.4 168.3 81.5 174.3 76.2 180.5 74.3ZM192.9 71.9 193.3 73.1 193.7 72.3 194.4 73.7 195.3 73.6 196.2 75.8 195.2 75.4 195.9 76.0 195.6 76.9 191.0 74.7 189.0 74.9 189.2 73.5 188.6 73.2 189.0 72.6 192.3 72.6 192.9 71.9ZM156.8 89.8 157.8 90.3 158.0 91.4 155.2 93.7 155.0 95.0 152.5 94.3 152.3 92.7 153.6 92.4 153.4 91.4 156.8 89.8ZM84.6 8.9 86.9 9.9 86.0 10.6 86.4 11.0 86.6 10.4 89.8 11.1 90.8 12.7 88.3 12.8 86.6 14.0 87.1 15.9 83.8 15.1 82.2 16.9 81.0 16.8 79.0 19.7 79.8 20.2 80.7 19.2 81.3 19.7 79.9 20.4 80.6 21.1 81.2 20.6 81.5 21.9 80.1 22.6 78.9 22.6 78.8 21.5 78.1 22.7 76.8 22.3 76.3 21.7 77.1 21.0 75.9 21.2 75.5 19.2 74.0 18.9 72.6 17.3 68.7 18.1 66.9 16.1 66.9 15.1 68.5 14.9 68.6 13.7 70.3 12.9 71.5 13.3 71.7 11.1 76.4 11.0 81.9 9.3 81.5 11.0 82.0 10.0 84.6 8.9ZM64.3 97.0 66.5 97.7 66.8 99.0 74.8 104.0 75.2 102.9 80.1 103.5 81.9 102.5 84.5 103.0 84.7 102.0 86.6 103.0 88.4 101.5 91.0 102.3 92.0 101.5 92.9 102.8 93.5 101.6 94.6 102.0 96.2 100.5 98.7 100.9 99.0 102.7 100.2 103.0 100.2 104.8 100.9 105.4 100.8 106.9 99.3 108.8 102.2 109.8 104.6 112.4 107.4 112.7 106.9 115.8 107.4 117.3 109.2 120.3 112.2 121.8 109.9 124.5 108.4 129.9 105.3 133.6 104.3 133.8 102.0 131.6 99.1 132.1 97.2 134.5 95.1 134.3 94.0 133.3 89.3 133.2 87.0 134.3 81.2 133.2 73.0 133.9 69.9 137.8 66.0 137.8 62.3 139.5 60.0 144.3 58.8 143.9 58.7 145.8 56.2 147.1 55.6 146.1 53.6 145.6 51.9 143.7 50.2 143.8 48.7 141.6 46.3 137.4 46.8 137.1 47.5 138.6 48.3 137.5 47.3 137.8 47.4 136.3 45.1 135.4 44.5 133.5 45.9 132.5 45.1 132.2 43.4 129.1 36.0 124.9 30.9 125.4 30.1 119.7 29.3 118.5 30.7 114.7 32.6 112.7 32.9 110.7 35.2 109.5 36.6 109.9 37.6 106.5 39.5 107.0 39.2 108.1 40.0 108.6 41.9 108.5 42.5 109.9 44.0 110.2 44.9 109.2 48.2 111.4 51.4 110.4 51.7 108.4 52.8 107.2 55.0 106.9 54.4 108.0 54.8 108.8 57.2 107.4 56.8 102.4 62.2 98.2 62.2 97.1 64.3 97.0ZM52.9 6.2 55.2 8.4 59.0 8.2 61.7 9.7 71.6 11.1 71.5 13.2 68.6 13.7 68.4 15.0 67.0 15.1 66.0 14.0 64.8 15.2 63.7 15.0 63.4 16.5 59.6 16.6 57.8 18.0 55.0 17.3 53.5 19.1 51.9 18.5 51.1 17.2 49.6 17.0 48.8 18.0 47.7 17.5 47.5 18.2 45.6 17.3 44.0 18.5 44.6 19.5 39.8 20.5 38.4 18.6 36.7 18.0 39.0 16.1 38.9 15.3 38.5 14.9 37.2 15.9 37.0 14.6 35.8 13.9 35.8 12.8 34.0 11.2 35.9 9.6 36.3 8.1 45.7 8.3 47.3 7.4 49.1 8.2 51.3 7.7 52.9 6.2ZM132.9 59.0 135.8 60.8 138.4 60.1 139.3 60.9 139.1 62.0 142.5 63.9 137.3 72.0 135.9 72.9 130.8 82.3 131.0 84.0 130.5 83.5 132.9 92.1 134.9 94.2 138.0 95.5 138.5 96.8 136.4 98.7 135.0 98.8 133.8 100.7 130.8 101.5 129.8 102.4 129.5 103.8 128.1 104.2 128.0 106.6 126.6 107.1 126.0 110.6 124.2 113.2 120.8 108.9 120.6 107.8 121.6 105.2 119.9 103.6 119.8 102.3 120.9 101.2 120.7 98.3 122.3 97.5 121.7 96.1 122.2 93.9 121.7 92.9 119.1 93.2 117.4 91.1 118.8 86.3 114.7 85.3 113.8 84.0 113.8 81.8 115.9 79.3 117.4 79.2 118.3 74.5 121.3 73.9 122.3 74.2 122.7 76.3 124.0 75.7 123.4 74.0 124.6 72.7 126.6 72.3 127.5 68.9 129.2 69.1 131.2 66.8 130.3 65.4 131.4 64.8 131.1 62.3 130.0 62.3 129.8 61.3 131.9 60.8 132.9 59.0ZM117.0 69.7 117.7 71.4 119.0 71.4 120.1 72.6 117.7 73.6 115.8 73.2 114.7 71.1 116.1 71.2 117.0 69.7ZM111.9 12.7 112.6 13.8 113.6 13.0 115.7 13.7 115.3 16.0 114.5 16.8 114.9 17.5 116.1 17.9 116.4 16.4 117.3 16.2 116.8 17.1 117.4 17.6 121.9 19.2 124.6 19.0 125.0 19.8 123.7 20.2 123.0 22.7 120.7 23.9 120.4 25.0 119.0 24.9 118.3 26.7 117.3 26.7 115.2 32.9 115.5 34.5 116.8 36.0 115.2 38.4 113.2 38.4 108.4 36.2 109.4 34.0 111.0 34.3 111.6 33.3 108.8 32.1 107.1 30.1 105.8 30.4 105.5 29.1 101.4 28.1 101.5 25.8 100.7 26.3 100.0 25.5 101.2 24.6 103.0 24.7 102.5 23.5 103.3 23.0 103.7 19.7 106.5 18.7 106.7 17.2 108.4 15.9 108.3 14.2 111.9 12.7ZM27.0 3.9 26.7 4.9 27.7 4.5 28.2 6.2 29.2 4.8 31.6 6.0 33.0 8.3 36.1 8.3 35.9 9.6 34.0 11.2 35.8 12.8 35.8 13.9 37.0 14.6 37.2 15.9 38.5 14.9 39.1 15.8 36.7 18.0 38.5 18.7 39.2 20.8 38.4 20.7 38.5 22.3 36.0 24.0 36.6 25.0 36.0 25.1 35.5 27.4 39.1 27.7 38.8 29.4 40.4 30.2 39.6 32.8 38.3 32.7 36.1 35.4 37.2 36.3 36.5 37.7 34.1 37.1 33.8 39.0 30.6 40.3 30.2 39.3 28.0 39.9 28.4 38.9 26.7 38.5 24.3 39.5 24.0 38.1 22.3 39.9 20.2 40.1 19.5 38.4 21.4 36.1 20.9 35.3 20.0 35.5 19.7 33.9 17.9 35.2 13.6 35.9 10.3 39.2 9.8 34.7 10.9 34.7 10.6 33.9 11.6 32.7 13.9 31.5 13.7 30.3 13.2 31.4 10.2 32.2 10.5 31.1 11.0 31.6 10.7 30.5 11.9 30.5 13.4 28.9 10.7 29.7 9.3 28.3 10.3 27.6 10.3 28.5 11.0 28.5 10.8 26.4 12.3 24.1 11.3 25.1 10.6 24.1 10.5 25.6 9.9 24.9 7.8 27.3 7.9 26.4 7.2 26.2 8.0 24.0 10.2 21.5 9.0 22.5 7.6 22.3 7.2 23.2 6.3 22.1 6.9 21.4 6.0 19.4 4.5 20.4 4.8 18.3 4.2 17.4 6.1 16.5 6.1 15.6 5.4 15.6 6.0 14.9 9.3 14.2 8.6 13.3 10.7 12.0 12.5 13.1 16.9 11.2 17.5 12.1 18.2 10.9 19.6 12.4 19.4 11.3 20.1 10.7 18.1 10.2 19.7 9.9 20.4 8.9 17.7 10.0 18.4 8.5 18.0 8.0 21.8 6.5 21.6 5.4 23.9 4.2 24.7 5.3 23.9 6.0 24.7 6.1 24.5 5.4 27.0 3.9ZM85.4 52.2 87.0 53.6 87.4 55.2 85.8 59.0 86.7 59.5 86.4 60.9 88.5 61.5 88.8 63.7 90.1 64.1 90.2 65.4 91.1 66.1 90.2 69.0 91.5 68.4 92.1 71.9 85.8 72.6 81.6 75.7 80.6 74.9 82.3 74.5 84.0 72.8 84.4 71.5 83.6 70.9 79.6 70.0 77.8 68.7 76.8 69.0 76.2 68.1 74.6 69.5 73.5 67.7 72.7 69.2 70.8 69.7 71.2 67.3 72.5 67.7 72.9 66.1 74.4 66.0 74.8 62.0 76.6 62.1 76.5 61.0 77.8 59.0 79.2 59.1 80.2 56.0 85.4 52.2ZM47.5 64.6 49.8 66.2 49.2 67.0 51.6 68.4 53.5 67.0 53.6 68.3 55.0 68.2 57.1 69.9 60.0 68.7 60.1 71.4 59.1 75.8 60.8 76.0 60.4 78.0 62.4 77.2 62.8 78.8 61.9 80.9 65.5 84.7 66.6 85.2 69.2 83.7 68.9 85.9 68.2 86.0 69.8 88.8 67.5 88.3 66.6 90.1 67.1 91.1 65.3 90.9 65.9 92.7 67.1 93.1 66.9 94.1 66.0 94.0 64.9 96.7 62.2 97.1 62.2 98.2 56.8 102.4 57.2 107.4 54.8 108.8 54.4 108.0 55.0 106.9 52.8 107.2 51.7 108.4 51.4 110.4 48.2 111.4 44.9 109.2 44.0 110.2 42.5 109.9 41.9 108.5 39.3 108.3 39.5 107.0 37.5 106.3 35.4 107.2 32.7 102.6 31.9 102.3 33.2 98.9 33.0 97.0 36.1 94.4 35.9 93.6 37.3 91.5 36.7 90.1 34.6 89.9 34.7 88.8 33.2 88.1 33.4 86.8 32.1 84.9 32.4 83.5 28.9 79.7 36.4 79.6 36.8 77.0 38.0 75.9 38.5 73.3 37.4 71.5 36.5 71.2 36.4 69.4 42.4 68.6 43.2 67.2 47.5 64.6ZM94.4 49.2 95.5 50.4 96.9 50.1 98.7 51.0 98.7 52.4 99.5 52.2 101.1 54.1 105.2 53.0 106.2 53.9 106.4 52.4 107.6 52.0 112.5 56.3 112.4 57.4 113.5 58.6 113.4 62.6 112.7 63.2 111.6 62.7 111.4 64.6 109.8 66.2 111.3 67.6 111.0 68.4 111.4 67.9 113.5 70.0 114.9 69.9 114.7 71.1 115.8 73.2 118.8 73.4 119.1 74.1 118.2 74.6 117.4 79.1 115.2 79.9 113.8 81.8 113.7 83.6 114.7 85.3 118.8 86.2 117.4 91.0 119.1 93.2 121.7 92.9 122.2 95.2 121.7 96.1 122.3 97.5 120.6 98.2 118.5 96.4 115.5 97.6 114.1 100.5 114.4 103.4 112.8 104.6 111.7 104.6 110.7 103.3 108.3 104.8 106.4 104.7 104.0 106.6 102.0 109.9 99.3 108.8 100.8 106.9 100.9 105.4 100.2 104.8 100.2 103.0 99.0 102.7 98.6 100.9 96.2 100.5 94.6 102.0 93.5 101.6 92.9 102.8 92.0 101.5 91.0 102.3 88.4 101.5 86.6 103.0 84.7 102.0 84.5 103.0 81.9 102.5 80.1 103.5 75.2 102.9 74.8 104.0 66.8 99.0 66.5 97.7 64.1 96.9 64.9 96.7 65.6 94.6 66.9 94.1 67.2 93.1 65.9 92.7 65.3 90.9 67.1 91.1 66.6 90.1 67.5 88.3 69.7 88.9 68.2 86.0 68.9 85.9 69.4 84.1 69.2 83.6 66.2 85.0 61.9 81.0 62.8 78.8 62.4 77.2 60.4 78.0 60.8 76.0 59.1 75.8 59.6 71.7 62.4 72.0 64.5 70.6 64.6 71.5 65.4 71.3 67.6 68.5 69.0 68.4 69.7 69.9 71.4 69.9 73.5 67.7 74.6 69.5 76.2 68.1 76.8 69.0 77.8 68.7 79.6 70.0 84.4 71.5 82.7 74.2 80.6 74.9 81.5 75.6 85.8 72.6 91.7 72.3 92.2 71.7 91.6 70.9 91.6 68.6 90.2 68.8 91.1 66.1 90.2 65.4 89.7 63.6 88.8 63.7 88.5 61.5 86.4 60.9 86.7 59.5 85.8 59.0 87.4 55.2 87.0 53.6 85.4 52.1 87.3 51.2 87.1 50.1 89.4 50.4 90.1 49.6 92.1 50.1 94.4 49.2ZM96.5 10.0 102.1 12.9 105.2 13.1 110.0 11.1 110.9 13.0 109.0 14.5 108.3 14.2 108.4 15.9 106.7 17.2 106.5 18.7 103.8 19.6 103.3 23.0 102.5 23.5 103.0 24.7 101.2 24.6 100.0 25.4 100.7 26.3 101.5 25.8 101.1 27.8 99.9 27.2 98.7 28.1 97.1 27.3 97.4 25.8 96.3 25.3 95.4 26.6 95.5 25.5 94.3 24.0 92.3 22.7 90.9 22.9 91.3 20.4 90.1 21.6 89.0 20.7 89.8 19.3 91.7 20.2 93.2 19.5 90.5 18.0 91.0 17.8 91.1 16.6 90.4 16.2 90.9 15.2 89.4 14.7 87.1 15.9 86.6 14.1 88.3 12.8 90.7 12.8 90.8 11.9 91.8 11.4 92.7 12.4 92.4 11.5 93.7 10.4 96.5 10.0ZM95.3 22.1 94.8 23.2 96.2 24.5 99.8 24.9 99.7 24.2 98.5 24.0 99.2 22.7 95.3 22.1Z" fill="#1d3a55" stroke="#3d5f80" stroke-width=".6"/><path d="M124.7 19.8 127.2 22.4 128.1 21.6 129.7 22.1 130.8 21.2 133.0 22.1 133.7 23.5 135.0 24.2 137.7 23.2 138.9 23.6 139.4 24.4 140.3 23.5 141.2 24.1 144.5 24.1 145.1 25.3 146.0 25.5 145.8 26.9 145.4 27.1 145.6 27.5 144.9 27.8 145.7 29.7 145.4 30.0 146.1 30.3 145.6 30.6 146.0 30.8 144.5 36.5 143.1 37.9 143.8 38.3 143.8 39.1 141.8 41.1 140.8 41.2 139.8 42.7 140.1 44.1 141.2 44.1 141.5 45.2 140.8 46.1 140.0 46.3 140.2 46.9 139.7 47.9 140.5 48.7 140.1 49.1 140.6 50.8 139.8 51.0 139.3 52.3 138.0 52.8 138.3 54.4 139.2 54.8 138.9 54.9 139.3 55.7 138.6 57.3 139.1 58.5 138.5 59.4 137.5 59.7 137.5 60.2 135.8 60.8 135.4 60.2 134.3 60.2 132.9 59.0 132.1 59.7 131.9 60.8 129.9 61.3 130.0 62.3 131.1 62.3 131.0 64.1 131.4 64.8 130.3 65.4 131.2 66.8 129.7 67.9 129.8 68.7 129.2 69.1 127.5 68.9 127.1 71.0 126.4 71.7 126.6 72.3 124.6 72.7 124.3 73.6 123.4 74.0 123.4 74.9 124.0 75.7 123.0 76.4 122.4 75.9 122.2 74.2 119.1 74.1 118.8 73.4 120.1 72.4 119.0 71.4 117.7 71.4 116.9 69.7 116.6 70.9 115.0 71.0 114.9 69.9 113.5 70.0 111.4 67.9 111.0 68.4 111.3 67.6 109.8 66.0 111.4 64.6 111.6 62.7 112.7 63.2 113.4 62.6 113.5 58.6 112.4 57.4 112.4 56.2 109.8 53.5 107.6 52.0 106.3 52.5 105.0 51.8 104.6 49.9 105.6 47.0 106.5 47.3 106.6 48.1 107.9 47.7 107.3 46.2 107.5 45.1 107.1 44.1 108.1 44.2 110.0 42.3 110.2 41.8 109.1 40.6 109.6 39.5 109.1 38.4 109.2 36.6 113.2 38.4 115.3 38.3 116.8 36.0 115.5 34.5 115.2 32.9 115.5 31.4 116.5 30.2 116.1 29.8 116.3 29.0 117.3 27.9 117.1 27.2 117.4 26.5 118.3 26.7 119.0 24.9 120.4 25.0 120.7 23.9 123.0 22.7 123.7 20.2 124.7 19.8Z" fill="#2f5a7d" stroke="#7fa8c9" stroke-width="1"/><circle cx="122.7" cy="43.2" r="5.5" fill="none" stroke="#D6AD55" stroke-width="1.6"/><circle cx="122.7" cy="43.2" r="2.4" fill="#D6AD55"/></svg><div class="loc-leg"><span><i style="background:#D6AD55"></i>Zaragoza</span><span><i style="background:#2f5a7d"></i>Aragón</span></div></div><button class="loc-open" aria-label="Abrir el mapa de situación" title="Situación"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"><path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2z"/><path d="M9 4v14M15 6v14"/></svg></button>`;
  d.querySelector('.loc-h button').onclick = () => d.classList.add('closed');
  d.querySelector('.loc-open').onclick = () => d.classList.remove('closed');
});

/* ============ Simulador: colocar y arrastrar la agencia nueva ============ */
function placeNew(latlng){
  S.newAg = xy(latlng);
  if (!newMarker){
    newMarker = L.marker(latlng, {draggable:true, icon:L.divIcon({className:'', iconSize:[34, 34], html:`<div style="position:relative;width:34px;height:34px">${sph(34, '#3CC0CA')}<svg style="position:absolute;inset:8px" viewBox="0 0 24 24" fill="#0b1722"><path d="M12 2l2.9 6.6 7.1.6-5.4 4.7 1.6 7L12 17.3 5.8 20.9l1.6-7L2 9.2l7.1-.6z"/></svg></div>`})});
    newMarker.on('dragend', () => { S.newAg = xy(newMarker.getLatLng()); render(); });
  } else newMarker.setLatLng(latlng);
  render();
}
hexes.on('click', e => {
  if (active === 'simulador') return placeNew(e.latlng);
  L.popup({maxHeight:400}).setLatLng(e.latlng).setContent(popup(e.layer.cell)).openOn(map);
});
map.on('click', e => { if (active === 'simulador') placeNew(e.latlng); });

/* ============ Eventos de la leyenda ============ */
$('legend').addEventListener('change', e => {
  const t = e.target;
  if (t.name === 'seg'){ S.seg = t.value; render(); }
  else if (t.name === 'ind'){ S.ind = t.value; render(); }
  else if (t.name === 'prod'){ S.prod = t.value; render(); }
  else if (t.id === 'agOn') t.checked ? agLayer.addTo(map) : map.removeLayer(agLayer);
  else if (t.id === 'attr' || t.id === 'beta'){ S[t.id] = +t.value; render(); }
  else if (t.id === 'opac'){ OPAC = +t.value / 100; }
});
$('legend').addEventListener('click', async e => {
  const t = e.target.closest('button'); if (!t) return;
  if (t.dataset.k){ S.k = +t.dataset.k; render(); }
  if (t.id === 'toSim' && SITES[0]){ location.hash = 'simulador'; setTimeout(() => placeNew(L.latLng(ll(SITES[0].x, SITES[0].y))), 0); }
  if (t.id === 'clear'){ S.newAg = null; if (newMarker) map.removeLayer(newMarker); newMarker = null; render(); }
  if (t.id === 'copy'){
    const txt = 'Puesto\tZona\t' + T.Uni + ' estimados\tÍndice\n' + RK.map((z, i) => `${i + 1}\t${z.name}\t${Math.round(z.v)}\t${Math.round(z.idx)}`).join('\n');
    try { await navigator.clipboard.writeText(txt); $('copyMsg').textContent = 'Copiado. Pégalo en Excel o en tu hoja.'; }
    catch { $('copyMsg').textContent = 'No se ha podido copiar en esta vista.'; }
  }
  if (t.id === 'geo'){
    const lines = $('dirs').value.split('\n').map(s => s.trim()).filter(Boolean).slice(0, 200), out = $('geoOut'), rows = [];
    out.innerHTML = '<small>Buscando…</small>'; geoLayer.clearLayers();
    for (const q of lines){
      try {
        const r = await fetch('https://www.cartociudad.es/geocoder/api/geocoder/find?q=' + encodeURIComponent(q));
        const j = await r.json(); if (j?.lat == null) throw 0;
        rows.push([q, j.postalCode || '', j.stateMsg || j.type || 'Encontrada']);
        L.marker([j.lat, j.lng], {icon:L.divIcon({className:'', iconSize:[18, 18], html:'<svg width="18" height="18"><circle cx="9" cy="9" r="7" fill="#D6AD55" stroke="#0b1722" stroke-width="2"/></svg>'})}).bindPopup(`<strong>${esc(q)}</strong><br>CP ${esc(j.postalCode || '')}`).addTo(geoLayer);
      } catch { rows.push([q, '', 'Sin conexión o sin resultado']); }
    }
    out.innerHTML = `<table class="rank"><tr><td><b>Dirección</b></td><td><b>CP</b></td><td><b>Resultado</b></td></tr>${rows.map(r => `<tr><td>${esc(r[0])}</td><td>${esc(r[1])}</td><td>${esc(r[2])}</td></tr>`).join('')}</table>`;
  }
});
$('legend').addEventListener('input', e => { if (e.target.id !== 'opac') return; OPAC = +e.target.value / 100; $('opv').textContent = nf(OPAC * 100) + ' %'; restyle(); });
$('concMin').onclick = () => { CONCMIN = false; $('conc').hidden = false; $('concMin').hidden = true; };
function secsFill(){ $('secs').innerHTML = SECTIONS.map(([id, t], i) => `<a href="#${id}"${id === active ? ' aria-current="page"' : ''}><span>${i + 1}</span>${t}</a>`).join(''); }
$('todas').onclick = () => { const o = $('secs').hidden; if (o){ secsFill(); toggleInfo(false); } $('secs').hidden = !o; $('todas').setAttribute('aria-expanded', o); };
$('secs').addEventListener('click', e => { if (e.target.closest('a')){ $('secs').hidden = true; $('todas').setAttribute('aria-expanded', false); } });
map.on('click', () => { $('secs').hidden = true; });
addEventListener('hashchange', () => go(location.hash.slice(1)));

fitAll();
go(location.hash.slice(1));
requestAnimationFrame(arrows);
}
