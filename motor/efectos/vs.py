"""vs: dos apps cara a cara. La pantalla se parte en diagonal detrás de ti (un lado frío, el otro cálido, con una línea de
luz entre los dos), un icono a cada lado de tu cabeza y «VS» en 3D encima; al final gana uno.

Cómo se ve:
  - detrás de ti (tu silueta queda delante, con el color de verdad de tu borde: sin halos de la pared), el fondo se oscurece
    un poco y se parte en diagonal: la mitad izquierda, fría (azul); la derecha, cálida (amarilla). La línea de luz se dibuja
    de arriba abajo con una cabeza brillante;
  - los dos iconos (fichas en 3D, como las de apps-orbita) entran cada uno por su lado girando en 3D, con una estela de su
    color y un poco de desenfoque de movimiento; frenan suave, aterrizan con una onda y se quedan girados hacia el centro,
    flotando despacio, cada uno con un aura de su color. Van detrás de ti (si pasas la mano, pasa por delante), a la altura de
    la cabeza y sin tocarla: su tamaño sale del hueco que deja tu silueta;
  - «VS» cae desde arriba con un golpe de luz (un destello cálido y chispas) y se queda encima de tu cabeza, en 3D: blanco con
    el borde oscuro y el canto amarillo, como la cifra del dinero, con un reflejo que lo cruza. Encima de cada icono, su
    nombre, también en 3D;
  - en `momento` gana uno (`gana`): el que pierde tiembla y se apaga a gris; el que gana crece con brillo y chispas, su mitad
    de la pantalla se ilumina y la línea se corre un poco hacia el otro lado (le quita sitio);
  - al final, todo se va con un fundido.

Todo lo que se lee va dentro de la zona segura de Instagram (x de 60 a 1020, y de 236 a 1590, a 1080 de ancho).

    .venv/bin/python efectos.py vs tu_video.mp4 --desde 4.4 --hasta 7.7 --op logos=mis-logos
    .venv/bin/python efectos.py vs tu_video.mp4 --desde 4.4 --hasta 7.7 --op logos=mis-logos --op izquierda=CapCut
        --op derecha=Claude --op gana=derecha
"""
import math

import cv2
import numpy as np
from PIL import Image, ImageDraw

import base as B
from efectos import apps_orbita as A
from efectos import top_10 as T

NOMBRE = 'vs'
DESCRIPCION = ('Dos apps cara a cara: la pantalla se parte en diagonal detrás de ti, cada icono entra girando por su lado, '
               '«VS» cae encima de tu cabeza con un golpe de luz y al final gana uno')
OPCIONES = {
    'izquierda': 'CapCut',     # la app de la izquierda
    'derecha': 'Claude',       # la app de la derecha
    'gana': 'derecha',         # quién gana al final: derecha, izquierda o ninguno
    'momento': '',             # cuándo gana (segundos desde que empieza); vacío: al 60 %
    'logos': '',               # la carpeta con un logo por app (capcut.png, claude.jpg…); sin logo, la inicial
    'nombres': 'si',           # el nombre de cada app encima de su icono (no: sin nombres)
    'color': '#FFC21A',        # la línea de luz, el brillo del «VS» y las chispas
}
DURACION = 3.3

TECHO, SUELO, MARGEN = 236.0, 1590.0, 60.0
SALE = 0.35                    # el fundido del final
GIRO_FINAL = 24.0              # grados: cada icono se queda girado hacia el centro
FRIO = np.array([10, 24, 60], np.float32) / 255.0
CALIDO = np.array([255, 176, 30], np.float32) / 255.0


# ── Números y colores ───────────────────────────────────────────────────────────────────────────────────────────────
def _num(v, defecto):
    try:
        return float(str(v).strip().replace(',', '.'))
    except (TypeError, ValueError):
        return float(defecto)


def _hex(col):
    return np.array(col[:3], np.float32) / 255.0


def _suave_luz(b, s):
    """La mezcla «luz suave» (soft-light) de la base b con el color s (los dos de 0 a 1)."""
    d = np.where(b <= 0.25, ((16 * b - 12) * b + 4) * b, np.sqrt(np.maximum(b, 0)))
    return np.where(s <= 0.5, b - (1 - 2 * s) * b * (1 - b), b + (2 * s - 1) * (d - b))


# ── El texto en 3D (como la cifra del dinero) ──────────────────────────────────────────────────────────────────────
def _texto3d(texto, tam, borde_col, canto_col, cara_grad, halo_col, hondo_k=0.065, borde_k=0.042):
    """El texto en capas: (el brillo de detrás, el cuerpo en RGBA uint8, la máscara de su cara para el reflejo). El cuerpo:
    su sombra, el canto (la letra con su borde repetida hacia abajo), el borde, la cara con su degradado y un brillo arriba."""
    f = B.fuente('extrabold', tam)
    mayus = -f.getbbox('H', anchor='ls')[1]
    ancho = f.getlength(texto)
    pad = int(0.62 * tam)
    W, H = int(math.ceil(ancho)) + 2 * pad, int(math.ceil(mayus + 0.3 * tam)) + 2 * pad
    cara = Image.new('L', (W, H), 0)
    ImageDraw.Draw(cara).text((pad, pad + mayus + 0.04 * tam), texto, font=f, fill=255, anchor='ls')
    a = np.asarray(cara, np.float32) / 255.0
    rb = max(2, int(round(borde_k * tam)))
    borde = cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * rb + 1, 2 * rb + 1)))
    hondo = max(3, int(round(hondo_k * tam)))
    canto = borde.copy()
    for k in range(1, hondo + 1):
        canto[k:] = np.maximum(canto[k:], borde[:-k])
    sombra = cv2.GaussianBlur(np.roll(canto, int(0.07 * tam), axis=0), (0, 0), 0.07 * tam)
    gordo = cv2.dilate(canto, np.ones((5, 5), np.uint8))
    brillo = 1.4 * cv2.GaussianBlur(gordo, (0, 0), 0.12 * tam) + 0.6 * cv2.GaussianBlur(gordo, (0, 0), 0.35 * tam)
    ys = np.where(a.max(1) > 0.5)[0]
    y0, y1 = (int(ys[0]), int(ys[-1])) if len(ys) else (0, H - 1)
    t = np.clip((np.arange(H, dtype=np.float32) - y0) / max(1, y1 - y0), 0, 1)[:, None, None]
    pos = [p for p, _ in cara_grad]
    grad = np.stack([np.interp(t[..., 0], pos, [col[i] / 255.0 for _, col in cara_grad]) for i in range(3)], -1)
    luz = np.clip(1.0 - t / 0.4, 0, 1) * 0.18
    cuerpo = np.zeros((H, W, 4), np.float32)

    def encima(rgb, alfa):
        al = alfa[..., None]
        cuerpo[..., :3] = cuerpo[..., :3] * (1 - al) + rgb * al
        cuerpo[..., 3:4] = cuerpo[..., 3:4] * (1 - al) + al

    encima(np.zeros(3, np.float32), np.clip(sombra * 0.5, 0, 1))
    encima(_hex(canto_col), canto)
    encima(_hex(borde_col), borde)
    encima(np.clip(grad + luz, 0, 1), a)
    halo = np.zeros((H, W, 4), np.float32)
    halo[..., :3] = _hex(halo_col)
    halo[..., 3] = np.clip(brillo, 0, 1)
    halo = Image.fromarray((np.clip(halo, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')
    return halo, (np.clip(cuerpo, 0, 1) * 255 + 0.5).astype(np.uint8), a


def _con_reflejo(cuerpo, cara, k):
    """El cuerpo del texto con un reflejo blanco que lo cruza en diagonal (k de 0 a 1)."""
    H, W = cuerpo.shape[:2]
    xx = np.arange(W, dtype=np.float32)[None, :]
    yy = np.arange(H, dtype=np.float32)[:, None]
    pos = -0.2 * W + 1.4 * W * B.suave(k)
    banda = np.exp(-((xx + 0.45 * yy - pos) / (0.07 * W)) ** 2) * cara * 0.75
    arr = cuerpo.astype(np.float32)
    arr[..., :3] += (255 - arr[..., :3]) * banda[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA')


# ── Las fichas ──────────────────────────────────────────────────────────────────────────────────────────────────────
def _dorso(lado, color, u):
    """La parte de atrás de una ficha (se ve cuando da la vuelta al entrar): su color, con brillo y su canto."""
    n = max(8, int(round(lado)))
    r = 0.225 * n
    canto = max(3, int(round(0.065 * n)))
    claro = tuple(int(min(255, v * 1.25 + 20)) for v in color)
    forma = B.caja(n, n, r, (255, 255, 255, 255)).split()[3]
    cara = T._relleno(n, n, [(0.0, claro), (1.0, tuple(int(v) for v in color))], forma)
    cara.alpha_composite(T._luz_arriba(forma, 0.3, 0.45))
    capa = Image.new('RGBA', (n, n + 2 * canto), (0, 0, 0, 0))
    capa.alpha_composite(B.caja(n, n, r, tuple(int(v * 0.55) for v in color) + (255,)), (0, 2 * canto))
    capa.alpha_composite(cara, (0, canto))
    return A.O._premultiplicada(B.con_sombra(capa, 0.11 * n, 0.08 * n, 110))


def _aura(capa, color, u):
    """El aura de un icono: su forma, desenfocada, de su color (una luz que se suma)."""
    a = capa[..., 3]
    pad = int(math.ceil(60 * u))
    a = np.pad(a, pad)
    a = cv2.GaussianBlur(cv2.dilate(a, np.ones((7, 7), np.uint8)), (0, 0), 26 * u)
    return np.clip(a * 1.1, 0, 1)[..., None] * color[None, None, :]


def _esquinas_3d(w, h, esc, ry, rx, rz):
    """Las cuatro esquinas de una capa de w × h girada en 3D (ry sobre su eje vertical, rx sobre el horizontal, rz en el
    plano; en grados) y vista en perspectiva, desde su centro."""
    f = 2.8 * max(w, h) * esc
    a, b, g = math.radians(ry), math.radians(rx), math.radians(rz)
    out = []
    for px, py in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
        x, y, z = px * esc, py * esc, 0.0
        x, z = x * math.cos(a), x * math.sin(a)                       # sobre su eje vertical
        y, z = y * math.cos(b) - z * math.sin(b), y * math.sin(b) + z * math.cos(b)
        x, y = x * math.cos(g) - y * math.sin(g), x * math.sin(g) + y * math.cos(g)
        k = f / (f + z)
        out.append((x * k, y * k))
    return out


def _poner_3d(dest, capas, cx, cy, ox, oy, alfa, brillo=1.0, gris=0.0):
    """Pone en `dest` (un trozo del cuadro, RGB, o un lienzo premultiplicado RGBA; su esquina en ox, oy) la mezcla de una o
    varias muestras [(capa, esc, ry, rx, rz, dx, dy, peso)] en perspectiva (varias: el desenfoque de movimiento)."""
    Hd, Wd = dest.shape[:2]
    puestas = []
    x0 = y0 = math.inf
    x1 = y1 = -math.inf
    for capa, esc, ry, rx, rz, dx, dy, peso in capas:
        h, w = capa.shape[:2]
        q = [(cx + dx + px - ox, cy + dy + py - oy) for px, py in _esquinas_3d(w, h, esc, ry, rx, rz)]
        puestas.append((capa, q, peso))
        xs, ys = [p[0] for p in q], [p[1] for p in q]
        x0, x1, y0, y1 = min(x0, min(xs)), max(x1, max(xs)), min(y0, min(ys)), max(y1, max(ys))
    X0, Y0 = max(0, int(math.floor(x0)) - 2), max(0, int(math.floor(y0)) - 2)
    X1, Y1 = min(Wd, int(math.ceil(x1)) + 2), min(Hd, int(math.ceil(y1)) + 2)
    if X1 <= X0 or Y1 <= Y0 or alfa <= 0.003:
        return
    suma = None
    for capa, q, peso in puestas:
        h, w = capa.shape[:2]
        src = np.float32([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]])
        dst = np.float32([[px - X0, py - Y0] for px, py in q])
        M = cv2.getPerspectiveTransform(src, dst)
        hecha = cv2.warpPerspective(capa, M, (X1 - X0, Y1 - Y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                                    borderValue=(0, 0, 0, 0))
        hecha *= np.float32(peso)
        suma = hecha if suma is None else cv2.add(suma, hecha)
    if gris > 0:
        lum = suma[..., 0] * 0.299 + suma[..., 1] * 0.587 + suma[..., 2] * 0.114
        suma[..., :3] += (lum[..., None] - suma[..., :3]) * np.float32(gris)
    A._encima(dest[Y0:Y1, X0:X1], suma, alfa, brillo)


def _luz_en(img, luz, cx, cy, esc, fuerza):
    """Suma una luz (alto × ancho × 3, de 0 a 1) centrada en (cx, cy), escalada, como una pantalla (no se pasa de blanco)."""
    if fuerza <= 0.003:
        return
    h, w = luz.shape[:2]
    M = np.array([[esc, 0, cx - esc * (w - 1) / 2], [0, esc, cy - esc * (h - 1) / 2]], np.float64)
    bw, bh = w * esc, h * esc
    X0, Y0 = max(0, int(cx - bw / 2) - 2), max(0, int(cy - bh / 2) - 2)
    X1, Y1 = min(img.shape[1], int(cx + bw / 2) + 2), min(img.shape[0], int(cy + bh / 2) + 2)
    if X1 <= X0 or Y1 <= Y0:
        return
    M[0, 2] -= X0
    M[1, 2] -= Y0
    hecha = cv2.warpAffine(luz, M, (X1 - X0, Y1 - Y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    zona = img[Y0:Y1, X0:X1]
    zona += hecha * np.float32(fuerza) * (1.0 - zona)


# ── Preparar ────────────────────────────────────────────────────────────────────────────────────────────────────────
def _hueco(m, y0, y1):
    """El hueco libre a cada lado de la persona entre las filas y0 e y1: (hasta dónde llega por la izquierda, desde dónde por
    la derecha)."""
    fil = m[max(0, int(y0)):min(m.shape[0], int(y1))] > 0.3
    cols = np.where(fil.any(0))[0]
    if not len(cols):
        return m.shape[1] / 2, m.shape[1] / 2
    return float(cols[0]), float(cols[-1])


def _preparar(c):
    u, op = c.u, c.op
    W, H = c.W, c.H
    cx, cy, fw = (float(v) for v in c.cara)
    m = c.mascara
    filas = np.where((m > 0.5).any(1))[0]
    cabeza = float(filas[0]) if len(filas) else cy - 1.2 * fw
    # los iconos: a la altura de la cabeza, lo más grandes que quepan entre el borde de la zona segura y su silueta
    opciones = []
    for iy in np.arange(cabeza + 60 * u, min(cy, SUELO * u - 200 * u), 10 * u):
        for L in np.arange(300 * u, 110 * u, -10 * u):
            izq, der = _hueco(m, iy - L / 2 - 20 * u, iy + L / 2 + 20 * u)
            libre_i = izq - 28 * u - MARGEN * u
            libre_d = (W - MARGEN * u) - (der + 28 * u)
            if L * 1.06 <= libre_i and L * 1.06 <= libre_d and iy - L / 2 - 90 * u >= TECHO * u:
                opciones.append((iy, L, izq, der))
                break
    mejor = None
    if opciones:                                   # lo más abajo (más cerca de la cara) con un 90 % del tamaño más grande
        L_max = max(o[1] for o in opciones)
        mejor = max((o for o in opciones if o[1] >= 0.9 * L_max), key=lambda o: o[0])
    if mejor is None:
        iy, L = cabeza + 160 * u, 150 * u
        izq, der = cx - 0.75 * fw, cx + 0.75 * fw
        print('  Aviso (vs): no hay sitio a los lados de tu cabeza: los iconos pueden pisarte.')
    else:
        iy, L, izq, der = mejor
        L = min(L, 260 * u)
    xi = max(MARGEN * u + 0.53 * L, min(izq - 28 * u - 0.53 * L, MARGEN * u + 0.53 * L + 40 * u))
    xd = min(W - MARGEN * u - 0.53 * L, max(der + 28 * u + 0.53 * L, W - MARGEN * u - 0.53 * L - 40 * u))
    logos = T._logos(op.get('logos'))
    lados = []
    for nombre, x, signo in ((str(op.get('izquierda') or 'CapCut').strip(), xi, -1),
                             (str(op.get('derecha') or 'Claude').strip(), xd, 1)):
        img = logos.get(T._normal(nombre))
        cara = A._cara_logo(img, nombre, 64)
        color = np.asarray(cara.convert('RGB'), np.float32).reshape(-1, 3).mean(0)
        color = np.clip(color * 255.0 / max(1.0, float(color.max())), 0, 255)          # su color, a tope
        ficha = A._ficha(img, nombre, L, u)
        canto = A._color_canto(cara)
        lados.append({'nombre': nombre, 'x': x, 'y': iy, 'signo': signo, 'ficha': ficha,
                      'dorso': _dorso(L, tuple(int(v) for v in np.clip(color * 0.8, 0, 255)), u),
                      'aura': _aura(ficha, color / 255.0, u), 'color': color / 255.0, 'canto': canto})
    gana = str(op.get('gana') or 'derecha').strip().lower()
    g = 1 if gana.startswith('der') else (0 if gana.startswith('izq') else -1)
    momento = str(op.get('momento') or '').strip()
    t_gana = _num(momento, 0.6 * c.dur) if momento else 0.6 * c.dur
    t_gana = min(max(1.4, t_gana), max(1.4, c.dur - 1.0))
    col = B.color(op.get('color') or OPCIONES['color'])
    # «VS»: encima de la cabeza, entre la cabecera de Instagram y la gorra
    hueco_vs = (cabeza - 30 * u) - TECHO * u
    tam_vs = max(110 * u, min(232 * u, hueco_vs / 0.92))
    vs = _texto3d('VS', tam_vs, (18, 18, 23), (227, 158, 0), [(0.0, (255, 255, 255)), (0.6, (255, 255, 255)),
                                                              (1.0, (255, 240, 196))], col)
    # el centro de lo que se ve de las letras queda 0,12 de su tamaño por encima del centro de la capa
    y_vs = 0.5 * (TECHO * u + cabeza - 30 * u) + 0.12 * tam_vs
    # los nombres, encima de cada icono (lo que quepa dentro de la zona segura)
    rotulos = []
    if str(op.get('nombres') or 'si').strip().lower() not in ('no', 'n', '0', 'false'):
        for lado in lados:
            texto = lado['nombre'].upper()
            ancho_max = 2 * min(lado['x'] - MARGEN * u, W - MARGEN * u - lado['x']) - 16 * u
            tam = min(46 * u, 44 * u * ancho_max / max(1.0, B.fuente('extrabold', 44 * u).getlength(texto) * 1.08))
            canto_col = (43, 53, 80) if lado['signo'] < 0 else (227, 158, 0)
            r = _texto3d(texto, tam, (18, 18, 23), canto_col, [(0.0, (255, 255, 255)), (1.0, (255, 255, 255))], col,
                         hondo_k=0.12, borde_k=0.05)
            rotulos.append((r, tam))
    # la línea de luz en diagonal (como en la maqueta: arriba un poco a la derecha, abajo un poco a la izquierda),
    # corrida para que pase por detrás de la cabeza
    xa, xb = 0.555 * W, 0.435 * W
    dx = cx - (xa + (xb - xa) * cy / H)
    xa, xb = xa + 0.5 * dx, xb + 0.5 * dx
    ang = math.atan2(xb - xa, H)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dist = (xx - (xa + (xb - xa) * yy / H)) * math.cos(ang)         # con signo: < 0, la mitad izquierda
    vert = yy / H
    chispa = T._chispa(34 * u)
    # el golpe de luz del «VS»
    R = int(round(520 * u))
    gy, gx = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
    golpe = (np.clip(1 - np.sqrt(gx * gx + gy * gy) / R, 0, 1) ** 2.0)[..., None] * _hex(col)
    return {'W': W, 'lados': lados, 'L': L, 'gana': g, 't_gana': t_gana, 'col': _hex(col), 'vs': vs, 'tam_vs': tam_vs,
            'y_vs': y_vs, 'rotulos': rotulos, 'dist': dist, 'vert': vert, 'ang': ang, 'xa': xa, 'xb': xb,
            'chispa': chispa, 'golpe': golpe.astype(np.float32), 'cabeza': cabeza}


# ── Cada cuadro ─────────────────────────────────────────────────────────────────────────────────────────────────────
def _fondo(c, e, t, fuera, k_gana):
    """El fondo nuevo (lo que queda detrás de la persona): oscurecido, partido en dos (frío y cálido), con la línea de luz.
    Devuelve el fondo y el reparto de la mitad derecha (0 izquierda, 1 derecha), sin la persona."""
    u = c.u
    k = B.suave(B.tramo(t, 0.0, 0.45)) * fuera
    g = e['gana']
    corre = (24 if g == 1 else -24 if g == 0 else 0) * u * B.suave(k_gana)       # la línea se corre hacia el que pierde
    d = e['dist'] - np.float32(corre * math.cos(e['ang']))
    lado = np.clip(0.5 + d / (3.0 * u), 0, 1)[..., None]                       # 1 = la mitad derecha
    vert = e['vert'][..., None]
    img = c.img
    # oscurecer y quitar un poco de color (en las dos mitades); el que gana, menos oscuro; el que pierde, más
    oscuro = 0.28 * k
    gris = 0.10 * k
    if g >= 0 and k_gana > 0:
        gan = lado if g == 1 else (1 - lado)
        oscuro = oscuro + k_gana * k * (0.18 * (1 - gan) - 0.16 * gan)
        gris = gris + k_gana * k * 0.45 * (1 - gan)
    lum = (img[..., 0:1] * 0.299 + img[..., 1:2] * 0.587 + img[..., 2:3] * 0.114)
    fondo = img + (lum - img) * gris
    fondo = fondo * (1 - oscuro)
    # la mitad izquierda, fría (un velo azul oscuro); la derecha, cálida (luz suave amarilla)
    a_frio = (0.42 - 0.12 * vert) * k * (1 - lado)
    fondo = fondo + (FRIO - fondo) * a_frio
    a_cal = (0.55 - 0.30 * vert) * k * lado
    if g >= 0 and k_gana > 0:                                                  # la mitad que gana se ilumina
        gan = lado if g == 1 else (1 - lado)
        a_cal = a_cal + 0.35 * k_gana * k * lado * (gan > 0)
        a_frio = a_frio * (1 - 0.6 * k_gana * (gan if g == 0 else 0))
    fondo = fondo + (_suave_luz(np.clip(fondo, 0, 1), CALIDO) - fondo) * a_cal
    if g == 0 and k_gana > 0:                                                  # si gana la izquierda: su mitad, más clara
        fondo = fondo + (1 - lado) * 0.12 * k_gana * k * (1 - fondo)
    # la línea de luz: se dibuja de arriba abajo, con una cabeza brillante
    baja = B.sale(B.tramo(t, 0.05, 0.5))
    if baja > 0:
        y_cab = baja * c.H
        hasta = np.clip((y_cab - e['vert'] * c.H) / (40 * u) + 1, 0, 1)[..., None]
        ad = np.abs(d)[..., None]
        nucleo = np.clip(1.0 - (ad - 2.0 * u) / (1.6 * u), 0, 1)
        brillo = np.exp(-(ad / (9 * u)) ** 2) * 0.55 + np.exp(-(ad / (26 * u)) ** 2) * 0.35
        luz = (nucleo * np.array([1.0, 0.95, 0.77], np.float32) + brillo * e['col']) * hasta * fuera
        if baja < 1:                                                            # la cabeza que baja, más brillante
            dy = (e['vert'] * c.H - y_cab)[..., None]
            cabeza = np.exp(-(dy / (40 * u)) ** 2) * np.exp(-(ad / (18 * u)) ** 2) * 1.2
            luz = luz + cabeza * e['col']
        fondo = fondo + np.clip(luz, 0, 1) * (1 - fondo)
    return fondo


def dibujar(c):
    if 'vs' not in c.estado:
        c.estado['vs'] = _preparar(c)
    e = c.estado['vs']
    u, t = c.u, c.t
    fuera = B.suave(B.tramo(c.queda, 0, SALE))
    t_gana = e['t_gana']
    k_gana = B.suave(B.tramo(t, t_gana, t_gana + 0.5)) if e['gana'] >= 0 else 0.0
    m = c.mascara
    m3 = m[..., None]

    # 1) lo de detrás de la persona: el fondo partido con la línea; encima, las luces (auras y estelas) y los iconos. Las
    #    luces y los iconos van en sus capas, para ponerlos igual sobre el fondo de verdad del borde (paso 2)
    fondo = _fondo(c, e, t, fuera, k_gana)
    luz = np.zeros_like(c.img)
    lienzo = np.zeros((c.H, c.W, 4), np.float32)
    _iconos(c, e, t, fuera, k_gana, luz, lienzo)

    def con_todo(f):
        f += luz * (1.0 - f)                                   # las luces, como una pantalla
        A._encima(f, lienzo)
        return f

    fondo = con_todo(fondo)
    nuevo = fondo * (1.0 - m3) + c.img * m3                    # la persona delante

    # 2) su borde: con su color de verdad, y el fondo nuevo hecho sobre el fondo de verdad (sin el filo de la pared)
    borde = (m > 0.004) & (m < 0.996)
    if borde.any():
        filas, cols = np.flatnonzero(borde.any(axis=1)), np.flatnonzero(borde.any(axis=0))
        aire = int(math.ceil(64 * u))
        X0, X1 = max(0, int(cols[0]) - aire), min(c.W, int(cols[-1]) + 1 + aire)
        Y0, Y1 = max(0, int(filas[0]) - aire), min(c.H, int(filas[-1]) + 1 + aire)
        F, Bf = B.color_persona(c.img[Y0:Y1, X0:X1].copy(), m[Y0:Y1, X0:X1], u)
        fondo_b = _fondo_trozo(Bf, c, e, t, fuera, k_gana, Y0, Y1, X0, X1)
        fondo_b += luz[Y0:Y1, X0:X1] * (1.0 - fondo_b)
        A._encima(fondo_b, lienzo[Y0:Y1, X0:X1])
        # cuánto es persona cada píxel del borde, medido por su color (entre el de la persona y el de la pared): queda tan
        # nítido como en el vídeo (el recorte es más suave que el borde de verdad y, sobre el fondo nuevo, se vería un filo
        # borroso). Donde la persona y la pared son de colores parecidos no se puede medir bien: ahí manda el recorte
        img_b = c.img[Y0:Y1, X0:X1]
        dif = F - Bf
        den = (dif * dif).sum(-1, keepdims=True)
        a_col = np.clip(((img_b - Bf) * dif).sum(-1, keepdims=True) / (den + 1e-4), 0, 1)
        fiable = np.clip(np.sqrt(den) / 0.25, 0, 1)
        mm = fiable * a_col + (1.0 - fiable) * m3[Y0:Y1, X0:X1]
        eb = borde[Y0:Y1, X0:X1]
        trozo = nuevo[Y0:Y1, X0:X1]
        trozo[eb] = (fondo_b * (1.0 - mm) + F * mm)[eb]
    c.img[...] = nuevo

    # 3) delante: los nombres, el «VS» con su golpe de luz y las chispas
    _delante(c, e, t, fuera, k_gana)


def _fondo_trozo(img, c, e, t, fuera, k_gana, Y0, Y1, X0, X1):
    """El fondo nuevo de un trozo del cuadro, hecho sobre `img` (el fondo de verdad del borde de la persona)."""
    class Trozo:
        pass
    sub = Trozo()
    sub.img = img
    sub.H, sub.W, sub.u = c.H, c.W, c.u
    e2 = dict(e, dist=e['dist'][Y0:Y1, X0:X1], vert=e['vert'][Y0:Y1, X0:X1])
    return _fondo(sub, e2, t, fuera, k_gana)


def _estado_icono(e, lado, t, k_gana, u):
    """Dónde está y cómo va un icono en el momento t: (x, y, escala, giro y, giro x, giro z, alfa, brillo, gris, velocidad)."""
    j = 0 if lado['signo'] < 0 else 1
    t0 = 0.15 + 0.1 * j
    dura = 0.7
    p = B.tramo(t, t0, t0 + dura)
    s = B.sale(p)                                                  # frena suave al llegar
    x_fin = lado['x']
    x_ini = (-0.7 * e['L']) if lado['signo'] < 0 else (e['W'] + 0.7 * e['L'])
    x = B.mezclar(x_ini, x_fin, s)
    y = lado['y'] + 40 * u * (1 - s) * math.sin(math.pi * p)        # un arco suave
    ry = -lado['signo'] * (GIRO_FINAL + 540 * (1 - s))             # da vuelta y media y se queda mirando al centro
    esc = 0.7 + 0.3 * s
    # al llegar, un pequeño apretón (se aplasta y vuelve)
    kl = B.tramo(t, t0 + dura - 0.05, t0 + dura + 0.4)
    if 0 < kl < 1:
        esc *= 1 + 0.06 * math.sin(math.pi * kl) * (1 - kl)
    # flota despacio
    flota = B.suave(B.tramo(t, t0 + dura, t0 + dura + 0.5))
    y += flota * 7 * u * math.sin(2 * math.pi * 0.55 * t + j * 1.7)
    rz = flota * 1.6 * math.sin(2 * math.pi * 0.42 * t + j * 2.3) + lado['signo'] * 4.0 * s
    ry += flota * 4.0 * math.sin(2 * math.pi * 0.35 * t + j)
    rx = 6.0
    alfa = min(1.0, p * 4)
    brillo, gris = 1.0, 0.0
    vel = abs(x - B.mezclar(x_ini, x_fin, B.sale(B.tramo(t - 1 / 30, t0, t0 + dura))))
    if e['gana'] >= 0 and k_gana > 0:
        gana = (j == e['gana'])
        if gana:                                                   # crece con brillo
            kc = B.tramo(t, e['t_gana'], e['t_gana'] + 0.55)
            esc *= 1 + 0.16 * B.rebote(kc, 1.2)
            ry = B.mezclar(ry, ry * 0.4, B.suave(kc))
        else:                                                      # tiembla y se apaga a gris
            kt = B.tramo(t, e['t_gana'], e['t_gana'] + 0.4)
            if 0 < kt < 1:
                x += 9 * u * math.sin(2 * math.pi * 13 * (t - e['t_gana'])) * (1 - kt)
                rz += 3.0 * math.sin(2 * math.pi * 11 * (t - e['t_gana'])) * (1 - kt)
            kg = B.suave(B.tramo(t, e['t_gana'] + 0.15, e['t_gana'] + 0.65))
            gris = 0.9 * kg
            brillo = 1 - 0.45 * kg
            esc *= 1 - 0.1 * kg
            y += 10 * u * kg
    return x, y, esc, ry, rx, rz, alfa, brillo, gris, vel, p


def _iconos(c, e, t, fuera, k_gana, luz, lienzo):
    u = c.u
    for j, lado in enumerate(e['lados']):
        x, y, esc, ry, rx, rz, alfa, brillo, gris, vel, p = _estado_icono(e, lado, t, k_gana, u)
        alfa *= fuera
        if alfa <= 0.003:
            continue
        # la estela: una luz de su color que se estira detrás mientras viene rápido
        if 0 < p < 1 and vel > 2 * u:
            largo = min(420 * u, vel * 9)
            for k in range(6):
                f = (k + 1) / 6
                _luz_en(luz, lado['aura'], x - lado['signo'] * largo * f * 0.85, y, 0.75 * esc * (1 - 0.35 * f),
                        0.28 * (1 - f) * alfa * min(1.0, vel / (25 * u)))
        # el aura: su luz suave detrás (late despacio); la del que gana, más fuerte; la del que pierde, se apaga
        late = 0.85 + 0.15 * math.sin(2 * math.pi * 0.6 * t + j)
        fuerza = 0.58 * late * B.tramo(p, 0.6, 1.0)
        if e['gana'] >= 0 and k_gana > 0:
            fuerza *= (1 + 0.9 * k_gana) if j == e['gana'] else (1 - k_gana)
        _luz_en(luz, lado['aura'], x, y, esc, fuerza * fuera)
        # el icono (de frente o de espaldas según cómo gira), con desenfoque de movimiento si va rápido
        n = 1 if vel < 6 * u else int(min(7, 2 + vel / (10 * u)))
        muestras = []
        for i in range(n):
            dt = (i / max(1, n - 1) - 0.5) * (1 / 30) * 0.6 if n > 1 else 0.0
            if dt:
                xs, ys, es, rys, rxs, rzs = _estado_icono(e, lado, t + dt, k_gana, u)[:6]
            else:
                xs, ys, es, rys, rxs, rzs = x, y, esc, ry, rx, rz
            cs = lado['ficha'] if math.cos(math.radians(rys)) >= 0 else lado['dorso']
            muestras.append((cs, es, rys, rxs, rzs, xs - x, ys - y, 1.0 / n))
        _poner_3d(lienzo, muestras, x, y, 0, 0, alfa, brillo, gris)
        # la onda al aterrizar
        kw = B.tramo(t, 0.15 + 0.1 * j + 0.65, 0.15 + 0.1 * j + 1.2)
        if 0 < kw < 1:
            lado_px = e['L'] * esc
            aro = B.caja(lado_px, lado_px, 0.225 * lado_px, (0, 0, 0, 0),
                         borde=tuple(int(v * 255) for v in np.clip(lado['color'] * 0.6 + 0.4, 0, 1)) + (255,),
                         grosor=max(1.5, 3.5 * u))
            capa_aro = A.O._premultiplicada(aro)
            _poner_3d(lienzo, [(capa_aro, 1 + 0.45 * B.sale(kw), 0.0, 0.0, rz, 0, 0, 1.0)], x, y, 0, 0,
                      (1 - kw) * 0.75 * fuera)
        lado['_sitio'] = (x, y, esc)


def _delante(c, e, t, fuera, k_gana):
    u = c.u
    # los nombres, encima de cada icono: entran cuando el icono ha llegado
    for j, (lado, (rot, tam)) in enumerate(zip(e['lados'], e['rotulos'])):
        x, y, esc = lado.get('_sitio', (lado['x'], lado['y'], 1.0))
        kr = B.tramo(t, 0.95 + 0.1 * j, 1.35 + 0.1 * j)
        if kr <= 0:
            continue
        halo, cuerpo, cara = rot
        yr = lado['y'] - 0.5 * e['L'] - 0.62 * tam - 22 * u
        alfa = min(1.0, kr * 2.5) * fuera
        escala = 0.6 + 0.4 * B.rebote(kr, 1.3)
        if e['gana'] >= 0 and k_gana > 0:
            if j == e['gana']:
                B.poner(c, halo, x, yr, escala=escala, alfa=0.9 * k_gana * fuera)
            else:
                alfa *= 1 - 0.45 * k_gana
        B.poner(c, Image.fromarray(cuerpo, 'RGBA'), x, yr - (1 - B.sale(kr)) * 18 * u, escala=escala, alfa=alfa)
    # «VS»: cae desde arriba (acelerando), golpea con un destello y rebota un poco
    t_vs = 0.85
    kv = B.tramo(t, t_vs, t_vs + 0.32)
    if kv > 0:
        halo, cuerpo, cara = e['vs']
        caida = 1 - B.entra(kv)
        kr = B.tramo(t, t_vs + 0.32, t_vs + 0.75)
        rebote = 1 + 0.08 * math.sin(math.pi * kr) * (1 - kr) if 0 < kr < 1 else 1.0
        escala = (1 + 0.45 * caida) * rebote
        x = c.W / 2
        y = e['y_vs'] - 220 * u * caida
        alfa = min(1.0, kv * 3) * fuera
        t_hit = t_vs + 0.32                                     # el golpe: sube en dos cuadros y se apaga despacio
        golpe = B.suave(B.tramo(t, t_hit - 0.07, t_hit)) * math.exp(-max(0.0, t - t_hit) / 0.2)
        late = 0.55 + 0.1 * math.sin(2 * math.pi * 0.7 * t)
        B.poner(c, halo, x, y, escala=escala, alfa=min(1.0, (late + 0.9 * golpe) * alfa))
        pasa = (t - t_vs - 0.45) % 2.2 if t > t_vs + 0.45 else -1
        capa = _con_reflejo(cuerpo, cara, pasa / 0.6) if 0 <= pasa <= 0.6 else Image.fromarray(cuerpo, 'RGBA')
        B.poner(c, capa, x, y, escala=escala, giro=-2.0 * caida, alfa=alfa)
        if golpe > 0.003:                                      # el golpe de luz: un destello cálido que se abre
            _luz_en(c.img, e['golpe'], x, y, 0.6 + 0.6 * B.sale(B.tramo(t, t_vs + 0.25, t_vs + 0.8)), 0.55 * golpe * fuera)
        # chispas alrededor del «VS»: salen al golpear y vuelven a brillar de vez en cuando
        ancho = cuerpo.shape[1] * 0.42
        alto = cuerpo.shape[0] * 0.32
        for fx, fy, k, retraso in ((-1.0, -0.55, 1.0, 0.0), (1.0, -0.6, 0.85, 0.1), (0.9, 0.7, 0.7, 0.2),
                                   (-0.85, 0.72, 0.75, 0.3)):
            s = t - (t_vs + 0.3) - retraso
            if s < 0:
                continue
            fase = s % 1.6
            if fase >= 0.55:
                continue
            brilla = math.sin(math.pi * fase / 0.55)
            if brilla > 0.01:
                B.poner(c, e['chispa'], x + fx * ancho, y + fy * alto, escala=k * (0.4 + 0.6 * brilla), giro=45 * s,
                        alfa=brilla * fuera)
    # las chispas del que gana
    if e['gana'] >= 0 and k_gana > 0:
        lado = e['lados'][e['gana']]
        x, y, esc = lado.get('_sitio', (lado['x'], lado['y'], 1.0))
        L = e['L'] * esc
        for fx, fy, k, retraso in ((-0.62, -0.58, 1.0, 0.0), (0.6, -0.62, 0.8, 0.12), (0.62, 0.6, 0.9, 0.24),
                                   (-0.58, 0.62, 0.7, 0.36), (0.0, -0.8, 0.6, 0.5)):
            s = t - e['t_gana'] - 0.1 - retraso
            if s < 0:
                continue
            fase = s % 1.5
            if fase >= 0.55:
                continue
            brilla = math.sin(math.pi * fase / 0.55)
            if brilla > 0.01:
                B.poner(c, e['chispa'], x + fx * L, y + fy * L, escala=k * (0.4 + 0.6 * brilla), giro=45 * s,
                        alfa=brilla * fuera)
