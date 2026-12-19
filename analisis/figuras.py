#!/usr/bin/env python3
"""
Figura estática de resultados para el artículo y la documentación: facturación potencial por tesela,
zonas ya cubiertas por la competencia y las tres ubicaciones propuestas (docs/figuras/ubicaciones.svg).

Ejecuta el mismo modelo que la web (analisis/ejecutar_modelo.js) sobre datos.js.
Uso: python analisis/figuras.py   (necesita Node.js y numpy)
"""
import json, math, subprocess, tempfile
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
R = 450.0
RAMPA = ['#e4f3f4', '#b4dfe2', '#77c3c9', '#2f9aa3', '#14666d']      # secuencial, un solo tono, de claro a oscuro
CUBIERTO, TXT, SUB, BORDE = '#d4d9de', '#172D43', '#5a6b7b', '#ffffff'


def modelo():
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as f:
        json.dump([{}], f)
    r = subprocess.run(['node', str(RAIZ / 'analisis' / 'ejecutar_modelo.js'), f.name, '--teselas'], capture_output=True, text=True, check=True)
    Path(f.name).unlink()
    return json.loads(r.stdout)[0]


def datos():
    t = (RAIZ / 'datos.js').read_text(encoding='utf-8')
    return json.loads(t[t.index('{'):t.rindex('}') + 1])


def mapa(ruta):
    m, d = modelo(), datos()
    tes = m['teselas']
    dist = {t['id']: dd for t, dd in zip(d['teselas'], d['dist']['agencias'])}
    sitios = {s['id']: i + 1 for i, s in enumerate(m['sitios'])}
    # Encuadre: núcleo urbano que reúne el 95 % de la población (como la web); las teselas rurales lejanas quedan fuera
    pop = np.array([t['pop'] for t in tes], float)

    def q(v, a):
        o = np.argsort(v); c = np.cumsum(pop[o]) / pop.sum()
        return v[o][np.searchsorted(c, a)]
    xs = np.array([t['x'] for t in tes], float); ys = np.array([t['y'] for t in tes], float)
    x0, x1, y0, y1 = q(xs, .025) - 2 * R, q(xs, .975) + 2 * R, q(ys, .025) - 2 * R, q(ys, .975) + 2 * R
    fuera = sum(1 for t in tes if not (x0 <= t['x'] <= x1 and y0 <= t['y'] <= y1))
    tes_all = tes
    tes = [t for t in tes if x0 - R <= t['x'] <= x1 + R and y0 - R <= t['y'] <= y1 + R]
    W, mx_, top, pie = 760, 20, 64, 132
    esc = (W - 2 * mx_) / (x1 - x0)
    Hmap = (y1 - y0) * esc
    H = top + Hmap + pie
    X = lambda x: mx_ + (x - x0) * esc
    Y = lambda y: top + (y1 - y) * esc
    f = np.array([t['fact'] for t in tes_all])
    br = np.quantile(f, [.2, .4, .6, .8])
    clase = lambda v: int(np.searchsorted(br, v, side='right'))
    hexa = lambda cx, cy: ' '.join(f'{X(cx + R * math.cos(math.radians(60 * k + 30))):.1f},{Y(cy + R * math.sin(math.radians(60 * k + 30))):.1f}' for k in range(6))
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H:.0f}" width="{W}" height="{H:.0f}" font-family="Roboto, Arial, sans-serif" role="img" aria-labelledby="t d">',
         '<title id="t">Ubicaciones propuestas para una agencia de viajes en Zaragoza</title>',
         '<desc id="d">Facturación potencial en agencia física por tesela hexagonal de 450 m, teselas ya cubiertas por una agencia a menos de 800 m por calles y las tres ubicaciones propuestas por el modelo de máxima cobertura.</desc>',
         f'<rect width="{W}" height="{H:.0f}" fill="#ffffff"/>',
         f'<text x="{mx_}" y="26" font-size="16" font-weight="500" fill="{TXT}">¿Dónde abrir una agencia de viajes en Zaragoza?</text>',
         f'<text x="{mx_}" y="46" font-size="12.5" fill="{SUB}">Facturación potencial en agencia física por tesela y ubicaciones propuestas (área de 800 m, unos 10 min a pie)</text>']
    s += [f'<clipPath id="marco"><rect x="{mx_}" y="{top}" width="{W - 2 * mx_}" height="{Hmap:.1f}"/></clipPath>', '<g clip-path="url(#marco)">']
    for t in tes:
        cub = dist.get(t['id'], 1e9) <= 800
        col = CUBIERTO if cub else RAMPA[clase(t['fact'])]
        s.append(f'<polygon points="{hexa(t["x"], t["y"])}" fill="{col}" stroke="{BORDE}" stroke-width="1"><title>{t["z"]} · {f"{t['fact'] / 1e6:.2f}".replace(".", ",")} M€/año{" · ya cubierta" if cub else ""}</title></polygon>')
    s.append('</g>')
    for t in tes:
        if t['id'] in sitios:
            n = sitios[t['id']]
            s.append(f'<circle cx="{X(t["x"]):.1f}" cy="{Y(t["y"]):.1f}" r="11" fill="#D6AD55" stroke="{TXT}" stroke-width="2"/>')
            s.append(f'<text x="{X(t["x"]):.1f}" y="{Y(t["y"]) + 4.5:.1f}" font-size="12.5" font-weight="700" fill="{TXT}" text-anchor="middle">{n}</text>')
            s.append(f'<text x="{X(t["x"]) + 15:.1f}" y="{Y(t["y"]) - 10:.1f}" font-size="12" font-weight="500" fill="{TXT}" stroke="#ffffff" stroke-width="3" paint-order="stroke">{t["z"]}</text>')
    # Norte y escala
    nx, ny = W - mx_ - 18, top + 20
    s += [f'<path d="M{nx} {ny - 14} l7 18 l-7 -4 l-7 4 z" fill="{TXT}"/>', f'<text x="{nx}" y="{ny + 20}" font-size="12" font-weight="700" fill="{TXT}" text-anchor="middle">N</text>']
    sb = 2000 * esc; sx, sy = mx_, top + Hmap + 22
    s += [f'<rect x="{sx}" y="{sy}" width="{sb / 2:.1f}" height="5" fill="{TXT}"/>', f'<rect x="{sx + sb / 2:.1f}" y="{sy}" width="{sb / 2:.1f}" height="5" fill="#ffffff" stroke="{TXT}" stroke-width="1"/>',
          f'<text x="{sx}" y="{sy + 18}" font-size="11" fill="{SUB}">0</text>', f'<text x="{sx + sb / 2:.1f}" y="{sy + 18}" font-size="11" fill="{SUB}" text-anchor="middle">1</text>',
          f'<text x="{sx + sb:.1f}" y="{sy + 18}" font-size="11" fill="{SUB}" text-anchor="middle">2 km</text>']
    # Leyenda
    lx, ly = mx_ + sb + 50, top + Hmap + 16
    s.append(f'<text x="{lx}" y="{ly}" font-size="11.5" font-weight="500" fill="{TXT}">Facturación potencial por tesela (miles de € al año, quintiles)</text>')
    k = lambda v: f'{v / 1e3:,.0f}'.replace(',', '.')
    eti = [f'&lt; {k(br[0])}'] + [f'{k(a)}–{k(b)}' for a, b in zip(br[:-1], br[1:])] + [f'&gt; {k(br[-1])}']
    for i, (c, e) in enumerate(zip(RAMPA, eti)):
        s += [f'<rect x="{lx + i * 74}" y="{ly + 7}" width="70" height="10" rx="2" fill="{c}"/>', f'<text x="{lx + i * 74 + 35}" y="{ly + 30}" font-size="10.5" fill="{SUB}" text-anchor="middle">{e}</text>']
    s += [f'<rect x="{lx}" y="{ly + 40}" width="16" height="10" rx="2" fill="{CUBIERTO}"/>', f'<text x="{lx + 22}" y="{ly + 49}" font-size="11" fill="{TXT}">Ya cubierta: agencia a menos de 800 m por calles</text>',
          f'<circle cx="{lx + 330}" cy="{ly + 45}" r="7" fill="#D6AD55" stroke="{TXT}" stroke-width="1.5"/>', f'<text x="{lx + 342}" y="{ly + 49}" font-size="11" fill="{TXT}">Ubicación propuesta (1 = mejor)</text>']
    fecha = d['meta']['generado']
    s.append(f'<text x="{mx_}" y="{H - 26:.0f}" font-size="10.5" fill="{SUB}">Fuentes: INE, Ayuntamiento de Zaragoza, Gobierno de Aragón, IGN (CartoCiudad) y © colaboradores de OpenStreetMap · Datos de {fecha}</text>')
    s.append(f'<text x="{mx_}" y="{H - 10:.0f}" font-size="10.5" fill="{SUB}">EPSG:25830 y plano local en metros · Núcleo urbano: 95 % de la población ({fuera} teselas rurales fuera) · Autor: J. F. Olivar Londoño</text>')
    s.append('</svg>')
    ruta.write_text('\n'.join(s) + '\n', encoding='utf-8')
    print('Figura:', ruta.relative_to(RAIZ), '·', len(tes), 'teselas ·', ', '.join(f'{n}: {m["sitios"][n - 1]["zona"]}' for n in (1, 2, 3)))


if __name__ == '__main__':
    mapa(RAIZ / 'docs' / 'figuras' / 'ubicaciones.svg')
