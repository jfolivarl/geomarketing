"""Agencias: registro de Aragón Open Data, oficinas de cadenas (data/manual/marcas.csv), geocodificación con CartoCiudad y fusión de duplicados."""
import csv, io, json, math, re, time

import requests

from .config import CFG, MARCAS, UA, URL
from .fuentes import get
from .geometria import a_local
from .registro import log, aviso, fuente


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


def fusiona(a, b, umbral=CFG['fusion']['umbral_m'], umbral_marca=CFG['fusion']['umbral_marca_m']):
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
    ruta = MARCAS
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
