#!/usr/bin/env python3
"""
Flujo de datos reales del estudio de geomarketing (Zaragoza).

Descarga las fuentes oficiales, las reúne en teselas hexagonales de 450 m y
escribe «datos.js», que el visor y la memoria leen en lugar de la rejilla de
demostración. Lo ejecuta GitHub Actions una vez al mes (o a mano).

Fuentes
  · Ayuntamiento de Zaragoza (IDEZar / Espacio de Datos)
      - Secciones censales con indicadores del padrón (WFS cusec_sociobasic)
      - Población residente por manzana (reparto dasimétrico)
      - Renta por sección censal (Atlas de Distribución de Renta del INE)
      - Juntas municipales (nombres de zona)
  · Gobierno de Aragón (Aragón Open Data): agencias de viaje registradas
  · IGN · CartoCiudad: geocodificación de direcciones
  · OpenStreetMap (Overpass): agencias, peluquerías, dentistas, río Ebro y calles

Solo usa requests, numpy y networkx. Si una fuente falla, sigue con las demás
y lo anota en datos.js; si falla lo esencial (población), conserva los datos
anteriores y termina sin romper la web.

Autor: Juan Felipe Olivar Londoño
"""
import csv, io, json, math, re, sys, time, datetime as dt
from pathlib import Path

import numpy as np
import requests

SALIDA = Path(__file__).with_name('datos.js')
UA = {'User-Agent': 'geomarketing-jfolivarl/1.0 (+https://jfolivarl.github.io/geomarketing/)'}
LON0, LAT0, KX, KY = -0.885, 41.648, 83300.0, 111000.0   # mismo origen que modelo.js
R = 450.0                                                # lado de la tesela (m)
AVISOS, FUENTES = [], []

IDEZAR = 'https://idezar-sig.zaragoza.es/servicios/geoserver'
URL = {
    'secciones': IDEZAR + '/ctsvg/wfs?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&typeName=ctsvg:cusec_sociobasic&outputFormat=application%2Fjson',
    'secciones_ogc': IDEZAR + '/ogc/features/v1/collections/cusec_sociobasic/items?f=json&limit=10000',
    'manzanas': 'https://www.zaragoza.es/contenidos/datosabiertos/SOCIO24/ETRS89/MZN_SUPMEDIAVIV_24_anominazado.geojson',
    'juntas': 'https://www.zaragoza.es/contenidos/datosabiertos/SOCIO24/ETRS89/DSTMUN_SUPMEDIAVIV_24_anominazado.geojson',
    'renta': ['https://www.zaragoza.es/contenidos/datosabiertos/SOCIO24/ETRS89/CUSEC_RENTA22_PERSONAHOGAR_24.geojson',
              'https://www.zaragoza.es/contenidos/datosabiertos/SOCIO24/ETRS89/DSTMUN_RENTA22_PERSONAHOGAR_24.geojson'],
    'ckan': 'https://opendata.aragon.es/ckan/api/3/action/package_search',
    'cartociudad': 'https://www.cartociudad.es/geocoder/api/geocoder/find',
    'overpass': ['https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter',
                 'https://maps.mail.ru/osm/tools/overpass/api/interpreter', 'https://overpass.kumi.systems/api/interpreter'],
}


# ----------------------------------------------------------------- utilidades
def log(*a):
    print('·', *a, flush=True)


def aviso(txt):
    AVISOS.append(txt)
    print('! ' + txt, flush=True)


def fuente(nombre, estado, detalle=''):
    FUENTES.append({'nombre': nombre, 'estado': estado, 'detalle': detalle})


def get(url, **kw):
    for intento in range(3):
        try:
            r = requests.get(url, headers=UA, timeout=kw.pop('timeout', 120), **kw)
            r.raise_for_status()
            return r
        except Exception as e:  # reintento con espera creciente
            if intento == 2:
                raise
            log(f'reintento {intento + 1} ({e.__class__.__name__}) {url[:80]}')
            time.sleep(4 * (intento + 1))


def overpass(query):
    ultimo = None
    cab = {**UA, 'Accept': 'application/json', 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8'}
    for ep in URL['overpass']:
        for intento in range(3):
            try:
                r = requests.post(ep, data={'data': query}, headers=cab, timeout=400)
                if r.status_code != 200:
                    log(f'Overpass {ep} → HTTP {r.status_code}: {r.text[:160]!r}')
                    ultimo = RuntimeError(f'HTTP {r.status_code}')
                    if r.status_code in (429, 502, 503, 504) and intento < 2:
                        time.sleep(30 * (intento + 1))
                        continue
                    break
                return r.json()
            except Exception as e:
                ultimo = e
                log(f'Overpass {ep} falló: {e.__class__.__name__}: {str(e)[:120]}')
                break
    raise ultimo


def utm30_a_lonlat(E, N):
    """ETRS89 / UTM huso 30N (EPSG:25830) → longitud y latitud (GRS80)."""
    a, f, k0 = 6378137.0, 1 / 298.257222101, 0.9996
    e2 = f * (2 - f); ep2 = e2 / (1 - e2)
    x = np.asarray(E, float) - 500000.0; y = np.asarray(N, float)
    M = y / k0
    mu = M / (a * (1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256))
    e1 = (1 - math.sqrt(1 - e2)) / (1 + math.sqrt(1 - e2))
    p1 = (mu + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * np.sin(2 * mu) + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * np.sin(4 * mu)
          + (151 * e1 ** 3 / 96) * np.sin(6 * mu) + (1097 * e1 ** 4 / 512) * np.sin(8 * mu))
    C1 = ep2 * np.cos(p1) ** 2; T1 = np.tan(p1) ** 2
    N1 = a / np.sqrt(1 - e2 * np.sin(p1) ** 2); R1 = a * (1 - e2) / (1 - e2 * np.sin(p1) ** 2) ** 1.5
    D = x / (N1 * k0)
    lat = p1 - (N1 * np.tan(p1) / R1) * (D ** 2 / 2 - (5 + 3 * T1 + 10 * C1 - 4 * C1 ** 2 - 9 * ep2) * D ** 4 / 24
                                         + (61 + 90 * T1 + 298 * C1 + 45 * T1 ** 2 - 252 * ep2 - 3 * C1 ** 2) * D ** 6 / 720)
    lon = (D - (1 + 2 * T1 + C1) * D ** 3 / 6 + (5 - 2 * C1 + 28 * T1 - 3 * C1 ** 2 + 8 * ep2 + 24 * T1 ** 2) * D ** 5 / 120) / np.cos(p1)
    return np.degrees(lon) - 3.0, np.degrees(lat)


def a_local(lon, lat):
    return (np.asarray(lon) - LON0) * KX, (np.asarray(lat) - LAT0) * KY


def anillos_locales(geom):
    """Geometría GeoJSON (Polygon o MultiPolygon, en grados o en UTM) → lista de polígonos, cada uno lista de anillos (n×2, metros locales)."""
    if not geom:
        return []
    polis = [geom['coordinates']] if geom['type'] == 'Polygon' else geom['coordinates'] if geom['type'] == 'MultiPolygon' else []
    out = []
    for poli in polis:
        anillos = []
        for ring in poli:
            a = np.asarray(ring, float)[:, :2]
            if abs(a[0, 0]) > 1000:  # coordenadas en metros UTM
                lon, lat = utm30_a_lonlat(a[:, 0], a[:, 1])
            else:
                lon, lat = a[:, 0], a[:, 1]
            x, y = a_local(lon, lat)
            anillos.append(np.column_stack([x, y]))
        if anillos:
            out.append(anillos)
    return out


def area_centroide(ring):
    x, y = ring[:, 0], ring[:, 1]
    x1, y1 = np.roll(x, -1), np.roll(y, -1)
    c = x * y1 - x1 * y
    A = c.sum() / 2
    if abs(A) < 1e-9:
        return 0.0, float(x.mean()), float(y.mean())
    return abs(A), float(((x + x1) * c).sum() / (6 * A)), float(((y + y1) * c).sum() / (6 * A))


def centroide(polis):
    mejor = max(((area_centroide(p[0]), p) for p in polis), key=lambda t: t[0][0], default=None)
    return (mejor[0][1], mejor[0][2]) if mejor else (None, None)


def dentro(px, py, polis):
    """Puntos (vectores) dentro de un polígono con huecos (par-impar)."""
    px = np.asarray(px, float); py = np.asarray(py, float); res = np.zeros(px.shape, bool)
    for anillos in polis:
        ins = np.zeros(px.shape, bool)
        for ring in anillos:
            x, y = ring[:, 0], ring[:, 1]; x1, y1 = np.roll(x, -1), np.roll(y, -1)
            for i in range(len(x)):
                cruza = ((y[i] > py) != (y1[i] > py)) & (px < (x1[i] - x[i]) * (py - y[i]) / ((y1[i] - y[i]) or 1e-12) + x[i])
                ins ^= cruza
        res |= ins
    return res


class IndicePoligonos:
    """Localiza en qué polígono cae cada punto, con filtro previo por caja."""
    def __init__(self, polis_lista):
        self.p = polis_lista
        self.bb = np.array([[min(r[:, 0].min() for a in p for r in a), min(r[:, 1].min() for a in p for r in a),
                             max(r[:, 0].max() for a in p for r in a), max(r[:, 1].max() for a in p for r in a)] if p else [0, 0, -1, -1]
                            for p in polis_lista])

    def buscar(self, px, py):
        px = np.asarray(px, float); py = np.asarray(py, float); res = np.full(px.shape, -1)
        for j, p in enumerate(self.p):
            b = self.bb[j]
            m = (res < 0) & (px >= b[0]) & (px <= b[2]) & (py >= b[1]) & (py <= b[3])
            if m.any():
                idx = np.where(m)[0]
                ok = dentro(px[idx], py[idx], p)
                res[idx[ok]] = j
        return res


def num(v, defecto=None):
    try:
        if v is None or v == '':
            return defecto
        return float(str(v).replace(',', '.'))
    except Exception:
        return defecto


def campo(props, *patrones):
    """Primer campo cuyo nombre (sin mayúsculas) encaja con un patrón; devuelve (nombre, valor)."""
    low = {k.lower(): k for k in props}
    for pat in patrones:
        for kl, k in low.items():
            if re.fullmatch(pat, kl):
                return k, props[k]
    return None, None


# ------------------------------------------------------------------- fuentes
def secciones():
    try:
        gj = get(URL['secciones'], timeout=300).json()
    except Exception as e:
        log('WFS de secciones falló, pruebo OGC API:', e.__class__.__name__)
        gj = get(URL['secciones_ogc'], timeout=300).json()
    feats = gj.get('features', [])
    # Si hay varios años, el más reciente
    años = sorted({str(f['properties'].get('year', '')) for f in feats if f['properties'].get('year')})
    if años:
        feats = [f for f in feats if str(f['properties'].get('year', '')) == años[-1]]
    out = []
    if feats:
        log('campos de secciones: ' + ', '.join(sorted(feats[0]['properties'].keys())))
    for f in feats:
        p = f['properties']
        _, cusec = campo(p, 'cusec')
        k, pop = campo(p, r'ps\d\d')
        if not cusec or pop is None:
            continue
        polis = anillos_locales(f.get('geometry'))
        if not polis:
            continue
        g = lambda *pats: num(campo(p, *pats)[1], 0) or 0
        pop = num(pop, 0)
        out.append({
            'cusec': str(cusec).strip(), 'polis': polis, 'pop': pop,
            'hg': g('hg'), 'ps_hg': g('ps_hg'), 'mn16': g('psmn16'), 'p65': g('ps65yms'),
            'p15a39': g('ps15a39'), 'mn5': g('psmn5'), 'p5a9': g('ps5a9'),
            'ext': num(campo(p, r'^ps_?ext', r'extr', r'^pe\d\d', r'ext')[1], None),
        })
    if not out:
        raise RuntimeError('el servicio de secciones no devolvió datos válidos')
    n_ext = sum(1 for o in out if o['ext'] is not None)
    log(f'población extranjera en {n_ext} de {len(out)} secciones')
    fuente('Secciones censales e indicadores del padrón', 'ok', f'Ayuntamiento de Zaragoza · {len(out)} secciones · año {años[-1] if años else "s/d"}')
    log(f'{len(out)} secciones censales')
    return out


def renta():
    for url in URL['renta']:
        try:
            gj = get(url, timeout=300).json()
        except Exception as e:
            log('renta no disponible en', url[-50:], e.__class__.__name__)
            continue
        res, año = {}, None
        fs = gj.get('features', [])
        if fs:
            log('campos de renta: ' + ', '.join(sorted(fs[0]['properties'].keys())))
        for f in fs:
            p = f['properties']
            _, cusec = campo(p, 'cusec')
            k, v = campo(p, r'rnm20\d\d_ps')
            kh, vh = campo(p, r'rnm20\d\d_hg')
            _, esp = campo(p, r'esp', r'nac')
            if cusec and v is not None:
                res[str(cusec).strip()] = {'ps': num(v), 'hg': num(vh), 'esp': num(esp, None)}
                año = '20' + re.findall(r'\d\d', k)[-1] if k else año
        if len(res) > 10:
            fuente('Renta por sección censal (Atlas de Distribución de Renta, INE)', 'ok', f'año {año} · {len(res)} secciones')
            return res
    aviso('No se pudo leer la renta por sección: se usa la media de la ciudad.')
    fuente('Renta por sección censal', 'error', 'se usa la media de la ciudad')
    return {}


def manzanas():
    try:
        gj = get(URL['manzanas'], timeout=400).json()
    except Exception as e:
        aviso('Sin población por manzana: el reparto entre teselas se hace por superficie.')
        fuente('Población por manzana', 'error', str(e.__class__.__name__))
        return []
    out = []
    for f in gj.get('features', []):
        k, v = campo(f['properties'], r'ps\d\d_noec')
        polis = anillos_locales(f.get('geometry'))
        if not polis:
            continue
        cx, cy = centroide(polis)
        if cx is not None:
            out.append((cx, cy, num(v, None)))
    fuente('Población por manzana (reparto dasimétrico)', 'ok', f'{len(out)} manzanas')
    log(f'{len(out)} manzanas')
    return out


def juntas():
    try:
        gj = get(URL['juntas'], timeout=300).json()
    except Exception as e:
        aviso('Sin juntas municipales: las zonas se nombran por distrito censal.')
        return []
    out = []
    for f in gj.get('features', []):
        _, nom = campo(f['properties'], 'nombre')
        polis = anillos_locales(f.get('geometry'))
        if nom and polis:
            out.append((str(nom).strip().title().replace(' De ', ' de ').replace(' Del ', ' del ').replace(' La ', ' la '), polis))
    fuente('Juntas municipales', 'ok', f'{len(out)} juntas')
    return out


# ------------------------------------------------------------- competencia
def osm(bbox):
    s, w, n, e = bbox
    q = f"""[out:json][timeout:300];
(
  nwr["shop"="travel_agency"]({s},{w},{n},{e});
  nwr["shop"="hairdresser"]({s},{w},{n},{e});
  nwr["amenity"="dentist"]({s},{w},{n},{e});
  nwr["healthcare"="dentist"]({s},{w},{n},{e});
);
out center tags;"""
    try:
        js = overpass(q)
    except Exception as e:
        aviso('OpenStreetMap no respondió: sin negocios de OSM este mes.')
        fuente('Negocios (OpenStreetMap)', 'error', e.__class__.__name__)
        return {'agencias': [], 'peluqueria': [], 'dentista': []}
    res = {'agencias': [], 'peluqueria': [], 'dentista': []}
    for el in js.get('elements', []):
        t = el.get('tags', {})
        lat = el.get('lat') or el.get('center', {}).get('lat'); lon = el.get('lon') or el.get('center', {}).get('lon')
        if lat is None:
            continue
        x, y = a_local(lon, lat); nombre = t.get('name') or t.get('brand') or ''
        if t.get('shop') == 'travel_agency':
            res['agencias'].append({'x': float(x), 'y': float(y), 'name': nombre or 'Agencia de viajes', 'tipo': 'agencia', 'src': 'osm'})
        elif t.get('shop') == 'hairdresser':
            inf = re.search(r'infantil|niñ|nin[oa]s|kids|baby|beb[eé]|peque|junior|child', nombre + ' ' + t.get('hairdresser', ''), re.I) or t.get('hairdresser') == 'children'
            res['peluqueria'].append({'x': float(x), 'y': float(y), 'name': nombre or 'Peluquería', 'tipo': 'infantil' if inf else 'general', 'src': 'osm'})
        else:
            res['dentista'].append({'x': float(x), 'y': float(y), 'name': nombre or 'Clínica dental', 'tipo': 'dentista', 'src': 'osm'})
    fuente('Negocios (OpenStreetMap)', 'ok', ', '.join(f'{k}: {len(v)}' for k, v in res.items()))
    return res


PARADAS = []


def paradas(bbox):
    """Paradas de bus y tranvía (consulta aparte y ligera: solo nodos)."""
    s, w, n, e = bbox
    q = f"""[out:json][timeout:180];
(
  node["highway"="bus_stop"]({s},{w},{n},{e});
  node["railway"="tram_stop"]({s},{w},{n},{e});
  node["public_transport"="stop_position"]["tram"="yes"]({s},{w},{n},{e});
);
out;"""
    PARADAS.clear()
    try:
        js = overpass(q)
    except Exception as ex:
        fuente('Paradas de bus y tranvía (OpenStreetMap)', 'error', ex.__class__.__name__)
        return
    for el in js.get('elements', []):
        t = el.get('tags', {})
        if el.get('lat') is None:
            continue
        x, y = a_local(el['lon'], el['lat'])
        PARADAS.append((float(x), float(y), 'tranvia' if (t.get('railway') == 'tram_stop' or t.get('tram') == 'yes') else 'bus'))
    ntr = sum(1 for p in PARADAS if p[2] == 'tranvia')
    fuente('Paradas de bus y tranvía (OpenStreetMap)', 'ok' if PARADAS else 'error', f'{len(PARADAS) - ntr} de bus y {ntr} de tranvía')


def a_parada(xs, ys):
    """Distancia (m) de cada punto a la parada de bus o tranvía más cercana."""
    if not PARADAS:
        return None
    P = np.array([(p[0], p[1]) for p in PARADAS])
    out = []
    for x, y in zip(xs, ys):
        out.append(int(round(float(np.sqrt(((P[:, 0] - x) ** 2 + (P[:, 1] - y) ** 2).min())))))
    return out


ABREV = [(r'^\s*c/\s*', 'Calle '), (r'^\s*cl\.?\s+', 'Calle '), (r'^\s*avda?\.?\s*', 'Avenida '), (r'^\s*av\.\s*', 'Avenida '),
         (r'^\s*p[ºo°]\.?\s*', 'Paseo '), (r'^\s*pza?\.?\s*', 'Plaza '), (r'^\s*ctra\.?\s*', 'Carretera '), (r'^\s*cno\.?\s*', 'Camino ')]


def limpia_direccion(d):
    """«C/ Santander, 36 (Pasaje Roma), bajos» → «Calle Santander 36»."""
    d = re.sub(r'\(.*?\)', ' ', str(d))
    for pat, rep in ABREV:
        d = re.sub(pat, rep, d, flags=re.I)
    d = re.sub(r'\b(bajos?|local(es)?|entlo?\.?|entresuelo|esc(alera)?\.?\s*\w*|pta\.?\s*\w*|puerta\s*\w*|planta\s*\w*|piso\s*\w*|nave\s*\d*|ofi(cina)?\.?\s*\d*|dcha\.?|izda\.?|s/n)\b', ' ', d, flags=re.I)
    m = re.match(r'\s*([^,\d]+?)[\s,]+(\d+)', d)
    if m:
        d = f'{m.group(1).strip()} {m.group(2)}'
    return re.sub(r'\s+', ' ', d).strip(' ,.-')


_GEO_LOG = [0]


def geocodifica(direccion):
    try:
        r = requests.get(URL['cartociudad'], params={'q': direccion}, headers=UA, timeout=30)
        txt = r.text.strip()
        if _GEO_LOG[0] < 3:
            _GEO_LOG[0] += 1
            log(f'CartoCiudad HTTP {r.status_code}: {txt[:200]!r}')
        if txt.startswith('callback(') or txt.endswith(')'):
            txt = txt[txt.index('(') + 1:txt.rindex(')')]
        j = json.loads(txt) if txt else None
        if isinstance(j, list):
            j = j[0] if j else None
        if j and j.get('lat') not in (None, '', 0):
            return float(j['lng']), float(j['lat']), j.get('postalCode')
        r = requests.get(URL['cartociudad'].replace('/find', '/candidates'), params={'q': direccion, 'limit': 1}, headers=UA, timeout=30)
        c = r.json() if r.text.strip().startswith('[') else []
        if c and c[0].get('lat') not in (None, '', 0) and (c[0].get('muni') or '').lower().startswith('zaragoza'):
            return float(c[0]['lng']), float(c[0]['lat']), c[0].get('postalCode')
    except Exception as e:
        if _GEO_LOG[0] < 5:
            _GEO_LOG[0] += 1
            log(f'CartoCiudad error: {e.__class__.__name__}: {str(e)[:120]}')
    return None


def agencias_aragon():
    """Registro oficial de agencias (Aragón Open Data), filtrado a Zaragoza y geocodificado con CartoCiudad."""
    try:
        js = get(URL['ckan'], params={'q': 'agencias de viaje', 'rows': 20}).json()
        paquetes = [p for p in js['result']['results'] if 'agencia' in p.get('title', '').lower() and 'viaje' in p.get('title', '').lower()]
        recurso = next(r['url'] for p in paquetes for r in p.get('resources', []) if 'csv' in (r.get('format', '') + r.get('url', '')).lower())
        texto = get(recurso, timeout=120).content.decode('utf-8-sig', errors='replace')
    except Exception as e:
        aviso('No se pudo leer el registro de agencias de Aragón: solo se usan las de OpenStreetMap.')
        fuente('Agencias de viaje registradas (Aragón Open Data)', 'error', e.__class__.__name__)
        return []
    log(f'registro de agencias: {recurso}')
    log('primeras líneas: ' + repr(texto[:300]))
    sep = ';' if texto.count(';') > texto.count(',') else ','
    filas = list(csv.DictReader(io.StringIO(texto), delimiter=sep))
    if not filas:
        return []
    cols = list(filas[0].keys())
    col = lambda *pats: next((c for c in cols for p in pats if re.search(p, c, re.I)), None)
    c_nom, c_dir = col('nombre_comercial', 'nombre', 'denomin', 'razon'), col('direcc', 'domicil', 'calle')
    c_mun, c_cp = col('municip', 'localidad', 'poblaci'), col('postal', r'\bcp\b')
    log(f'columnas: {cols} · nombre={c_nom} dirección={c_dir} municipio={c_mun} cp={c_cp} · filas={len(filas)}')
    out, n_zgz, n_fallo = [], 0, 0
    for f in filas:
        if 'cod_muni' in f and 'cod_prov' in f:
            es_zgz = str(f.get('cod_prov', '')).strip().lstrip('0') == '50' and str(f.get('cod_muni', '')).strip().lstrip('0') == '297'
        else:
            es_zgz = 'zaragoza' in ((f.get(c_mun) or '') if c_mun else ' '.join(str(v) for v in f.values())).lower()
        activa = not (f.get('fecha_baja') or '').strip() and (f.get('situacion') or 'A').strip().upper() in ('A', 'ALTA', '')
        if not es_zgz or not activa or not c_dir or not f.get(c_dir):
            continue
        n_zgz += 1
        q = limpia_direccion(f[c_dir])
        g = geocodifica(q + ', Zaragoza') or geocodifica(q + f", {f.get(c_cp) or ''} Zaragoza")
        if not g:
            n_fallo += 1
            if n_fallo <= 5:
                log(f'sin geocodificar: {q}')
        time.sleep(0.25)
        if g:
            x, y = a_local(g[0], g[1])
            out.append({'x': float(x), 'y': float(y), 'name': ((f.get(c_nom) or f.get('nombre') or 'Agencia de viajes').split('/')[0]).strip().title(), 'tipo': 'agencia', 'src': 'aragon'})
    log(f'agencias en Zaragoza: {n_zgz} · geocodificadas: {len(out)} · sin resultado: {n_fallo}')
    fuente('Agencias de viaje registradas (Aragón Open Data)', 'ok', f'{len(out)} de {n_zgz} en Zaragoza, geocodificadas con CartoCiudad')
    return out


MARCA_CLAVE = {'Viajes El Corte Inglés': 'corte ingl', 'Halcón Viajes': 'halc', 'B the travel brand': r'b ?the ?travel|b ?travel|barcel', 'Viajes Carrefour': 'carrefour',
               'Azul Marino': r'azul ?marino', 'Nautalia': 'nautalia', 'Viajes Eroski': 'eroski', 'Logitravel': r'logi ?travel'}


def marca_de(p):
    return next((m for m, pat in MARCA_CLAVE.items() if re.search(pat, p.get('name', ''), re.I)), None)


def misma_marca(p, q):
    """True si los dos puntos son de la misma marca de cadena (por el nombre)."""
    a = marca_de(p)
    return a is not None and a == marca_de(q)


def marcas_distintas(p, q):
    """Dos cadenas distintas pueden estar puerta con puerta: nunca son duplicados."""
    a, b = marca_de(p), marca_de(q)
    return a is not None and b is not None and a != b


def fusiona(a, b, umbral=60, umbral_marca=250):
    """Une dos listas de puntos y descarta duplicados: a menos de «umbral» metros,
    o a menos de «umbral_marca» si son de la misma cadena (las coordenadas de cada fuente difieren)."""
    out = list(a)
    for p in b:
        if all(marcas_distintas(p, q) or math.hypot(p['x'] - q['x'], p['y'] - q['y']) > (umbral_marca if misma_marca(p, q) else umbral) for q in out):
            out.append(p)
    return out


def agencias_marcas():
    """Oficinas físicas de las grandes cadenas (marcas.csv, mantenido a mano): no están en el registro de Aragón
    porque se dan de alta en su comunidad de origen, y OpenStreetMap no las tiene todas."""
    ruta = Path(__file__).resolve().parent / 'data' / 'manual' / 'marcas.csv'
    if not ruta.exists():
        return []
    filas = list(csv.DictReader(open(ruta, encoding='utf-8'), delimiter=';'))
    out, fallos = [], []
    for f in filas:
        q = limpia_direccion(f['direccion'])
        cp = (f.get('cp') or '').strip()
        if (f.get('lon') or '').strip() and (f.get('lat') or '').strip():  # posición dada a mano (sin portal publicado)
            g = (float(f['lon']), float(f['lat']), cp)
        else:
            g = (cp and geocodifica(f'{q}, {cp} Zaragoza')) or geocodifica(q + ', Zaragoza')
            time.sleep(0.25)
        if not g:
            fallos.append(f"{f['marca']}: {f['direccion']}")
            continue
        x, y = a_local(g[0], g[1])
        out.append({'x': float(x), 'y': float(y), 'name': f['marca'], 'tipo': 'agencia', 'src': 'marca'})
    log(f'oficinas de cadenas: {len(out)} de {len(filas)} geocodificadas' + (f" · sin resultado: {'; '.join(fallos)}" if fallos else ''))
    if fallos:
        aviso(f'{len(fallos)} oficinas de cadenas sin geocodificar: ' + '; '.join(fallos))
    fuente('Oficinas de cadenas (marcas.csv)', 'ok' if out else 'error', f'{len(out)} de {len(filas)} geocodificadas con CartoCiudad')
    return out


# ------------------------------------------------------- río y red de calles
def rio(bbox):
    s, w, n, e = bbox
    try:
        js = overpass(f'[out:json][timeout:120];way["waterway"="river"]["name"~"Ebro"]({s},{w},{n},{e});out geom;')
    except Exception:
        aviso('Sin geometría del río Ebro de OpenStreetMap.')
        return []
    lineas = []
    for el in js.get('elements', []):
        g = el.get('geometry') or []
        if len(g) > 1:
            x, y = a_local([p['lon'] for p in g], [p['lat'] for p in g])
            lineas.append([[round(float(a)), round(float(b))] for a, b in zip(x, y)])
    return lineas


def red_calles(bbox):
    s, w, n, e = bbox
    q = f"""[out:json][timeout:400][maxsize:1073741824];
way["highway"]["highway"!~"motorway|motorway_link|trunk|trunk_link|construction|proposed|raceway|bus_guideway|platform"]["access"!~"private|no"]["foot"!="no"]({s},{w},{n},{e});
out geom;"""
    try:
        js = overpass(q)
    except Exception:
        aviso('Sin red de calles: las distancias se calculan en línea recta.')
        fuente('Red de calles (OpenStreetMap)', 'error', 'distancias en línea recta')
        return None
    import networkx as nx
    G = nx.Graph()
    for el in js.get('elements', []):
        g = el.get('geometry') or []
        pts = [(round(p['lon'], 7), round(p['lat'], 7)) for p in g]
        for (lo1, la1), (lo2, la2) in zip(pts, pts[1:]):
            x1, y1 = a_local(lo1, la1); x2, y2 = a_local(lo2, la2)
            G.add_edge((lo1, la1), (lo2, la2), w=float(math.hypot(x2 - x1, y2 - y1)))
    if G.number_of_nodes() < 100:
        aviso('Red de calles incompleta: distancias en línea recta.')
        return None
    # Solo el componente conexo mayor
    G = G.subgraph(max(nx.connected_components(G), key=len)).copy()
    fuente('Red de calles (OpenStreetMap)', 'ok', f'{G.number_of_nodes()} nodos')
    log(f'red de calles: {G.number_of_nodes()} nodos')
    return G


def distancias_red(G, destinos, origenes, tope=8000):
    """Distancia por calles desde cada origen al destino más cercano (multi-fuente Dijkstra)."""
    import networkx as nx
    nodos = list(G.nodes)
    nx_, ny_ = a_local([n[0] for n in nodos], [n[1] for n in nodos])
    celda = 250.0
    rej = {}
    for i, (a, b) in enumerate(zip(nx_, ny_)):
        rej.setdefault((int(a // celda), int(b // celda)), []).append(i)

    def cercano(x, y):
        cx, cy = int(x // celda), int(y // celda)
        for rad in range(0, 8):
            cand = [i for dx in range(-rad, rad + 1) for dy in range(-rad, rad + 1) for i in rej.get((cx + dx, cy + dy), [])]
            if cand:
                d = [(nx_[i] - x) ** 2 + (ny_[i] - y) ** 2 for i in cand]
                k = int(np.argmin(d))
                return nodos[cand[k]], math.sqrt(d[k])
        return None, None

    fuentes = {}
    for p in destinos:
        n, d0 = cercano(p['x'], p['y'])
        if n is not None:
            fuentes[n] = min(fuentes.get(n, 1e9), d0)
    if not fuentes:
        return None
    # Arista virtual para incluir el tramo hasta el portal
    H = G.copy(); H.add_node('_src')
    for n, d0 in fuentes.items():
        H.add_edge('_src', n, w=d0)
    dist = nx.single_source_dijkstra_path_length(H, '_src', cutoff=tope, weight='w')
    out = []
    for (x, y) in origenes:
        n, d0 = cercano(x, y)
        out.append(round(dist.get(n, tope) + (d0 or 0)) if n is not None else None)
    return out


# ------------------------------------------------------------------ teselas
def hex_de(x, y):
    q = (math.sqrt(3) / 3 * x - y / 3) / R; r = (2 / 3 * y) / R
    xc, zc = q, r; yc = -xc - zc
    rx, ry, rz = round(xc), round(yc), round(zc)
    dx, dy, dz = abs(rx - xc), abs(ry - yc), abs(rz - zc)
    if dx > dy and dx > dz:
        rx = -ry - rz
    elif dy > dz:
        ry = -rx - rz
    else:
        rz = -rx - ry
    return int(rx), int(rz)


def centro_hex(q, r):
    return R * math.sqrt(3) * (q + r / 2), R * 1.5 * r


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
    renta_media = float(np.median(ps_vals)) if ps_vals else 13500.0

    # 1) Puntos de población: manzanas con su peso (dasimétrico) o rejilla fina por superficie
    idx = IndicePoligonos([s['polis'] for s in secs])
    if mzs:
        mx = np.array([m[0] for m in mzs]); my = np.array([m[1] for m in mzs]); mw = np.array([m[2] if m[2] else 1.0 for m in mzs])
        ms = idx.buscar(mx, my)
        puntos = [(mx[i], my[i], mw[i], ms[i]) for i in range(len(mzs)) if ms[i] >= 0]
    else:
        puntos = []
    con_mz = {p[3] for p in puntos}
    for j, s in enumerate(secs):  # secciones sin manzanas: rejilla de 75 m dentro del polígono
        if j in con_mz:
            continue
        b = idx.bb[j]; gx, gy = np.meshgrid(np.arange(b[0], b[2], 75), np.arange(b[1], b[3], 75))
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
        t['hg'] += (s['hg'] or (s['pop'] / (s['ps_hg'] or 2.4))) * f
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

    claves = [k for k, t in tes.items() if t['pop'] >= 20]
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


def resumen(titulo, extra=''):
    """Resumen legible en la pestaña Actions de GitHub."""
    import os
    ruta = os.environ.get('GITHUB_STEP_SUMMARY')
    if not ruta:
        return
    lineas = [f'## {titulo}', '', '| Fuente | Estado | Detalle |', '|---|---|---|']
    lineas += [f"| {f['nombre']} | {'✅' if f['estado'] == 'ok' else '❌'} | {f['detalle']} |" for f in FUENTES]
    if AVISOS:
        lineas += ['', '**Avisos**', ''] + [f'- {a}' for a in AVISOS]
    if extra:
        lineas += ['', extra]
    with open(ruta, 'a', encoding='utf-8') as fh:
        fh.write('\n'.join(lineas) + '\n')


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
    print(f'✓ datos.js: {len(datos["teselas"])} teselas, {sum(len(v) for v in datos["comp"].values())} negocios, {len(AVISOS)} avisos')
    resumen('Datos reales actualizados', f"{len(datos['teselas'])} teselas · {round(sum(t['pop'] for t in datos['teselas'])):,} habitantes · distancias: {datos['meta']['distancias']}".replace(',', '.'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
