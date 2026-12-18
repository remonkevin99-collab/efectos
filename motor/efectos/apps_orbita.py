"""apps-orbita: «Las apps te rodean». Los iconos de tus apps giran en un anillo inclinado a tu alrededor y, al final, una
sale delante, grande, con brillo y chispas.

Cómo se ve:
  - cada icono es una ficha cuadrada redondeada en 3D: el logo, un brillo arriba, un filo claro, su canto debajo (del color
    de la app, más oscuro) y su sombra suave;
  - giran en un anillo inclinado (sube un poco por la derecha) que marca una línea de luz fina con un brillo suave, unas
    lucecitas que lo recorren y una estela detrás de cada icono. El anillo se dibuja al empezar y los iconos entran
    creciendo, uno detrás de otro;
  - por detrás (arriba del anillo) los iconos son más pequeños, algo desenfocados y más oscuros, y van DETRÁS de ti: los
    tapa tu silueta de verdad, con el color de verdad de tu borde (sin el filo de la pared alrededor del pelo, la gorra, la
    oreja o los dedos). La mitad de atrás de la línea de luz y sus estelas, también;
  - por delante (abajo, sobre el pecho) son más grandes y van encima, pero nunca sobre tu cara: si uno la pisaría, baja;
  - en `momento`, la `estrella` (Claude) se suelta del anillo y se queda delante, más grande, en el pecho (o a un lado), con
    un brillo cálido detrás, un aro que sale y chispas. Las demás se apagan un poco y se van encogiéndose, y el anillo se
    apaga;
  - al final, la estrella se va con un fundido.

El anillo sigue a la persona (la cara, ya suavizada por el motor) y su tamaño se fija al empezar. Siempre dentro de la zona
segura (x de 60 a 1020 a 1080 de ancho).

    .venv/bin/python efectos.py apps-orbita tu_video.mp4 --desde 1 --hasta 4.6 --op logos=mis-logos
    .venv/bin/python efectos.py apps-orbita tu_video.mp4 --desde 1 --hasta 4.6 --op logos=mis-logos --op estrella=Claude
        --op apps="CapCut|Premiere|InShot|Canva|Claude" --op sitio=pecho
"""
import math

import cv2
import numpy as np
from PIL import Image, ImageFilter, ImageOps

import base as B
from efectos import orbita as O
from efectos import top_10 as T

NOMBRE = 'apps-orbita'
DESCRIPCION = ('Los iconos de tus apps giran en un anillo a tu alrededor, por detrás de ti y por delante sin taparte la cara, '
               'y al final una sale delante, grande, con brillo y chispas')
OPCIONES = {
    'logos': '',                                    # la carpeta con un logo por app (capcut.png, claude.jpg…); sin logo, la inicial
    'apps': 'CapCut|Premiere|InShot|Canva|Claude',  # las que giran (de 3 a 7), separadas por «|»
    'estrella': 'Claude',                           # la que sale delante al final (vacío: ninguna)
    'momento': '',                                  # cuándo sale la estrella (segundos desde que empieza); vacío: al 50 %
    'sitio': 'pecho',                               # dónde se queda la estrella: pecho, izquierda o derecha
    'tamano': '160',                                # el lado de un icono en el lado del anillo (a 1080 de ancho)
    'velocidad': '1',                               # 1 = una vuelta cada 4,5 s; 2, el doble de rápido; negativo, al revés
    'luz': '#FFE7A3',                               # el color de la línea de luz del anillo
}
DURACION = 3.6

INCLINACION = -3.0      # grados: el anillo sube apenas por la derecha (más, y el lado izquierdo baja hasta el hombro: el
                        # icono que cruza ahí de delante a detrás pisaría el hombro al cambiar y se vería el salto)
VUELTA = 4.5            # segundos por vuelta con velocidad 1
MARGEN = 60.0           # la zona segura (a 1080 de ancho)
CRECE_Z = 0.25          # por delante, un 25 % más grandes; por detrás, un 25 % más pequeños
APRIETA = 0.16          # en los lados se estrechan un poco (como si giraran)
OSCURO_ATRAS = 0.4      # cuánto se oscurecen los de más atrás
ESTRELLA = 1.55         # la estrella, veces el tamaño del lado
VIAJA = 0.7             # lo que tarda la estrella en llegar a su sitio
SALE = 0.3              # el fundido del final
ABAJO = 0.3             # por delante, el anillo baja un 30 % más de lo que sube por detrás (un huevo suave): lo de delante
                        # pasa por el pecho, lejos de la cara


# ── Las fichas ──────────────────────────────────────────────────────────────────────────────────────────────────────
def _num(v, defecto):
    try:
        return float(str(v).strip().replace(',', '.'))
    except (TypeError, ValueError):
        return float(defecto)


def _cara_logo(img, nombre, n):
    """La cara del icono (n × n), sin esquinas todavía: el logo llenándola (si trae sus esquinas redondeadas o un filo, se
    amplía un poco para que no se vean dos) o, sin logo, la inicial sobre un degradado oscuro."""
    if img is None:
        cara = T._relleno(n, n, [(0.0, (78, 78, 102)), (1.0, (28, 28, 40))], Image.new('L', (n, n), 255))
        letra = next((ch.upper() for ch in nombre if ch.isalnum()), '')
        if letra:
            T._escribir(cara, letra, 0.52 * n, 'extrabold', n / 2, n / 2, (255, 255, 255, 255), 'm')
        return cara
    a = np.asarray(img.split()[3])
    esquinas = [a[2, 2], a[2, -3], a[-3, 2], a[-3, -3]]
    zoom = 1.07 if min(esquinas) < 128 else 1.0
    m = int(round(n * zoom))
    grande = ImageOps.fit(img, (m, m), Image.LANCZOS)
    o = (m - n) // 2
    cara = Image.new('RGBA', (n, n), (255, 255, 255, 255))
    cara.alpha_composite(grande.crop((o, o, o + n, o + n)))
    return cara


def _color_canto(cara):
    """El canto: el color de abajo del icono, más oscuro."""
    a = np.asarray(cara.convert('RGB'), np.float32)
    h = a.shape[0]
    col = a[int(0.82 * h):, :].reshape(-1, 3).mean(0)
    return tuple(int(v) for v in np.clip(col * 0.55, 0, 255))


def _ficha(img, nombre, lado, u, borrosa=0.0):
    """El icono en 3D, de lado `lado`, en una capa premultiplicada (con su sombra): la cara con el logo, un brillo arriba,
    un filo claro y su canto debajo. El centro de la capa es el centro de la cara. `borrosa`: un desenfoque (los de atrás)."""
    n = max(8, int(round(lado)))
    r = 0.225 * n
    canto = max(3, int(round(0.065 * n)))
    cara = _cara_logo(img, nombre, n)
    forma = B.caja(n, n, r, (255, 255, 255, 255)).split()[3]
    # el brillo: arriba fuerte, a la mitad nada y abajo un poco de sombra (como un icono de cristal)
    ys = np.linspace(0.0, 1.0, n, dtype=np.float32)[:, None]
    luz = np.interp(ys, [0.0, 0.38, 0.52, 1.0], [0.42, 0.10, 0.0, 0.0]).astype(np.float32)
    som = np.interp(ys, [0.0, 0.55, 1.0], [0.0, 0.0, 0.12]).astype(np.float32)
    arr = np.asarray(cara, np.float32)
    arr[..., :3] = arr[..., :3] * (1 - luz - som)[..., None] + 255 * luz[..., None]
    cara = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA')
    cara.putalpha(forma)
    # un brillo de cristal en la parte de arriba, más marcado
    gl = Image.new('L', (n, n), 0)
    gl.paste(B.caja(0.84 * n, 0.3 * n, r, (255, 255, 255, 255)).split()[3], (int(0.08 * n), int(0.05 * n)))
    gl = np.asarray(gl, np.float32) * np.clip(1 - (ys - 0.05) / 0.3, 0, 1) * 0.30
    capa_gl = np.zeros((n, n, 4), np.uint8)
    capa_gl[..., :3] = 255
    capa_gl[..., 3] = np.clip(gl, 0, 255).astype(np.uint8)
    cara.alpha_composite(Image.fromarray(capa_gl, 'RGBA'))
    cara.alpha_composite(B.caja(n, n, r, (0, 0, 0, 0), borde=(255, 255, 255, 72), grosor=max(1.0, 0.012 * n)))
    # el canto debajo y la capa con el mismo aire arriba (su centro es el de la cara)
    capa = Image.new('RGBA', (n, n + 2 * canto), (0, 0, 0, 0))
    capa.alpha_composite(B.caja(n, n, r, _color_canto(cara) + (255,)), (0, 2 * canto))
    capa.alpha_composite(cara, (0, canto))
    if borrosa > 0:
        pad = int(math.ceil(3 * borrosa))
        grande = Image.new('RGBA', (capa.width + 2 * pad, capa.height + 2 * pad), (0, 0, 0, 0))
        grande.alpha_composite(capa, (pad, pad))
        capa = grande.filter(ImageFilter.GaussianBlur(borrosa))
    return O._premultiplicada(B.con_sombra(capa, 0.11 * n, 0.08 * n, 110))


# ── Poner una capa con escala distinta en x y en y ─────────────────────────────────────────────────────────────────
def _matriz(capa, cx, cy, sx, sy, giro, X0, Y0):
    h, w = capa.shape[:2]
    th = math.radians(giro)
    co, si = math.cos(th), math.sin(th)
    M = np.array([[co * sx, -si * sy, 0.0], [si * sx, co * sy, 0.0]], np.float64)
    M[0, 2] = cx - X0 - (M[0, 0] * (w - 1) / 2 + M[0, 1] * (h - 1) / 2)
    M[1, 2] = cy - Y0 - (M[1, 0] * (w - 1) / 2 + M[1, 1] * (h - 1) / 2)
    return M


def _caja(capa, cx, cy, sx, sy, giro, W, H):
    h, w = capa.shape[:2]
    th = math.radians(giro)
    co, si = abs(math.cos(th)), abs(math.sin(th))
    bw, bh = w * sx * co + h * sy * si, w * sx * si + h * sy * co
    X0, Y0 = max(0, int(math.floor(cx - bw / 2)) - 2), max(0, int(math.floor(cy - bh / 2)) - 2)
    X1, Y1 = min(W, int(math.ceil(cx + bw / 2)) + 2), min(H, int(math.ceil(cy + bh / 2)) + 2)
    return (X0, Y0, X1, Y1) if X1 > X0 and Y1 > Y0 else None


def _hecha(capas, cx, cy, sx, sy, giro, caja):
    """Las capas (premultiplicadas) puestas en la caja, con decimales; varias: [(capa, peso)] mezcladas (de nítida a borrosa
    sin que se transparente en medio)."""
    X0, Y0, X1, Y1 = caja
    suma = None
    for capa, peso in capas:
        if peso <= 0.002:
            continue
        M = _matriz(capa, cx, cy, sx, sy, giro, X0, Y0)
        hecha = cv2.warpAffine(capa, M, (X1 - X0, Y1 - Y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                               borderValue=(0, 0, 0, 0))
        hecha *= np.float32(peso)
        suma = hecha if suma is None else cv2.add(suma, hecha)
    return suma


def _encima(dest, capa_pm, alfa=1.0, brillo=1.0):
    """`capa_pm` (premultiplicada) encima de `dest` (RGB o RGBA premultiplicado, del mismo tamaño)."""
    if capa_pm is None or alfa <= 0.003:
        return
    a = capa_pm[..., 3:4] * np.float32(alfa)
    rgb = capa_pm[..., :3] * np.float32(alfa * brillo)
    if dest.shape[2] == 4:
        dest[..., :3] *= (1.0 - a)
        dest[..., :3] += rgb
        dest[..., 3:4] = dest[..., 3:4] * (1.0 - a) + a
    else:
        dest *= (1.0 - a)
        dest += rgb


# ── Preparar ────────────────────────────────────────────────────────────────────────────────────────────────────────
def _preparar(c):
    u, op = c.u, c.op
    nombres = [s.strip() for s in str(op.get('apps') or '').split('|') if s.strip()]
    estrella = str(op.get('estrella') or '').strip()
    if estrella and not any(T._normal(w) == T._normal(estrella) for w in nombres):
        nombres.append(estrella)
    if len(nombres) < 3:
        for extra in ('CapCut', 'Premiere', 'InShot'):
            if len(nombres) >= 3:
                break
            if extra not in nombres:
                nombres.append(extra)
    if len(nombres) > 7:
        print('  Aviso (apps-orbita): como mucho 7 apps; van las 7 primeras.')
        nombres = nombres[:7]
    logos = T._logos(op.get('logos'))
    S = max(40.0, _num(op.get('tamano'), 160)) * u
    fichas = []
    for w in nombres:
        img = logos.get(T._normal(w))
        color = np.asarray(_cara_logo(img, w, 64).convert('RGB'), np.float32).reshape(-1, 3).mean(0)
        fichas.append({'nombre': w, 'color': color,
                       'nitida': _ficha(img, w, S * (1 + CRECE_Z), u),
                       'borrosa': _ficha(img, w, S * (1 - CRECE_Z) * 1.04, u, borrosa=1.3 * u),
                       'grande': _ficha(img, w, S * ESTRELLA, u)})
    k_est = next((k for k, w in enumerate(nombres) if estrella and T._normal(w) == T._normal(estrella)), -1)
    momento = str(op.get('momento') or '').strip()
    t_est = _num(momento, 0.5 * c.dur) if momento else 0.5 * c.dur
    t_est = min(max(0.8, t_est), max(0.8, c.dur - 1.2))
    vel = _num(op.get('velocidad'), 1.0)
    w_ang = 2 * math.pi * vel / VUELTA
    n = len(nombres)
    # la estrella llega por delante justo cuando se suelta (un poco antes del centro, hacia donde gira)
    sentido = 1.0 if w_ang >= 0 else -1.0
    th_est = math.pi / 2 - 0.28 * sentido
    th0 = [th_est - w_ang * t_est + 2 * math.pi * (j - k_est) / n if k_est >= 0 else 2 * math.pi * j / n + 0.35
           for j in range(n)]
    sitio = str(op.get('sitio') or 'pecho').strip().lower()
    luz = B.color(op.get('luz') or OPCIONES['luz'])
    cal = fichas[k_est]['color'] if k_est >= 0 else np.array([255.0, 170.0, 90.0])
    calido = tuple(int(v) for v in np.clip(cal * 255.0 / max(1.0, float(cal.max())), 0, 255))   # su color, a tope
    # el brillo (una luz suave y redonda) detrás de la estrella
    R = int(round(1.25 * S * ESTRELLA))
    yy, xx = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
    d = np.sqrt(xx * xx + yy * yy) / R
    glow = (np.clip(1 - d, 0, 1) ** 1.4)[..., None] * (np.array(calido, np.float32) / 255.0)
    chispa = T._chispa(40 * u)
    # y un brillo pegado a la ficha (su forma, desenfocada), como la luz que suelta un icono encendido
    borde = None
    if k_est >= 0:
        a = fichas[k_est]['grande'][..., 3]
        pad = int(math.ceil(40 * u))
        a = np.pad(a, pad)
        a = cv2.GaussianBlur(cv2.dilate(a, np.ones((5, 5), np.uint8)), (0, 0), 16 * u)
        borde = np.clip(a * 1.15, 0, 1)[..., None] * (np.array(calido, np.float32) / 255.0)
    return {'n': n, 'S': S, 'fichas': fichas, 'k_est': k_est, 't_est': t_est, 'w': w_ang, 'th0': th0,
            'sitio': sitio, 'fw': float(c.cara[2]), 'luz': np.array(luz[:3], np.float32) / 255.0,
            'glow': glow.astype(np.float32), 'borde': None if borde is None else borde.astype(np.float32),
            'chispa': chispa,
            'onda_lado': S * ESTRELLA}


# ── El anillo ───────────────────────────────────────────────────────────────────────────────────────────────────────
def _geometria(c, e):
    """El anillo de este cuadro: centro (ex, ey) y radios (rx, ry). Sigue a la cara; el tamaño, fijo desde el principio."""
    u = c.u
    fw, S = e['fw'], e['S']
    cx, cy, _ = (float(v) for v in c.cara)
    ry = 0.72 * fw
    ey = cy + 0.25 * fw                 # a la altura de la barbilla: los lados del anillo (donde cada icono pasa de delante a
                                        # detrás) quedan junto al cuello, fuera de los hombros
    medio = 0.5 * S * (1 - APRIETA) + 10 * u                  # medio icono en el lado (estrecho), con un poco de aire
    rx_max = (c.W - 2 * MARGEN * u) / 2 - medio
    rx = min(1.35 * fw + 0.5 * S, rx_max)
    lo, hi = MARGEN * u + rx + medio, c.W - MARGEN * u - rx - medio
    ex = min(max(cx, lo), hi) if lo <= hi else c.W / 2
    # que el de delante (y la estrella) no bajen de la zona de los textos
    ey = min(ey, 1500 * u - ry)
    return ex, ey, rx, ry


def _punto(ex, ey, rx, ry, th):
    fi = math.radians(INCLINACION)
    z = math.sin(th)
    X, Y = rx * math.cos(th), ry * z + ABAJO * ry * (z + z * z) / 2
    return ex + X * math.cos(fi) - Y * math.sin(fi), ey + X * math.sin(fi) + Y * math.cos(fi), math.sin(th)


def _pintar_anillo(c, e, geo, t, alfa_anillo, recorrido, caja, atras):
    """La línea de luz del anillo (la mitad de atrás o la de delante), con su brillo, las lucecitas y las estelas de los
    iconos, en una capa premultiplicada del tamaño de `caja`."""
    u = c.u
    ex, ey, rx, ry = geo
    X0, Y0, X1, Y1 = caja
    w, h = X1 - X0, Y1 - Y0
    brillo = np.zeros((h, w), np.uint8)
    nucleo = np.zeros((h, w), np.uint8)
    F = 16.0                                                  # coordenadas con decimales (shift=4)

    def pt(th):
        x, y, z = _punto(ex, ey, rx, ry, th)
        return (int(round((x - X0) * F)), int(round((y - Y0) * F))), z

    def de_su_lado(z):
        return (z < 0) == atras

    # la línea: se dibuja al empezar (`recorrido` de 0 a 1), desde la izquierda
    pasos = 240
    a0 = math.pi
    previo = None
    for i in range(pasos + 1):
        th = a0 + 2 * math.pi * recorrido * i / pasos
        p, z = pt(th)
        if previo is not None and de_su_lado(0.5 * (z + previo[1])):
            cv2.line(nucleo, previo[0], p, 255, max(1, int(round((2.6 if not atras else 2.0) * u))), cv2.LINE_AA, 4)
            cv2.line(brillo, previo[0], p, 150, max(1, int(round(10 * u))), cv2.LINE_AA, 4)
        previo = (p, z)
        if recorrido <= 0:
            break
    # las estelas: detrás de cada icono, siguiendo el anillo, suaves y que se apagan
    sentido = 1.0 if e['w'] >= 0 else -1.0
    for j, (th, alfa, _) in enumerate(e['_angulos']):
        if alfa <= 0.02 or j == e.get('_suelta', -1):
            continue
        for k in range(18):
            f0, f1 = k / 18, (k + 1) / 18
            ta = th - sentido * (0.10 + 0.55 * f0)
            tb = th - sentido * (0.10 + 0.55 * f1)
            pa, za = pt(ta)
            pb, zb = pt(tb)
            if de_su_lado(0.5 * (za + zb)):
                v = int(round(200 * alfa * (1 - f0) ** 1.4))
                if v > 0:
                    grosor = max(1, int(round((0.14 + 0.04 * za) * e['S'])))
                    cv2.line(brillo, pa, pb, v, grosor, cv2.LINE_AA, 4)
    # las lucecitas: puntos que recorren el anillo despacio y titilan
    for k in range(18):
        th = 2 * math.pi * k / 18 + 0.55 * e['w'] * t + 0.4 * math.sin(k * 1.7)
        if (th - a0) % (2 * math.pi) > 2 * math.pi * recorrido:
            continue
        p, z = pt(th)
        if not de_su_lado(z):
            continue
        tit = 0.55 + 0.45 * math.sin(2 * math.pi * (0.7 * t + k * 0.37))
        radio = int(round((2.2 + 1.8 * (z + 1) / 2) * u * F))
        cv2.circle(nucleo, p, radio, int(255 * tit), -1, cv2.LINE_AA, 4)
        cv2.circle(brillo, p, radio * 3, int(200 * tit), -1, cv2.LINE_AA, 4)
    b = cv2.GaussianBlur(brillo.astype(np.float32) / 255.0, (0, 0), 6 * u)
    n_ = cv2.GaussianBlur(nucleo.astype(np.float32) / 255.0, (0, 0), 0.6 * u)
    k_atras = 0.55 if atras else 1.0
    ab = np.clip(b * 0.55 * alfa_anillo * k_atras, 0, 1)
    an = np.clip(n_ * 0.85 * alfa_anillo * k_atras, 0, 1)
    capa = np.zeros((h, w, 4), np.float32)
    blanco = np.array([1.0, 0.98, 0.93], np.float32)
    capa[..., :3] = ab[..., None] * e['luz'] + an[..., None] * blanco
    capa[..., 3] = 1 - (1 - ab) * (1 - an)
    capa[..., :3] = np.minimum(capa[..., :3], capa[..., 3:4])
    return capa


# ── Cada cuadro ─────────────────────────────────────────────────────────────────────────────────────────────────────
def dibujar(c):
    if 'apps' not in c.estado:
        c.estado['apps'] = _preparar(c)
    e = c.estado['apps']
    u, t = c.u, c.t
    S, n = e['S'], e['n']
    geo = _geometria(c, e)
    ex, ey, rx, ry = geo
    cx, cy, _ = (float(v) for v in c.cara)
    fw = e['fw']
    fuera = B.suave(B.tramo(c.queda, 0, SALE))
    t_est, k_est = e['t_est'], e['k_est']
    k_suelta = B.suave(B.tramo(t, t_est, t_est + VIAJA)) if k_est >= 0 else 0.0
    apaga = B.tramo(t, t_est, t_est + 0.4) if k_est >= 0 else 0.0                     # las demás, un poco más oscuras
    se_van = B.suave(B.tramo(t, t_est + 0.55, t_est + 1.15)) if k_est >= 0 else 0.0   # y se van
    alfa_anillo = B.tramo(t, 0, 0.3) * (1 - se_van) * fuera
    recorrido = B.sale(B.tramo(t, 0.0, 0.7))
    caja_cara = (cx - 0.62 * fw - 14 * u, cy - 0.9 * fw, cx + 0.62 * fw + 14 * u, cy + 0.62 * fw)

    # dónde va cada icono
    iconos = []
    angulos = []
    for j in range(n):
        th = e['th0'][j] + e['w'] * t
        ent = B.tramo(t, 0.08 * j, 0.08 * j + 0.5)
        crece = B.rebote(ent, 1.0)
        alfa = min(1.0, ent * 3.0) * fuera
        x, y, z = _punto(ex, ey, rx, ry, th)
        esc = crece * (1 + CRECE_Z * z)
        sx = 1 - APRIETA * abs(math.cos(th))
        giro = 0.5 * INCLINACION + 7.0 * math.cos(th)
        brillo = 1.0 - OSCURO_ATRAS * ((1 - (z + 1) / 2) ** 1.2)
        estrella = j == k_est and k_suelta > 0
        if j == k_est:
            alfa_est = alfa
        else:
            brillo *= 1 - 0.35 * apaga
            esc *= 1 - 0.4 * se_van
            alfa *= 1 - se_van
        angulos.append((th, alfa if not estrella else 0.0, z))
        if estrella:                                            # se suelta y va a su sitio, delante
            if e['sitio'] in ('izquierda', 'derecha'):
                lado = -1 if e['sitio'] == 'izquierda' else 1
                tx, ty, _ = _punto(ex, ey, rx, ry, math.pi / 2 - lado * 0.75)
            else:
                tx = ex
                ty = ey + 0.62 * ry
            ty = max(ty, cy + 0.62 * fw + 0.5 * S * ESTRELLA + 24 * u)            # nunca en la cara
            ty = min(ty, 1560 * u - 0.5 * S * ESTRELLA)
            x = B.mezclar(x, tx, k_suelta)
            y = B.mezclar(y, ty, k_suelta)
            esc = B.mezclar(esc, ESTRELLA, k_suelta)
            sx = B.mezclar(sx, 1.0, k_suelta)
            giro = B.mezclar(giro, -3.0, k_suelta)
            brillo = B.mezclar(brillo, 1.0, k_suelta)
            z = max(z, 0.5)
            alfa = alfa_est
        if alfa <= 0.003 or esc <= 0.01:
            continue
        delante = z >= 0
        if delante and not estrella:                            # nunca encima de la cara: si la pisaría, baja (poco a poco,
            hw = 0.5 * esc * S * sx + 8 * u                     # según lo que la pisa: sin saltos)
            hh = 0.5 * esc * S + 8 * u
            solape = min(x + hw, caja_cara[2]) - max(x - hw, caja_cara[0])
            if solape > 0:
                y += max(0.0, caja_cara[3] - (y - hh)) * min(1.0, solape / (30 * u)) * min(1.0, z * 4)
        iconos.append({'j': j, 'x': x, 'y': y, 'z': z, 'esc': esc, 'sx': sx, 'giro': giro, 'alfa': alfa,
                       'brillo': brillo, 'delante': delante, 'estrella': estrella})
    e['_angulos'] = angulos
    e['_suelta'] = k_est if k_suelta > 0 else -1

    # 1) DETRÁS de la persona: la mitad de atrás del anillo, sus estelas y los iconos de atrás, en una capa, y esa capa
    #    debajo de la persona (su silueta la tapa, con el color de verdad de su borde)
    m_anillo = int(math.ceil(0.9 * S))
    caja_an = (max(0, int(ex - rx - m_anillo)), max(0, int(ey - ry - 1.2 * S)), min(c.W, int(ex + rx + m_anillo)),
               min(c.H, int(ey + ry + 1.4 * S)))
    X0, Y0, X1, Y1 = caja_an
    lienzo = _pintar_anillo(c, e, geo, t, alfa_anillo, recorrido, caja_an, atras=True)
    for ic in sorted([i for i in iconos if not i['delante']], key=lambda i: i['z']):
        _icono_en(c, e, ic, lienzo, caja_an)
    _detras(c, lienzo, caja_an)

    # 2) DELANTE: la mitad de delante del anillo y los iconos de delante (de atrás hacia delante), y la estrella
    zona = c.img[Y0:Y1, X0:X1]
    _encima(zona, _pintar_anillo(c, e, geo, t, alfa_anillo, recorrido, caja_an, atras=False))
    for ic in sorted([i for i in iconos if i['delante'] and not i['estrella']], key=lambda i: i['z']):
        _icono_en(c, e, ic, None, None)
    for ic in [i for i in iconos if i['estrella']]:
        _estrella(c, e, ic, t, k_suelta, fuera)


def _icono_en(c, e, ic, lienzo, caja):
    """Pone un icono en el cuadro (lienzo None) o en el lienzo de detrás (premultiplicado, en `caja`)."""
    f = e['fichas'][ic['j']]
    S = e['S']
    if ic['estrella']:
        capas = [(f['grande'], 1.0)]
        base = S * ESTRELLA
    else:
        atras = B.tramo(-ic['z'], 0.15, 0.6)                  # de nítida a borrosa al irse atrás
        capas = [(f['nitida'], 1 - atras), (f['borrosa'], atras)]
        base = None
    hechas = []
    for capa, peso in capas:
        if peso <= 0.002:
            continue
        lado = (S * ESTRELLA) if ic['estrella'] else (S * (1 + CRECE_Z) if capa is f['nitida'] else S * (1 - CRECE_Z) * 1.04)
        k = ic['esc'] * S / lado if not ic['estrella'] else ic['esc'] * S / base
        hechas.append((capa, peso, k))
    if not hechas:
        return
    W, H = (c.W, c.H) if lienzo is None else (caja[2] - caja[0], caja[3] - caja[1])
    ox, oy = (0, 0) if lienzo is None else (caja[0], caja[1])
    cajas = [_caja(capa, ic['x'] - ox, ic['y'] - oy, k * ic['sx'], k, ic['giro'], W, H) for capa, _, k in hechas]
    cajas = [b for b in cajas if b]
    if not cajas:
        return
    bx = (min(b[0] for b in cajas), min(b[1] for b in cajas), max(b[2] for b in cajas), max(b[3] for b in cajas))
    suma = None
    for capa, peso, k in hechas:
        h = _hecha([(capa, peso)], ic['x'] - ox, ic['y'] - oy, k * ic['sx'], k, ic['giro'], bx)
        if h is not None:
            suma = h if suma is None else cv2.add(suma, h)
    if suma is None:
        return
    dest = c.img[bx[1]:bx[3], bx[0]:bx[2]] if lienzo is None else lienzo[bx[1]:bx[3], bx[0]:bx[2]]
    _encima(dest, suma, ic['alfa'], ic['brillo'])


def _detras(c, lienzo, caja):
    """El lienzo (premultiplicado) DETRÁS de la persona: donde está ella, la tapa; en su borde, con su color de verdad
    (`B.color_persona`), así no queda el filo de la pared alrededor del pelo, la gorra, la oreja o los dedos."""
    u = c.u
    X0, Y0, X1, Y1 = caja
    al = lienzo[..., 3]
    if float(al.max()) <= 0.003:
        return
    zona = c.img[Y0:Y1, X0:X1]
    m = c.mascara[Y0:Y1, X0:X1]
    fuera = (1.0 - m)[..., None]
    borde = (m > 0.004) & (m < 0.996) & (al > 0.003)
    antes = None
    if borde.any():
        filas, cols = np.flatnonzero(borde.any(axis=1)), np.flatnonzero(borde.any(axis=0))
        fr, aire = int(math.ceil(4 * u)), int(math.ceil(64 * u))
        bx0, bx1 = max(0, X0 + int(cols[0]) - fr), min(c.W, X0 + int(cols[-1]) + 1 + fr)
        by0, by1 = max(0, Y0 + int(filas[0]) - fr), min(c.H, Y0 + int(filas[-1]) + 1 + fr)
        ax0, ay0, ax1, ay1 = max(0, bx0 - aire), max(0, by0 - aire), min(c.W, bx1 + aire), min(c.H, by1 + aire)
        Fp, _ = B.color_persona(c.img[ay0:ay1, ax0:ax1].copy(), c.mascara[ay0:ay1, ax0:ax1], u)
        antes = (Fp[by0 - ay0:by1 - ay0, bx0 - ax0:bx1 - ax0] - c.img[by0:by1, bx0:bx1], bx0, by0, bx1, by1)
    k = (al * m)[..., None]
    zona *= (1.0 - al[..., None] * fuera)
    zona += lienzo[..., :3] * fuera
    if antes is not None:
        dF, bx0, by0, bx1, by1 = antes
        zona[by0 - Y0:by1 - Y0, bx0 - X0:bx1 - X0] += dF * k[by0 - Y0:by1 - Y0, bx0 - X0:bx1 - X0]


def _estrella(c, e, ic, t, k_suelta, fuera):
    """La estrella: su brillo cálido detrás (luz que se suma), la ficha grande, un aro que sale al llegar y las chispas."""
    u = c.u
    llega = e['t_est'] + VIAJA
    # el brillo de detrás: sube mientras viene y late despacio
    g = e['glow']
    R = (g.shape[0] - 1) // 2
    late = 0.9 + 0.1 * math.sin(2 * math.pi * 0.8 * max(0.0, t - llega))
    fuerza = 1.0 * k_suelta * late * fuera
    x, y = int(round(ic['x'])), int(round(ic['y']))
    X0, Y0, X1, Y1 = max(0, x - R), max(0, y - R), min(c.W, x + R + 1), min(c.H, y + R + 1)
    if fuerza > 0.003 and X1 > X0 and Y1 > Y0:
        luz = g[Y0 - (y - R):Y1 - (y - R), X0 - (x - R):X1 - (x - R)] * np.float32(fuerza)
        zona = c.img[Y0:Y1, X0:X1]
        zona += luz * (1.0 - zona)                              # como una luz (pantalla): nunca se pasa de blanco
    if e['borde'] is not None and fuerza > 0.003:               # el brillo pegado a la ficha, con su tamaño de ahora
        k = ic['esc'] / ESTRELLA
        bo = e['borde']
        hb, wb = bo.shape[:2]
        M = _matriz(bo, ic['x'], ic['y'], k, k, ic['giro'], 0, 0)
        caja = _caja(bo, ic['x'], ic['y'], k, k, ic['giro'], c.W, c.H)
        if caja is not None:
            X0, Y0, X1, Y1 = caja
            M[0, 2] -= X0
            M[1, 2] -= Y0
            luz = cv2.warpAffine(bo, M, (X1 - X0, Y1 - Y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
            zona = c.img[Y0:Y1, X0:X1]
            zona += luz * np.float32(0.9 * fuerza) * (1.0 - zona)
    _icono_en(c, e, ic, None, None)
    # el aro que sale al llegar
    kw = B.tramo(t, llega - 0.1, llega + 0.5)
    if 0 < kw < 1:
        lado = e['onda_lado'] * ic['esc'] / ESTRELLA
        aro = B.caja(lado, lado, 0.225 * lado, (0, 0, 0, 0), borde=(255, 236, 200, 255), grosor=max(1.5, 3 * u))
        B.poner(c, aro, ic['x'], ic['y'], escala=1 + 0.28 * B.sale(kw), giro=ic['giro'], alfa=(1 - kw) * 0.8 * fuera)
    # las chispas: salen una detrás de otra al llegar y vuelven a brillar de vez en cuando
    s0 = t - llega + 0.15
    lado = e['S'] * ic['esc']
    for fx, fy, k, retraso in ((-0.62, -0.5, 1.0, 0.0), (0.6, -0.56, 0.75, 0.12), (0.58, 0.58, 0.85, 0.24),
                               (-0.56, 0.6, 0.65, 0.36)):
        s = s0 - retraso
        if s < 0:
            continue
        fase = s % 1.6
        if fase >= 0.55:
            continue
        brilla = math.sin(math.pi * fase / 0.55)
        if brilla > 0.01:
            B.poner(c, e['chispa'], ic['x'] + fx * lado, ic['y'] + fy * lado, escala=k * (0.4 + 0.6 * brilla),
                    giro=45 * s, alfa=brilla * fuera)
