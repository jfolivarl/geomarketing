"""Registro de la ejecución: mensajes, avisos, estado de cada fuente y resumen para GitHub Actions."""
AVISOS, FUENTES = [], []


def log(*a):
    print('·', *a, flush=True)


def aviso(txt):
    AVISOS.append(txt)
    print('! ' + txt, flush=True)


def fuente(nombre, estado, detalle=''):
    FUENTES.append({'nombre': nombre, 'estado': estado, 'detalle': detalle})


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
