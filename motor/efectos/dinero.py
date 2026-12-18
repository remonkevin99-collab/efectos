"""dinero: el dinero que cae. Llueven billetes de dólar por detrás de la persona (y unos pocos por delante) y sale una
cantidad grande en verde («$5.000»). Para cuando habla de dinero.

Cómo se ve:
  - su fondo de verdad se queda (algo más oscuro, para que resalte lo nuevo) y por DETRÁS de la persona caen billetes: su
    cabeza y su cuerpo los tapan, como si cayeran entre ella y la pared. Cada billete gira en 3D (da vueltas sobre su largo,
    se ladea y va un poco doblado por la mitad, como un billete de verdad), se bambolea de lado a lado al caer, tiene su luz
    (cada mitad, según hacia dónde mira, y un destello cuando le da de lleno), su sombra suave en la pared y su desenfoque de
    movimiento. Los hay de varios tamaños: los de más atrás son más pequeños, caen más despacio, están algo más oscuros y un
    poco desenfocados (la profundidad);
  - unos pocos (`delante`) caen por DELANTE: más grandes, más rápidos y desenfocados, como algo pegado a la cámara. Caen por
    los lados y nunca se quedan sobre la cara: si uno la pisaría, se aparta lo justo;
  - a la vez sale la cantidad, grande y en verde: entra con un rebote, con un brillo verde detrás, un canto oscuro debajo
    (en 3D), su sombra, un reflejo que la cruza y unas chispas. Va encima de la cabeza si cabe grande y, si no, debajo de la
    barbilla (la zona de los textos). Siempre dentro de la zona segura de Instagram (x de 60 a 1020, y de 236 a 1590);
  - al final, todo se va con un fundido.

Los billetes están dibujados en código: el papel claro con su margen, el marco verde con su grabado, el óvalo del centro con
el «$», el número en las esquinas, dos sellos y los números de serie; por detrás, verdes, con un edificio y el «100». Parecen
billetes de dólar a simple vista, pero no son la copia de ninguno.

El sonido no va en el efecto: le va muy bien una caja registradora («ka-ching») justo cuando sale la cantidad.

    .venv/bin/python efectos.py dinero tu_video.mp4 --desde 1 --hasta 5 --op cantidad="$5.000" --fotos 1.4,2.2,3.5
"""
import math
import re

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import base as B

NOMBRE = 'dinero'
DESCRIPCION = ('Llueven billetes de dólar por detrás de ti (y alguno por delante), girando en 3D, y sale una cantidad grande '
               'en verde con rebote y brillo')
OPCIONES = {
    'cantidad': '$5.000',     # el texto grande; vacío: sin texto, solo los billetes
    'color': '#22C55E',       # el verde de la cantidad
    'billetes': '40',         # cuántos caen por detrás (de 0 a 80)
    'delante': '3',           # cuántos caen por delante (de 0 a 8)
    'momento': '0',           # el segundo (desde que empieza el efecto) en que arranca: caen y sale la cantidad
    'lugar': 'auto',          # dónde va la cantidad: auto (encima de la cabeza si cabe grande), arriba o abajo
}
DURACION = 4.0

# ── Las medidas (a 1080 × 1920; todo se multiplica por la escala) ──────────────────────────────────────────────────────
RATIO = 2.35            # largo ÷ alto de un billete (el de dólar: 156 × 66 mm)
FOCAL = 1500.0          # la perspectiva: más pequeño, más se nota el 3D
OBTURADOR = 0.5         # el desenfoque de movimiento: la parte del cuadro que «está abierta» (180°)
OSCURO = 0.16           # cuánto se oscurece el fondo (la persona no)
SOMBRA = 0.34           # lo oscura que es la sombra de los billetes en la pared
SALE = 0.35             # lo que tarda todo en irse al final
ANTES = 1.0             # los primeros billetes ya llevan hasta 1 s cayendo cuando arranca
TECHO, SUELO = 236.0, 1590.0   # la cantidad, entre la cabecera de Instagram y el final de la zona de los textos
MARGEN = 60.0
LUZ = np.array([-0.38, -0.72, -0.58]) / np.linalg.norm([-0.38, -0.72, -0.58])   # de arriba, a la izquierda y de frente
MIRA = np.array([0.0, 0.0, -1.0])                                               # hacia la cámara
MEDIO = (LUZ + MIRA) / np.linalg.norm(LUZ + MIRA)

# los colores del billete
PAPEL = (216, 228, 203)
PAPEL_CLARO = (230, 238, 221)
TINTA = (22, 62, 40)
TINTA_MEDIA = (56, 106, 70)
TINTA_CLARA = (150, 186, 150)
GRABADO = (184, 205, 178)
SELLO_VERDE = (38, 118, 68)
SELLO_NEGRO = (30, 42, 36)
DORSO = (190, 212, 182)


# ── Leer las opciones ───────────────────────────────────────────────────────────────────────────────────────────────
def _num(v, defecto):
    try:
        return float(str(v).strip().replace(',', '.'))
    except (TypeError, ValueError):
        return float(defecto)


def _entero(v, defecto, lo, hi):
    return int(max(lo, min(hi, round(_num(v, defecto)))))


def _color(v, defecto='#22C55E'):
    try:
        return B.color(v)
    except (TypeError, ValueError):
        return B.color(defecto)


# ── Dónde está la cabeza ────────────────────────────────────────────────────────────────────────────────────────────
def _cabeza(c):
    """(coronilla, barbilla, izquierda, derecha): la cabeza medida sobre la silueta, junto a la cara (la coronilla, la primera
    fila con persona; la barbilla, un poco por encima de donde la silueta se ensancha en los hombros). Se mide una vez."""
    if '_cabeza' in c.estado:
        return c.estado['_cabeza']
    cx, cy, ac = (float(v) for v in c.cara)
    m = c.mascara > 0.5
    x0, x1 = int(max(0, cx - 1.2 * ac)), int(min(c.W, cx + 1.2 * ac))
    filas = np.where(m[:, x0:x1].mean(1) > 0.15)[0] if x1 - x0 > 4 else []
    corona = float(filas[0]) if len(filas) else cy - 1.25 * ac
    ancho = np.convolve(m.sum(1).astype(np.float32), np.ones(9, np.float32) / 9, mode='same')
    a, b = int(corona + 0.25 * ac), int(min(c.H - 2, corona + 0.9 * ac))
    barbilla = min(cy + 1.05 * ac, corona + 1.5 * ac)
    if b > a + 4:
        hombros = np.where(ancho[int(corona + 0.5 * ac):] > 1.7 * float(ancho[a:b].max()))[0]
        if len(hombros):
            y = corona + 0.5 * ac + float(hombros[0])
            barbilla = min(barbilla, y - 0.10 * (y - corona))
    f0, f1 = int(corona), int(max(corona + 4, barbilla))
    c0, c1 = int(max(0, cx - 1.6 * ac)), int(min(c.W, cx + 1.6 * ac))
    col = m[f0:f1, c0:c1].mean(0) if c1 > c0 else np.zeros(1)
    cols = np.where(col > 0.35)[0]
    izq, der = (c0 + float(cols[0]), c0 + float(cols[-1])) if len(cols) else (cx - 0.6 * ac, cx + 0.6 * ac)
    c.estado['_cabeza'] = (corona, barbilla, izq, der)
    return c.estado['_cabeza']


# ── El billete, dibujado ────────────────────────────────────────────────────────────────────────────────────────────
def _ondas(d, x0, y0, x1, y1, col, paso, amp, periodo, grosor, fase=0.0):
    """Líneas onduladas (el grabado de los billetes) que cubren la caja."""
    xs = np.arange(x0 - 4, x1 + 8, max(2.0, periodo / 14))
    k = -1
    while y0 + k * paso <= y1 + amp + paso:
        ys = y0 + k * paso + amp * np.sin(2 * math.pi * xs / periodo + fase)
        d.line(list(zip(xs.tolist(), ys.tolist())), fill=col, width=grosor)
        k += 1


def _forma(capa, mascara):
    """La capa con su transparencia recortada por la máscara (L)."""
    a = np.asarray(capa.split()[3], np.float32) * np.asarray(mascara, np.float32) / 255.0
    capa.putalpha(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))
    return capa


def _sello(d, cx, cy, R, col, dientes=40, hondo=0.09):
    pts = []
    for i in range(2 * dientes):
        r = R if i % 2 == 0 else R * (1 - hondo)
        a = math.pi * i / dientes
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d.polygon(pts, fill=col)


def _estrella(d, cx, cy, R, col, puntas=5, dentro=0.42):
    pts = []
    for i in range(2 * puntas):
        r = R if i % 2 == 0 else R * dentro
        a = -math.pi / 2 + math.pi * i / puntas
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d.polygon(pts, fill=col)


def _escribir(d, s, cx, cy, tam, col, peso='bold'):
    d.text((cx, cy), s, font=B.fuente(peso, tam), fill=col, anchor='mm')


def _anillo(W, H, caja_fuera, caja_dentro):
    m = Image.new('L', (W, H), 0)
    dm = ImageDraw.Draw(m)
    dm.ellipse(caja_fuera, fill=255)
    dm.ellipse(caja_dentro, fill=0)
    return m


def _papel(W, H, tono):
    """El papel con su margen, las esquinas apenas redondeadas."""
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, W - 1, H - 1], radius=0.012 * W, fill=tono + (255,))
    return im


def _frente(W, H):
    im = _papel(W, H, PAPEL)
    d = ImageDraw.Draw(im)
    g = max(1, round(0.006 * H))
    mx, my = 0.032 * W, 0.075 * H
    p = [mx, my, W - mx, H - my]
    bnd = 0.085 * H
    dentro = [p[0] + bnd, p[1] + bnd, p[2] - bnd, p[3] - bnd]
    # el marco: verde con su grabado en cuerda
    banda = Image.new('L', (W, H), 0)
    db = ImageDraw.Draw(banda)
    db.rounded_rectangle(p, radius=0.03 * H, fill=255)
    db.rounded_rectangle(dentro, radius=0.02 * H, fill=0)
    capa = Image.new('RGBA', (W, H), TINTA_MEDIA + (255,))
    dc = ImageDraw.Draw(capa)
    for fase in (0.0, math.pi):
        _ondas(dc, 0, 0, W, H, TINTA_CLARA + (255,), 0.024 * H, 0.012 * H, 0.075 * H, g, fase)
    im.alpha_composite(_forma(capa, banda))
    # el campo: un grabado muy suave
    campo = Image.new('L', (W, H), 0)
    ImageDraw.Draw(campo).rounded_rectangle(dentro, radius=0.02 * H, fill=255)
    capa = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    _ondas(ImageDraw.Draw(capa), 0, 0, W, H, GRABADO + (255,), 0.032 * H, 0.009 * H, 0.12 * H, g)
    im.alpha_composite(_forma(capa, campo))
    d.rounded_rectangle(p, radius=0.03 * H, outline=TINTA + (255,), width=max(2, round(0.009 * H)))
    d.rounded_rectangle(dentro, radius=0.02 * H, outline=TINTA + (255,), width=max(1, round(0.005 * H)))
    # el óvalo del centro: su anillo con grabado y dentro, líneas como de grabado y el «$»
    ox, oy, rx, ry = 0.5 * W, 0.545 * H, 0.15 * W, 0.29 * H
    fuera, anillo = [ox - rx, oy - ry, ox + rx, oy + ry], 0.05 * H
    medio = [fuera[0] + anillo, fuera[1] + anillo, fuera[2] - anillo, fuera[3] - anillo]
    capa = Image.new('RGBA', (W, H), TINTA_MEDIA + (255,))
    dc = ImageDraw.Draw(capa)
    for fase in (0.0, math.pi):
        _ondas(dc, 0, 0, W, H, TINTA_CLARA + (255,), 0.02 * H, 0.008 * H, 0.05 * H, g, fase)
    im.alpha_composite(_forma(capa, _anillo(W, H, fuera, medio)))
    d.ellipse(medio, fill=PAPEL_CLARO + (255,))
    for k in range(1, 14):
        e = k * 0.011 * H
        caja = [medio[0] + e, medio[1] + e * 1.9, medio[2] - e, medio[3] - e * 1.9]
        if caja[2] - caja[0] < 4 or caja[3] - caja[1] < 4:
            break
        d.ellipse(caja, outline=GRABADO + (255,), width=g)
    d.ellipse(fuera, outline=TINTA + (255,), width=max(2, round(0.008 * H)))
    d.ellipse(medio, outline=TINTA + (255,), width=g)
    _escribir(d, '$', ox, oy + 0.01 * H, 0.46 * H, TINTA + (255,), 'extrabold')
    # arriba, el texto; a los lados, los sellos y los números de serie
    _escribir(d, 'CIEN  DÓLARES', ox, 0.205 * H, 0.068 * H, TINTA + (255,), 'bold')
    sx, sy, sr = 0.22 * W, 0.57 * H, 0.14 * H
    _sello(d, sx, sy, sr, SELLO_NEGRO + (255,))
    d.ellipse([sx - 0.72 * sr, sy - 0.72 * sr, sx + 0.72 * sr, sy + 0.72 * sr], outline=PAPEL_CLARO + (255,), width=g)
    _escribir(d, 'S', sx, sy, 0.95 * sr, PAPEL_CLARO + (255,), 'extrabold')
    sx2, sy2, sr2 = 0.8 * W, 0.5 * H, 0.12 * H
    _sello(d, sx2, sy2, sr2, SELLO_VERDE + (255,))
    d.ellipse([sx2 - 0.7 * sr2, sy2 - 0.7 * sr2, sx2 + 0.7 * sr2, sy2 + 0.7 * sr2], outline=PAPEL_CLARO + (255,), width=g)
    _estrella(d, sx2, sy2, 0.5 * sr2, PAPEL_CLARO + (255,))
    _escribir(d, 'SC 10802026 A', 0.235 * W, 0.31 * H, 0.055 * H, SELLO_VERDE + (255,), 'medium')
    _escribir(d, 'SC 10802026 A', 0.765 * W, 0.31 * H, 0.055 * H, SELLO_VERDE + (255,), 'medium')
    # el número en las cuatro esquinas, en su cartela clara (el de abajo a la derecha, más grande)
    for (fx, fy, tam) in ((0.115, 0.2, 0.2), (0.885, 0.2, 0.2), (0.115, 0.8, 0.2), (0.87, 0.775, 0.23)):
        cx, cy, t = fx * W, fy * H, tam * H
        f = B.fuente('extrabold', t)
        w = f.getlength('100')
        d.rounded_rectangle([cx - 0.5 * w - 0.08 * t, cy - 0.45 * t, cx + 0.5 * w + 0.08 * t, cy + 0.42 * t],
                            radius=0.2 * t, fill=PAPEL_CLARO + (255,), outline=TINTA + (255,), width=g)
        _escribir(d, '100', cx, cy, t, TINTA + (255,), 'extrabold')
    return im


def _dorso(W, H):
    im = _papel(W, H, DORSO)
    d = ImageDraw.Draw(im)
    g = max(1, round(0.006 * H))
    mx, my = 0.032 * W, 0.075 * H
    p = [mx, my, W - mx, H - my]
    # todo el impreso, verde con su grabado
    zona = Image.new('L', (W, H), 0)
    ImageDraw.Draw(zona).rounded_rectangle(p, radius=0.03 * H, fill=255)
    capa = Image.new('RGBA', (W, H), TINTA_MEDIA + (255,))
    dc = ImageDraw.Draw(capa)
    for fase in (0.0, math.pi):
        _ondas(dc, 0, 0, W, H, (108, 152, 112, 255), 0.03 * H, 0.012 * H, 0.09 * H, g, fase)
    im.alpha_composite(_forma(capa, zona))
    d.rounded_rectangle(p, radius=0.03 * H, outline=TINTA + (255,), width=max(2, round(0.009 * H)))
    # el cuadro del centro, claro y rayado como un grabado, con un edificio de columnas
    v = [0.3 * W, 0.2 * H, 0.7 * W, 0.82 * H]
    d.rounded_rectangle(v, radius=0.06 * H, fill=PAPEL_CLARO + (255,), outline=TINTA + (255,), width=max(2, round(0.008 * H)))
    y = v[1] + 0.03 * H
    while y < v[3] - 0.03 * H:
        d.line([(v[0] + 0.02 * H, y), (v[2] - 0.02 * H, y)], fill=GRABADO + (255,), width=g)
        y += 0.022 * H
    cx, base_y = 0.5 * W, 0.73 * H
    ancho = 0.3 * W
    for k in range(3):                                              # los escalones
        e = k * 0.02 * W
        d.rectangle([cx - ancho / 2 + e, base_y - (k + 1) * 0.035 * H, cx + ancho / 2 - e, base_y - k * 0.035 * H],
                    fill=TINTA_MEDIA + (255,))
    arriba = base_y - 3 * 0.035 * H
    techo = arriba - 0.24 * H
    for k in range(6):                                              # las columnas
        x = cx - 0.42 * ancho + k * (0.84 * ancho / 5)
        d.rectangle([x - 0.012 * W, techo, x + 0.012 * W, arriba], fill=TINTA + (255,))
    d.rectangle([cx - 0.47 * ancho, techo - 0.045 * H, cx + 0.47 * ancho, techo], fill=TINTA + (255,))
    d.polygon([(cx - 0.5 * ancho, techo - 0.045 * H), (cx + 0.5 * ancho, techo - 0.045 * H), (cx, techo - 0.16 * H)],
              fill=TINTA_MEDIA + (255,), outline=TINTA + (255,))
    # los «100» grandes a los lados y el texto arriba
    for fx in (0.165, 0.835):
        _escribir(d, '100', fx * W, 0.52 * H, 0.3 * H, PAPEL_CLARO + (255,), 'extrabold')
    _escribir(d, 'CIEN  DÓLARES', 0.5 * W, 0.135 * H, 0.06 * H, PAPEL_CLARO + (255,), 'bold')
    for (fx, fy) in ((0.09, 0.2), (0.91, 0.2), (0.09, 0.82), (0.91, 0.82)):
        _escribir(d, '100', fx * W, fy * H, 0.13 * H, PAPEL_CLARO + (255,), 'extrabold')
    # se ve por detrás: va dado la vuelta, así se lee bien cuando el billete gira
    return im.transpose(Image.FLIP_LEFT_RIGHT)


def _envejecer(im, semilla):
    """Un poco de papel: grano fino y los bordes algo más oscuros."""
    a = np.asarray(im, np.float32)
    h, w = a.shape[:2]
    rng = np.random.default_rng(semilla)
    grano = cv2.GaussianBlur(rng.normal(0, 5.0, (h, w)).astype(np.float32), (0, 0), 0.8)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    borde = 1.0 - 0.06 * (((xx / w - 0.5) * 2) ** 4 + ((yy / h - 0.5) * 2) ** 4)
    a[..., :3] = np.clip(a[..., :3] * borde[..., None] + grano[..., None], 0, 255)
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def _premult(im, pad):
    """De PIL RGBA a float32 premultiplicado, con `pad` píxeles transparentes alrededor (bordes suaves al girar)."""
    a = np.asarray(im, np.float32) / 255.0
    a[..., :3] *= a[..., 3:4]
    return np.ascontiguousarray(np.pad(a, ((pad, pad), (pad, pad), (0, 0))))


PAD = 3


def _texturas(ancho_max):
    """Los billetes (por delante y por detrás) en varios tamaños, del más grande al más pequeño, cada uno √2 más pequeño: al
    girar, cada billete coge el más parecido a lo que ocupa (si se encoge mucho de golpe, el grabado parpadea)."""
    w = int(math.ceil(ancho_max))
    W, H = 2 * w, 2 * int(round(w / RATIO))
    caras = [_envejecer(_frente(W, H), 1), _envejecer(_dorso(W, H), 2)]
    niveles = []
    while w >= 40:
        h = int(round(w / RATIO))
        niveles.append((w, [_premult(cara.resize((w, h), Image.LANCZOS), PAD) for cara in caras]))
        w = int(round(w / math.sqrt(2)))
    return niveles


# ── Cómo cae cada billete ───────────────────────────────────────────────────────────────────────────────────────────
def _rot(a, b, g):
    """Gira primero sobre su largo (a), después sobre su alto (b) y por último en el plano (g); en radianes."""
    ca, sa, cb, sb, cg, sg = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(g), math.sin(g)
    Rx = np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]])
    Ry = np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]])
    Rz = np.array([[cg, -sg, 0], [sg, cg, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def _nuevo_billete(rng, largo, vy, x0, llega, desenfoque, brillo, delante=False):
    """Los números de un billete: con ellos, dónde está y cómo gira en cada momento sale de una cuenta (sin estado: da igual
    el orden en que se pinten los cuadros)."""
    w_baile = 2 * math.pi * rng.uniform(0.32, 0.7)
    amp = rng.uniform(0.12, 0.3) * largo
    gira = rng.random() < (0.45 if delante else 0.6)
    return {
        'L': largo, 'vy': vy, 'x0': x0, 'llega': llega, 'sigma': desenfoque, 'brillo': brillo, 'delante': delante,
        'amp': amp, 'w': w_baile, 'fase': rng.uniform(0, 2 * math.pi),
        'deriva': rng.uniform(-0.25, 0.25) * largo,
        'sube': rng.uniform(0.04, 0.11) * vy / (2 * w_baile),            # al final de cada vaivén cae un poco más lento
        'g0': math.radians(rng.uniform(-50, 50)), 'g_amp': math.radians(rng.uniform(12, 28)),
        'g_vel': math.radians(rng.uniform(-30, 30)),
        'a0': rng.uniform(0, 2 * math.pi) if gira else math.radians(rng.uniform(-25, 25)),
        'a_vel': (2 * math.pi * rng.uniform(0.3, 0.6 if delante else 1.05) * rng.choice((-1, 1))) if gira else 0.0,
        'a_amp': 0.0 if gira else math.radians(rng.uniform(35, 65)), 'a_w': 2 * math.pi * rng.uniform(0.5, 1.0),
        'b0': math.radians(rng.uniform(-40, 40)), 'b_amp': math.radians(rng.uniform(12, 40)),
        'b_w': 2 * math.pi * rng.uniform(0.3, 0.8), 'b_vel': math.radians(rng.uniform(-90, 90)) * (rng.random() < 0.35),
        'pliegue': math.radians(rng.uniform(8, 26)) * rng.choice((-1, 1)), 'p_w': 2 * math.pi * rng.uniform(0.4, 1.0),
        'p_fase': rng.uniform(0, 2 * math.pi),
    }


def _sitio(b, tau, y0):
    """(x, y, vx, vy, giro sobre el largo, sobre el alto, en el plano, pliegue) del billete `tau` segundos después de que
    empieza a llover. `y0`: de dónde sale (encima del cuadro)."""
    s = tau - b['llega']
    fw = b['w'] * s + b['fase']
    x = b['x0'] + b['amp'] * math.sin(fw) + b['deriva'] * s
    vx = b['amp'] * b['w'] * math.cos(fw) + b['deriva']
    y = y0 + b['vy'] * s + b['sube'] * math.sin(2 * fw)
    vy = b['vy'] + 2 * b['w'] * b['sube'] * math.cos(2 * fw)
    a = b['a0'] + b['a_vel'] * s + b['a_amp'] * math.sin(b['a_w'] * s + b['fase'])
    bb = b['b0'] + b['b_amp'] * math.sin(b['b_w'] * s + 1.3 * b['fase']) + b['b_vel'] * s
    g = b['g0'] + b['g_amp'] * math.cos(fw) + b['g_vel'] * s                 # se ladea con el vaivén, como una hoja
    p = b['pliegue'] * (0.75 + 0.25 * math.sin(b['p_w'] * s + b['p_fase']))
    return x, y, vx, vy, a, bb, g, p


_NUCLEOS = {}


def _nucleo(dx, dy):
    """El desenfoque de movimiento: una raya suave en la dirección (dx, dy), del largo de lo que recorre."""
    largo = math.hypot(dx, dy)
    clave = (int(round(math.degrees(math.atan2(dy, dx)) / 6)), int(round(largo)))
    if clave not in _NUCLEOS:
        n = int(math.ceil(largo)) // 2 * 2 + 3
        k = np.zeros((n * 4, n * 4), np.uint8)
        ang = math.radians(clave[0] * 6)
        c, r = 2 * n, 2 * clave[1]
        p0 = (int(round((c - r * math.cos(ang)) * 16)), int(round((c - r * math.sin(ang)) * 16)))
        p1 = (int(round((c + r * math.cos(ang)) * 16)), int(round((c + r * math.sin(ang)) * 16)))
        cv2.line(k, p0, p1, 255, 4, cv2.LINE_AA, shift=4)
        k = cv2.resize(k.astype(np.float32), (n, n), interpolation=cv2.INTER_AREA)
        _NUCLEOS[clave] = k / max(1e-6, float(k.sum()))
    return _NUCLEOS[clave]


def _pintar_billete(b, tau, e, c, cara=None):
    """El billete en su capa: (capa premultiplicada, x0, y0) o None si no se ve. `cara`: (x0, y0, x1, y1) que no puede
    pisar (los de delante)."""
    u = c.u
    L = b['L']
    hl, hh = L / 2, L / RATIO / 2
    alcance = 0.62 * L
    y_sale = -alcance * 1.25
    x, y, vx, vy, a, bb, g, pl = _sitio(b, tau, y_sale)
    if tau < b['llega'] or y - alcance > c.H + 20 * u or x + alcance < -20 * u or x - alcance > c.W + 20 * u:
        return None
    R = _rot(a, bb, g)
    cp, sp = math.cos(pl / 2), math.sin(pl / 2)
    f = FOCAL * u

    # el tamaño de la textura: la más pequeña que no se queda corta
    w_tex, caras = e['niveles'][0]
    for nivel in e['niveles']:
        if nivel[0] >= 0.85 * L:
            w_tex, caras = nivel
    s = L / w_tex                                   # unidades del billete por píxel de la textura
    th, tw = caras[0].shape[:2]
    medio = PAD + (tw - 2 * PAD) / 2.0

    def punto(xl, yl):
        """Del billete (x a lo largo, y a lo alto, en píxeles; doblado por la mitad) a la pantalla."""
        P = R @ np.array([xl * cp, yl, abs(xl) * sp])
        k = f / (f + P[2])
        return x + P[0] * k, y + P[1] * k, P

    # las dos mitades, cada una con su luz; se solapan 2 píxeles de textura para que no se vea la costura
    mitades = []
    for lado in (-1, 1):
        c0, c1 = (0, int(math.ceil(medio)) + 2) if lado < 0 else (int(math.floor(medio)) - 2, tw)
        xs = [(c0 - PAD) * s - hl, (c1 - 1 - PAD) * s - hl]
        ys = [(0 - PAD) * s - hh, (th - 1 - PAD) * s - hh]
        esq = [punto(xs[0], ys[0]), punto(xs[1], ys[0]), punto(xs[1], ys[1]), punto(xs[0], ys[1])]
        pant = np.array([[p[0], p[1]] for p in esq], np.float32)
        P = [p[2] for p in esq]
        n = np.cross(P[1] - P[0], P[3] - P[0])
        nn = float(np.linalg.norm(n))
        if nn < 1e-6:
            continue
        n /= nn
        frente = n[2] > 0                           # mira a la cámara la cara de delante
        hacia = -n if n[2] > 0 else n               # la normal, hacia la cámara
        luz = max(0.0, float(hacia @ LUZ))
        destello = max(0.0, float(hacia @ MEDIO)) ** 40
        (ax, ay), (bx, by) = pant[1] - pant[0], pant[3] - pant[0]
        (qx, qy), (rx, ry) = pant[3] - pant[2], pant[1] - pant[2]
        area = 0.5 * abs(float(ax * by - ay * bx)) + 0.5 * abs(float(qx * ry - qy * rx))
        z = float(np.mean([p[2] for p in P]))
        mitades.append((z, c0, c1, pant, frente, luz, destello, area))
    if not mitades:
        return None

    todos = np.concatenate([m[3] for m in mitades])
    # los de delante: si pisarían la cara, se apartan lo justo hacia su lado. Cuánto, según lo que pisan a lo alto: entra
    # poco a poco, así que de un cuadro al siguiente no salta
    if cara is not None:
        fx0, fy0, fx1, fy1 = cara
        bx0, bx1 = float(todos[:, 0].min()), float(todos[:, 0].max())
        solape_y = min(float(todos[:, 1].max()), fy1) - max(float(todos[:, 1].min()), fy0)
        if solape_y > 0:
            mover = min(0.0, fx0 - bx1) if x < (fx0 + fx1) / 2 else max(0.0, fx1 - bx0)
            mover *= B.suave(min(1.0, solape_y / (60 * u)))
            if mover:
                corre = np.float32([mover, 0])
                todos = todos + corre
                mitades = [(m[0], m[1], m[2], m[3] + corre) + tuple(m[4:]) for m in mitades]

    # la capa: lo que ocupan las dos mitades, con aire para el desenfoque
    dx, dy = vx * OBTURADOR / c.fps, vy * OBTURADOR / c.fps
    aire = int(math.ceil(3 * b['sigma'] + 0.5 * math.hypot(dx, dy) + 4))
    X0, Y0 = int(math.floor(todos[:, 0].min())) - aire, int(math.floor(todos[:, 1].min())) - aire
    X1, Y1 = int(math.ceil(todos[:, 0].max())) + aire, int(math.ceil(todos[:, 1].max())) + aire
    if X1 <= 0 or Y1 <= 0 or X0 >= c.W or Y0 >= c.H:
        return None
    cw, ch = X1 - X0, Y1 - Y0
    capa = None
    for z, c0, c1, pant, frente, luz, destello, area in sorted(mitades, key=lambda m: -m[0]):
        if area < 2.0:
            continue
        tex = caras[0 if frente else 1][:, c0:c1]
        # la luz: más clara de cara a la luz, más oscura de canto, y un destello cuando le da de lleno
        k = b['brillo'] * (0.56 + 0.4 * luz)
        luz_tex = tex * np.float32(k)
        luz_tex[..., 3] = tex[..., 3]
        if destello > 0.01:
            luz_tex[..., :3] += tex[..., 3:4] * np.float32(0.2 * destello)
        origen = np.float32([[0, 0], [c1 - c0 - 1, 0], [c1 - c0 - 1, th - 1], [0, th - 1]])
        try:
            M = cv2.getPerspectiveTransform(origen, pant - np.float32([X0, Y0]))
        except cv2.error:
            continue
        hecha = cv2.warpPerspective(luz_tex, M, (cw, ch), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                                    borderValue=(0, 0, 0, 0))
        if capa is None:
            capa = hecha
        else:
            capa = hecha + capa * (1.0 - hecha[..., 3:4])
    if capa is None:
        return None
    if b['sigma'] > 0.35:
        capa = cv2.GaussianBlur(capa, (0, 0), b['sigma'])
    if math.hypot(dx, dy) > 1.2:
        capa = cv2.filter2D(capa, -1, _nucleo(dx, dy), borderType=cv2.BORDER_CONSTANT)
    return capa, X0, Y0


def _sobre(lienzo, capa, x0, y0):
    """Pone una capa premultiplicada encima de un lienzo premultiplicado (RGBA), recortada con él."""
    H, W = lienzo.shape[:2]
    h, w = capa.shape[:2]
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if X1 <= X0 or Y1 <= Y0:
        return None
    trozo = capa[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    zona = lienzo[Y0:Y1, X0:X1]
    zona *= (1.0 - trozo[..., 3:4])
    zona += trozo
    return X0, Y0, X1, Y1


# ── La cantidad ─────────────────────────────────────────────────────────────────────────────────────────────────────
def _mezcla(col, otro, k):
    return tuple(int(round(col[i] + (otro[i] - col[i]) * k)) for i in range(3))


def _cifra(texto, tam, col, u):
    """La cantidad, en capas: (el brillo de detrás, el cuerpo y la máscara de la cara para el reflejo). El «$» del principio
    va más pequeño y arriba, como en un precio."""
    m = re.match(r'^([+\-−]?\s*\$)\s*(.+)$', texto)
    trozos = [(m.group(1).replace(' ', ''), 0.66), (m.group(2), 1.0)] if m else [(texto, 1.0)]
    f = B.fuente('extrabold', tam)
    mayus = -f.getbbox('5', anchor='ls')[1]                     # el alto de los números
    ancho, items = 0.0, []
    for s, k in trozos:
        fk = B.fuente('extrabold', tam * k)
        arriba = fk.getbbox(s, anchor='ls')[1]
        base = 0.0 if k == 1.0 else -mayus - arriba             # el pequeño, con su parte de arriba a la altura de los números
        items.append((s, fk, ancho, base))
        ancho += fk.getlength(s) + (0.03 * tam if k != 1.0 else 0)
    pad = int(0.62 * tam)
    W, H = int(math.ceil(ancho)) + 2 * pad, int(math.ceil(mayus + 0.3 * tam)) + 2 * pad
    linea = pad + mayus + 0.06 * tam
    cara = Image.new('L', (W, H), 0)
    dc = ImageDraw.Draw(cara)
    for s, fk, x, base in items:
        dc.text((pad + x, linea + base), s, font=fk, fill=255, anchor='ls')
    a = np.asarray(cara, np.float32) / 255.0
    r_borde = max(2, int(round(0.045 * tam)))
    borde = cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r_borde + 1, 2 * r_borde + 1)))
    hondo = max(3, int(round(0.06 * tam)))
    canto = borde.copy()
    for k in range(1, hondo + 1):                               # el canto: la letra repetida hacia abajo, en 3D
        canto[k:] = np.maximum(canto[k:], borde[:-k])
    sombra = cv2.GaussianBlur(np.roll(canto, int(0.07 * tam), axis=0), (0, 0), 0.07 * tam)
    gordo = cv2.dilate(canto, np.ones((5, 5), np.uint8))
    brillo = 1.5 * cv2.GaussianBlur(gordo, (0, 0), 0.14 * tam) + 0.7 * cv2.GaussianBlur(gordo, (0, 0), 0.4 * tam)

    oscuro = np.array(_mezcla(col, (0, 0, 0), 0.72), np.float32) / 255
    canto_col = np.array(_mezcla(col, (0, 0, 0), 0.55), np.float32) / 255
    claro = np.array(_mezcla(col, (255, 255, 255), 0.55), np.float32) / 255
    medio = np.array(col[:3], np.float32) / 255
    hondo_col = np.array(_mezcla(col, (0, 0, 0), 0.25), np.float32) / 255
    ys = np.where(a.max(1) > 0.5)[0]
    y0, y1 = (int(ys[0]), int(ys[-1])) if len(ys) else (0, H - 1)
    t = np.clip((np.arange(H, dtype=np.float32) - y0) / max(1, y1 - y0), 0, 1)[:, None, None]
    degradado = np.where(t < 0.5, claro + (medio - claro) * (t / 0.5), medio + (hondo_col - medio) * ((t - 0.5) / 0.5))
    luz = np.clip(1.0 - t / 0.42, 0, 1) * 0.22                  # un brillo arriba, dentro de la letra
    cuerpo = np.zeros((H, W, 4), np.float32)

    def encima(rgb, alfa):
        al = alfa[..., None]
        cuerpo[..., :3] = cuerpo[..., :3] * (1 - al) + rgb * al
        cuerpo[..., 3:4] = cuerpo[..., 3:4] * (1 - al) + al

    encima(np.zeros(3, np.float32), np.clip(sombra * 0.6, 0, 1))
    encima(canto_col, canto)
    encima(oscuro, borde)
    encima(np.clip(degradado + luz, 0, 1), a)
    halo = np.zeros((H, W, 4), np.float32)
    halo[..., :3] = np.array(_mezcla(col, (255, 255, 255), 0.2), np.float32) / 255
    halo[..., 3] = np.clip(brillo, 0, 1)
    halo = Image.fromarray((np.clip(halo, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')
    return halo, (np.clip(cuerpo, 0, 1) * 255 + 0.5).astype(np.uint8), a, ancho


def _chispa(tam):
    """Una chispa de cuatro puntas, blanca con un brillo suave."""
    n = int(math.ceil(tam * 2.2)) | 1
    im = Image.new('L', (n * 3, n * 3), 0)
    d = ImageDraw.Draw(im)
    c, R, r = 1.5 * n, 1.5 * tam, 0.2 * tam
    pts = []
    for i in range(8):
        rr = R if i % 2 == 0 else r * 1.5
        a = -math.pi / 2 + math.pi * i / 4
        pts.append((c + rr * math.cos(a), c + rr * math.sin(a)))
    d.polygon(pts, fill=255)
    im = im.resize((n, n), Image.LANCZOS)
    glow = im.filter(ImageFilter.GaussianBlur(tam * 0.35))
    capa = Image.new('RGBA', (n, n), (255, 255, 255, 0))
    a = np.maximum(np.asarray(im, np.float32), np.asarray(glow, np.float32) * 0.8)
    capa.putalpha(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))
    return capa


def _preparar_cifra(c, e):
    op, u = c.op, c.u
    texto = str(op.get('cantidad') or '').strip()
    if not texto:
        return None
    col = _color(op.get('color'))
    corona, barbilla, _, _ = _cabeza(c)
    lugar = str(op.get('lugar') or 'auto').strip().lower()
    # el tamaño: lo más grande que quepa a lo ancho (dentro de la zona segura, con aire)
    f100 = B.fuente('extrabold', 100)
    largo100 = f100.getlength(texto) * 0.94
    mayus100 = -f100.getbbox('5', anchor='ls')[1]
    ancho_max = 820 * u
    tam_ancho = 100 * ancho_max / max(1.0, largo100)
    # arriba: entre la cabecera de Instagram y la cabeza
    hueco_arriba = (corona - 34 * u) - TECHO * u
    tam_arriba = min(tam_ancho, 270 * u, 100 * (hueco_arriba / 1.22) / mayus100)
    # abajo: debajo de la barbilla, en la zona de los textos
    desde_abajo = max(barbilla + 50 * u, 1180 * u)
    hueco_abajo = SUELO * u - desde_abajo
    tam_abajo = min(tam_ancho, 270 * u, 100 * (hueco_abajo / 1.22) / mayus100)
    if lugar == 'arriba' or (lugar != 'abajo' and tam_arriba >= 175 * u):
        tam, arriba = max(tam_arriba, 120 * u), True
        hueco0, hueco1 = TECHO * u, corona - 34 * u
    else:
        tam, arriba = max(tam_abajo, 120 * u), False
        hueco0, hueco1 = desde_abajo, SUELO * u
    halo, cuerpo, cara, ancho_vis = _cifra(texto, tam, col, u)
    alto_vis = mayus100 * tam / 100                     # el alto de los números
    bloque = 1.2 * alto_vis                             # con su canto y su rebote
    sobra = max(0.0, (hueco1 - hueco0) - bloque)
    # arriba, más cerca de la cabeza que de la cabecera; abajo, más cerca de la barbilla que del final
    medio = (hueco1 - bloque / 2 - 0.3 * sobra) if arriba else (hueco0 + bloque / 2 + 0.3 * sobra)
    cy = medio + 0.09 * tam                             # el centro de la capa va un poco por debajo del de los números
    cx = c.W / 2
    lim0, lim1 = MARGEN * u + 0.5 * ancho_vis, c.W - MARGEN * u - 0.5 * ancho_vis
    cx = min(max(cx, lim0), lim1) if lim0 <= lim1 else c.W / 2
    chispas = [(-0.52, -0.42, 1.0, 0.0), (0.54, -0.5, 0.8, 0.12), (0.47, 0.46, 0.65, 0.24), (-0.44, 0.52, 0.75, 0.36),
               (0.06, -0.66, 0.55, 0.48)]
    return {'halo': halo, 'cuerpo': cuerpo, 'cara': cara, 'cx': cx, 'cy': cy, 'tam': tam,
            'ancho': ancho_vis, 'alto': alto_vis, 'chispa': _chispa(26 * u), 'chispas': chispas}


def _pintar_cifra(c, e, tau, fade):
    z = e['cifra']
    if z is None:
        return
    u = c.u
    tt = tau - 0.08
    if tt <= 0:
        return
    entra = B.tramo(tt, 0, 0.55)
    escala = 0.3 + 0.7 * B.rebote(entra, 1.7)
    escala *= 1.0 + 0.012 * math.sin(2 * math.pi * 0.55 * tt)            # respira
    sale = B.suave(B.tramo(c.queda, 0, SALE))
    escala *= 0.86 + 0.14 * sale
    alfa = B.tramo(tt, 0, 0.12) * sale
    giro = -7.0 + 4.5 * B.sale(B.tramo(tt, 0, 0.6))
    y = z['cy'] - 34 * u * (1 - B.sale(B.tramo(tt, 0, 0.45))) + 5 * u * math.sin(2 * math.pi * 0.45 * tt)
    # el brillo de detrás: sube fuerte al llegar y se queda latiendo
    golpe = math.exp(-((tt - 0.42) / 0.22) ** 2)
    halo = (0.55 + 0.45 * golpe + 0.08 * math.sin(2 * math.pi * 0.9 * tt)) * alfa
    B.poner(c, z['halo'], z['cx'], y, escala=escala, giro=giro, alfa=min(1.0, halo))
    # el reflejo que la cruza: al llegar y cada 1,8 s
    cuerpo = z['cuerpo']
    pasa = (tt - 0.5) % 1.8 if tt > 0.5 else -1
    if 0 <= pasa <= 0.55:
        H, W = cuerpo.shape[:2]
        pos = -0.2 * W + 1.4 * W * B.suave(pasa / 0.55)
        xx = np.arange(W, dtype=np.float32)[None, :]
        yy = np.arange(H, dtype=np.float32)[:, None]
        banda = np.exp(-((xx + 0.45 * yy - pos) / (0.07 * W)) ** 2) * z['cara'] * 0.75
        arr = cuerpo.astype(np.float32)
        arr[..., :3] += (255 - arr[..., :3]) * banda[..., None]
        capa = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA')
    else:
        capa = Image.fromarray(cuerpo, 'RGBA')
    B.poner(c, capa, z['cx'], y, escala=escala, giro=giro, alfa=alfa)
    # las chispas: salen al llegar, una detrás de otra, y vuelven a brillar de vez en cuando
    for fx, fy, k, retraso in z['chispas']:
        s = tt - 0.38 - retraso
        if s < 0:
            continue
        brilla = math.sin(math.pi * min(1.0, (s % 1.6) / 0.55)) if (s % 1.6) < 0.55 else 0.0
        if brilla <= 0.01:
            continue
        px = z['cx'] + fx * z['ancho'] * escala
        py = y + fy * z['alto'] * 1.25 * escala
        B.poner(c, z['chispa'], px, py, escala=k * (0.4 + 0.6 * brilla), giro=45 * s, alfa=brilla * sale)


# ── Preparar y pintar ───────────────────────────────────────────────────────────────────────────────────────────────
def _preparar(c):
    u, op = c.u, c.op
    n = _entero(op.get('billetes'), 40, 0, 80)
    nd = _entero(op.get('delante'), 3, 0, 8)
    momento = max(0.0, _num(op.get('momento'), 0.0))
    cara = min(max(float(c.cara[2]), 150 * u), 320 * u)     # el ancho de la cara: un billete al lado de la cabeza mide eso
    lluvia = max(0.6, c.dur - momento - 0.55)                # cuándo siguen entrando billetes por arriba
    rng = np.random.default_rng(1080)
    billetes = []
    # los de detrás: la profundidad (0 = pegado a la pared, 1 = junto a la persona) manda en el tamaño, la velocidad, la luz
    # y el desenfoque. Repartidos parejo a lo ancho y en el tiempo (más al principio, para que llueva desde el arranque)
    hondos = (np.arange(n) + rng.uniform(0, 1, n)) / max(1, n)
    rng.shuffle(hondos)
    for i in range(n):
        d = float(hondos[i])
        largo = cara * (0.62 + 0.6 * d) * rng.uniform(0.92, 1.08)
        vy = (520 + 430 * d) * u * rng.uniform(0.9, 1.1)
        x0 = (((i * 0.618034) % 1.0) * 1.1 - 0.05 + rng.uniform(-0.03, 0.03)) * c.W
        # los primeros ya van cayendo al arrancar (aparecen con el fundido): llueve desde el primer momento
        llega = -ANTES + (lluvia + ANTES) * ((i + rng.uniform(0, 0.9)) / max(1, n)) ** 1.25
        sigma = 1.8 * u * (1 - d) ** 1.6
        billetes.append(_nuevo_billete(rng, largo, vy, x0, llega, sigma, 0.8 + 0.2 * d))
        billetes[-1]['hondo'] = d
    billetes.sort(key=lambda b: b['L'])                      # los de más atrás, primero
    # los de delante: grandes, rápidos y desenfocados, por los lados
    frente = []
    cx = float(c.cara[0])
    primero = -1 if cx > c.W / 2 else 1                     # el primero, por el lado donde hay más sitio
    for j in range(nd):
        largo = cara * rng.uniform(1.75, 2.15)
        lado = primero * (1 if j % 2 == 0 else -1)
        x0 = (0.12 + rng.uniform(-0.04, 0.06)) * c.W if lado < 0 else (0.88 + rng.uniform(-0.06, 0.04)) * c.W
        llega = lluvia * (0.06 + 0.8 * (j + rng.uniform(0.1, 0.6)) / max(1, nd))
        vy = rng.uniform(1150, 1350) * u
        b = _nuevo_billete(rng, largo, vy, x0, llega, rng.uniform(3.0, 4.4) * u, 1.02, delante=True)
        b['amp'] *= 0.5
        b['deriva'] = -lado * abs(b['deriva']) * 0.4                     # se abren un poco hacia fuera, nunca hacia la cara
        frente.append(b)
    mayor = max([b['L'] for b in billetes + frente] or [cara])
    e = {'billetes': billetes, 'frente': frente, 'momento': momento,
         'niveles': _texturas(min(mayor * 1.05, 900 * u))}
    e['cifra'] = _preparar_cifra(c, e)
    return e


def dibujar(c):
    if 'dinero' not in c.estado:
        c.estado['dinero'] = _preparar(c)
    e = c.estado['dinero']
    u = c.u
    tau = c.t - e['momento']
    if tau < 0:
        return
    fade = B.tramo(tau, 0, 0.3) * B.suave(B.tramo(c.queda, 0, SALE))
    if fade <= 0.002:
        return
    B.oscurecer(c, OSCURO * fade)

    # los de detrás: todos en una capa (y sus sombras en otra) y después, una sola vez, detrás de la persona
    H, W = c.H, c.W
    if 'lienzo' not in e or e['lienzo'].shape[:2] != (H, W):
        e['lienzo'] = np.zeros((H, W, 4), np.float32)
        e['sombra'] = np.zeros((H, W), np.float32)
    lienzo, sombra = e['lienzo'], e['sombra']
    lienzo.fill(0)
    sombra.fill(0)
    caja = None
    sdx, sdy = int(round(10 * u)), int(round(22 * u))
    for b in e['billetes']:
        r = _pintar_billete(b, tau, e, c)
        if r is None:
            continue
        capa, x0, y0 = r
        hecho = _sobre(lienzo, capa, x0, y0)
        if hecho is None:
            continue
        X0, Y0, X1, Y1 = hecho
        caja = hecho if caja is None else (min(caja[0], X0), min(caja[1], Y0), max(caja[2], X1), max(caja[3], Y1))
        # su sombra en la pared, un poco abajo y a la derecha (la luz viene de arriba a la izquierda)
        h, w = capa.shape[:2]
        sx0, sy0 = x0 + sdx, y0 + sdy
        A0, B0, A1, B1 = max(0, sx0), max(0, sy0), min(W, sx0 + w), min(H, sy0 + h)
        if A1 > A0 and B1 > B0:
            s = sombra[B0:B1, A0:A1]
            np.maximum(s, capa[B0 - sy0:B1 - sy0, A0 - sx0:A1 - sx0, 3] * np.float32(0.55 + 0.45 * b['hondo']), out=s)
    if caja is not None:
        X0, Y0, X1, Y1 = caja
        X1, Y1 = min(W, X1 + sdx + int(30 * u)), min(H, Y1 + sdy + int(30 * u))
        zona = c.img[Y0:Y1, X0:X1]
        m = c.mascara[Y0:Y1, X0:X1]
        fuera = (1.0 - m)[..., None]
        sm = cv2.GaussianBlur(sombra[Y0:Y1, X0:X1], (0, 0), 9 * u)
        zona *= 1.0 - (np.float32(SOMBRA * fade) * sm)[..., None] * fuera
        capa = lienzo[Y0:Y1, X0:X1]
        al = capa[..., 3] * np.float32(fade)
        # el borde de la persona, con su color de verdad (sin el filo de la pared) donde pasa un billete por detrás
        borde = (m > 0.004) & (m < 0.996) & (al > 0.003)
        antes = None
        if borde.any():
            filas, cols = np.flatnonzero(borde.any(axis=1)), np.flatnonzero(borde.any(axis=0))
            fr, aire = int(math.ceil(4 * u)), int(math.ceil(64 * u))
            bx0, bx1 = max(0, X0 + int(cols[0]) - fr), min(W, X0 + int(cols[-1]) + 1 + fr)
            by0, by1 = max(0, Y0 + int(filas[0]) - fr), min(H, Y0 + int(filas[-1]) + 1 + fr)
            ax0, ay0, ax1, ay1 = max(0, bx0 - aire), max(0, by0 - aire), min(W, bx1 + aire), min(H, by1 + aire)
            F, _ = B.color_persona(c.img[ay0:ay1, ax0:ax1].copy(), c.mascara[ay0:ay1, ax0:ax1], u)
            antes = (F[by0 - ay0:by1 - ay0, bx0 - ax0:bx1 - ax0] - c.img[by0:by1, bx0:bx1], bx0, by0, bx1, by1)
        k = (al * m)[..., None]
        zona *= (1.0 - al[..., None] * fuera)
        zona += capa[..., :3] * np.float32(fade) * fuera
        if antes is not None:
            dF, bx0, by0, bx1, by1 = antes
            zona[by0 - Y0:by1 - Y0, bx0 - X0:bx1 - X0] += dF * k[by0 - Y0:by1 - Y0, bx0 - X0:bx1 - X0]

    # los de delante: encima de todo, sin pisar la cara
    if e['frente']:
        cx, cy, ac = (float(v) for v in c.cara)
        corona, barbilla, h_izq, h_der = _cabeza(c)
        cara = (min(h_izq, cx - 0.7 * ac) - 24 * u, corona - 30 * u, max(h_der, cx + 0.7 * ac) + 24 * u, barbilla + 20 * u)
        for b in sorted(e['frente'], key=lambda b: b['L']):
            r = _pintar_billete(b, tau, e, c, cara=cara)
            if r is None:
                continue
            capa, x0, y0 = r
            h, w = capa.shape[:2]
            X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
            if X1 <= X0 or Y1 <= Y0:
                continue
            trozo = capa[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] * np.float32(fade)
            zona = c.img[Y0:Y1, X0:X1]
            zona *= (1.0 - trozo[..., 3:4])
            zona += trozo[..., :3]

    # la cantidad, encima de todo
    _pintar_cifra(c, e, tau, fade)
