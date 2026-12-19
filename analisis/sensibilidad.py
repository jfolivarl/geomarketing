#!/usr/bin/env python3
"""
Análisis de sensibilidad, incertidumbre y validación indirecta del estudio de agencias de viajes.

Ejecuta el mismo modelo que la web (modelo.js + productos.js, con Node.js) sobre datos.js:
  1. Un supuesto cada vez, ±20 %  → tornado (docs/figuras/tornado.svg).
  2. Monte Carlo: 1.000 combinaciones al azar (cada supuesto ×U(0,8; 1,2)), con el radio fijo y con el radio variable
     → probabilidad de cada ubicación.
  3. Validación indirecta: ¿están las agencias existentes donde el modelo ve más facturación potencial?
Escribe analisis/resultados.json. No cambia ningún resultado de la web.

Uso: python analisis/sensibilidad.py   (necesita Node.js y numpy)
"""
import json, math, subprocess, tempfile
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
RUNNER = RAIZ / 'analisis' / 'ejecutar_modelo.js'
SEMILLA, N_MC, DELTA = 2026, 1000, 0.20

# Supuestos de la web (productos.js y modelo.js). La clave dice cómo se pasa a window.SUPUESTOS.
PRODUCTOS = {
    'gran': ('Gran viaje', {'ticket': 6000, 'on': .20, 'base': .03, 'umbral': 25000}),
    'crucero': ('Crucero', {'ticket': 2500, 'on': .25, 'base': .05, 'umbral': 19000}),
    'disney': ('Disney', {'ticket': 1200, 'on': .30, 'base': .04, 'umbral': 40000}),
    'etnico': ('Étnico', {'ticket': 900, 'on': .35, 'base': .10}),
    'vuelo': ('Vuelo', {'ticket': 200, 'on': .55, 'base': .43}),
    'escapada': ('Escapada', {'ticket': 300, 'on': .45, 'base': .35, 'umbral': 13000}),
}
GLOBALES = {'radio': ('Radio de cobertura (m)', 800), 'beta': ('β de Huff', 2), 'sigma': ('σ de la renta', .55),
            'afinidad': ('Intensidad de la afinidad', .75)}
NOMBRE_CAMPO = {'ticket': 'ticket', 'on': 'parte online', 'base': 'peso base', 'umbral': 'umbral de renta'}


def supuestos():
    """Lista de (clave, etiqueta, valor base)."""
    out = [(k, et, v) for k, (et, v) in GLOBALES.items()]
    for p, (nom, campos) in PRODUCTOS.items():
        out += [(f'{p}.{c}', f'{nom}: {NOMBRE_CAMPO[c]}', v) for c, v in campos.items()]
    return out


def escenario(valores):
    """{clave: valor} → objeto window.SUPUESTOS."""
    sup = {}
    for k, v in valores.items():
        if '.' in k:
            p, c = k.split('.')
            sup.setdefault('productos', {}).setdefault(p, {})[c] = v
        else:
            sup[k] = v
    return sup


def ejecutar(escenarios, teselas=False):
    out = []
    for i in range(0, len(escenarios), 200):
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as f:
            json.dump(escenarios[i:i + 200], f)
        r = subprocess.run(['node', str(RUNNER), f.name] + (['--teselas'] if teselas else []),
                           capture_output=True, text=True, check=True)
        Path(f.name).unlink()
        out += json.loads(r.stdout)
    return out


def tornado_svg(filas, base, ruta):
    """Tornado estático (SVG): variación de la facturación cubierta por la ubicación 1 al bajar o subir cada supuesto un 20 %."""
    filas = filas[:12]
    W, izq, der, alto, top = 760, 250, 40, 30, 70
    H = top + alto * len(filas) + 60
    m = max(max(abs(f['menos_pct']), abs(f['mas_pct'])) for f in filas)
    m = max(10, math.ceil(m / 10) * 10)
    mill = f'{base / 1e6:.2f}'.replace('.', ',')
    x0 = izq + (W - izq - der) / 2
    esc = (W - izq - der) / 2 / m
    C_MENOS, C_MAS, TXT, SUB, EJE = '#1DA0AB', '#B8862B', '#172D43', '#5a6b7b', '#c9d1d9'
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Roboto, Arial, sans-serif" role="img" aria-labelledby="t d">',
         '<title id="t">Análisis de sensibilidad: facturación cubierta por la ubicación 1</title>',
         f'<desc id="d">Variación porcentual al mover cada supuesto un 20 % hacia abajo o hacia arriba. Base: {mill} millones de euros al año.</desc>',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         f'<text x="16" y="26" font-size="16" font-weight="500" fill="{TXT}">¿Cuánto cambia la facturación que cubre la ubicación 1?</text>',
         f'<text x="16" y="46" font-size="12.5" fill="{SUB}">Cada supuesto, un 20 % más bajo o más alto · base {mill} M€/año · los 12 con más efecto</text>']
    for t in range(-m, m + 1, 10):
        x = x0 + t * esc
        s.append(f'<line x1="{x:.1f}" y1="{top - 6}" x2="{x:.1f}" y2="{top + alto * len(filas)}" stroke="{EJE}" stroke-width="{1.2 if t == 0 else .6}"/>')
        s.append(f'<text x="{x:.1f}" y="{top + alto * len(filas) + 16}" font-size="11.5" fill="{SUB}" text-anchor="middle">{(f"{t:+d} %" if t else "0 %").replace("-", "−")}</text>')
    for i, f in enumerate(filas):
        y = top + i * alto
        s.append(f'<text x="{izq - 10}" y="{y + alto / 2 + 4}" font-size="12.5" fill="{TXT}" text-anchor="end">{f["etiqueta"]}</text>')
        for j, (val, col) in enumerate(((f['menos_pct'], C_MENOS), (f['mas_pct'], C_MAS))):
            w = abs(val) * esc
            x = x0 if val >= 0 else x0 - w
            ytop = y + 5 + j * (alto - 10) / 2 + j * 1      # −20 % arriba, +20 % abajo, con 2 px de separación
            txt = f'{val:+.1f}'.replace('.', ',')
            s.append(f'<rect x="{x:.1f}" y="{ytop:.1f}" width="{max(w, .8):.1f}" height="{(alto - 10) / 2 - 1:.1f}" rx="2" fill="{col}"><title>{f["etiqueta"]} {"−20 %" if j == 0 else "+20 %"}: {txt} %</title></rect>')
        if f['cambia_1']:
            s.append(f'<text x="{W - der + 8}" y="{y + alto / 2 + 4}" font-size="13" fill="{TXT}">↺</text>')
    ly = top + alto * len(filas) + 38
    s += [f'<rect x="{izq}" y="{ly - 10}" width="12" height="12" rx="3" fill="{C_MENOS}"/>', f'<text x="{izq + 18}" y="{ly}" font-size="12" fill="{TXT}">Supuesto −20 %</text>',
          f'<rect x="{izq + 140}" y="{ly - 10}" width="12" height="12" rx="3" fill="{C_MAS}"/>', f'<text x="{izq + 158}" y="{ly}" font-size="12" fill="{TXT}">Supuesto +20 %</text>',
          f'<text x="{izq + 290}" y="{ly}" font-size="12" fill="{TXT}">↺ cambia la ubicación 1</text>', '</svg>']
    ruta.write_text('\n'.join(s) + '\n', encoding='utf-8')


def main():
    lista = supuestos()
    base = ejecutar([{}], teselas=True)[0]
    b1 = base['sitios'][0]
    top3 = [s['id'] for s in base['sitios']]
    print(f"Base: 1 = {b1['zona']} ({b1['cubre'] / 1e6:.2f} M€), cuota {base['cuota']:.2%}")

    # 1) Un supuesto cada vez
    esc = [escenario({k: v * (1 + d)}) for k, _, v in lista for d in (-DELTA, DELTA)]
    res = ejecutar(esc)
    filas = []
    for i, (k, et, v) in enumerate(lista):
        rm, rp = res[2 * i], res[2 * i + 1]
        pct = lambda r: (r['sitios'][0]['cubre'] / b1['cubre'] - 1) * 100
        filas.append({'clave': k, 'etiqueta': et, 'base': v, 'menos_pct': pct(rm), 'mas_pct': pct(rp),
                      'uno_menos': rm['sitios'][0]['zona'], 'uno_mas': rp['sitios'][0]['zona'],
                      'cambia_1': rm['sitios'][0]['id'] != b1['id'] or rp['sitios'][0]['id'] != b1['id'],
                      'cambia_top3': [s['id'] for s in rm['sitios']] != top3 or [s['id'] for s in rp['sitios']] != top3,
                      'cuota_menos': rm['cuota'], 'cuota_mas': rp['cuota']})
    filas.sort(key=lambda f: -max(abs(f['menos_pct']), abs(f['mas_pct'])))
    tornado_svg(filas, b1['cubre'], RAIZ / 'docs' / 'figuras' / 'tornado.svg')

    # 2) Monte Carlo: (a) solo supuestos de demanda, radio fijo en 800 m; (b) todos, también el radio
    rng = np.random.default_rng(SEMILLA)
    zona = {t['id']: t['z'] for t in base['teselas']}

    def monte_carlo(fijos):
        mult = rng.uniform(1 - DELTA, 1 + DELTA, size=(N_MC, len(lista)))
        mc = ejecutar([escenario({k: (v if k in fijos else v * m) for (k, _, v), m in zip(lista, fila)}) for fila in mult])
        uno, tres = {}, {}
        for r in mc:
            uno[r['sitios'][0]['id']] = uno.get(r['sitios'][0]['id'], 0) + 1
            for s in r['sitios']:
                tres[s['id']] = tres.get(s['id'], 0) + 1
        por_zona = {}
        for i, nn in uno.items():
            por_zona[zona[i]] = por_zona.get(zona[i], 0) + nn / N_MC
        cubre = np.array([r['sitios'][0]['cubre'] for r in mc]); cuota = np.array([r['cuota'] for r in mc])
        return {'n': N_MC, 'fijos': sorted(fijos), 'rango': f'resto de supuestos × U({1 - DELTA:.1f}; {1 + DELTA:.1f})',
                'prob_ubicacion_1': sorted([{'id': i, 'zona': zona[i], 'p': nn / N_MC} for i, nn in uno.items()], key=lambda d: -d['p']),
                'prob_ubicacion_1_por_zona': dict(sorted(por_zona.items(), key=lambda kv: -kv[1])),
                'prob_entre_3': sorted([{'id': i, 'zona': zona[i], 'p': nn / N_MC} for i, nn in tres.items()], key=lambda d: -d['p'])[:8],
                'base_es_1': uno.get(b1['id'], 0) / N_MC,
                'cubre_1_p05_p50_p95': np.percentile(cubre, [5, 50, 95]).round(0).tolist(),
                'cuota_1_p05_p50_p95': np.percentile(cuota, [5, 50, 95]).round(5).tolist()}
    monte = {'semilla': SEMILLA, 'demanda': monte_carlo({'radio'}), 'todo': monte_carlo(set())}

    # 3) Validación indirecta: teselas con agencia frente a teselas al azar
    tes = base['teselas']; xy = np.array([[t['x'], t['y']] for t in tes]); fact = np.array([t['fact'] for t in tes]); pop = np.array([t['pop'] for t in tes])
    con = set()
    for a in base['agencias']:
        d = np.hypot(xy[:, 0] - a['x'], xy[:, 1] - a['y'])
        if d.min() <= 450:
            con.add(int(d.argmin()))
    con = np.array(sorted(con)); n = len(con)
    obs = fact[con].mean(); obs_hab = (fact[con] / pop[con]).mean()
    perm = np.array([fact[rng.choice(len(tes), n, replace=False)].mean() for _ in range(10000)])
    pw = pop / pop.sum()     # al azar pero donde vive la gente: controla el efecto de la población
    perm_pop = np.array([(fact[s] / pop[s]).mean() for s in (rng.choice(len(tes), n, replace=False, p=pw) for _ in range(10000))])
    valid = {'teselas_con_agencia': n, 'teselas': len(tes), 'agencias': len(base['agencias']),
             'fact_media_con_agencia': round(float(obs)), 'fact_media_todas': round(float(fact.mean())),
             'p_valor_uniforme': float((np.sum(perm >= obs) + 1) / (len(perm) + 1)),
             'fact_por_hab_con_agencia': round(float(obs_hab), 1),
             'fact_por_hab_azar_por_poblacion_media': round(float(perm_pop.mean()), 1),
             'p_valor_por_poblacion': float((np.sum(perm_pop >= obs_hab) + 1) / (len(perm_pop) + 1)),
             'poblacion_total': int(pop.sum())}

    out = {'base': {k: base[k] for k in ('sitios', 'cuota', 'fact_ciudad')}, 'un_supuesto': filas, 'montecarlo': monte, 'validacion': valid}
    (RAIZ / 'analisis' / 'resultados.json').write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({'cambian_1': [f['etiqueta'] for f in filas if f['cambia_1']], 'cambian_top3': [f['etiqueta'] for f in filas if f['cambia_top3']],
                      'top5': [(f['etiqueta'], round(f['menos_pct'], 1), round(f['mas_pct'], 1)) for f in filas[:6]],
                      'montecarlo': {m: {k: monte[m][k] for k in ('prob_ubicacion_1_por_zona', 'base_es_1', 'cubre_1_p05_p50_p95', 'cuota_1_p05_p50_p95')} | {'entre3': monte[m]['prob_entre_3'][:6], 'uno': monte[m]['prob_ubicacion_1'][:6]} for m in ('demanda', 'todo')},
                      'validacion': valid}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
