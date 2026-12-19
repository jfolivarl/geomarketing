"""Descarga de fuentes: Ayuntamiento de Zaragoza (IDEZar), INE (renta), OpenStreetMap (negocios, paradas y río)."""
import re, time

import numpy as np
import requests

from .config import UA, URL
from .geometria import anillos_locales, a_local, centroide
from .registro import log, aviso, fuente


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
