"""Modelo de Huff de modelo.js: la demanda de cada tesela se reparte entera entre las agencias."""


def test_probabilidades_suman_uno(modelo_js):
    r = modelo_js("""
        cells.forEach(c => c.v = c.pop);
        const sh = huff(STORES());
        ({sumas: cells.map(c => c.p.reduce((a, b) => a + b, 0)),
          negativas: cells.some(c => c.p.some(p => p < 0)),
          total: sh.reduce((a, b) => a + b, 0),
          demanda: cells.reduce((a, c) => a + c.v, 0)})
    """)
    assert len(r['sumas']) > 100
    assert all(abs(s - 1) < 1e-9 for s in r['sumas'])
    assert not r['negativas']
    assert abs(r['total'] - r['demanda']) < 1e-6 * r['demanda']


def test_agencia_mas_cercana_capta_mas(modelo_js):
    """Con dos agencias iguales, cada tesela da más probabilidad a la que tiene más cerca."""
    r = modelo_js("""
        const dos = [{x: -3000, y: 0, A: 1}, {x: 3000, y: 0, A: 1}];
        cells.forEach(c => c.v = 1);
        huff(dos);
        cells.filter(c => Math.abs(c.x) > 500).map(c => [c.x, c.p[0], c.p[1]])
    """)
    assert r
    for x, p0, p1 in r:
        assert (p0 > p1) if x < 0 else (p1 > p0)
