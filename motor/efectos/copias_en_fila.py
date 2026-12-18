"""copias-en-fila: copias de la persona, cada vez más pequeñas y más apagadas, salen de detrás de ella hacia los lados y se quedan en fila hacia el fondo, como un desfile de clones (de la galería
que Kevin aprobó). Las copias se mueven igual que la persona (son recortes en vivo).

Cada copia sale de detrás de la persona, se desliza hasta su sitio y se queda un escalón más arriba y más pequeña que la anterior; la fila se reparte a los dos lados (`lado=ambos`) o a uno
(`izq`, `der`). `cantidad` es cuántas copias (2–6). Van por detrás de la persona de verdad, con el mismo recorte que usa el motor para poner cosas detrás.

    python efectos.py copias-en-fila mi-video.mp4 --desde 1 --hasta 5 --op cantidad=4 --op lado=ambos
"""
import math

import base as B
import numpy as np
from PIL import Image

NOMBRE = 'copias-en-fila'
DESCRIPCION = 'Copias de la persona, cada vez más pequeñas y apagadas, en fila hacia el fondo y por detrás de ella'
OPCIONES = {'cantidad': '4', 'lado': 'ambos'}
DURACION = 4.5

SALE = 0.3


def _recorte(c):
    """La persona recortada (RGBA) del cuadro de ahora y el centro de su recorte."""
    m = c.mascara
    ys, xs = np.where(m > 0.35)
    if len(xs) < 50:
        return None
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1
    rgb = (np.clip(c.img[y0:y1, x0:x1], 0, 1) * 255).astype(np.uint8)
    a = (np.clip(m[y0:y1, x0:x1], 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(np.dstack([rgb, a]), 'RGBA'), (x0 + x1) / 2, (y0 + y1) / 2, y1


def dibujar(c):
    r = _recorte(c)
    if r is None:
        return
    capa, cx, cy, abajo = r
    u = c.u
    esc = min(1.0, c.dur / 4.5)
    sale = B.suave(B.tramo(c.queda, 0, SALE))
    try:
        n = max(1, min(6, int(c.op.get('cantidad') or 4)))
    except ValueError:
        n = 4
    lado = str(c.op.get('lado') or 'ambos').lower()
    arr = np.asarray(capa, np.float32)
    # las copias (la última, primero, para que las de delante tapen a las de atrás)
    for i in range(n, 0, -1):
        prof = (i + 1) // 2 if lado == 'ambos' else i                   # la profundidad: en dos lados, dos copias por escalón
        signo = (-1 if i % 2 else 1) if lado == 'ambos' else (-1 if lado == 'izq' else 1)
        t0 = (0.2 + 0.32 * (i - 1)) * esc
        k = B.tramo(c.t, t0, t0 + 0.6 * esc)
        if k <= 0.002:
            continue
        s = 0.84 ** prof
        dx = signo * (0.30 + sum(0.13 * 0.85 ** (j - 1) for j in range(2, prof + 1))) * c.W          # cada escalón se separa un poco menos: la fila se va al fondo
        alto = capa.height * s
        y_fin = abajo - alto / 2 - 0.045 * c.H * prof                     # alineadas por abajo y cada vez más arriba (más lejos)
        x = cx + dx * B.sale(k)
        y = cy + (y_fin - cy) * B.sale(k)
        # más lejos = más apagadas y un poco azuladas
        t = 0.88 ** prof
        copia = arr.copy()
        copia[..., :3] = np.clip(copia[..., :3] * np.array((t * 0.92, t * 0.97, min(1.15, t * 1.06)), np.float32), 0, 255)
        im = Image.fromarray(copia.astype(np.uint8), 'RGBA')
        flota = math.sin(c.t * 2.0 + i) * 4 * u
        B.poner(c, im, x, y + flota, escala=s * (0.92 + 0.08 * B.sale(k)), alfa=B.tramo(c.t, t0, t0 + 0.25 * esc) * (0.95 - 0.05 * prof) * sale, detras=True)
