"""antes-y-despues: una raya vertical con un botón que recorre el cuadro de lado a lado: a un lado, la toma «tal cual» (apagada, con poco color y poco contraste) y al otro, la toma editada
(más contraste y más color); arriba, los rótulos «ANTES» y «DESPUÉS» (ficha 937 del Notion y de la galería que Kevin aprobó).

La raya empieza en el medio, va hacia la izquierda, cruza hasta la derecha y vuelve al centro, y los rótulos entran y salen con ella. `antes` y `despues` son los textos de los rótulos. El «antes»
se hace restando color y contraste al cuadro y el «después» sumándoselos, así que sirve con cualquier plano.

    python efectos.py antes-y-despues mi-video.mp4 --desde 1 --hasta 5 --op antes="TAL CUAL" --op despues="EDITADO"
"""
import math

import base as B
import numpy as np
from PIL import Image, ImageDraw

NOMBRE = 'antes-y-despues'
DESCRIPCION = 'Una raya que recorre el cuadro: a un lado la toma tal cual, al otro la editada, con sus rótulos'
OPCIONES = {'antes': 'ANTES', 'despues': 'DESPUÉS'}
DURACION = 4.0

SALE = 0.3


def _posicion(t, dur):
    """Dónde está la raya (0–1 del ancho): del centro a la izquierda, de ahí a la derecha y otra vez al centro."""
    if t < 0.35:
        return 0.5
    if t < 1.25:
        return 0.5 - 0.42 * B.suave(B.tramo(t, 0.35, 1.25))
    if t < 2.55:
        return 0.08 + 0.84 * B.suave(B.tramo(t, 1.25, 2.55))
    return 0.92 - 0.42 * B.suave(B.tramo(t, 2.55, 3.25))


def _preparar(c):
    u, op = c.u, c.op
    sb = max(2, round(4 * u))
    def pastilla(texto):
        t = B.texto(texto, 40 * u, 'extrabold', sombra=sb, color_sombra=(0, 0, 0, 120))
        p = B.caja(t.width + 40 * u, t.height + 4 * u, (t.height + 4 * u) / 2, (10, 12, 18, 215))
        p.alpha_composite(t, (int(20 * u), int(2 * u)))
        return B.con_sombra(p, 6 * u, 4 * u, 100)
    # el botón de la raya: un círculo blanco con dos flechitas
    d = int(78 * u)
    s = 3
    im = Image.new('RGBA', (d * s, d * s), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    dr.ellipse([2 * s, 2 * s, (d - 2) * s, (d - 2) * s], fill=(255, 255, 255, 255))
    for sg in (-1, 1):
        cx = d * s / 2 + sg * 14 * u * s
        dr.polygon([(cx + sg * 9 * u * s, d * s / 2), (cx - sg * 4 * u * s, d * s / 2 - 12 * u * s), (cx - sg * 4 * u * s, d * s / 2 + 12 * u * s)], fill=(30, 34, 50, 255))
    boton = B.con_sombra(im.resize((d, d), Image.LANCZOS), 8 * u, 4 * u, 130)
    return {'p1': pastilla(str(op.get('antes') or 'ANTES').upper()), 'p2': pastilla(str(op.get('despues') or 'DESPUÉS').upper()), 'boton': boton}


def dibujar(c):
    if 'ayd' not in c.estado:
        c.estado['ayd'] = _preparar(c)
    e, u = c.estado['ayd'], c.u
    esc = min(1.0, c.dur / 4.0)
    t = c.t / esc
    k = B.suave(B.tramo(c.t, 0, 0.3)) * B.suave(B.tramo(c.queda, 0, SALE))
    if k <= 0.003:
        return
    x = _posicion(t, c.dur) * c.W
    # a la izquierda de la raya, el «antes»; a la derecha, el «después»
    img = c.img
    gris = img.mean(axis=2, keepdims=True)
    antes = np.clip(((img * 0.52 + gris * 0.48) - 0.5) * 0.86 + 0.5, 0, 1) * 0.93
    desp = np.clip((img - 0.5) * 1.14 + 0.5, 0, 1)
    gd = desp.mean(axis=2, keepdims=True)
    desp = np.clip(gd + (desp - gd) * 1.28, 0, 1)
    xs = np.arange(c.W, dtype=np.float32)[None, :, None]
    izq = np.clip((x - xs) / 2.0 + 0.5, 0, 1)                      # 1 a la izquierda de la raya (con un borde de 2 px)
    nuevo = antes * izq + desp * (1 - izq)
    c.img[:] = img * (1 - k) + nuevo * k
    # la raya, el botón y los rótulos
    raya = B.caja(max(3, 5 * u), c.H, 2 * u, (255, 255, 255, 255))
    B.poner(c, B.con_sombra(raya, 4 * u, 0, 120), x, c.H / 2, alfa=k)
    B.poner(c, e['boton'], x, c.H * 0.56, alfa=k)
    y_p = 350 * u
    kp = B.suave(B.tramo(c.t, 0.1, 0.5))
    B.poner(c, e['p1'], 70 * u + e['p1'].width / 2, y_p, alfa=kp * k * (1.0 if x > 70 * u + e['p1'].width else 0.35))
    B.poner(c, e['p2'], c.W - 70 * u - e['p2'].width / 2, y_p, alfa=kp * k * (1.0 if x < c.W - 70 * u - e['p2'].width else 0.35))
