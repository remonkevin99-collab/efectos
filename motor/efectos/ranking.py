"""ranking: tres tarjetas de cristal en fila encima de la cabeza, MALO · BUENO · EXCELENTE, que se destapan una a una con
el logo y el nombre de cada cosa; la excelente brilla de verde, sube y crece.

Cómo se ve (copiado de un Reel hecho a mano, medido cuadro a cuadro):
  - la parte de arriba del cuadro se oscurece con un degradado negro que se apaga antes de llegar a la cara;
  - suben las tres tarjetas desde abajo, una detrás de otra y con un muelle, cada una con su palabra encima en una pastilla
    oscura (MALO, BUENO, EXCELENTE) y su reflejo debajo, como sobre un suelo de cristal;
  - el cristal es de verdad: desenfoca mucho lo que tiene detrás y le sube el color, y lleva un velo blanco en diagonal, un
    filo claro, una línea de luz arriba por dentro y su sombra;
  - dentro, el logo borroso y apagado hasta que le toca: entonces se enfoca, sale su nombre debajo, la tarjeta se enciende
    con un aro y un brillo de su color (rojo, amarillo y `color`) y un reflejo blanco la cruza en diagonal; la palabra de
    arriba se enciende del mismo color;
  - cuando se destapa la excelente, sube un poco y crece, con más brillo, y las otras dos se apagan un poco;
  - al final, todo se va con un fundido.

Nunca tapan la cara: van arriba, dentro de la zona segura de Instagram (de x 60 a 1020 y por debajo de y 220, a 1080 de
ancho). Si la cabeza está alta, la fila sube hasta el límite y las tarjetas se hacen un poco más pequeñas; pueden pisar un
poco el pelo o la gorra, nunca la frente. Si ni así caben encima, van debajo de la barbilla.

    .venv/bin/python efectos.py ranking tu_video.mp4 --op logo_1=inshot.png --op logo_2=capcut.png --op logo_3=claude.png
        --fotos 0.5,1.3,2.2,3.3
    .venv/bin/python efectos.py ranking tu_video.mp4 --op logos=mis-logos --op "nombres=InShot|CapCut|Claude"

Los logos: `logo_1`, `logo_2` y `logo_3` (la ruta de cada imagen) o `logos`, una carpeta con un logo por cosa, con su nombre
(inshot.png, capcut.png, claude.jpg…). Sin logo, la inicial del nombre en un cuadrado oscuro.

"""
import math
import os
import sys
import unicodedata

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageOps

import base as B

NOMBRE = 'ranking'
DESCRIPCION = ('Tres tarjetas de cristal encima de tu cabeza (malo, bueno, excelente) que se destapan una a una con su logo; '
               'la excelente brilla, sube y crece')
OPCIONES = {
    'etiquetas': 'MALO|BUENO|EXCELENTE',   # la palabra de encima de cada tarjeta
    'nombres': 'InShot|CapCut|Claude',     # el nombre de cada cosa (sale debajo de su logo)
    'logo_1': '',                          # la imagen del logo de cada una (png, jpg o webp; cuadrada queda mejor).
    'logo_2': '',                          # Sin imagen, la inicial del nombre en un cuadrado oscuro
    'logo_3': '',
    'logos': '',                           # o una carpeta con un logo por cosa, con su nombre (inshot.png, capcut.png…)
    'momentos': '',                        # el segundo (desde que empieza el efecto) en que se destapa cada una: «1.1|1.85|2.85».
                                           # Vacío: repartidas como en el Reel (al 26 %, 47 % y 70 % del efecto)
    'color': '#32D74B',                    # el brillo de la excelente (las otras dos: rojo y amarillo)
    'oscurecer': 'si',                     # el degradado oscuro de arriba (no: sin él)
    'arriba': 'auto',                      # el borde de arriba de las tarjetas, en px a 1080 × 1920 (auto: 300, o lo que quepa)
}
DURACION = 4.0

# ── Las medidas del Reel (a 1080 × 1920; todo se multiplica por la escala) ─────────────────────────────────────────────
AN, AL = 214.0, 240.0          # la tarjeta
RADIO = 34.0                   # sus esquinas
SEPARACION = 330.0             # de centro a centro (centros en x 210, 540 y 870)
ARRIBA = 300.0                 # su borde de arriba
ARRIBA_MIN = 290.0             # lo más arriba que puede ir (con la pastilla y la excelente crecida, por debajo de y 220)
ICONO = 118.0                  # el logo (55 % del ancho), con esquinas del 22,5 %
LETRA_NOMBRE, ALTO_NOMBRE, HUECO = 26.0, 32.0, 12.0   # el nombre, su renglón y el aire entre el logo y el nombre
LETRA_PASTILLA = 28.0          # la palabra de encima, con 2 px entre letras, 3 × 15 de relleno y un filo de 1,5
PASTILLA_SOBRE = 50.0          # la pastilla empieza 50 px por encima de la tarjeta
REFLEJO_HUECO = 14.0           # el reflejo empieza 14 px por debajo
COLORES = ['#FF453A', '#FFD60A', '#32D74B']
DESENFOQUE = 40.0              # el cristal
SATURA = 1.6
VELO = ((0.0, 0.28), (0.45, 0.16), (1.0, 0.064))     # el velo blanco del cristal, en diagonal (155°)
OSCURO = ((0.0, 0.74), (0.34, 0.58), (0.56, 0.0))   # el degradado de arriba (alfa, en fracción del alto del Reel)
FRACCIONES = (0.26, 0.465, 0.705)                    # cuándo se destapa cada una, en fracción del efecto (1,04 · 1,86 · 2,82 en 4 s)

BLANCO = (255, 255, 255, 255)
_avisados = set()


def _avisar(texto):
    if texto not in _avisados:
        _avisados.add(texto)
        print('  Aviso (ranking): ' + texto, file=sys.stderr)


# ── Curvas ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def _muelle(t, amortigua, rigidez):
    """El muelle del Reel (masa 1): 0 antes de empezar; llega a 1, se pasa un poco y se asienta. t en segundos."""
    if t <= 0:
        return 0.0
    w0 = math.sqrt(rigidez)
    z = amortigua / (2.0 * w0)
    if z < 1:
        w1 = w0 * math.sqrt(1 - z * z)
        return 1.0 - math.exp(-z * w0 * t) * ((z * w0 / w1) * math.sin(w1 * t) + math.cos(w1 * t))
    return 1.0 - math.exp(-w0 * t) * (1 + w0 * t)


def _rampa(x, a, b):
    return min(1.0, max(0.0, (x - a) / (b - a)))


# ── Dibujo con números ──────────────────────────────────────────────────────────────────────────────────────────────
def _rejilla(X0, Y0, X1, Y1):
    xs = np.arange(X0, X1, dtype=np.float32) + 0.5
    ys = np.arange(Y0, Y1, dtype=np.float32) + 0.5
    return np.meshgrid(xs, ys)


def _sdf(xx, yy, cx, cy, hw, hh, r):
    """Distancia con signo a un rectángulo redondeado (negativa dentro)."""
    r = min(r, hw, hh)
    qx = np.abs(xx - cx) - (hw - r)
    qy = np.abs(yy - cy) - (hh - r)
    return np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0) - r


def _cob(sd):
    return np.clip(0.5 - sd, 0.0, 1.0).astype(np.float32)


def _difuminar(m, sigma, borde=cv2.BORDER_CONSTANT):
    """Desenfoque gaussiano; los grandes, en pequeño (son suaves: no se nota y va mucho más rápido)."""
    if sigma < 0.3:
        return m
    h, w = m.shape[:2]
    f = int(max(1, min(sigma / 3.0, min(h, w) / 8.0)))
    if f > 1:
        peq = cv2.resize(m, (max(2, w // f), max(2, h // f)), interpolation=cv2.INTER_AREA)
        peq = cv2.GaussianBlur(peq, (0, 0), sigma / f, borderType=borde)
        return cv2.resize(peq, (w, h), interpolation=cv2.INTER_LINEAR)
    return cv2.GaussianBlur(m, (0, 0), sigma, borderType=borde)


def _saturar(rgb, k):
    """El saturate() de CSS (k = 1, igual; < 1, más gris; > 1, más color)."""
    m = np.array([[0.213 + 0.787 * k, 0.715 - 0.715 * k, 0.072 - 0.072 * k],
                  [0.213 - 0.213 * k, 0.715 + 0.285 * k, 0.072 - 0.072 * k],
                  [0.213 - 0.213 * k, 0.715 - 0.715 * k, 0.072 + 0.928 * k]], np.float32)
    return np.clip(rgb @ m.T, 0.0, 1.0)


def _premult(capa):
    arr = np.asarray(capa, np.float32) / 255.0
    a = arr[..., 3:4]
    return arr[..., :3] * a, a


def _desplazar(arr, f):
    """Baja un trozo una fracción de píxel (repartida entre dos filas)."""
    out = np.zeros((arr.shape[0] + 1,) + arr.shape[1:], np.float32)
    out[:-1] += arr * (1 - f)
    out[1:] += arr * f
    return out


def _transformada(capa, cx, cy, escala, X0, Y0, X1, Y1):
    """La capa con su centro en (cx, cy) y escalada, dentro del recuadro X0..X1 × Y0..Y1 (premultiplicada)."""
    w, h = capa.size
    a, d = 1.0 / escala, 1.0 / escala
    ox, oy = X0 - cx, Y0 - cy
    hecha = capa.convert('RGBa').transform((X1 - X0, Y1 - Y0), Image.AFFINE,
                                           (a, 0, a * ox + w / 2, 0, d, d * oy + h / 2),
                                           resample=Image.BICUBIC)
    arr = np.asarray(hecha, np.float32) / 255.0
    return arr[..., :3], arr[..., 3:4]


# ── Leer las opciones ───────────────────────────────────────────────────────────────────────────────────────────────
def _tres(texto, defecto):
    trozos = [x.strip() for x in str(texto if texto is not None else '').split('|')]
    trozos = (trozos + [''] * 3)[:3]
    return [t if t or texto else d for t, d in zip(trozos, defecto)]


def _momentos(c):
    texto = str(c.op.get('momentos') or '').strip()
    auto = [f * c.dur for f in FRACCIONES]
    if not texto or texto.lower() == 'auto':
        return auto
    r = []
    for i, x in enumerate((texto.split('|') + [''] * 3)[:3]):
        try:
            r.append(float(x.strip().replace(',', '.')))
        except ValueError:
            r.append(auto[i])
    return r


def _normal(s):
    s = unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode()
    return ''.join(ch for ch in s.lower() if ch.isalnum())


def _en_carpeta(carpeta, nombre):
    """La ruta del logo de `nombre` en la carpeta (CapCut → capcut.png, capcut.jpg…), o '' si no está."""
    carpeta = str(carpeta or '').strip()
    if not carpeta or not nombre:
        return ''
    if not os.path.isdir(carpeta):
        _avisar(f'no encuentro la carpeta de logos «{carpeta}»: van las iniciales.')
        return ''
    for archivo in sorted(os.listdir(carpeta)):
        base, _, ext = archivo.rpartition('.')
        if base and ext.lower() in ('png', 'jpg', 'jpeg', 'webp') and _normal(base) == _normal(nombre):
            return os.path.join(carpeta, archivo)
    return ''


def _logo(ruta, nombre, carpeta=''):
    ruta = str(ruta or '').strip() or _en_carpeta(carpeta, nombre)
    if not ruta:
        return None
    if not os.path.isfile(ruta):
        _avisar(f'no encuentro el logo «{ruta}»: va la inicial de «{nombre}».')
        return None
    try:
        return Image.open(ruta).convert('RGBA')
    except Exception:
        _avisar(f'no puedo abrir «{ruta}» (¿es un SVG?): pásalo a PNG o JPG. Mientras, va la inicial de «{nombre}».')
        return None


# ── Las piezas que no cambian ───────────────────────────────────────────────────────────────────────────────────────
def _icono(img, nombre, lado):
    """El logo cuadrado con sus esquinas redondeadas; sin logo, la inicial en un cuadrado oscuro."""
    n = int(round(lado))
    if img is not None:
        cuadrado = ImageOps.fit(img, (n, n), Image.LANCZOS)
        return B.recortar_redondo(cuadrado, 0.225 * n)
    capa = B.caja(n, n, 0.225 * n, (20, 20, 26, 217))
    letra = next((ch.upper() for ch in nombre if ch.isalnum()), '')
    if letra:
        f = B.fuente('extrabold', n * 0.5)
        ImageDraw.Draw(capa).text((n / 2, n / 2), letra, font=f, fill=BLANCO, anchor='mm')
    return capa


def _texto_con_sombra(s, tam, color, sombra_dy, sombra_sigma, sombra_alfa, glow=None, espacio=0.0):
    """Un texto en una capa (premultiplicable) con su sombra o su brillo; devuelve (capa, ascendente, ancho, margen)."""
    f = B.fuente('extrabold', tam)
    asc, desc = f.getmetrics()
    anchos = [f.getlength(ch) for ch in s]
    ancho = sum(anchos) + espacio * len(s)              # el espacio de CSS va también detrás de la última letra
    m = int(math.ceil(tam * 0.6 + sombra_dy))
    W, H = int(math.ceil(ancho)) + 2 * m, asc + desc + 2 * m
    letras = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(letras)
    x = m
    for ch, a in zip(s, anchos):
        d.text((x, m + asc), ch, font=f, fill=255, anchor='ls')
        x += a + espacio
    capa = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if glow is not None:                                # text-shadow 0 0 R color (el brillo)
        gl = cv2.GaussianBlur(np.asarray(letras, np.float32) / 255.0, (0, 0), max(0.3, glow[1]))
        g = Image.new('RGBA', (W, H), glow[0][:3] + (0,))
        g.putalpha(Image.fromarray((np.clip(gl, 0, 1) * 255).astype(np.uint8)))
        capa.alpha_composite(g)
    if sombra_alfa > 0:                                 # text-shadow 0 dy R negro
        sm = np.zeros((H, W), np.float32)
        dy = int(round(sombra_dy))
        sm[dy:] = (np.asarray(letras, np.float32) / 255.0)[:H - dy] if dy else np.asarray(letras, np.float32) / 255.0
        sm = cv2.GaussianBlur(sm, (0, 0), max(0.3, sombra_sigma)) * sombra_alfa
        g = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        g.putalpha(Image.fromarray((np.clip(sm, 0, 1) * 255).astype(np.uint8)))
        capa.alpha_composite(g)
    tinta = Image.new('RGBA', (W, H), color[:3] + (0,))
    tinta.putalpha(letras.point(lambda v: v * color[3] // 255))
    capa.alpha_composite(tinta)
    return capa, asc, ancho, m


def _pastilla(palabra, s, encendida, col):
    """La palabra de encima en su pastilla oscura: apagada (gris) o encendida (de su color, con brillo)."""
    tam = LETRA_PASTILLA * s
    txt_col = col if encendida else (255, 255, 255, 166)
    capa_t, asc, ancho, m = _texto_con_sombra(palabra, tam, txt_col, 0, 0, 0,
                                             glow=(col, 7 * s) if encendida else None, espacio=2 * s)
    f = B.fuente('extrabold', tam)
    a, dsc = f.getmetrics()
    w = ancho + 2 * 15 * s + 2 * 1.5 * s
    h = (a + dsc) + 2 * 3 * s + 2 * 1.5 * s
    pad = int(math.ceil(16 * s))
    capa = Image.new('RGBA', (int(math.ceil(w)) + 2 * pad, int(math.ceil(h)) + 2 * pad), (0, 0, 0, 0))
    filo = col[:3] + (255,) if encendida else (255, 255, 255, 64)
    fondo = B.caja(w, h, h / 2, (10, 10, 14, 184), borde=filo, grosor=1.5 * s)
    capa.alpha_composite(fondo, (pad, pad))
    # el texto: empieza tras el filo y el relleno, con su línea base a la altura del ascendente
    capa.alpha_composite(capa_t, (int(round(pad + 1.5 * s + 15 * s - m)), int(round(pad + 1.5 * s + 3 * s - m))))
    return capa, pad, h


def _contenido(c, i, d):
    """Lo de dentro de la tarjeta (el logo y su nombre) para un punto del destape d (0 tapado, 1 a la vista), a la escala base.
    Lo de los extremos se guarda; lo de en medio (medio segundo) se hace en cada cuadro."""
    e = c.estado
    clave = (i, 0 if d <= 0.001 else (1 if d >= 0.997 else None))
    if clave[1] is not None and clave in e['_cont']:
        return e['_cont'][clave]
    s = e['s']
    W, H = AN * s, AL * s
    pad = int(math.ceil(60 * s))
    lienzo = np.zeros((int(math.ceil(H)) + 2 * pad, int(math.ceil(W)) + 2 * pad, 4), np.float32)  # premultiplicado
    lado = ICONO * s
    arriba = (H - (lado + HUECO * s + ALTO_NOMBRE * s)) / 2

    # el logo: borroso, gris y un poco transparente hasta que se destapa (filter: blur 16 → 0, saturate 0,5 → 1, opacidad
    # 0,8 → 1), con su sombra cuando ya se ve
    ic = e['iconos'][i]
    m = int(math.ceil(3 * 16 * s + 34 * s))
    caja_ic = np.zeros((ic.height + 2 * m, ic.width + 2 * m, 4), np.float32)
    rgbp, a = _premult(ic)
    k_sombra = _rampa(d, 0.4, 0.6)
    if k_sombra > 0:
        sm = np.zeros(caja_ic.shape[:2], np.float32)
        dy = int(round(10 * s))
        sm[m + dy:m + dy + ic.height, m:m + ic.width] = a[..., 0]
        sm = cv2.GaussianBlur(sm, (0, 0), 12 * s) * (0.35 * k_sombra)
        caja_ic[..., 3] = sm
    rgb = np.where(a > 1e-4, rgbp / np.maximum(a, 1e-4), 0.0)
    rgbp = _saturar(rgb, 0.5 + 0.5 * d) * a
    zona = caja_ic[m:m + ic.height, m:m + ic.width]
    zona[..., :3] = zona[..., :3] * (1 - a) + rgbp
    zona[..., 3:4] = zona[..., 3:4] * (1 - a) + a
    sigma = 16 * (1 - d) * s
    if sigma > 0.3:
        caja_ic = cv2.GaussianBlur(caja_ic, (0, 0), sigma)
    caja_ic *= 0.8 + 0.2 * d
    x0 = int(round(pad + (W - ic.width) / 2)) - m
    y0 = int(round(pad + arriba)) - m
    _sobre(lienzo, caja_ic, x0, y0)

    # el nombre, debajo, que aparece con el destape
    if d > 0.003 and e['nombres'][i]:
        capa, asc, ancho, mm = e['rotulos'][i]
        rgbp_n, a_n = _premult(capa)
        xn = int(round(pad + W / 2 - ancho / 2)) - mm
        yn = int(round(pad + arriba + lado + HUECO * s)) - mm
        _sobre(lienzo, np.concatenate([rgbp_n, a_n], -1) * d, xn, yn)

    rgbp = np.clip(lienzo[..., :3], 0, 1)
    a = np.clip(lienzo[..., 3:4], 0, 1)
    rgb = np.where(a > 1e-4, rgbp / np.maximum(a, 1e-4), 0.0)
    capa = Image.fromarray((np.concatenate([rgb, a], -1) * 255 + 0.5).astype(np.uint8), 'RGBA')
    if clave[1] is not None:
        e['_cont'][clave] = capa
    return capa


def _sobre(dst, src, x0, y0):
    h, w = src.shape[:2]
    X0, Y0 = max(0, x0), max(0, y0)
    X1, Y1 = min(dst.shape[1], x0 + w), min(dst.shape[0], y0 + h)
    if X1 <= X0 or Y1 <= Y0:
        return
    s = src[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    zona = dst[Y0:Y1, X0:X1]
    zona *= 1 - s[..., 3:4]
    zona += s


def _cabeza_arriba(c):
    """Lo más alto de la cabeza: lo que diga la cara (con margen para el pelo) o lo que diga la silueta (una gorra o un
    peinado alto cuentan)."""
    cx, cy, ac = (float(v) for v in c.cara)
    por_cara = cy - 1.25 * ac
    x0, x1 = int(max(0, cx - 1.2 * ac)), int(min(c.W, cx + 1.2 * ac))
    if x1 - x0 < 4:
        return por_cara
    filas = np.where((c.mascara[:, x0:x1] > 0.5).mean(1) > 0.15)[0]
    return min(por_cara, float(filas[0])) if len(filas) else por_cara


def _preparar(c):
    e = c.estado
    u = c.u
    op = c.op
    cx, cy, ac = (float(v) for v in c.cara)
    etiquetas = _tres(op.get('etiquetas'), ['MALO', 'BUENO', 'EXCELENTE'])
    nombres = _tres(op.get('nombres'), ['', '', ''])
    colores = [B.color(COLORES[0]), B.color(COLORES[1]), B.color(op.get('color') or COLORES[2])]
    e['colores'] = [np.array(col[:3], np.float32) / 255.0 for col in colores]

    # dónde va la fila: encima de la cabeza, sin tocar la frente (la frente, a ~0,62 anchos de cara por encima de su centro)
    cabeza = _cabeza_arriba(c)
    frente = cy - 0.62 * ac
    e['limite_cara'] = frente - 12 * u
    k = 1.0
    modo = 'arriba'
    pedido = str(op.get('arriba') or 'auto').strip().lower()
    if pedido not in ('', 'auto'):
        try:
            top = float(pedido.replace(',', '.')) * u
        except ValueError:
            top = ARRIBA * u
    else:
        top = ARRIBA * u
        if top + AL * u > cabeza - 14 * u:                       # pisa el pelo o la gorra: más arriba y algo más pequeñas
            top = ARRIBA_MIN * u
            k = min(1.0, max(0.84, (cabeza - 14 * u - top) / (AL * u)))
        if top + AL * k * u > e['limite_cara']:                  # pisaría la frente: más pequeñas…
            k = max(0.62, (e['limite_cara'] - top) / (AL * u))
        if top + AL * k * u > e['limite_cara']:                  # …y si ni así, debajo de la barbilla
            modo = 'abajo'
            k = 0.85
            top = cy + 1.05 * ac + (PASTILLA_SOBRE + 30) * k * u
            top = min(top, c.H - 330 * u - AL * k * u)
    e['modo'] = modo
    s = u * k
    e['s'] = s
    e['arriba'] = top
    e['al'] = AL * s
    e['xs'] = [c.W / 2 + (j - 1) * SEPARACION * u for j in range(3)]
    # lo que sube: hasta 240 (como en el Reel), sin pasar por encima de la cara
    if modo == 'arriba':
        e['subida'] = max(60 * s, min(AL * s, e['limite_cara'] - (top + AL * s)))
    else:
        e['subida'] = AL * s
    e['en'] = _momentos(c)

    # el degradado oscuro de arriba: el del Reel (de 0,74 a 0,58 en el 34 % del alto y nada en el 56 %), pero que se apague
    # antes de la frente si la cara está más arriba
    e['oscurecer'] = str(op.get('oscurecer', 'si')).strip().lower() not in ('no', 'false', '0', 'nada')
    H = c.H
    ys = np.arange(H, dtype=np.float32) + 0.5
    if modo == 'arriba':
        fin = min(OSCURO[2][0] * H, max(top + AL * s + 60 * u, frente - 10 * u))
        medio = min(OSCURO[1][0] * H, fin * (OSCURO[1][0] / OSCURO[2][0]))
        a = np.interp(ys, [0.0, medio, fin], [OSCURO[0][1], OSCURO[1][1], 0.0]).astype(np.float32)
    else:                                                        # debajo de la barbilla: el mismo degradado, desde abajo
        barbilla = cy + 1.05 * ac
        fin = min(OSCURO[2][0] * H, max(H - (top - (PASTILLA_SOBRE + 20) * s), H - barbilla))
        medio = fin * (OSCURO[1][0] / OSCURO[2][0])
        a = np.interp(H - ys, [0.0, medio, fin], [OSCURO[0][1], OSCURO[1][1], 0.0]).astype(np.float32)
    filas = np.where(a > 0.002)[0]
    e['oscuro'] = (int(filas[0]), int(filas[-1]) + 1, a[filas[0]:filas[-1] + 1, None, None]) if len(filas) else None

    # los logos, los nombres y las pastillas (apagada y encendida)
    lados = []
    for j in range(3):
        img = _logo(op.get(f'logo_{j + 1}'), nombres[j] or etiquetas[j], op.get('logos'))
        lados.append(_icono(img, nombres[j] or etiquetas[j], ICONO * s))
    e['iconos'] = lados
    e['nombres'] = nombres
    e['rotulos'] = [_texto_con_sombra(n, LETRA_NOMBRE * s, BLANCO, 2 * s, 4 * s, 0.5) if n else None for n in nombres]
    e['pastillas'] = [(_pastilla(etiquetas[j], s, False, colores[j]), _pastilla(etiquetas[j], s, True, colores[j]))
                      if etiquetas[j] else None for j in range(3)]
    # el reflejo blanco que cruza al destaparse: una franja de 80 px, girada 22°, con su borde suave (blur 6)
    xs = np.arange(-90, 90.25, 0.25, dtype=np.float32)
    tri = 0.85 * np.clip(1 - np.abs(xs) / 40.0, 0, 1)
    g = np.exp(-0.5 * (np.arange(-24, 24.25, 0.25) / 6.0) ** 2)
    e['franja'] = (xs, np.convolve(tri, g / g.sum(), mode='same').astype(np.float32))
    e['_cont'] = {}
    e['listo'] = True


# ── Cada tarjeta ────────────────────────────────────────────────────────────────────────────────────────────────────
def _tarjeta(c, i, cx, cy, sc, d, heroe, p, alfa):
    e = c.estado
    s0 = e['s']
    s = s0 * sc
    hw, hh, r = AN / 2 * s, AL / 2 * s, RADIO * s
    M = 112 * s
    X0, X1 = int(max(0, math.floor(cx - hw - M))), int(min(c.W, math.ceil(cx + hw + M)))
    Y0, Y1 = int(max(0, math.floor(cy - hh - M))), int(min(c.H, math.ceil(cy + hh + M)))
    if X1 <= X0 or Y1 <= Y0:
        return
    xx, yy = _rejilla(X0, Y0, X1, Y1)
    sd = _sdf(xx, yy, cx, cy, hw, hh, r)
    forma = _cob(sd)
    fuera = 1.0 - forma
    fondo = c.img[Y0:Y1, X0:X1]
    G = fondo.copy()
    col = e['colores'][i]

    # 1) por fuera: el aro de su color (2,5 px), su brillo y la sombra que cae
    if d > 0.05:
        k_on = _rampa(d, 0.05, 0.2)
        aro = ((_cob(sd - 2.5 * s) - forma) * k_on)[..., None]
        G = G * (1 - aro) + col * aro
        brillo = (_difuminar(forma, (26 * d + 46 * heroe) / 2 * s) * fuera * k_on)[..., None]
        G = G * (1 - brillo) + col * brillo
    sombra = 0.5 * _difuminar(_cob(_sdf(xx, yy, cx, cy + 24 * s, hw, hh, r)), 25 * s) * fuera
    G *= (1 - sombra)[..., None]

    # 2) el cristal: lo de detrás muy desenfocado (solo lo que cae dentro de la tarjeta, con el borde en espejo) y con más color
    gx0, gx1 = int(max(0, math.floor(cx - hw))), int(min(c.W, math.ceil(cx + hw)))
    gy0, gy1 = int(max(0, math.floor(cy - hh))), int(min(c.H, math.ceil(cy + hh)))
    if gx1 > gx0 and gy1 > gy0:
        vidrio = _saturar(_difuminar(np.ascontiguousarray(fondo[gy0 - Y0:gy1 - Y0, gx0 - X0:gx1 - X0]), DESENFOQUE * s,
                                     cv2.BORDER_REFLECT), SATURA)
        f = forma[gy0 - Y0:gy1 - Y0, gx0 - X0:gx1 - X0, None]
        zona = G[gy0 - Y0:gy1 - Y0, gx0 - X0:gx1 - X0]
        zona *= 1 - f
        zona += vidrio * f

    # 3) la capa propia de la tarjeta (lo que también sale en el reflejo): el velo blanco en diagonal, la línea de luz de
    # arriba por dentro, el filo claro, el logo y el nombre, y el reflejo que la cruza
    dx, dy = math.sin(math.radians(155)), -math.cos(math.radians(155))
    largo = 2 * hw * abs(dx) + 2 * hh * abs(dy)
    tg = ((xx - cx) * dx + (yy - cy) * dy) / largo + 0.5
    velo = np.interp(tg, [v[0] for v in VELO], [v[1] for v in VELO]).astype(np.float32) * forma
    Lp = np.repeat(velo[..., None], 3, -1)                     # premultiplicado (blanco)
    La = velo[..., None].copy()

    def encima(a, rgb=None):
        nonlocal Lp, La
        a = a[..., None] if a.ndim == 2 else a
        Lp = Lp * (1 - a) + (a if rgb is None else rgb)
        La = La * (1 - a) + a

    dentro = _cob(sd + 1.5 * s)
    bajada = _cob(_sdf(xx, yy, cx, cy + 2 * s, hw - 1.5 * s, hh - 1.5 * s, r - 1.5 * s))
    encima(0.7 * dentro * (1 - bajada))                          # inset 0 2px 0 blanco al 70 %
    encima(0.55 * forma * np.clip(sd + 1.5 * s + 0.5, 0, 1))     # el filo de 1,5 px, blanco al 55 %
    capa = _contenido(c, i, d)
    rgbp, a = _transformada(capa, cx, cy, sc, X0, Y0, X1, Y1)
    encima(a, rgbp)
    if 0 < p < 1:                                                # el reflejo que cruza (0,47 s)
        lx = (xx - cx) / s + AN / 2
        ly = (yy - cy) / s + AL / 2
        bx = -150 + (AL + 60 + 150) * p + 40
        xp = (lx - bx) * math.cos(math.radians(22)) + (ly - AL / 2) * math.sin(math.radians(22))
        encima(np.interp(xp, *e['franja'], left=0, right=0).astype(np.float32) * forma)
    G = G * (1 - La) + Lp

    # todo junto, con su opacidad
    fondo += (G - fondo) * np.float32(alfa)

    # 4) el reflejo, debajo: la capa propia dada la vuelta, con un 20 % junto a la tarjeta que se apaga en un tercio de su
    # alto; nunca llega a la cara
    espejo = cy + hh + REFLEJO_HUECO * s / 2
    inicio = cy + hh + REFLEJO_HUECO * s
    alto_vis = 0.36 * 2 * hh
    Lpf, Laf = Lp[::-1], La[::-1]
    n = Y1 - Y0
    yt = 2 * espejo - Y0 - n
    yi = int(math.floor(yt))
    fr = yt - yi
    if fr > 1e-3:
        Lpf, Laf = _desplazar(Lpf, fr), _desplazar(Laf, fr)
    ys = yi + np.arange(Laf.shape[0], dtype=np.float32) + 0.5
    rr = (ys - inicio) / (2 * hh)
    mascara = 0.2 * np.clip(1 - rr / 0.36, 0, 1) * (rr >= 0)
    mascara *= np.clip((e['limite_cara'] - ys) / (24 * c.u), 0, 1) if e['modo'] == 'arriba' else 1
    filas = np.where(mascara > 1e-4)[0]
    if len(filas) and alto_vis > 0:
        j0, j1 = filas[0], filas[-1] + 1
        RY0, RY1 = max(0, yi + j0), min(c.H, yi + j1)
        if RY1 > RY0:
            m = (mascara[RY0 - yi:RY1 - yi] * alfa)[:, None, None].astype(np.float32)
            zona = c.img[RY0:RY1, X0:X1]
            zona *= 1 - Laf[RY0 - yi:RY1 - yi] * m
            zona += Lpf[RY0 - yi:RY1 - yi] * m


def _pastilla_en(c, i, cx, arriba_pastilla, d, alfa):
    par = c.estado['pastillas'][i]
    if par is None or alfa <= 0.003:
        return
    (apagada, pad, h), (encendida, _, _) = par
    k = _rampa(d, 0.05, 0.3)
    capa = encendida if k >= 1 else (apagada if k <= 0 else Image.blend(apagada, encendida, k))
    B.poner(c, capa, cx, arriba_pastilla + h / 2, alfa=alfa)


# ── Cada cuadro ─────────────────────────────────────────────────────────────────────────────────────────────────────
def dibujar(c):
    e = c.estado
    if not e.get('listo'):
        _preparar(c)
    t = c.t
    s = e['s']
    sale = B.tramo(c.queda, 0, 0.25)                             # el fundido del final
    escena = B.tramo(t, 0, 0.3) * sale
    if e['oscurecer'] and e['oscuro'] and escena > 0.003:
        y0, y1, a = e['oscuro']
        c.img[y0:y1] *= 1 - a * np.float32(escena)
    en = e['en']
    for i in range(3):
        sube = _muelle(t - 0.13 * i, 15, 120)
        if sube <= 0:
            continue
        d = min(1.0, max(0.0, _muelle(t - en[i], 13, 150)))
        heroe = _muelle(t - en[2], 12, 100) if i == 2 else 0.0
        apagado = 1 - 0.4 * _rampa(t, en[2] + 0.07, en[2] + 0.19) if i < 2 else 1.0
        alfa = min(1.0, sube) * apagado * sale
        if alfa <= 0.003:
            continue
        arriba = e['arriba'] + (1 - sube) * e['subida'] - 12 * s * heroe
        cx = e['xs'][i]
        cy = arriba + e['al'] / 2
        p = _rampa(t, en[i], en[i] + 0.47)
        _tarjeta(c, i, cx, cy, 1 + 0.12 * heroe, d, heroe, p, alfa)
        _pastilla_en(c, i, cx, arriba - PASTILLA_SOBRE * s - 14 * s * heroe, d, alfa)
