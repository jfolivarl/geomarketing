"""Getis-Ord Gi* de modelo.js en un caso sintético: un foco de valores altos en una rejilla uniforme."""


def test_detecta_foco(modelo_js):
    r = modelo_js("""
        const FX = -300, FY = 300;
        cells.forEach(c => c.v = Math.hypot(c.x - FX, c.y - FY) <= 900 ? 100 : 1);
        getisOrd();
        ({foco: cells.filter(c => Math.hypot(c.x - FX, c.y - FY) <= 400).map(c => c.gi),
          lejos: cells.filter(c => Math.hypot(c.x - FX, c.y - FY) >= 3000).map(c => c.gi)})
    """)
    assert r['foco'] and r['lejos']
    assert min(r['foco']) > 2.58            # punto caliente al 99 %
    assert all(abs(g) < 1.65 for g in r['lejos'])   # sin patrón significativo lejos del foco


def test_sin_patron_en_rejilla_uniforme(modelo_js):
    """Con todos los valores casi iguales no aparece ningún punto caliente al 95 %."""
    r = modelo_js("""
        cells.forEach((c, i) => c.v = 10 + (i % 2) * 0.001);
        getisOrd();
        cells.map(c => c.gi)
    """)
    assert max(r) < 1.96
