"""Construcción de datos.js: reparto dasimétrico de la población a teselas, zonas, competencia y distancias."""
import datetime as dt, json, math

import numpy as np

from .agencias import agencias_aragon, agencias_marcas, fusiona
from .config import CFG, SALIDA, LON0, LAT0, KX, KY, R
from .fuentes import secciones, renta, manzanas, juntas, osm, paradas, a_parada, rio
from .manifiesto import escribe as escribe_manifiesto
from .geometria import IndicePoligonos, dentro, centroide, hex_de, centro_hex
from .red import red_calles, distancias_red
from .registro import AVISOS, FUENTES, log, aviso, resumen


def anteriores():
    """Datos de la ejecución anterior, para no perder lo que este mes no responda."""
    try:
        t = SALIDA.read_text(encoding='utf-8')
        return json.loads(t[t.index('{'):t.rindex('}') + 1])
    except Exception:
        return {}


def construir():
    secs = secciones()
    rent = renta()
    mzs = manzanas()
    jts = juntas()

    # Renta media de la ciudad para huecos
    ps_vals = [v['ps'] for v in rent.values() if v.get('ps')]
    renta_media = float(np.median(ps_vals)) if ps_vals else float(CFG['reparto']['renta_defecto'])

    # 1) Puntos de población: manzanas con su peso (dasimétrico) o rejilla fina por superficie
    idx = IndicePoligonos([s['polis'] for s in secs])
    if mzs:
        mx = np.array([m[0] for m in mzs]); my = np.array([m[1] for m in mzs]); mw = np.array([m[2] if m[2] else 1.0 for m in mzs])
        ms = idx.buscar(mx, my)
        puntos = [(mx[i], my[i], mw[i], ms[i]) for i in range(len(mzs)) if ms[i] >= 0]
    else:
        puntos = []
    con_mz = {p[3] for p in puntos}
    for j, s in enumerate(secs):  # secciones sin manzanas: rejilla fina (config) dentro del polígono
        if j in con_mz:
            continue
        b = idx.bb[j]; gx, gy = np.meshgrid(np.arange(b[0], b[2], CFG['reparto']['rejilla_m']), np.arange(b[1], b[3], CFG['reparto']['rejilla_m']))
        gx, gy = gx.ravel(), gy.ravel(); ok = dentro(gx, gy, s['polis'])
        if not ok.any():
            cx, cy = centroide(s['polis']); puntos.append((cx, cy, 1.0, j)); continue
        for a, c in zip(gx[ok], gy[ok]):
            puntos.append((a, c, 1.0, j))

    # 2) Reparto de cada sección entre sus puntos y agregación a teselas
    peso_sec = {}
    for _, _, w, j in puntos:
        peso_sec[j] = peso_sec.get(j, 0) + w
    tes = {}
    for x, y, w, j in puntos:
        s = secs[j]; f = w / peso_sec[j]; key = hex_de(x, y)
        t = tes.setdefault(key, {'pop': 0, 'mn16': 0, 'p65': 0, 'p1': 0, 'hg': 0, 'rentaw': 0, 'mn5': 0, 'p5a9': 0, 'ext': 0, 'extn': 0, 'sec': {}})
        rp = (rent.get(s['cusec']) or {}).get('ps') or renta_media
        t['pop'] += s['pop'] * f; t['mn16'] += s['mn16'] * f; t['p65'] += s['p65'] * f
        t['p1'] += s['p15a39'] * f * 19 / 25        # 16–34 aproximado a partir de 15–39
        t['hg'] += (s['hg'] or (s['pop'] / (s['ps_hg'] or CFG['reparto']['hogar_defecto']))) * f
        t['rentaw'] += rp * s['pop'] * f; t['mn5'] += s['mn5'] * f; t['p5a9'] += s['p5a9'] * f
        ex = s.get('ext')
        if ex is None:  # % de población española del Atlas de renta (INE), si viene
            esp = (rent.get(s['cusec']) or {}).get('esp')
            ex = s['pop'] * (1 - esp / 100) if esp is not None and esp > 1 else (s['pop'] * (1 - esp) if esp is not None else None)
        elif ex <= 1.0 and s['pop'] > 10:
            ex = ex * s['pop']           # venía como proporción
        if ex is not None:
            t['ext'] += ex * f; t['extn'] += s['pop'] * f
        t['sec'][s['cusec']] = t['sec'].get(s['cusec'], 0) + s['pop'] * f

    claves = [k for k, t in tes.items() if t['pop'] >= CFG['reparto']['pob_min_tesela']]
    cx = np.array([centro_hex(*k)[0] for k in claves]); cy = np.array([centro_hex(*k)[1] for k in claves])

    # 3) Zona de cada tesela: junta municipal (o distrito censal)
    if jts:
        zi = IndicePoligonos([j[1] for j in jts]).buscar(cx, cy)
        nombres = [j[0] for j in jts]
    else:
        zi = np.full(len(claves), -1); nombres = []
    zonas, zmap = [], {}
    teselas = []
    for n, k in enumerate(claves):
        t = tes[k]; pop = t['pop']
        if zi[n] >= 0:
            nom = nombres[zi[n]]
        else:
            sec = max(t['sec'], key=t['sec'].get); nom = f'Distrito {sec[5:7]}'
        if nom not in zmap:
            zmap[nom] = len(zonas); zonas.append({'name': nom})
        p0, p65, p1 = t['mn16'] / pop, t['p65'] / pop, t['p1'] / pop
        teselas.append({
            'id': n + 1, 'q': k[0], 'r': k[1], 'x': round(float(cx[n])), 'y': round(float(cy[n])), 'pop': round(pop),
            'p0': round(float(p0), 4), 'p1': round(float(p1), 4), 'p65': round(float(p65), 4), 'p2': round(float(max(0, 1 - p0 - p1 - p65)), 4),
            'renta': round(float(t['rentaw'] / pop)), 'hh': round(float(pop / t['hg']), 2) if t['hg'] else 2.4,
            'k012': round(float((t['mn5'] + t['p5a9'] + max(0, t['mn16'] - t['mn5'] - t['p5a9']) * 3 / 6) / pop), 4), 'z': zmap[nom],
            **({'ext': round(float(t['ext'] / t['extn']), 4)} if t['extn'] > pop * .5 else {}),
        })
    for z in zonas:  # centro de cada zona, ponderado por población
        ts = [t for t in teselas if zonas[t['z']] is z]
        p = sum(t['pop'] for t in ts) or 1
        z['cx'] = round(sum(t['x'] * t['pop'] for t in ts) / p); z['cy'] = round(sum(t['y'] * t['pop'] for t in ts) / p)
    log(f'{len(teselas)} teselas · {len(zonas)} zonas · {round(sum(t["pop"] for t in teselas)):,} habitantes')

    # 4) Competencia y río
    allx = np.concatenate([r[:, 0] for s in secs for a in s['polis'] for r in a]); ally = np.concatenate([r[:, 1] for s in secs for a in s['polis'] for r in a])
    bbox = (LAT0 + ally.min() / KY - .005, LON0 + allx.min() / KX - .005, LAT0 + ally.max() / KY + .005, LON0 + allx.max() / KX + .005)
    prev = anteriores()
    comp = osm(bbox)
    if not any(comp.values()) and prev.get('comp'):
        comp = {k: [{**p, 'src': 'anterior'} for p in v if p.get('src') not in ('aragon', 'marca')] for k, v in prev['comp'].items()}
        aviso('Se reutilizan los negocios de OpenStreetMap de la ejecución anterior.')
    comp['agencias'] = fusiona(fusiona(agencias_marcas(), agencias_aragon()), comp['agencias'])
    # fuera del municipio = geocodificación errónea (calle homónima en otra localidad)
    x0, x1, y0, y1 = allx.min() - 2000, allx.max() + 2000, ally.min() - 2000, ally.max() + 2000
    for k in comp:
        malos = [p for p in comp[k] if not (x0 <= p['x'] <= x1 and y0 <= p['y'] <= y1)]
        if malos:
            log(f'{k}: {len(malos)} puntos fuera de Zaragoza descartados: ' + '; '.join(p['name'] for p in malos[:5]))
            comp[k] = [p for p in comp[k] if p not in malos]
    if not comp['agencias']:
        aviso('No hay agencias: el estudio de agencias usará la rejilla de demostración para la competencia.')
    lineas_rio = rio(bbox) or prev.get('rio', [])

    # 5) Distancias por calles al competidor que «cubre» cada sector
    origenes = list(zip(cx.tolist(), cy.tolist()))
    cubre = {'agencias': lambda p: True, 'peluqueria': lambda p: p['tipo'] == 'infantil', 'dentista': lambda p: True}
    G = red_calles(bbox)
    dist = {}
    for sec, lista in comp.items():
        dest = [p for p in lista if cubre[sec](p)] or lista
        if not dest:
            continue
        d = distancias_red(G, dest, origenes) if G is not None else None
        if d is None:
            d = [round(min(math.hypot(x - p['x'], y - p['y']) for p in dest)) for x, y in origenes]
        dist[sec] = d

    for sec in comp:
        comp[sec] = [{'x': round(p['x']), 'y': round(p['y']), 'name': p['name'][:60], 'tipo': p['tipo'], 'src': p.get('src', 'osm')} for p in comp[sec]]
    # Distancia a la parada de bus o tranvía más cercana (para el tiempo en transporte público)
    paradas(bbox)
    dpt = a_parada([t['x'] for t in teselas], [t['y'] for t in teselas])
    if dpt is None and prev.get('teselas'):
        ant = {(t['q'], t['r']): t.get('dps') for t in prev['teselas']}
        dpt = [ant.get((t['q'], t['r'])) for t in teselas]
        if any(d is not None for d in dpt):
            aviso('Sin paradas de OpenStreetMap este mes: se reutilizan las distancias a parada anteriores.')
    if dpt:
        for t, d in zip(teselas, dpt):
            if d is not None:
                t['dps'] = d
    da = a_parada([p['x'] for p in comp['agencias']], [p['y'] for p in comp['agencias']])
    if da:
        for p, d in zip(comp['agencias'], da):
            p['dps'] = d

    return {
        'meta': {'generado': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d'), 'fuentes': FUENTES, 'avisos': AVISOS,
                 'origen': [LON0, LAT0, KX, KY], 'tesela_m': R, 'distancias': 'calles' if G is not None else 'linea_recta'},
        'R': R, 'teselas': teselas, 'zonas': zonas, 'comp': comp, 'dist': dist, 'rio': lineas_rio,
    }


def main():
    try:
        datos = construir()
    except Exception as e:
        print(f'✗ No se han podido construir los datos ({e}).', flush=True)
        resumen('Datos no actualizados', f'Error: `{e}`. La web conserva los datos anteriores.')
        if SALIDA.exists():
            print('  Se conservan los datos anteriores; la web sigue funcionando.')
            return 0
        print('  La web seguirá con la rejilla de demostración.')
        return 0
    txt = ('/* Generado automáticamente por pipeline.py · no editar a mano */\n'
           'window.DATOS = ' + json.dumps(datos, ensure_ascii=False, separators=(',', ':')) + ';\n')
    SALIDA.write_text(txt, encoding='utf-8')
    escribe_manifiesto(datos, FUENTES, AVISOS)
    print(f'✓ datos.js: {len(datos["teselas"])} teselas, {sum(len(v) for v in datos["comp"].values())} negocios, {len(AVISOS)} avisos')
    resumen('Datos reales actualizados', f"{len(datos['teselas'])} teselas · {round(sum(t['pop'] for t in datos['teselas'])):,} habitantes · distancias: {datos['meta']['distancias']}".replace(',', '.'))
    return 0
