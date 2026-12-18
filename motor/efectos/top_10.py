"""top-10: la lista de los «rankings» de TikTok e Instagram, a la izquierda: los números del 1 al 10, uno debajo del otro,
unos ya con su palabra y otros vacíos. Entra la palabra nueva, grande, y vuela hasta su puesto, que se enciende.

Cómo se ve:
  - arriba a la izquierda, el título. Si lleva «·», lo de antes va en una pastilla del color de acento («TOP 10 · APPS PARA
    EDITAR»). Si encima de la cabeza hay sitio, va en una línea; si no, en dos y del ancho de la columna;
  - debajo, la columna: cada puesto es una fila de cristal (lo de detrás, desenfocado y oscurecido) con su número en un
    cuadradito y su palabra en blanco; los vacíos, con una rayita. Entran de arriba abajo, deslizándose desde la izquierda;
  - la palabra nueva aparece grande abajo, en la zona de los textos (debajo de la barbilla), en una pastilla del color de
    acento y con un rebote. Mientras, su puesto late. Se queda un momento y vuela en arco hasta él, encogiéndose y sin pasar
    por la cara;
  - al llegar, el puesto se enciende: el número se rellena del color, la fila brilla, da un pequeño salto y saltan chispas;
  - al final, todo se va con un fundido hacia la izquierda.
  Si el puesto ya tenía palabra, la nueva la sustituye (la vieja se apaga al llegar).

Nunca tapa la cara: la columna va pegada al borde de la zona segura (x 60) y, a la altura de la cara, acaba antes de ella; si
no cabe, se hace más pequeña. Todo va por debajo de y 236 (la cabecera de Instagram tapa hasta 220) y por encima de 1590.

    .venv/bin/python efectos.py top-10 tu_video.mp4 --op lista="2=CapCut|4=Premiere|6=InShot|9=Canva" --op nueva=Claude
        --op puesto=1 --fotos 0.4,1.0,1.6,2.1,2.6,3.6

Tres estilos (`estilo`), con la misma estructura (la lista entra deslizándose, la nueva entra grande abajo, su puesto late,
vuela en arco sin pasar por la cara y al final todo se va hacia la izquierda):
  - `lista` (el de siempre): la columna del 1 al 10 de arriba;
  - `tiers`: la tier list de TikTok. Filas S, A, B, C y D (con `cuantos`, de 3 a 6: S…F), cada una con su cuadro de letra
    a la izquierda en su color con volumen (S rojo, A naranja, B amarillo, C verde, D azul) y el cuerpo de cristal oscuro.
    Las apps ya puestas van como fichas en su fila (logo y nombre): `lista="A=CapCut|B=Premiere|C=InShot|D=Canva"` (varias en
    una fila: «A=CapCut|A=VN»). La nueva entra como ficha grande del color de acento y vuela a su fila (`puesto=S`), detrás
    de las que ya tenía; la fila se enciende con su color y saltan chispas;
  - `podio`: un top 5 premium. Cada puesto es una tarjeta de cristal con su medalla y su número grande (el 1 de oro, el 2 de
    plata y el 3 de bronce, metálicas y con volumen; el 4 y el 5, neutras) y su logo y su nombre. La nueva vuela a su puesto
    (`puesto=1`), las de debajo bajan uno deslizándose (su medalla gira y cambia: el oro pasa a plata…) y el último se va;
    si va al 1, le cae una corona encima, con brillo dorado y chispas.
  En `tiers` y `podio`, `logos` es una carpeta con un logo por app, con su nombre (capcut.png, claude.jpg…); la que no lo
  tiene, va con su inicial en un cuadrado oscuro. Si `titulo`, `lista` o `cuantos` se dejan como vienen, cada estilo pone los
  suyos («TIER LIST · APPS PARA EDITAR» con 5 filas; «TOP 5 · APPS PARA EDITAR» con 5 puestos).

    .venv/bin/python efectos.py top-10 tu_video.mp4 --op estilo=tiers --op logos=mis_logos --op nueva=Claude --op puesto=S
    .venv/bin/python efectos.py top-10 tu_video.mp4 --op estilo=podio --op logos=mis_logos
        --op lista="1=CapCut|2=Premiere|3=InShot|4=Canva|5=iMovie" --op nueva=Claude

"""
import math
import os
import sys
import unicodedata

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

import base as B

try:                                   # OpenCV hace el desenfoque del cristal mucho más rápido; si no está, Pillow
    import cv2
except ImportError:                    # pragma: no cover
    cv2 = None

NOMBRE = 'top-10'
DESCRIPCION = ('La lista del 1 al 10 a tu izquierda, con unos puestos ya llenos: entra tu palabra, grande, y vuela hasta su '
               'puesto, que se enciende')
OPCIONES = {
    'estilo': 'lista',                                  # lista (del 1 al 10), tiers (S, A, B, C, D) o podio (top 5 con medallas)
    'titulo': 'TOP 10 · APPS PARA EDITAR',              # «·» separa la pastilla de color del resto; vacío: sin título
    'lista': '2=CapCut|4=Premiere|6=InShot|9=Canva',    # lo que ya está puesto: «puesto=palabra|…»
    'nueva': 'Claude',                                  # la palabra que entra
    'puesto': '1',                                      # adónde va
    'antes': '',                                        # tiers: las que entran ANTES de la nueva, una detrás de otra, como
                                                        # en `lista` («A=CapCut|B=VN»); vacío: solo la nueva
    'color': '#FFC21A',                                 # el acento (la pastilla, el puesto encendido y las chispas)
    'cuantos': '10',                                    # cuántos puestos: 10, o 5 para una lista corta (de 3 a 10)
    'momento': '',                                      # el segundo (desde que empieza el efecto) en que entra la palabra
                                                        # nueva; vacío: a los 0,75 s
    'logos': '',                                        # tiers y podio: la carpeta con un logo por app (capcut.png…)
}
DURACION = 4.0

# ── Las medidas (a 1080 × 1920; todo se multiplica por la escala) ──────────────────────────────────────────────────────
IZQ = 60.0             # el borde izquierdo de la columna (la zona segura de Instagram)
TECHO = 236.0          # lo más arriba que va algo (la cabecera de Instagram tapa hasta 220)
SUELO = 1236.0         # lo más abajo de la columna (debajo, la zona de los subtítulos, donde entra la palabra nueva)
PASO_MAX = 100.0       # de una fila a la siguiente, como mucho
ALTO = 0.8             # el alto de una fila, en fracción del paso
K_MIN = 0.6            # lo más pequeña que se hace la columna para no tapar la cara
GRANDE = 100.0         # la letra de la palabra nueva cuando entra
TITULO_FICHA, TITULO_LETRA = 34.0, 46.0   # la pastilla del título y el resto
TINTE = np.array([12, 11, 22], np.float32) / 255.0   # el cristal: oscuro, un poco morado
BLANCO = (255, 255, 255, 255)
TINTA = (26, 26, 46, 255)                             # el texto oscuro sobre un acento claro (#1A1A2E)

_avisados = set()


def _avisar(texto):
    if texto not in _avisados:
        _avisados.add(texto)
        print('  Aviso (top-10): ' + texto, file=sys.stderr)


# ── Leer las opciones ───────────────────────────────────────────────────────────────────────────────────────────────
def _entero(x, defecto, lo, hi):
    try:
        v = int(round(float(str(x).strip().replace(',', '.'))))
    except (TypeError, ValueError):
        return defecto
    return max(lo, min(hi, v))


def _lista(texto, n):
    """'2=CapCut|4=Premiere' → {2: 'CapCut', 4: 'Premiere'} (vale también «2:CapCut»)."""
    r = {}
    for trozo in str(texto or '').split('|'):
        trozo = trozo.strip()
        if not trozo:
            continue
        sep = '=' if '=' in trozo else (':' if ':' in trozo else None)
        if sep is None:
            _avisar(f'«{trozo}» no lleva su puesto (va así: «2=CapCut»): no sale.')
            continue
        a, _, palabra = trozo.partition(sep)
        try:
            p = int(a.strip())
        except ValueError:
            _avisar(f'«{trozo}»: el puesto tiene que ser un número (así: «2=CapCut»). No sale.')
            continue
        if not 1 <= p <= n:
            _avisar(f'el puesto {p} no está en la lista (va del 1 al {n}): «{palabra.strip()}» no sale.')
            continue
        if palabra.strip():
            r[p] = palabra.strip()
    return r


def _titulo(texto):
    """'TOP 10 · APPS PARA EDITAR' → ('TOP 10', 'APPS PARA EDITAR'); sin «·», todo es el resto."""
    texto = str(texto or '').strip()
    for sep in ('·', '|'):
        if sep in texto:
            a, _, b = texto.partition(sep)
            return a.strip(), b.strip()
    return '', texto


def _luz(col):
    r, g, b = (v / 255.0 for v in col[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


# ── Dibujo ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def _escribir(capa, s, tam, peso, x, y_centro, col, ancla='l'):
    """Escribe con las mayúsculas centradas en y_centro (ancla: l, m o r)."""
    f = B.fuente(peso, tam)
    alto_mayus = -f.getbbox('H', anchor='ls')[1]
    ImageDraw.Draw(capa).text((x, y_centro + alto_mayus / 2), s, font=f, fill=col, anchor=ancla + 's')


def _largo(s, peso, tam):
    return B.fuente(peso, tam).getlength(s)


def _ficha(texto, tam, acento, tinta, u):
    """La pastilla del color de acento con su palabra: la de la palabra nueva y la del título. Sus medidas van en proporción
    a la letra (alto 1,3; relleno 0,42 a cada lado), así la grande encogida es igual que la pequeña."""
    tw = _largo(texto, 'extrabold', tam)
    h = 1.3 * tam
    w = tw + 2 * 0.42 * tam
    r = 0.3 * h
    capa = B.caja(w, h, r, acento[:3] + (255,))
    a = np.asarray(capa.split()[3], np.float32)
    ys = np.linspace(0.0, 1.0, capa.height, dtype=np.float32)[:, None]
    luz = np.clip(0.24 * (1 - ys / 0.55), 0, None)                     # un brillo arriba, que se apaga a la mitad
    encima = np.zeros((capa.height, capa.width, 4), np.uint8)
    encima[..., :3] = 255
    encima[..., 3] = np.clip(a * luz, 0, 255).astype(np.uint8)
    capa.alpha_composite(Image.fromarray(encima, 'RGBA'))
    capa.alpha_composite(B.caja(w, h, r, (0, 0, 0, 0), borde=(255, 255, 255, 120), grosor=max(1.0, 0.05 * tam)))
    _escribir(capa, texto, tam, 'extrabold', capa.width / 2, capa.height / 2, tinta, 'm')
    return capa


def _con_halo(capa, col, halo, halo_alfa, sombra, sombra_dy, sombra_alfa):
    """La capa con un brillo de su color alrededor y una sombra debajo (crece por igual por los cuatro lados, así su centro
    no se mueve)."""
    pad = int(math.ceil(3 * max(halo, sombra) + abs(sombra_dy)))
    W, H = capa.width + 2 * pad, capa.height + 2 * pad
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    alfa = capa.split()[3]
    if sombra_alfa > 0:
        m = Image.new('L', (W, H), 0)
        m.paste(alfa, (pad, pad + int(round(sombra_dy))))
        m = m.filter(ImageFilter.GaussianBlur(sombra)).point(lambda v: int(v * sombra_alfa))
        sm = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        sm.putalpha(m)
        out.alpha_composite(sm)
    if halo_alfa > 0:
        m = Image.new('L', (W, H), 0)
        m.paste(alfa, (pad, pad))
        m = m.filter(ImageFilter.GaussianBlur(halo)).point(lambda v: int(min(255, v * halo_alfa)))
        hl = Image.new('RGBA', (W, H), col[:3] + (0,))
        hl.putalpha(m)
        out.alpha_composite(hl)
    out.alpha_composite(capa, (pad, pad))
    return out


def _sdf(xx, yy, cx, cy, hw, hh, r):
    """Distancia con signo a un rectángulo redondeado (negativa dentro)."""
    r = min(r, hw, hh)
    qx = np.abs(xx - cx) - (hw - r)
    qy = np.abs(yy - cy) - (hh - r)
    return np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0) - r


# ── Dónde está la persona ───────────────────────────────────────────────────────────────────────────────────────────
def _cabeza_arriba(c):
    """Lo más alto de la cabeza: lo que diga la cara (con margen para el pelo) o la silueta (una gorra cuenta)."""
    cx, cy, ac = (float(v) for v in c.cara)
    por_cara = cy - 1.25 * ac
    x0, x1 = int(max(0, cx - 1.2 * ac)), int(min(c.W, cx + 1.2 * ac))
    if x1 - x0 < 4:
        return por_cara
    filas = np.where((c.mascara[:, x0:x1] > 0.5).mean(1) > 0.15)[0]
    return min(por_cara, float(filas[0])) if len(filas) else por_cara


def _limite(c, y0, y1, e):
    """Hasta qué x puede llegar algo que ocupa de y0 a y1 sin tocar la cabeza. None: a esa altura no hay cabeza (encima
    de ella, o debajo de la barbilla, donde se puede pisar el hombro)."""
    u = c.u
    if y1 < e['cabeza'] - 10 * u or y0 > e['barbilla']:
        return None
    cx, cy, ac = e['cara']
    lim = cx - 0.54 * ac - 18 * u                                   # la oreja (a 0,53 de la caja de la cara), con aire
    # la silueta, solo arriba (el pelo, la gorra): a la altura de la cara se le pegan a veces el respaldo de la silla o el
    # cuello y los hombros, y ahí manda la caja de la cara
    ya, yb = int(max(0, max(y0, e['cabeza']))), int(min(c.H, min(y1, cy - 0.05 * ac)))
    xa, xb = int(max(0, cx - 0.85 * ac)), int(min(c.W, cx))          # solo cerca de la cabeza (no los hombros)
    if yb > ya and xb > xa:                                         # el pelo, la gorra, una oreja que asoma más
        cols = np.where((c.mascara[ya:yb, xa:xb] > 0.5).mean(0) > 0.15)[0]
        if len(cols):
            lim = min(lim, xa + float(cols[0]) - 16 * u)
    return lim


# ── Preparar (una vez) ──────────────────────────────────────────────────────────────────────────────────────────────
def _cabecera(c, ficha_t, resto, ancho_max, ancha, acento, tinta):
    """El título en una capa: (capa, margen, alto del contenido). ancha: en una línea; si no, la pastilla arriba y el resto
    debajo, en una o dos líneas. None si no cabe en una línea y se pidió ancha."""
    u = c.u
    ficha = _ficha(ficha_t, TITULO_FICHA * u, acento, tinta, u) if ficha_t else None
    lineas, tam = [], TITULO_LETRA * u
    if resto:
        largo1 = _largo(resto, 'extrabold', 100) / 100
        if ancha:
            sitio = ancho_max - (ficha.width + 16 * u if ficha else 0)
            tam = min(TITULO_LETRA * u, sitio / max(1e-6, largo1))
            if tam < 30 * u:
                return None
            lineas = [resto]
        else:
            tam = min(TITULO_LETRA * u, ancho_max / max(1e-6, largo1))
            lineas = [resto]
            palabras = resto.split()
            if tam < 30 * u and len(palabras) > 1:                       # en dos líneas, lo más parejas posible
                mejor = None
                for i in range(1, len(palabras)):
                    a, b = ' '.join(palabras[:i]), ' '.join(palabras[i:])
                    largo = max(_largo(a, 'extrabold', 100), _largo(b, 'extrabold', 100)) / 100
                    if mejor is None or largo < mejor[0]:
                        mejor = (largo, [a, b])
                lineas = mejor[1]
                tam = min(TITULO_LETRA * u, ancho_max / max(1e-6, mejor[0]))
            tam = max(tam, 22 * u)
    alto_linea = 1.12 * tam
    anchos = [_largo(ln, 'extrabold', tam) for ln in lineas]
    if ancha:
        fw = ficha.width + 16 * u if ficha else 0
        W = int(math.ceil(fw + (anchos[0] if anchos else 0)))
        H = int(math.ceil(max(ficha.height if ficha else 0, alto_linea if lineas else 0)))
    else:
        W = int(math.ceil(max([ficha.width if ficha else 0] + anchos)))
        H = int(math.ceil((ficha.height + (10 * u if lineas else 0) if ficha else 0) + alto_linea * len(lineas)))
    if W <= 0 or H <= 0:
        return None
    capa = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if ancha:
        x = 0
        if ficha:
            capa.alpha_composite(ficha, (0, int(round((H - ficha.height) / 2))))
            x = ficha.width + 16 * u
        if lineas:
            _escribir(capa, lineas[0], tam, 'extrabold', x, H / 2, BLANCO)
    else:
        y = 0
        if ficha:
            capa.alpha_composite(ficha, (0, 0))
            y = ficha.height + (10 * u if lineas else 0)
        for ln in lineas:
            _escribir(capa, ln, tam, 'extrabold', 0, y + alto_linea / 2, BLANCO)
            y += alto_linea
    con = B.con_sombra(capa, 9 * u, 3 * u, 150)
    pad = (con.width - W) // 2
    return con, pad, H


def _geometria(h, u):
    """Las medidas de dentro de una fila de alto h."""
    pad = max(2, int(round(0.1 * h)))
    b = h - 2 * pad                                  # el cuadradito del número
    hueco = 0.12 * h
    st = 0.5 * h                                     # la letra de las palabras
    cp = 0.42 * st                                   # el relleno de la pastilla (y el sangrado de las palabras)
    return dict(h=h, pad=pad, b=b, hueco=hueco, st=st, cp=cp, x_ficha=pad + b + hueco, tx=pad + b + hueco + cp,
                r=0.28 * h, rb=0.26 * b)


def _capa_fila(numero, palabra, g, w, u, modo, acento=None, tinta=None, tam=None):
    """Lo de encima del cristal de una fila (el filo, el número y la palabra) en una capa de w × h.
    modo: 'normal', 'encendida' (el filo y el número del color de acento, sin palabra: la pone su pastilla) o 'late' (solo
    el filo de color, para el puesto que espera)."""
    h = g['h']
    capa = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    if modo == 'late':
        capa.alpha_composite(B.caja(w, h, g['r'], (0, 0, 0, 0), borde=acento[:3] + (255,), grosor=max(1.5, 2.5 * u)))
        return capa
    if modo == 'normal':
        capa.alpha_composite(B.caja(w, h, g['r'], (0, 0, 0, 0), borde=(255, 255, 255, 46), grosor=max(1, 1.5 * u)))
        cuadro = B.caja(g['b'], g['b'], g['rb'], (255, 255, 255, 34), borde=(255, 255, 255, 84), grosor=max(1, 1.5 * u))
        col_num = BLANCO
    else:
        capa.alpha_composite(B.caja(w, h, g['r'], (0, 0, 0, 0), borde=acento[:3] + (255,), grosor=max(1.5, 2.5 * u)))
        cuadro = B.caja(g['b'], g['b'], g['rb'], acento[:3] + (255,))
        col_num = tinta
    _escribir(cuadro, str(numero), 0.46 * g['b'], 'extrabold', cuadro.width / 2, cuadro.height / 2, col_num, 'm')
    capa.alpha_composite(cuadro, (g['pad'], g['pad']))
    if modo == 'normal':
        if palabra:
            _escribir(capa, palabra, tam or g['st'], 'bold', g['tx'], h / 2, BLANCO)
        else:                                                           # vacío: una rayita
            lw = min(0.9 * h, w - g['tx'] - g['pad'] - g['cp'])
            lh = max(2.0, 0.06 * h)
            capa.alpha_composite(B.caja(lw, lh, lh / 2, (255, 255, 255, 70)),
                                 (int(round(g['tx'])), int(round((h - lh) / 2))))
    return capa


def _sombra_fila(w, h, r, u):
    """La sombra suave de una fila (sola: el cristal va encima)."""
    s, dy = 10 * u, 6 * u
    pad = int(math.ceil(3 * s + dy))
    m = Image.new('L', (w + 2 * pad, h + 2 * pad), 0)
    m.paste(B.caja(w, h, r, BLANCO).split()[3], (pad, pad + int(round(dy))))
    m = m.filter(ImageFilter.GaussianBlur(s)).point(lambda v: int(v * 0.42))
    capa = Image.new('RGBA', m.size, (0, 0, 0, 0))
    capa.putalpha(m)
    return capa


def _preparar(c):
    e = c.estado
    u = c.u
    op = c.op
    cx, cy, ac = (float(v) for v in c.cara)
    e['cara'] = (cx, cy, ac)
    e['cabeza'] = _cabeza_arriba(c)
    e['barbilla'] = cy + 0.56 * ac                                  # la barbilla (la caja de la cara acaba en +0,5)
    n = _entero(op.get('cuantos'), 10, 3, 10)
    lista = _lista(op.get('lista'), n)
    nueva = str(op.get('nueva') or '').strip()
    puesto = _entero(op.get('puesto'), 1, 1, n)
    if str(op.get('puesto') or '').strip() and _entero(op.get('puesto'), -1, -99, 99) not in range(1, n + 1):
        _avisar(f'el puesto {op.get("puesto")} no está en la lista (va del 1 al {n}): va al {puesto}.')
    acento = B.color(op.get('color') or OPCIONES['color'])
    tinta = TINTA if _luz(acento) > 0.6 else BLANCO
    e['n'], e['nueva'], e['puesto'], e['acento'] = n, nueva, puesto, acento
    if nueva and puesto in lista:
        _avisar(f'el puesto {puesto} ya tenía «{lista[puesto]}»: «{nueva}» lo sustituye.')

    # el tiempo: si el efecto dura menos de lo normal, todo va más deprisa
    f = min(1.0, c.dur / DURACION)
    e['f'] = f
    momento = str(op.get('momento') or '').strip()
    t_in = 0.75
    if momento and momento.lower() != 'auto':
        try:
            t_in = float(momento.replace(',', '.')) / f
        except ValueError:
            _avisar(f'«momento={momento}» no es un número de segundos: entra a los {0.75 * f:.2f} s.')
    tope = DURACION - 2.25
    if t_in > tope:
        _avisar(f'la palabra nueva entraría muy tarde para que se vea llegar: entra a los {tope * f:.2f} s.')
    e['t_in'] = t_in = min(max(0.2, t_in), tope)
    e['t_vuela'] = t_in + 0.72
    e['t_llega'] = e['t_vuela'] + 0.62

    # 1) el título: en una línea si cabe encima de la cabeza; si no, del ancho de la columna
    ficha_t, resto = _titulo(op.get('titulo'))
    cab = None
    techo = TECHO * u
    if ficha_t or resto:
        cab = _cabecera(c, ficha_t, resto, (c.W - 60 * u) - IZQ * u, True, acento, tinta)
        if cab is not None and techo + cab[2] + 18 * u >= e['cabeza']:
            cab = None
        if cab is None:
            lim = _limite(c, techo, techo + 150 * u, e)
            ancho = (lim - IZQ * u) if lim is not None else 440 * u
            cab = _cabecera(c, ficha_t, resto, max(200 * u, min(440 * u, ancho)), False, acento, tinta)
    e['cabecera'] = cab
    arriba = techo + (cab[2] + 24 * u if cab else 0)

    # 2) la columna: lo más grande que quepa entre el título y el suelo, y que a la altura de la cara acabe antes de ella
    k = 1.0
    roza = False
    for _ in range(6):
        paso = min(PASO_MAX * u, (SUELO * u - arriba) / n) * k
        h = max(16, int(round(ALTO * paso)))
        g = _geometria(h, u)
        largos = [_largo(w, 'bold', g['st']) for w in lista.values()]
        if nueva:
            largos.append(_largo(nueva, 'extrabold', g['st']))
        texto = min(max(largos + [2.2 * h]), 440 * u * k)
        lleno = g['tx'] + texto + g['cp'] + g['pad']                       # el ancho que pide la palabra más larga
        justo = g['tx'] + max(0.75 * texto, 2.2 * h) + g['cp'] + g['pad']  # …si esa palabra se encoge al 75 %
        lims = []
        for i in range(n):
            top = arriba + paso * i + (paso - h) / 2
            lim = _limite(c, top, top + h, e)
            if lim is not None:
                lims.append(lim)
        sitio = (min(lims) - IZQ * u) if lims else None
        if sitio is None or lleno <= sitio:
            ancho = lleno
            break
        if justo <= sitio:                                                 # cabe encogiendo solo las palabras largas
            ancho = sitio
            break
        if k <= K_MIN:
            ancho = max(sitio, g['tx'] + 1.2 * h)
            roza = ancho > sitio + 1
            break
        k = max(K_MIN, k * sitio / justo * 0.995)
    ancho = int(math.floor(ancho))
    if roza:
        _avisar('no hay sitio a la izquierda de la cara: la columna roza la cabeza. Mejor un tramo donde se te vea más '
                'centrado o más lejos.')
    elif k < 0.97:
        _avisar(f'la columna va al {k * 100:.0f} % para no taparte la cara.')
    e['k'] = k
    e['g'] = g
    e['ancho'] = ancho
    e['x0'] = int(round(IZQ * u))
    e['ys'] = [int(round(arriba + paso * i + (paso - h) / 2)) + h / 2 for i in range(n)]   # el centro de cada fila

    # 3) las capas de cada fila
    sitio = ancho - g['tx'] - g['cp'] - g['pad']
    capas = []
    for i in range(n):
        p = i + 1
        w = lista.get(p, '')
        tam = g['st']
        if w and _largo(w, 'bold', tam) > sitio:
            tam = max(0.6 * g['st'], g['st'] * sitio / _largo(w, 'bold', g['st']))
        capas.append(_capa_fila(p, w, g, ancho, u, 'normal', tam=tam))
    e['capas'] = capas
    e['sombra'] = _sombra_fila(ancho, h, g['r'], u)

    # 4) la palabra nueva: su pastilla pequeña (en la fila), la grande (cuando entra) y el camino entre las dos
    if nueva:
        i = puesto - 1
        e['encendida'] = _capa_fila(puesto, '', g, ancho, u, 'encendida', acento, tinta)
        e['late'] = _capa_fila(puesto, '', g, ancho, u, 'late', acento)
        st_n = g['st']
        hueco_ficha = ancho - g['x_ficha'] - g['pad']
        if _largo(nueva, 'extrabold', st_n) + 2 * g['cp'] > hueco_ficha:
            st_n = max(0.55 * g['st'], hueco_ficha / (_largo(nueva, 'extrabold', 100) / 100 + 0.84))
        chica = _ficha(nueva, st_n, acento, tinta, u)
        e['chica'] = chica
        e['chica_dx'] = g['x_ficha'] + chica.width / 2 - ancho / 2         # su centro, desde el centro de la fila
        largo1 = _largo(nueva, 'extrabold', 100) / 100
        sb = min(GRANDE * u, (min(820 * u, c.W - 2 * IZQ * u - 40 * u)) / (largo1 + 0.84))
        grande = _ficha(nueva, sb, acento, tinta, u)
        e['grande'] = _con_halo(grande, acento, 16 * u, 0.55, 14 * u, 10 * u, 0.45)
        e['fin'] = chica.width / grande.width                              # la escala al llegar
        # el brillo de la fila encendida
        hal = Image.new('RGBA', (ancho + int(80 * u), h + int(80 * u)), (0, 0, 0, 0))
        hal.alpha_composite(B.caja(ancho, h, g['r'], acento[:3] + (255,)), (int(40 * u), int(40 * u)))
        e['brillo'] = hal.filter(ImageFilter.GaussianBlur(14 * u))
        e['rayas'] = [B.caja(30 * u, 8 * u, 4 * u, BLANCO),
                      B.caja(30 * u, 8 * u, 4 * u, tuple(int(B.mezclar(v, 255, 0.35)) for v in acento[:3]) + (255,))]
        # dónde entra: abajo, en la zona de los textos, debajo de la barbilla
        hb = grande.height
        yb = max(e['barbilla'] + 70 * u + hb / 2, 1350 * u)
        yb = min(yb, 1590 * u - hb / 2 - 10 * u)
        p0 = (c.W / 2, yb)
        p2 = (e['x0'] + ancho / 2 + e['chica_dx'], e['ys'][i])
        p1 = (p2[0] + 20 * u, p0[1])                                       # primero hacia la izquierda, luego sube
        caja_cara = (cx - 0.62 * ac - 14 * u, e['cabeza'], cx + 0.62 * ac + 14 * u, e['barbilla'] + 10 * u)
        for _ in range(10):                                               # que el camino no pase por la cara
            choca = False
            for kf in np.linspace(0, 1, 41):
                x, y, esc = _vuelo(kf, p0, p1, p2, e['fin'])
                hw, hh = grande.width * esc / 2, grande.height * esc / 2
                if x + hw > caja_cara[0] and x - hw < caja_cara[2] and y + hh > caja_cara[1] and y - hh < caja_cara[3]:
                    choca = True
                    break
            if not choca:
                break
            p1 = (p1[0] - 50 * u, p1[1] + 30 * u)
        e['camino'] = (p0, p1, p2)

    # 5) el cristal: el recuadro donde se calcula (la columna, con aire para que entre deslizándose y dé su saltito)
    X1 = int(min(c.W, math.ceil(e['x0'] + ancho + 40 * u)))
    Y0 = int(max(0, math.floor(e['ys'][0] - h / 2 - 24 * u)))
    Y1 = int(min(c.H, math.ceil(e['ys'][-1] + h / 2 + 24 * u)))
    e['recuadro'] = (0, Y0, X1, Y1)
    e['_quietas'] = {}
    e['_formas'] = {}
    e['listo'] = True


def _vuelo(kf, p0, p1, p2, fin):
    """Dónde va la palabra nueva (x, y) y a qué escala, en el punto kf (0–1) de su vuelo."""
    s = B.suave(kf) * 0.35 + B.sale(kf) * 0.65                       # arranca con fuerza y frena al llegar
    x = (1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * p1[0] + s * s * p2[0]
    y = (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * p1[1] + s * s * p2[1]
    esc = B.mezclar(1.0, fin, B.sale(min(1.0, kf * 1.25)))             # encoge deprisa: llega chica antes de subir
    return x, y, esc


# ── Cada cuadro ─────────────────────────────────────────────────────────────────────────────────────────────────────
def _vidrio(c, X0, Y0, X1, Y1):
    """Lo de detrás de la columna, muy desenfocado y oscurecido. Para que sea rápido, se desenfoca en pequeño."""
    u = c.u
    trozo = c.img[Y0:Y1, X0:X1]
    h, w = trozo.shape[:2]
    pw, ph = max(2, w // 8), max(2, h // 8)
    if cv2 is not None:
        peq = cv2.resize(trozo, (pw, ph), interpolation=cv2.INTER_AREA)
        peq = cv2.GaussianBlur(peq, (0, 0), 2.8 * u)
        borroso = cv2.resize(peq, (w, h), interpolation=cv2.INTER_LINEAR)
    else:
        im = B.a_capa(trozo).convert('RGB').resize((pw, ph), Image.BOX).filter(ImageFilter.GaussianBlur(2.8 * u))
        borroso = np.asarray(im.resize((w, h), Image.BILINEAR), np.float32) / 255.0
    return borroso * 0.34 + TINTE * 0.66


def _cristal(c, vid, i, cx, cy, sc, alfa, quieta):
    """El cristal de una fila (su forma con decimales), con su opacidad."""
    e = c.estado
    g = e['g']
    X0, Y0, X1, Y1 = e['recuadro']
    hw, hh, r = e['ancho'] / 2 * sc, g['h'] / 2 * sc, g['r'] * sc
    x0, x1 = int(max(X0, math.floor(cx - hw - 2))), int(min(X1, math.ceil(cx + hw + 2)))
    y0, y1 = int(max(Y0, math.floor(cy - hh - 2))), int(min(Y1, math.ceil(cy + hh + 2)))
    if x1 <= x0 or y1 <= y0:
        return
    llave = (i, round(cx, 2), round(cy, 2))
    forma = e['_formas'].get(llave) if quieta else None
    if forma is None:
        xx, yy = np.meshgrid(np.arange(x0, x1, dtype=np.float32) + 0.5, np.arange(y0, y1, dtype=np.float32) + 0.5)
        forma = np.clip(0.5 - _sdf(xx, yy, cx, cy, hw, hh, r), 0.0, 1.0).astype(np.float32)[..., None]
        if quieta:
            e['_formas'][llave] = forma
    zona = c.img[y0:y1, x0:x1]
    zona += (vid[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0] - zona) * (forma * np.float32(alfa))


def _poner(c, clave, capa, cx, cy, quieta, alfa, **mov):
    """Mientras se mueve, B.poner (con decimales). Quieta, se coloca una vez y se guarda: después solo se mezcla."""
    if alfa <= 0.003:
        return
    if not quieta:
        B.poner(c, capa, cx, cy, alfa=alfa, **mov)
        return
    guardadas = c.estado['_quietas']
    llave = (clave, round(cx, 2), round(cy, 2))
    if llave not in guardadas:
        w, h = capa.size
        X0, Y0 = max(0, int(math.floor(cx - w / 2)) - 2), max(0, int(math.floor(cy - h / 2)) - 2)
        X1, Y1 = min(c.W, int(math.ceil(cx + w / 2)) + 2), min(c.H, int(math.ceil(cy + h / 2)) + 2)
        if X1 <= X0 or Y1 <= Y0:
            guardadas[llave] = None
        else:
            hecha = capa.convert('RGBa').transform((X1 - X0, Y1 - Y0), Image.AFFINE,
                                                   (1, 0, X0 - cx + w / 2, 0, 1, Y0 - cy + h / 2),
                                                   resample=Image.BICUBIC).convert('RGBA')
            arr = np.asarray(hecha, np.float32) / 255.0
            guardadas[llave] = (X0, Y0, X1, Y1, np.ascontiguousarray(arr[..., :3]), np.ascontiguousarray(arr[..., 3:4]))
    g = guardadas[llave]
    if g is None:
        return
    X0, Y0, X1, Y1, rgb, a = g
    al = a * np.float32(alfa)
    zona = c.img[Y0:Y1, X0:X1]
    zona *= (1.0 - al)
    zona += rgb * al


def _destello(c, cx, cy, w, h, k):
    """Rayitas que salen de la pastilla hacia fuera y se apagan (k de 0 a 1)."""
    if k <= 0 or k >= 1:
        return
    u = c.u
    e = c.estado
    dist = (12 + 40 * B.sale(k)) * u
    alfa = (1 - B.entra(k)) * min(1.0, k * 7)
    sitios = []
    for ang in (-62, -31, 0, 31, 62):                                  # en abanico por la derecha: arriba está el título
        th = math.radians(ang)                                         # o la fila de antes, y abajo la siguiente
        sitios.append((w / 2 + dist * math.cos(th) + 4 * u, (h / 2) * math.sin(th) + dist * math.sin(th) * 0.7, th))
    for n, (x, y, th) in enumerate(sitios):
        B.poner(c, e['rayas'][n % 2], cx + x, cy + y, escala=1 - 0.55 * k, giro=math.degrees(th), alfa=alfa)


def dibujar(c):
    e = c.estado
    if 'estilo' not in e:
        e['estilo'] = _estilo(c.op)
    if e['estilo'] == 'tiers':
        return _dibujar_tiers(c)
    if e['estilo'] == 'podio':
        return _dibujar_podio(c)
    if not e.get('listo'):
        _preparar(c)
    u = c.u
    tt = c.t / e['f']                                                  # el tiempo del efecto (más deprisa si dura menos)
    g, ancho, n = e['g'], e['ancho'], e['n']
    fuera = B.suave(B.tramo(c.queda, 0, 0.35))                          # el fundido del final…
    sal = -(1 - fuera) * 34 * u                                         # …hacia la izquierda
    parada = abs(sal) < 0.01

    # 1) el título
    if e['cabecera']:
        capa, pad, _ = e['cabecera']
        k = B.sale(B.tramo(tt, 0, 0.4))
        alfa = B.tramo(tt, 0, 0.25) * fuera
        x = e['x0'] - pad + capa.width / 2 + sal
        y = TECHO * u - pad + capa.height / 2 - (1 - k) * 18 * u
        _poner(c, 'titulo', capa, x, y, k >= 1 and parada, alfa)

    # 2) la columna
    nueva = bool(e.get('nueva'))
    destino = e['puesto'] - 1 if nueva else -1
    t_in, t_vuela, t_llega = e.get('t_in', 99), e.get('t_vuela', 99), e.get('t_llega', 99)
    k_on = B.tramo(tt, t_llega - 0.02, t_llega + 0.08) if nueva else 0.0   # el puesto se enciende, de golpe pero suave
    kb = B.tramo(tt, t_llega, t_llega + 0.5)                            # y da un saltito
    salto = 1 + 0.06 * math.sin(math.pi * min(1.0, kb * 1.6)) * (1 - kb) if 0 < kb < 1 else 1.0
    X0, Y0, X1, Y1 = e['recuadro']
    vid = None
    for i in range(n):
        t0 = 0.1 + 0.05 * i
        k = B.sale(B.tramo(tt, t0, t0 + 0.42))
        alfa = B.tramo(tt, t0, t0 + 0.22) * fuera
        if alfa <= 0.003:
            continue
        cx = e['x0'] + ancho / 2 - (1 - k) * 48 * u + sal
        cy = e['ys'][i]
        sc = salto if i == destino else 1.0
        quieta = k >= 1 and parada and sc == 1.0
        if vid is None:                                                 # lo de detrás, antes de pintar nada encima
            vid = _vidrio(c, X0, Y0, X1, Y1)
        if i == destino and k_on > 0:                                   # el brillo de su color, por fuera
            kd = B.tramo(tt, t_llega - 0.03, t_llega + 0.9)
            brillo = (0.3 + 0.6 * (1 - B.sale(kd))) * k_on
            _poner(c, 'brillo', e['brillo'], cx, cy, quieta, brillo * alfa, escala=sc)
        _poner(c, 'sombra', e['sombra'], cx, cy, quieta, alfa, escala=sc)
        _cristal(c, vid, i, cx, cy, sc, alfa, quieta)
        if i == destino:
            # lo de antes se va cuando lo encendido ya lo tapa (si se cruzan a la vez, el número se pierde un momento)
            _poner(c, f'fila{i}', e['capas'][i], cx, cy, quieta, alfa * (1 - B.tramo(k_on, 0.6, 1.0)), escala=sc)
            if t_in + 0.2 < tt and k_on < 1:                            # mientras llega, su puesto late
                late = 0.5 - 0.5 * math.cos(2 * math.pi * (tt - t_in - 0.2) / 0.6)
                a_late = (0.2 + 0.7 * late) * B.tramo(tt, t_in + 0.2, t_in + 0.4) * (1 - k_on)
                _poner(c, 'late', e['late'], cx, cy, False, alfa * a_late, escala=sc)
            if k_on > 0:
                _poner(c, 'encendida', e['encendida'], cx, cy, quieta, alfa * k_on, escala=sc)
        else:
            _poner(c, f'fila{i}', e['capas'][i], cx, cy, quieta, alfa)

    if not nueva:
        return

    # 3) la pastilla ya en su puesto (nítida), con el saltito de la fila
    i = destino
    fx = e['x0'] + ancho / 2 + sal + e['chica_dx'] * salto
    fy = e['ys'][i]
    a_chica = B.tramo(tt, t_llega - 0.02, t_llega + 0.07) * fuera
    if a_chica > 0.003:
        _poner(c, 'chica', e['chica'], fx, fy, salto == 1.0 and parada, a_chica, escala=salto)

    # 4) la palabra nueva: entra grande abajo con un rebote, espera y vuela a su puesto encogiéndose
    if t_in <= tt < t_llega + 0.07:
        p0, p1, p2 = e['camino']
        if tt < t_vuela:
            kp = B.tramo(tt, t_in, t_in + 0.45)
            esc = 0.55 + 0.45 * B.rebote(kp, 1.5)
            flota = math.sin(math.pi * (tt - t_in) / (t_vuela - t_in)) * 4 * u   # sube un poco y vuelve antes de salir
            x, y = p0[0], p0[1] + (1 - B.sale(kp)) * 40 * u - flota
            giro = 0.0
        else:
            kf = B.tramo(tt, t_vuela, t_llega)
            x, y, esc = _vuelo(kf, p0, p1, p2, e['fin'])
            giro = -7 * math.sin(math.pi * kf)
        a = B.tramo(tt, t_in, t_in + 0.16) * (1 - B.tramo(tt, t_llega, t_llega + 0.07)) * fuera
        B.poner(c, e['grande'], x + sal, y, escala=esc, giro=giro, alfa=a)

    # 5) las chispas al llegar
    kd = B.tramo(tt, t_llega - 0.02, t_llega + 0.55)
    ch = e['chica']
    _destello(c, fx, fy, ch.width * salto, ch.height * salto, kd)


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# Los otros dos estilos: «tiers» (la tier list S, A, B, C, D) y «podio» (el top 5 con medallas). El de arriba («lista»)
# no usa nada de lo que viene ahora.
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════════
ESTILOS = {'lista': 'lista', 'top10': 'lista', 'tiers': 'tiers', 'tier': 'tiers', 'tierlist': 'tiers',
           'podio': 'podio', 'top5': 'podio', 'medallas': 'podio'}
LETRAS = 'SABCDF'
COLOR_TIER = {'S': '#FF3B4E', 'A': '#FF8A1C', 'B': '#FFCF1F', 'C': '#25C760', 'D': '#2F86FF', 'F': '#A855F7'}
LISTA_TIERS = 'A=CapCut|B=Premiere|C=InShot|D=Canva'
LISTA_PODIO = '1=CapCut|2=Premiere|3=InShot|4=Canva|5=iMovie'
PASO_T, PASO_P = 175.0, 180.0     # de una fila a la siguiente, como mucho (tiers y podio)
ALTO_T, ALTO_P = 0.84, 0.84       # el alto de una fila o tarjeta, en fracción del paso
GRANDE_FICHA = 240.0              # el alto de la ficha nueva cuando entra (el logo arriba y el nombre debajo)
CORONA_SOBRA = 34.0               # el aire que se deja bajo el título para la corona del 1
# tiers: cada una que entra (las de `antes` y la nueva) entra grande abajo con un rebote corto (ENTRA_S), espera un poco (vuela a
# los ESPERA_S de entrar), vuela suave (VUELO_S) y, HUECO_S después de que aterrice, entra la siguiente. Kevin, 17 dic 2026:
# *"la animación más lenta… más suave para que no se vea tan brusco. No importa que el video sea un poco más lento"*
ENTRA_S, ESPERA_S, VUELO_S, HUECO_S = 0.6, 0.8, 0.9, 0.35
PRIMERA_S = 0.6                   # cuándo entra la primera (si `momento` va vacío)
COLA_S = 1.65                     # lo que queda después de que aterrice la última: la corona, mirarla y el fundido
# lo que pide la tier list con una de `antes` y la nueva para ir tranquila: 6 s (con una sola, DURACION; cada una más, 2,05 s)
DURACION_SEGUIDAS = round(PRIMERA_S + 2 * (ESPERA_S + VUELO_S) + HUECO_S + COLA_S, 2)
# los metales de las medallas: las paradas de un degradado en diagonal (claro, medio, oscuro, un reflejo y el borde)
ORO = [(0.0, (255, 248, 204)), (0.22, (255, 214, 72)), (0.46, (232, 166, 0)), (0.6, (255, 224, 118)),
       (0.8, (196, 132, 0)), (1.0, (122, 78, 0))]
PLATA = [(0.0, (255, 255, 255)), (0.22, (226, 231, 239)), (0.46, (156, 166, 182)), (0.6, (238, 241, 246)),
         (0.8, (126, 136, 152)), (1.0, (78, 86, 100))]
BRONCE = [(0.0, (255, 222, 192)), (0.22, (234, 160, 98)), (0.46, (174, 96, 42)), (0.6, (240, 176, 118)),
          (0.8, (138, 70, 26)), (1.0, (86, 40, 12))]
METALES = {'oro': ORO, 'plata': PLATA, 'bronce': BRONCE}
TINTA_METAL = {'oro': (96, 60, 0), 'plata': (52, 58, 72), 'bronce': (76, 32, 6)}
DORADO = (255, 196, 36)


def _estilo(op):
    s = ''.join(ch for ch in str(op.get('estilo') or '').strip().lower() if ch.isalnum())
    if not s:
        return 'lista'
    if s in ESTILOS:
        return ESTILOS[s]
    _avisar(f'el estilo «{op.get("estilo")}» no existe (hay lista, tiers y podio): va el de lista.')
    return 'lista'


def _opcion(op, clave, propia):
    """La opción como la escribió la persona; si la dejó como viene (la del estilo lista), la de este estilo."""
    v = op.get(clave)
    v = '' if v is None else str(v).strip()
    return propia if v == str(OPCIONES[clave]).strip() else v


def _mezcla(col, otro, k):
    return tuple(int(round(col[i] + (otro[i] - col[i]) * k)) for i in range(3))


def _normal(s):
    s = unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode()
    return ''.join(ch for ch in s.lower() if ch.isalnum())


def _logos(carpeta):
    """{nombre sin tildes ni espacios: imagen} con los logos de la carpeta (capcut.png → «capcut»)."""
    carpeta = str(carpeta or '').strip()
    if not carpeta:
        return {}
    if not os.path.isdir(carpeta):
        _avisar(f'no encuentro la carpeta de logos «{carpeta}»: van las iniciales.')
        return {}
    r = {}
    for nombre in sorted(os.listdir(carpeta)):
        base, _, ext = nombre.rpartition('.')
        if not base or ext.lower() not in ('png', 'jpg', 'jpeg', 'webp'):
            continue
        try:
            r[_normal(base)] = Image.open(os.path.join(carpeta, nombre)).convert('RGBA')
        except Exception:
            _avisar(f'no puedo abrir el logo «{nombre}» (¿es un SVG?): va la inicial.')
    return r


def _letra(x, letras):
    """'S', 's' o un número (1 = la primera fila) → la letra; None si no está."""
    s = str(x or '').strip().upper()
    if len(s) == 1 and s in letras:
        return s
    try:
        i = int(float(s.replace(',', '.')))
    except ValueError:
        return None
    return letras[i - 1] if 1 <= i <= len(letras) else None


def _lista_tiers(texto, letras):
    """'A=CapCut|B=Premiere|A=VN' → {'A': ['CapCut', 'VN'], 'B': ['Premiere']} (vale también «A:CapCut» y «A=CapCut,VN»)."""
    r = {}
    for trozo in str(texto or '').split('|'):
        trozo = trozo.strip()
        if not trozo:
            continue
        sep = '=' if '=' in trozo else (':' if ':' in trozo else None)
        if sep is None:
            _avisar(f'«{trozo}» no lleva su fila (va así: «A=CapCut»): no sale.')
            continue
        a, _, palabras = trozo.partition(sep)
        letra = _letra(a, letras)
        if letra is None:
            _avisar(f'la fila «{a.strip()}» no está en la tier list (hay {", ".join(letras)}): «{palabras.strip()}» no sale.')
            continue
        for w in palabras.split(','):
            if w.strip():
                r.setdefault(letra, []).append(w.strip())
    return r


def _pares_tiers(texto, letras):
    """'A=CapCut|B=VN' → [('A', 'CapCut'), ('B', 'VN')], en el orden en que se escribieron (el orden en que entran)."""
    r = []
    for trozo in str(texto or '').split('|'):
        trozo = trozo.strip()
        if not trozo:
            continue
        sep = '=' if '=' in trozo else (':' if ':' in trozo else None)
        if sep is None:
            _avisar(f'«{trozo}» (en antes) no lleva su fila (va así: «A=CapCut»): no entra.')
            continue
        a, _, palabras = trozo.partition(sep)
        letra = _letra(a, letras)
        if letra is None:
            _avisar(f'la fila «{a.strip()}» (en antes) no está en la tier list (hay {", ".join(letras)}): '
                    f'«{palabras.strip()}» no entra.')
            continue
        for w in palabras.split(','):
            if w.strip():
                r.append((letra, w.strip()))
    return r


# ── Piezas con volumen ──────────────────────────────────────────────────────────────────────────────────────────────
def _degradado(w, h, paradas, angulo=90.0):
    """Un degradado (h × w × 3, de 0 a 255) con varias paradas [(0–1, (r, g, b))]. angulo 90: de arriba abajo; 45: en
    diagonal, desde arriba a la izquierda."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    a = math.radians(angulo)
    t = xx * math.cos(a) + yy * math.sin(a)
    t = (t - t.min()) / max(1e-6, float(t.max() - t.min()))
    pos = [p for p, _ in paradas]
    return np.stack([np.interp(t, pos, [col[i] for _, col in paradas]) for i in range(3)], -1)


def _relleno(w, h, paradas, forma, angulo=90.0):
    """Una capa RGBA con el degradado dentro de la forma (una máscara L del mismo tamaño)."""
    rgb = np.clip(_degradado(w, h, paradas, angulo) + 0.5, 0, 255).astype(np.uint8)
    capa = Image.fromarray(rgb, 'RGB').convert('RGBA')
    capa.putalpha(forma)
    return capa


def _luz_arriba(forma, fuerza=0.3, hasta=0.5):
    """Un brillo blanco dentro de la forma, fuerte arriba y que se apaga a `hasta` del alto."""
    w, h = forma.size
    ys = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    luz = np.clip(fuerza * (1 - ys / hasta), 0, None)
    capa = np.zeros((h, w, 4), np.uint8)
    capa[..., :3] = 255
    capa[..., 3] = np.clip(np.asarray(forma, np.float32) * luz, 0, 255).astype(np.uint8)
    return Image.fromarray(capa, 'RGBA')


def _chispa(tam):
    """Una chispa de cuatro puntas, blanca con un brillo suave (la del efecto «dinero»)."""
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


def _discontinua(w, h, r, col, grosor, raya, hueco):
    """El contorno de un rectángulo redondeado en rayas: el sitio vacío que espera a la nueva."""
    S = 3
    W, H = max(2, int(round(w))), max(2, int(round(h)))
    g = grosor * S
    m = g / 2
    x0, y0, x1, y1 = m, m, W * S - m, H * S - m
    rr = max(0.0, min(r * S - m, (x1 - x0) / 2, (y1 - y0) / 2))
    pts = []
    for (ax, ay, a0) in ((x1 - rr, y0 + rr, -90), (x1 - rr, y1 - rr, 0), (x0 + rr, y1 - rr, 90), (x0 + rr, y0 + rr, 180)):
        for k in range(13):
            a = math.radians(a0 + 90 * k / 12)
            pts.append((ax + rr * math.cos(a), ay + rr * math.sin(a)))
    pts.append(pts[0])
    px, py = np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
    largo = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(px), np.diff(py)))])
    total = float(largo[-1])
    n = max(1, int(round(total / ((raya + hueco) * S))))
    periodo = total / n
    trazo = periodo * raya / (raya + hueco)
    big = Image.new('L', (W * S, H * S), 0)
    d = ImageDraw.Draw(big)
    for k in range(n):
        s = np.linspace(k * periodo, k * periodo + trazo, 10)
        seg = list(zip(np.interp(s, largo, px).tolist(), np.interp(s, largo, py).tolist()))
        d.line(seg, fill=255, width=max(1, int(round(g))), joint='curve')
        for x, y in (seg[0], seg[-1]):                                    # las puntas, redondas
            d.ellipse([x - m, y - m, x + m, y + m], fill=255)
    capa = Image.new('RGBA', (W, H), tuple(col[:3]) + (0,))
    capa.putalpha(big.resize((W, H), Image.LANCZOS))
    return capa


def _icono(img, nombre, lado, u):
    """El logo cuadrado con sus esquinas redondeadas; sin logo, la inicial en un cuadrado oscuro con volumen."""
    n = max(4, int(round(lado)))
    r = 0.24 * n
    if img is not None:
        capa = B.recortar_redondo(ImageOps.fit(img, (n, n), Image.LANCZOS), r)
    else:
        capa = _relleno(n, n, [(0.0, (78, 78, 102)), (1.0, (28, 28, 40))], B.caja(n, n, r, BLANCO).split()[3])
        letra = next((ch.upper() for ch in nombre if ch.isalnum()), '')
        if letra:
            _escribir(capa, letra, 0.5 * n, 'extrabold', n / 2, n / 2, BLANCO, 'm')
    capa.alpha_composite(B.caja(n, n, r, (0, 0, 0, 0), borde=(255, 255, 255, 64), grosor=max(1.0, 0.03 * n)))
    return capa


def _ancho_ficha(nombre, T, modo, s=1.0):
    """El ancho de una ficha de alto T (ver `_ficha_app`), con la letra del nombre al s."""
    tw = _largo(nombre, 'extrabold' if modo == 'nueva' else 'bold', 0.28 * T * s)
    return max(0.56 * T, tw) + (0.0 if modo == 'plano' else 0.2 * T)


def _ficha_app(nombre, logo, T, modo, u, acento=None, tinta=None, s=1.0):
    """Una ficha de alto T, como las de una tier list: el logo (o la inicial) arriba y el nombre debajo. modo 'ficha'
    (cristal claro), 'oscura' (la misma con el cristal oscuro de la fila debajo, para cuando vuela sola), 'nueva' (del color de
    acento, con brillo y canto) o 'plano' (sin fondo). La capa lleva arriba el mismo aire que el canto abajo: su centro es el
    centro de la ficha."""
    pad, lado, hueco = 0.07 * T, 0.56 * T, 0.04 * T
    peso = 'extrabold' if modo == 'nueva' else 'bold'
    w = _ancho_ficha(nombre, T, modo, s)
    canto = int(round(0.05 * T)) if modo == 'nueva' else 0
    W, Hc = int(math.ceil(w)), int(math.ceil(T))
    capa = Image.new('RGBA', (W, Hc + 2 * canto), (0, 0, 0, 0))
    r = 0.17 * T
    if modo == 'nueva':
        capa.alpha_composite(B.caja(W, Hc, r, _mezcla(acento, (0, 0, 0), 0.42) + (255,)), (0, 2 * canto))
        forma = B.caja(W, Hc, r, BLANCO).split()[3]
        cara = _relleno(W, Hc, [(0.0, _mezcla(acento, (255, 255, 255), 0.32)), (0.55, tuple(acento[:3])),
                                (1.0, _mezcla(acento, (0, 0, 0), 0.1))], forma)
        cara.alpha_composite(_luz_arriba(forma, 0.24, 0.45))
        cara.alpha_composite(B.caja(W, Hc, r, (0, 0, 0, 0), borde=(255, 255, 255, 130), grosor=max(1.0, 0.014 * T)))
        capa.alpha_composite(cara, (0, canto))
    elif modo in ('ficha', 'oscura'):
        if modo == 'oscura':                          # la misma ficha con el cristal oscuro de la fila debajo (cuando va sola)
            capa.alpha_composite(B.caja(W, Hc, r, (24, 22, 36, 228)), (0, canto))
        capa.alpha_composite(B.caja(W, Hc, r, (255, 255, 255, 26), borde=(255, 255, 255, 66),
                                    grosor=max(1.0, 0.012 * T)), (0, canto))
    icono = _icono(logo, nombre, lado, u)
    capa.alpha_composite(icono, (int(round((W - icono.width) / 2)), int(round(canto + pad))))
    y_nombre = canto + pad + lado + hueco + (T - 2 * pad - lado - hueco) / 2
    _escribir(capa, nombre, 0.28 * T * s, peso, W / 2, y_nombre, tinta if modo == 'nueva' else BLANCO, 'm')
    return capa


def _bloque(w, h, r, col, letra, u):
    """El cuadro de la letra de una fila (w × h): su color con volumen (degradado, brillo arriba, un filo claro y un canto
    debajo) y la letra grande con su sombra."""
    W, H = int(round(w)), int(round(h))
    canto = max(3, int(round(7 * u)))
    hc = H - canto
    capa = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    capa.alpha_composite(B.caja(W, hc, r, _mezcla(col, (0, 0, 0), 0.45) + (255,)), (0, canto))
    forma = B.caja(W, hc, r, BLANCO).split()[3]
    cara = _relleno(W, hc, [(0.0, _mezcla(col, (255, 255, 255), 0.34)), (0.5, tuple(col[:3])),
                            (1.0, _mezcla(col, (0, 0, 0), 0.16))], forma)
    cara.alpha_composite(_luz_arriba(forma, 0.28, 0.46))
    cara.alpha_composite(B.caja(W, hc, r, (0, 0, 0, 0), borde=_mezcla(col, (255, 255, 255), 0.6) + (170,),
                                grosor=max(1.0, 1.6 * u)))
    # la letra, blanca y en 3D: un filo y un canto del color oscuro del cuadro (así se lee también sobre el amarillo)
    tam = 0.58 * hc
    f = B.fuente('extrabold', tam)
    y = hc / 2 + (-f.getbbox('H', anchor='ls')[1]) / 2 - 0.03 * tam
    oscuro = _mezcla(col, (0, 0, 0), 0.55) + (255,)
    borde = max(1, int(round(0.035 * tam)))
    d = ImageDraw.Draw(cara)
    for k in range(max(2, int(round(0.08 * tam))), 0, -1):
        d.text((W / 2, y + k), letra, font=f, fill=oscuro, anchor='ms', stroke_width=borde, stroke_fill=oscuro)
    d.text((W / 2, y), letra, font=f, fill=BLANCO, anchor='ms', stroke_width=borde, stroke_fill=oscuro)
    capa.alpha_composite(cara, (0, 0))
    return capa


def _disco(W, diam, dy=0.0):
    m = Image.new('L', (W, W), 0)
    o = (W - diam) / 2
    ImageDraw.Draw(m).ellipse([o, o + dy, o + diam - 1, o + diam - 1 + dy], fill=255)
    return m


def _medalla(D, numero, metal, u):
    """La medalla de un puesto (D de diámetro): metálica (oro, plata o bronce: el aro, el bisel hundido, la cara, el número
    grabado, un brillo y un canto debajo) o neutra (metal oscuro con el número en blanco). Devuelve (capa, forma de la cara
    en la capa, para el reflejo); el centro de la capa es el de la medalla, con su sombra."""
    S = 3
    d = int(round(D * S))
    canto = int(round(0.075 * D * S))
    W = d + 2 * (canto + int(round(0.04 * D * S)))
    capa = Image.new('RGBA', (W, W), (0, 0, 0, 0))
    if metal:
        paradas = METALES[metal]
        base = Image.new('RGBA', (W, W), _mezcla(paradas[-1][1], (0, 0, 0), 0.3) + (255,))
        base.putalpha(_disco(W, d, canto))
        capa.alpha_composite(base)
        capa.alpha_composite(_relleno(W, W, paradas, _disco(W, d), 45))
        capa.alpha_composite(_relleno(W, W, [(1 - p, col) for p, col in reversed(paradas)], _disco(W, 0.82 * d), 45))
        suaves = [(0.0, paradas[0][1]), (0.4, paradas[1][1]), (0.75, paradas[2][1]), (1.0, paradas[4][1])]
        capa.alpha_composite(_relleno(W, W, suaves, _disco(W, 0.73 * d), 60))
        col_num, luz_num = TINTA_METAL[metal] + (255,), (255, 255, 255, 150)
        brillo = 0.42
    else:
        base = Image.new('RGBA', (W, W), (8, 8, 12, 255))
        base.putalpha(_disco(W, d, canto))
        capa.alpha_composite(base)
        capa.alpha_composite(_relleno(W, W, [(0.0, (120, 120, 140)), (1.0, (34, 34, 46))], _disco(W, d), 60))
        capa.alpha_composite(_relleno(W, W, [(0.0, (62, 62, 80)), (1.0, (20, 20, 28))], _disco(W, 0.84 * d), 70))
        col_num, luz_num = BLANCO, (0, 0, 0, 150)
        brillo = 0.16
    tam = (0.52 if len(str(numero)) < 2 else 0.42) * d
    _escribir(capa, str(numero), tam, 'extrabold', W / 2, W / 2 + 0.05 * tam, luz_num, 'm')
    _escribir(capa, str(numero), tam, 'extrabold', W / 2, W / 2, col_num, 'm')
    o = (W - d) / 2
    gl = Image.new('L', (W, W), 0)
    ImageDraw.Draw(gl).ellipse([o + 0.14 * d, o + 0.05 * d, o + 0.66 * d, o + 0.4 * d], fill=255)
    gl = np.minimum(np.asarray(gl.filter(ImageFilter.GaussianBlur(0.07 * d)), np.float32) * brillo,
                    np.asarray(_disco(W, d), np.float32))
    luz = np.zeros((W, W, 4), np.uint8)
    luz[..., :3] = 255
    luz[..., 3] = np.clip(gl, 0, 255).astype(np.uint8)
    capa.alpha_composite(Image.fromarray(luz, 'RGBA'))
    n = max(4, int(round(W / S)))
    capa = capa.resize((n, n), Image.LANCZOS)
    forma = _disco(W, d).resize((n, n), Image.LANCZOS)
    con = B.con_sombra(capa, 7 * u, 5 * u, 130)
    pad = (con.width - n) // 2
    forma_con = Image.new('L', con.size, 0)
    forma_con.paste(forma, (pad, pad))
    return con, forma_con


def _corona(w, u):
    """La corona dorada (w de ancho), con volumen: el oro en degradado, un canto debajo, el filo, tres puntas con su bola,
    la banda con sus piedras y un brillo. El centro de la capa es el de la corona."""
    S = 3
    W, H = int(round(w * S)), int(round(0.78 * w * S))
    canto = int(round(0.07 * w * S))
    pad = int(round(0.14 * w * S))
    CW, CH = W + 2 * pad, H + 2 * pad + 2 * canto
    ox, oy = pad, pad + canto

    def P(x, y):
        return (ox + x * W, oy + y * H)

    cuerpo = [P(0.05, 0.9), P(0.0, 0.3), P(0.27, 0.58), P(0.5, 0.12), P(0.73, 0.58), P(1.0, 0.3), P(0.95, 0.9)]
    bolas = [(0.0, 0.3, 0.08), (0.5, 0.12, 0.09), (1.0, 0.3, 0.08)]
    banda = (P(0.02, 0.7), P(0.98, 0.98))

    def forma(dy=0.0, con_banda=True):
        m = Image.new('L', (CW, CH), 0)
        dm = ImageDraw.Draw(m)
        dm.polygon([(x, y + dy) for x, y in cuerpo], fill=255)
        for bx, by, br in bolas:
            x, y = P(bx, by)
            dm.ellipse([x - br * W, y - br * W + dy, x + br * W, y + br * W + dy], fill=255)
        if con_banda:
            dm.rounded_rectangle([banda[0][0], banda[0][1] + dy, banda[1][0], banda[1][1] + dy], radius=0.07 * H, fill=255)
        return m

    capa = Image.new('RGBA', (CW, CH), (0, 0, 0, 0))
    base = Image.new('RGBA', (CW, CH), (112, 66, 0, 255))
    base.putalpha(forma(canto))
    capa.alpha_composite(base)
    todo = forma()
    capa.alpha_composite(_relleno(CW, CH, [(0.0, (255, 250, 210)), (0.3, (255, 212, 60)), (0.62, (230, 156, 0)),
                                           (1.0, (150, 94, 0))], todo, 80))
    mb = Image.new('L', (CW, CH), 0)
    ImageDraw.Draw(mb).rounded_rectangle([banda[0][0], banda[0][1], banda[1][0], banda[1][1]], radius=0.07 * H, fill=255)
    capa.alpha_composite(_relleno(CW, CH, [(0.0, (255, 226, 110)), (0.5, (232, 160, 8)), (1.0, (170, 104, 0))], mb, 90))
    # el filo: una línea oscura por dentro del borde
    filo = np.asarray(todo, np.float32) - np.asarray(todo.filter(ImageFilter.MinFilter(5)), np.float32)
    filo = np.maximum(filo, np.asarray(mb, np.float32) - np.asarray(mb.filter(ImageFilter.MinFilter(5)), np.float32))
    oscuro = np.zeros((CH, CW, 4), np.uint8)
    oscuro[..., :3] = (128, 76, 0)
    oscuro[..., 3] = np.clip(filo * 0.85, 0, 255).astype(np.uint8)
    capa.alpha_composite(Image.fromarray(oscuro, 'RGBA'))
    # las piedras
    d = ImageDraw.Draw(capa)
    for (px, rr, col) in ((0.5, 0.075, (230, 32, 60)), (0.24, 0.055, (40, 120, 255)), (0.76, 0.055, (40, 120, 255))):
        x, y = P(px, 0.84)
        R = rr * W
        d.ellipse([x - R, y - R, x + R, y + R], fill=_mezcla(col, (0, 0, 0), 0.35) + (255,))
        d.ellipse([x - 0.8 * R, y - 0.8 * R, x + 0.8 * R, y + 0.8 * R], fill=col + (255,))
        d.ellipse([x - 0.45 * R, y - 0.55 * R, x - 0.05 * R, y - 0.2 * R], fill=(255, 255, 255, 200))
    # el brillo de arriba a la izquierda y el de las bolas
    gl = Image.new('L', (CW, CH), 0)
    dg = ImageDraw.Draw(gl)
    x0, y0 = P(0.06, 0.28)
    x1, y1 = P(0.5, 0.62)
    dg.ellipse([x0, y0, x1, y1], fill=200)
    for bx, by, br in bolas:
        x, y = P(bx, by)
        dg.ellipse([x - 0.6 * br * W, y - 0.7 * br * W, x, y - 0.1 * br * W], fill=255)
    gl = np.minimum(np.asarray(gl.filter(ImageFilter.GaussianBlur(0.02 * W)), np.float32) * 0.55,
                    np.asarray(todo, np.float32))
    luz = np.zeros((CH, CW, 4), np.uint8)
    luz[..., :3] = 255
    luz[..., 3] = np.clip(gl, 0, 255).astype(np.uint8)
    capa.alpha_composite(Image.fromarray(luz, 'RGBA'))
    capa = capa.resize((max(4, int(round(CW / S))), max(4, int(round(CH / S)))), Image.LANCZOS)
    return B.con_sombra(capa, 8 * u, 6 * u, 140)


# ── Lo que comparten los dos estilos ────────────────────────────────────────────────────────────────────────────────
def _caras(c, e):
    cx, cy, ac = (float(v) for v in c.cara)
    e['cara'] = (cx, cy, ac)
    e['cabeza'] = _cabeza_arriba(c)
    e['barbilla'] = cy + 0.56 * ac


def _tiempos(c, e):
    """Cuándo entra la palabra nueva, cuándo vuela y cuándo llega (como en la lista)."""
    f = min(1.0, c.dur / DURACION)
    e['f'] = f
    momento = str(c.op.get('momento') or '').strip()
    t_in = 0.75
    if momento and momento.lower() != 'auto':
        try:
            t_in = float(momento.replace(',', '.')) / f
        except ValueError:
            _avisar(f'«momento={momento}» no es un número de segundos: entra a los {0.75 * f:.2f} s.')
    tope = DURACION - 2.25
    if t_in > tope:
        _avisar(f'la palabra nueva entraría muy tarde para que se vea llegar: entra a los {tope * f:.2f} s.')
    e['t_in'] = t_in = min(max(0.2, t_in), tope)
    e['t_vuela'] = t_in + 0.72
    e['t_llega'] = e['t_vuela'] + 0.62


def _preparar_titulo(c, e, titulo, acento, tinta):
    """El título (como en la lista); devuelve dónde puede empezar lo de debajo."""
    u = c.u
    ficha_t, resto = _titulo(titulo)
    cab = None
    techo = TECHO * u
    if ficha_t or resto:
        cab = _cabecera(c, ficha_t, resto, (c.W - 60 * u) - IZQ * u, True, acento, tinta)
        if cab is not None and techo + cab[2] + 18 * u >= e['cabeza']:
            cab = None
        if cab is None:
            lim = _limite(c, techo, techo + 150 * u, e)
            ancho = (lim - IZQ * u) if lim is not None else 440 * u
            cab = _cabecera(c, ficha_t, resto, max(200 * u, min(440 * u, ancho)), False, acento, tinta)
    e['cabecera'] = cab
    return techo + (cab[2] + 24 * u if cab else 0)


def _pintar_titulo(c, e, tt, fuera, sal, parada):
    if e['cabecera']:
        u = c.u
        capa, pad, _ = e['cabecera']
        k = B.sale(B.tramo(tt, 0, 0.4))
        alfa = B.tramo(tt, 0, 0.25) * fuera
        x = e['x0'] - pad + capa.width / 2 + sal
        y = TECHO * u - pad + capa.height / 2 - (1 - k) * 18 * u
        _poner(c, 'titulo', capa, x, y, k >= 1 and parada, alfa)


def _encajar(c, e, n, arriba, paso_max, alto_frac, pide):
    """Las filas, lo más grandes que quepan entre `arriba` y el suelo y que a la altura de la cara acaben antes de ella (la
    misma cuenta que la lista). pide(h, s) → el ancho que piden las filas de alto h con los nombres al s.
    Devuelve (k, paso, h, ancho, s)."""
    u = c.u
    k, roza = 1.0, False
    for _ in range(8):
        paso = min(paso_max * u, (SUELO * u - arriba) / n) * k
        h = max(16, int(round(alto_frac * paso)))
        lleno, justo = pide(h, 1.0), pide(h, 0.8)
        lims = []
        for i in range(n):
            top = arriba + paso * i + (paso - h) / 2
            lim = _limite(c, top, top + h, e)
            if lim is not None:
                lims.append(lim)
        sitio = (min(lims) - IZQ * u) if lims else None
        if sitio is None or lleno <= sitio:
            ancho = lleno
            break
        if justo <= sitio:
            ancho = sitio
            break
        if k <= K_MIN:
            ancho = max(sitio, pide(h, 0.6))
            roza = ancho > sitio + 1
            break
        k = max(K_MIN, k * sitio / justo * 0.995)
    ancho = int(math.floor(ancho))
    if roza:
        _avisar('no hay sitio a la izquierda de la cara: la columna roza la cabeza. Mejor un tramo donde se te vea más '
                'centrado o más lejos.')
    elif k < 0.97:
        _avisar(f'la columna va al {k * 100:.0f} % para no taparte la cara.')
    s = 1.0                                                               # los nombres, todos a la misma letra
    while s > 0.5 and pide(h, s) > ancho + 0.5:
        s -= 0.02
    return k, paso, h, ancho, s


def _camino(c, e, gw, gh, p2, vuelo=None):
    """El camino de la nueva: sale de abajo (la zona de los textos, debajo de la barbilla), va primero hacia la izquierda y
    sube hasta su sitio, sin pasar por la cara."""
    u = c.u
    cx, cy, ac = e['cara']
    yb = max(e['barbilla'] + 70 * u + gh / 2, 1350 * u)
    yb = min(yb, 1590 * u - gh / 2 - 10 * u)
    p0 = (c.W / 2, yb)
    p1 = (p2[0] + 20 * u, p0[1])
    caja_cara = (cx - 0.62 * ac - 14 * u, e['cabeza'], cx + 0.62 * ac + 14 * u, e['barbilla'] + 10 * u)
    vuelo = vuelo or _vuelo
    for _ in range(10):
        choca = False
        for kf in np.linspace(0, 1, 41):
            x, y, esc = vuelo(kf, p0, p1, p2, e['fin'])
            hw, hh = gw * esc / 2, gh * esc / 2
            if x + hw > caja_cara[0] and x - hw < caja_cara[2] and y + hh > caja_cara[1] and y - hh < caja_cara[3]:
                choca = True
                break
        if not choca:
            break
        p1 = (p1[0] - 50 * u, p1[1] + 30 * u)
    return p0, p1, p2


def _grande(c, e, nueva, logo, T, s, acento, tinta):
    """La ficha nueva en pequeño (en su sitio) y en grande (cuando entra), con la misma forma."""
    u = c.u
    chica = _ficha_app(nueva, logo, T, 'nueva', u, acento, tinta, s)
    tb = GRANDE_FICHA * u
    maximo = min(820 * u, c.W - 2 * IZQ * u - 40 * u)
    tb = min(tb, tb * maximo / max(1.0, _ancho_ficha(nueva, tb, 'nueva', s)))
    grande = _ficha_app(nueva, logo, tb, 'nueva', u, acento, tinta, s)
    e['chica'] = chica
    e['grande'] = _con_halo(grande, acento, 16 * u, 0.55, 14 * u, 10 * u, 0.45)
    e['fin'] = chica.width / grande.width
    e['onda'] = B.caja(chica.width, T, 0.17 * T, (0, 0, 0, 0),
                       borde=acento[:3] + (255,), grosor=max(1.5, 3 * u))
    return grande


def _cristal_en(c, vid, llave, cx, cy, hw, hh, r, alfa, quieta):
    """El cristal de un rectángulo redondeado (con decimales) y su opacidad: lo de detrás, desenfocado y oscurecido."""
    if alfa <= 0.003:
        return
    e = c.estado
    X0, Y0, X1, Y1 = e['recuadro']
    x0, x1 = int(max(X0, math.floor(cx - hw - 2))), int(min(X1, math.ceil(cx + hw + 2)))
    y0, y1 = int(max(Y0, math.floor(cy - hh - 2))), int(min(Y1, math.ceil(cy + hh + 2)))
    if x1 <= x0 or y1 <= y0:
        return
    clave = (llave, round(cx, 2), round(cy, 2), round(hw, 2))
    forma = e['_formas'].get(clave) if quieta else None
    if forma is None:
        xx, yy = np.meshgrid(np.arange(x0, x1, dtype=np.float32) + 0.5, np.arange(y0, y1, dtype=np.float32) + 0.5)
        forma = np.clip(0.5 - _sdf(xx, yy, cx, cy, hw, hh, r), 0.0, 1.0).astype(np.float32)[..., None]
        if quieta:
            e['_formas'][clave] = forma
    zona = c.img[y0:y1, x0:x1]
    zona += (vid[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0] - zona) * (forma * np.float32(alfa))


def _brillo_de(w, h, r, col, u, aire=40.0, borroso=14.0):
    hal = Image.new('RGBA', (int(w + 2 * aire * u), int(h + 2 * aire * u)), (0, 0, 0, 0))
    hal.alpha_composite(B.caja(w, h, r, tuple(col[:3]) + (255,)), (int(aire * u), int(aire * u)))
    return hal.filter(ImageFilter.GaussianBlur(borroso * u))


def _pintar_vuelo(c, e, tt, sal, fuera):
    """La nueva: entra grande abajo con un rebote, espera un momento y vuela a su sitio encogiéndose (como en la lista)."""
    u = c.u
    t_in, t_vuela, t_llega = e['t_in'], e['t_vuela'], e['t_llega']
    if not (t_in <= tt < t_llega + 0.07):
        return
    p0, p1, p2 = e['camino']
    if tt < t_vuela:
        kp = B.tramo(tt, t_in, t_in + 0.45)
        esc = 0.55 + 0.45 * B.rebote(kp, 1.5)
        flota = math.sin(math.pi * (tt - t_in) / (t_vuela - t_in)) * 4 * u
        x, y = p0[0], p0[1] + (1 - B.sale(kp)) * 40 * u - flota
        giro = 0.0
    else:
        kf = B.tramo(tt, t_vuela, t_llega)
        x, y, esc = _vuelo(kf, p0, p1, p2, e['fin'])
        giro = -7 * math.sin(math.pi * kf)
        # si para no pasar por la cara el arco se abre mucho, que no se salga de la zona segura por la izquierda
        x = max(x, IZQ * u + e['chica'].width / e['fin'] * esc / 2 + 4 * u)
    a = B.tramo(tt, t_in, t_in + 0.16) * (1 - B.tramo(tt, t_llega, t_llega + 0.07)) * fuera
    B.poner(c, e['grande'], x + sal, y, escala=esc, giro=giro, alfa=a)


def _chispas(c, e, cx, cy, w, h, s0, alfa, sitios):
    """Chispas de cuatro puntas alrededor de (cx, cy) (en w × h): salen una detrás de otra desde que llega (s0 = segundos
    desde entonces) y vuelven a brillar de vez en cuando."""
    for fx, fy, k, retraso in sitios:
        s = s0 - retraso
        if s < 0:
            continue
        fase = s % 1.7
        if fase >= 0.55:
            continue
        brilla = math.sin(math.pi * fase / 0.55)
        if brilla > 0.01:
            B.poner(c, e['chispa'], cx + fx * w, cy + fy * h, escala=k * (0.4 + 0.6 * brilla), giro=45 * s,
                    alfa=brilla * alfa)


def _onda(c, e, cx, cy, kw, alfa):
    """Un aro del color de acento que sale de la ficha al llegar y se apaga (crece 24 px por lado como mucho)."""
    if 0 < kw < 1 and alfa > 0.003:
        o = e['onda']
        esc = 1 + 2 * 24 * c.u * B.sale(kw) / o.width
        B.poner(c, o, cx, cy, escala=esc, alfa=(1 - kw) * 0.85 * alfa)


SITIOS_FICHA = [(-0.56, -0.62, 1.0, 0.0), (0.58, -0.58, 0.8, 0.1), (0.56, 0.62, 0.7, 0.2), (-0.46, 0.64, 0.75, 0.3),
                (0.08, -0.8, 0.6, 0.42)]


# ── tiers: la tier list ─────────────────────────────────────────────────────────────────────────────────────────────
def _preparar_tiers(c):
    e = c.estado
    u, op = c.u, c.op
    _caras(c, e)
    n = _entero(_opcion(op, 'cuantos', '5'), 5, 3, len(LETRAS))
    letras = LETRAS[:n]
    filas = _lista_tiers(_opcion(op, 'lista', LISTA_TIERS), letras)
    nueva = str(op.get('nueva') or '').strip()
    pedido = _opcion(op, 'puesto', letras[0])
    destino = _letra(pedido, letras)
    if destino is None:
        destino = letras[0]
        if pedido:
            _avisar(f'la fila «{pedido}» no está en la tier list (hay {", ".join(letras)}): va a la {destino}.')
    acento = B.color(op.get('color') or OPCIONES['color'])
    tinta = TINTA if _luz(acento) > 0.6 else BLANCO
    logos = _logos(op.get('logos'))
    e['_quietas'], e['_formas'] = {}, {}
    # las que entran: primero las de `antes` (Kevin, 17 dic 2026: *"primero que entre otro y luego de último el del S"*), con la
    # ficha normal; la última, la nueva, del color de acento (*"todas, menos la S, tienen que ser del color de las demás"*)
    entradas = [(L, w, False) for L, w in _pares_tiers(op.get('antes'), letras)]
    if nueva:
        entradas.append((destino, nueva, True))
    e['seguidas'] = entradas
    _tiempos_seguidas(c, e, len(entradas))
    arriba = _preparar_titulo(c, e, _opcion(op, 'titulo', 'TIER LIST · APPS PARA EDITAR'), acento, tinta)
    # si la nueva va a la fila de arriba (la S), le cae una corona encima, como en el podio (Kevin, 17 dic 2026: *"me gustaría que
    # saliera la coronita cuando se pone el logo en la S"*); se deja aire bajo el título para ella. Solo la nueva
    corona = bool(nueva) and destino == letras[0]
    if corona:
        arriba += (CORONA_SOBRA + 28) * u          # la corona va más alta que en el podio (no tapa el logo): más aire
    e['n'], e['letras'], e['nueva'], e['corona'] = n, letras, nueva, corona

    def medidas(h):
        return dict(LB=0.6 * h, GAP=0.05 * h, BP=0.06 * h, CG=0.06 * h, T=0.86 * h)

    def pide(h, s):
        m = medidas(h)
        mayor = 0.0
        for L in letras:
            fichas = [_ancho_ficha(w, m['T'], 'ficha', s) for w in filas.get(L, [])]
            fichas += [_ancho_ficha(w, m['T'], 'nueva' if es_nueva else 'ficha', s) for (Lw, w, es_nueva) in entradas
                       if Lw == L]
            cuerpo = sum(fichas) + m['CG'] * max(0, len(fichas) - 1) + 2 * m['BP'] if fichas else 0.0
            mayor = max(mayor, m['LB'] + m['GAP'] + max(cuerpo, 1.2 * h))
        return mayor

    k, paso, h, ancho, s = _encajar(c, e, n, arriba, PASO_T, ALTO_T, pide)
    m = medidas(h)
    r = 0.2 * h
    e['k'], e['h'], e['ancho'], e['r'] = k, h, ancho, r
    e['x0'] = int(round(IZQ * u))
    e['ys'] = [int(round(arriba + paso * i + (paso - h) / 2)) + h / 2 for i in range(n)]
    bx = int(round(m['LB'] + m['GAP']))
    bw = ancho - bx
    e['cuerpo'] = (bx, bw)

    def logo(nombre):
        return logos.get(_normal(nombre))

    capas, x_fin = [], []
    for i, L in enumerate(letras):
        capa = Image.new('RGBA', (ancho, h), (0, 0, 0, 0))
        forma = B.caja(bw, h, r, BLANCO).split()[3]
        tono = np.zeros((h, bw, 4), np.uint8)                          # un poco del color de su letra, a la izquierda
        tono[..., :3] = B.color(COLOR_TIER[L])[:3]
        xs = np.linspace(0.0, 1.0, bw, dtype=np.float32)[None, :]
        tono[..., 3] = np.clip(np.asarray(forma, np.float32) * 0.2 * np.clip(1 - xs / 0.75, 0, 1), 0, 255).astype(np.uint8)
        capa.alpha_composite(Image.fromarray(tono, 'RGBA'), (bx, 0))
        capa.alpha_composite(_luz_arriba(forma, 0.07, 0.45), (bx, 0))
        capa.alpha_composite(B.caja(bw, h, r, (0, 0, 0, 0), borde=(255, 255, 255, 46), grosor=max(1, 1.5 * u)), (bx, 0))
        x = bx + m['BP']
        for w in filas.get(L, []):
            f = _ficha_app(w, logo(w), m['T'], 'ficha', u, s=s)
            capa.alpha_composite(f, (int(round(x)), int(round((h - f.height) / 2))))
            x += f.width + m['CG']
        x_fin.append(x)
        capa.alpha_composite(_bloque(m['LB'], h, r, B.color(COLOR_TIER[L]), L, u), (0, 0))
        capas.append(capa)
    e['capas'], e['x_fin'] = capas, x_fin
    e['sombra'] = _sombra_fila(ancho, h, r, u)
    e['chispa'] = _chispa(26 * u)
    _preparar_seguidas(c, e, entradas, m, s, acento, tinta, logo)

    X1 = int(min(c.W, math.ceil(e['x0'] + ancho + 40 * u)))
    Y0 = int(max(0, math.floor(e['ys'][0] - h / 2 - 24 * u)))
    Y1 = int(min(c.H, math.ceil(e['ys'][-1] + h / 2 + 24 * u)))
    e['recuadro'] = (0, Y0, X1, Y1)
    e['listo'] = True


def _dibujar_tiers(c):
    if not c.estado.get('listo'):
        _preparar_tiers(c)
    _dibujar_seguidas(c)


# ── podio: el top 5 con medallas ────────────────────────────────────────────────────────────────────────────────────
def _metal(i):
    return ('oro', 'plata', 'bronce')[i] if i < 3 else None


def _preparar_podio(c):
    e = c.estado
    u, op = c.u, c.op
    _caras(c, e)
    n = _entero(_opcion(op, 'cuantos', '5'), 5, 3, 8)
    lista = _lista(_opcion(op, 'lista', LISTA_PODIO), n)
    nueva = str(op.get('nueva') or '').strip()
    puesto = _entero(op.get('puesto'), 1, 1, n)
    if str(op.get('puesto') or '').strip() and _entero(op.get('puesto'), -1, -99, 99) not in range(1, n + 1):
        _avisar(f'el puesto {op.get("puesto")} no está en el top (va del 1 al {n}): va al {puesto}.')
    acento = B.color(op.get('color') or OPCIONES['color'])
    tinta = TINTA if _luz(acento) > 0.6 else BLANCO
    logos = _logos(op.get('logos'))
    e['_quietas'], e['_formas'] = {}, {}
    _tiempos(c, e)
    arriba = _preparar_titulo(c, e, _opcion(op, 'titulo', f'TOP {n} · APPS PARA EDITAR'), acento, tinta)
    corona = bool(nueva) and puesto == 1
    if corona:
        arriba += CORONA_SOBRA * u
    p = puesto - 1 if nueva else -1
    e['n'], e['nueva'], e['p'], e['corona'] = n, nueva, p, corona

    def medidas(h):
        return dict(MP=0.08 * h, D=0.64 * h, G=0.08 * h, RP=0.08 * h, T=0.86 * h)

    def pide(h, s):
        m = medidas(h)
        fijo = m['MP'] + m['D'] + m['G'] + m['RP']
        anchos = [_ancho_ficha(w, m['T'], 'plano', s) for w in lista.values()] + [0.9 * h]
        if nueva:
            anchos.append(_ancho_ficha(nueva, m['T'], 'nueva', s))
        return fijo + max(anchos)

    k, paso, h, ancho, s = _encajar(c, e, n, arriba, PASO_P, ALTO_P, pide)
    m = medidas(h)
    r = 0.2 * h
    e['k'], e['h'], e['paso'], e['ancho'], e['r'] = k, h, paso, ancho, r
    e['x0'] = int(round(IZQ * u))
    e['ys'] = [int(round(arriba + paso * i + (paso - h) / 2)) + h / 2 for i in range(n)]
    e['medalla_dx'] = m['MP'] + m['D'] / 2 - ancho / 2
    x_cont = m['MP'] + m['D'] + m['G']
    x_col = x_cont + (ancho - x_cont - m['RP']) / 2                     # el centro de la columna del logo y el nombre

    def logo(nombre):
        return logos.get(_normal(nombre))

    tarjeta = Image.new('RGBA', (ancho, h), (0, 0, 0, 0))
    tarjeta.alpha_composite(_luz_arriba(B.caja(ancho, h, r, BLANCO).split()[3], 0.07, 0.45))
    oro = tarjeta.copy()
    tarjeta.alpha_composite(B.caja(ancho, h, r, (0, 0, 0, 0), borde=(255, 255, 255, 46), grosor=max(1, 1.5 * u)))
    oro.alpha_composite(B.caja(ancho, h, r, (0, 0, 0, 0), borde=(255, 214, 90, 255), grosor=max(1.5, 3 * u)))
    e['tarjeta'], e['tarjeta_oro'] = tarjeta, oro
    e['sombra'] = _sombra_fila(ancho, h, r, u)
    contenidos = []
    for j in range(n):
        w = lista.get(j + 1, '')
        capa = Image.new('RGBA', (ancho, h), (0, 0, 0, 0))
        if w:
            f = _ficha_app(w, logo(w), m['T'], 'plano', u, s=s)
            capa.alpha_composite(f, (int(round(x_col - f.width / 2)), int(round((h - f.height) / 2))))
        else:                                                           # vacío: una rayita
            lw, lh = 0.6 * h, max(2.0, 0.05 * h)
            capa.alpha_composite(B.caja(lw, lh, lh / 2, (255, 255, 255, 70)),
                                 (int(round(x_col - lw / 2)), int(round((h - lh) / 2))))
        contenidos.append(capa)
    e['contenidos'] = contenidos
    e['medallas'] = [_medalla(m['D'], j + 1, _metal(j), u) for j in range(n)]
    e['chispa'] = _chispa(26 * u)

    if nueva:
        grande = _grande(c, e, nueva, logo(nueva), m['T'], s, acento, tinta)
        chica = e['chica']
        alto_ficha = m['T']
        e['hueco'] = _discontinua(chica.width, alto_ficha, 0.17 * alto_ficha, acento, 2.5 * u, 10 * u, 7 * u)
        e['chica_dx'] = x_col - ancho / 2
        e['brillo'] = _brillo_de(ancho, h, r, DORADO if corona else acento, u)
        e['corona_capa'] = _corona(0.86 * m['D'], u) if corona else None
        e['D'] = m['D']
        p2 = (e['x0'] + ancho / 2 + e['chica_dx'], e['ys'][p])
        e['camino'] = _camino(c, e, grande.width, grande.height, p2)

    X1 = int(min(c.W, math.ceil(e['x0'] + ancho + 40 * u)))
    Y0 = int(max(0, math.floor(e['ys'][0] - h / 2 - 24 * u)))
    Y1 = int(min(c.H, math.ceil(e['ys'][-1] + h / 2 + 0.8 * paso + 24 * u)))
    e['recuadro'] = (0, Y0, X1, Y1)
    e['listo'] = True


def _medalla_girando(medalla_a, medalla_b, k):
    """La medalla da media vuelta (como una moneda) y cambia: k de 0 a 1. Devuelve (capa, escala)."""
    capa = medalla_a[0] if k < 0.5 else medalla_b[0]
    sx = abs(math.cos(math.pi * k))
    if sx > 0.985:
        return capa, 1.0
    w = max(1, int(round(capa.width * sx)))
    return capa.resize((w, capa.height), Image.BICUBIC), 1.0


def _reflejo(medalla, k):
    """La medalla con un reflejo blanco que la cruza en diagonal (k de 0 a 1)."""
    capa, forma = medalla
    W, H = capa.size
    xx = np.arange(W, dtype=np.float32)[None, :]
    yy = np.arange(H, dtype=np.float32)[:, None]
    pos = -0.3 * W + 1.6 * W * B.suave(k)
    banda = np.exp(-((xx + 0.5 * yy - pos) / (0.09 * W)) ** 2) * (np.asarray(forma, np.float32) / 255.0) * 0.8
    arr = np.asarray(capa, np.float32).copy()
    arr[..., :3] += (255 - arr[..., :3]) * banda[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA')


def _dibujar_podio(c):
    e = c.estado
    if not e.get('listo'):
        _preparar_podio(c)
    u = c.u
    tt = c.t / e['f']
    h, ancho, n, r, paso = e['h'], e['ancho'], e['n'], e['r'], e['paso']
    fuera = B.suave(B.tramo(c.queda, 0, 0.35))
    sal = -(1 - fuera) * 34 * u
    parada = abs(sal) < 0.01
    _pintar_titulo(c, e, tt, fuera, sal, parada)

    nueva = bool(e['nueva'])
    p = e['p']
    t_in, t_llega = e['t_in'], e['t_llega']
    t_s = t_in + 0.22                                                    # las de debajo empiezan a bajar
    k_on = B.tramo(tt, t_llega - 0.02, t_llega + 0.08) if nueva else 0.0
    kb = B.tramo(tt, t_llega, t_llega + 0.5)
    salto = 1 + 0.06 * math.sin(math.pi * min(1.0, kb * 1.6)) * (1 - kb) if 0 < kb < 1 else 1.0
    X0, Y0, X1, Y1 = e['recuadro']
    vid = _vidrio(c, X0, Y0, X1, Y1) if tt > 0.1 else None
    mdx = e['medalla_dx']

    def tarjeta(llave, cx, cy, alfa, quieta, sc=1.0, encima='tarjeta'):
        _poner(c, 'sombra', e['sombra'], cx, cy, quieta, alfa, escala=sc)
        _cristal_en(c, vid, llave, cx, cy, ancho / 2 * sc, h / 2 * sc, r * sc, alfa, quieta)
        _poner(c, encima, e[encima], cx, cy, quieta, alfa, escala=sc)

    # 1) el sitio nuevo: aparece cuando la de arriba ya bajó, late mientras espera y se enciende al llegar
    if nueva:
        a_sitio = B.tramo(tt, t_s + 0.38, t_s + 0.6) * fuera
        if a_sitio > 0.003 and vid is not None:
            cx = e['x0'] + ancho / 2 + sal
            cy = e['ys'][p]
            quieta = parada and salto == 1.0 and a_sitio >= 1
            if k_on > 0:
                kd = B.tramo(tt, t_llega - 0.03, t_llega + 0.9)
                latido = 0.06 * math.sin(2 * math.pi * 0.7 * (tt - t_llega)) if tt > t_llega + 0.9 else 0.0
                _poner(c, 'brillo', e['brillo'], cx, cy, False,
                       (0.34 + latido + 0.6 * (1 - B.sale(kd))) * k_on * a_sitio, escala=salto)
            tarjeta(('sitio',), cx, cy, a_sitio, quieta, salto)
            if k_on > 0:
                _poner(c, 'tarjeta_oro', e['tarjeta_oro'], cx, cy, quieta, a_sitio * k_on, escala=salto)
            late = 0.5 - 0.5 * math.cos(2 * math.pi * (tt - t_s - 0.4) / 0.6)
            if k_on < 1:
                _poner(c, 'hueco', e['hueco'], cx + e['chica_dx'], cy, False, a_sitio * (0.3 + 0.7 * late) * (1 - k_on))
            km = B.tramo(tt, t_s + 0.42, t_s + 0.8)
            esc = (0.4 + 0.6 * B.rebote(km, 1.6)) * (1 + 0.05 * late * (1 - k_on)) * salto
            medalla = e['medallas'][p]
            pasa = (tt - t_llega - 0.35) % 2.0 if tt > t_llega + 0.35 else -1
            capa = _reflejo(medalla, pasa / 0.6) if 0 <= pasa <= 0.6 else medalla[0]
            B.poner(c, capa, cx + mdx * salto, cy, escala=esc, alfa=a_sitio * B.tramo(km, 0, 0.25))

    # 2) las tarjetas: entran deslizándose y, si llega una nueva, las de debajo bajan un puesto (la última se va)
    for j in range(n):
        t0 = 0.1 + 0.08 * j
        k = B.sale(B.tramo(tt, t0, t0 + 0.42))
        alfa = B.tramo(tt, t0, t0 + 0.22) * fuera
        if alfa <= 0.003 or vid is None:
            continue
        cx = e['x0'] + ancho / 2 - (1 - k) * 48 * u + sal
        cy = e['ys'][j]
        baja = nueva and j >= p
        kd = B.tramo(tt, t_s + 0.05 * (n - 1 - j), t_s + 0.05 * (n - 1 - j) + 0.46) if baja else 0.0
        sd = B.suave(kd)
        ultima = baja and j == n - 1
        if ultima:                                                      # la última se cae y se va
            cy += sd * 0.75 * paso
            cx -= 30 * u * sd
            alfa *= 1 - B.entra(kd) if kd < 1 else 0.0
            if alfa <= 0.003:
                continue
        elif baja:
            cy += sd * paso
        quieta = k >= 1 and parada and (kd == 0 or kd >= 1)
        tarjeta(('tarjeta', j, kd >= 1), cx, cy, alfa, quieta)
        _poner(c, f'contenido{j}', e['contenidos'][j], cx, cy, quieta, alfa)
        km = B.tramo(tt, t0 + 0.1, t0 + 0.5)
        esc = 0.55 + 0.45 * B.rebote(km, 1.5)
        if baja and not ultima and 0 < kd < 1:                          # su medalla gira y cambia (el oro pasa a plata…)
            capa, _ = _medalla_girando(e['medallas'][j], e['medallas'][j + 1], kd)
        elif baja and not ultima and kd >= 1:
            capa = e['medallas'][j + 1][0]
        else:
            capa = e['medallas'][j][0]
        B.poner(c, capa, cx + mdx, cy, escala=esc, alfa=alfa * B.tramo(km, 0, 0.25))

    if not nueva:
        return

    # 3) la nueva en su sitio, el vuelo, la corona y las chispas
    fx = e['x0'] + ancho / 2 + sal + e['chica_dx'] * salto
    fy = e['ys'][p]
    a_chica = B.tramo(tt, t_llega - 0.02, t_llega + 0.07) * fuera
    if a_chica > 0.003:
        _poner(c, 'chica', e['chica'], fx, fy, salto == 1.0 and parada, a_chica, escala=salto)
    _pintar_vuelo(c, e, tt, sal, fuera)
    _onda(c, e, fx, fy, B.tramo(tt, t_llega, t_llega + 0.45), fuera)
    ch = e['chica']
    _chispas(c, e, fx, fy, ch.width, ch.height, tt - t_llega + 0.02, fuera, SITIOS_FICHA)
    if e['corona']:
        kc = B.tramo(tt, t_llega - 0.04, t_llega + 0.34)
        if kc > 0:
            D = e['D']
            capa = e['corona_capa']
            mx = e['x0'] + ancho / 2 + sal + mdx * salto
            reposo = fy - D / 2 * salto - 0.2 * D
            y = reposo - 90 * u * (1 - B.rebote(kc, 1.3))
            giro = -14 - 16 * (1 - B.sale(kc))
            B.poner(c, capa, mx - 0.04 * D, y, escala=1 + 0.25 * (1 - B.sale(kc)), giro=giro,
                    alfa=B.tramo(kc, 0, 0.3) * fuera)
            _chispas(c, e, mx, reposo, D, 0.8 * D, tt - t_llega - 0.3, fuera,
                     [(-0.62, -0.5, 0.9, 0.0), (0.58, -0.7, 0.75, 0.12), (0.05, -1.0, 0.65, 0.26)])


# ── tiers: las que entran, una detrás de otra ───────────────────────────────────────────────────────────────────────
def _tiempos_seguidas(c, e, m):
    """Cuándo entra, vuela y aterriza cada una de las m que entran (en el tiempo del efecto). A su duración de fábrica (4 s con
    una sola, 6 s con una de `antes` y la nueva) va tranquila; si el efecto dura menos, todo va más deprisa."""
    paso = ESPERA_S + VUELO_S + HUECO_S
    ref = max(DURACION, DURACION_SEGUIDAS + (m - 2) * paso)
    f = min(1.0, c.dur / ref)
    e['f'] = f
    t0 = PRIMERA_S
    momento = str(c.op.get('momento') or '').strip()
    if momento and momento.lower() != 'auto':
        try:
            t0 = float(momento.replace(',', '.')) / f
        except ValueError:
            _avisar(f'«momento={momento}» no es un número de segundos: la primera entra a los {PRIMERA_S * f:.2f} s.')
    tope = ref - COLA_S - max(0, m - 1) * paso - (ESPERA_S + VUELO_S)
    if t0 > tope + 1e-6 and m:
        _avisar(f'la primera entraría muy tarde para que se vean llegar todas: entra a los {tope * f:.2f} s.')
    t0 = min(max(0.2, t0), max(0.2, tope))
    e['tiempos'] = [(t0 + j * paso, t0 + j * paso + ESPERA_S, t0 + j * paso + ESPERA_S + VUELO_S) for j in range(m)]


def _liso(x):
    """Arranca y frena suave, sin acelerón en medio (la curva «smoothstep»: en medio va a 1,5 veces su media; `B.suave`, a 3)."""
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def _vuelo_suave(kf, p0, p1, p2, fin):
    """Como `_vuelo`, pero arranca y frena suave y sin tirón en medio: la tier list."""
    s = _liso(kf)
    x = (1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * p1[0] + s * s * p2[0]
    y = (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * p1[1] + s * s * p2[1]
    esc = B.mezclar(1.0, fin, _liso(min(1.0, kf * 1.15)))
    return x, y, esc


def _preparar_seguidas(c, e, entradas, m, s, acento, tinta, logo):
    """Las piezas de cada una de las que entran. La nueva: su ficha del color de acento (grande y pequeña), su hueco y su
    latido del acento, su fila encendida, su brillo, su aro y, si va a la S, su corona. Las de `antes`: la ficha normal (la
    grande, con el cristal oscuro debajo), su hueco y su latido en blanco suave y el brillo del color de su fila."""
    u = c.u
    h, ancho, r = e['h'], e['ancho'], e['r']
    bx, bw = e['cuerpo']
    for clave, col in (('late', acento[:3] + (255,)), ('late_suave', (255, 255, 255, 150))):
        late = Image.new('RGBA', (ancho, h), (0, 0, 0, 0))
        late.alpha_composite(B.caja(bw, h, r, (0, 0, 0, 0), borde=col, grosor=max(1.5, 2.5 * u)), (bx, 0))
        e[clave] = late
    canto = max(3, int(round(7 * u)))
    e['flash'] = B.caja(m['LB'], h - canto, r, BLANCO)
    e['flash_dx'] = m['LB'] / 2 - ancho / 2
    e['flash_dy'] = -canto / 2
    x_hueco = list(e['x_fin'])                       # dónde va la siguiente ficha de cada fila
    ents = []
    for j, (L, nombre, es_nueva) in enumerate(entradas):
        i = e['letras'].index(L)
        col = B.color(COLOR_TIER[L])
        ent = {'i': i, 'nueva': es_nueva, 'chispa': e['chispa']}
        if es_nueva:
            grande = _grande(c, ent, nombre, logo(nombre), m['T'], s, acento, tinta)
            borde = acento
            encendida = e['capas'][i].copy()
            encendida.alpha_composite(B.caja(bw, h, r, (0, 0, 0, 0), borde=_mezcla(col, (255, 255, 255), 0.15) + (255,),
                                             grosor=max(1.5, 3 * u)), (bx, 0))
            ent['encendida'] = encendida
        else:                                        # la ficha normal, también cuando entra grande y cuando vuela
            chica = _ficha_app(nombre, logo(nombre), m['T'], 'ficha', u, s=s)
            tb = GRANDE_FICHA * u
            maximo = min(820 * u, c.W - 2 * IZQ * u - 40 * u)
            tb = min(tb, tb * maximo / max(1.0, _ancho_ficha(nombre, tb, 'oscura', s)))
            grande = _ficha_app(nombre, logo(nombre), tb, 'oscura', u, s=s)
            ent['chica'] = chica
            ent['grande'] = _con_halo(grande, (0, 0, 0), 1, 0.0, 16 * u, 10 * u, 0.5)
            ent['fin'] = chica.width / grande.width
            borde = (255, 255, 255, 150)
        chica = ent['chica']
        ent['hueco'] = _discontinua(chica.width, m['T'], 0.17 * m['T'], borde, 2.5 * u, 10 * u, 7 * u)
        if not es_nueva:
            ent['hueco'].putalpha(ent['hueco'].split()[3].point(lambda v: v * 150 // 255))
        ent['chica_dx'] = x_hueco[i] + chica.width / 2 - ancho / 2
        x_hueco[i] += chica.width + m['CG']
        ent['brillo'] = _brillo_de(ancho, h, r, col, u)
        ent['t_in'], ent['t_vuela'], ent['t_llega'] = e['tiempos'][j]
        p2 = (e['x0'] + ancho / 2 + ent['chica_dx'], e['ys'][i])
        ent['camino'] = _camino(c, dict(e, fin=ent['fin']), grande.width, grande.height, p2, vuelo=_vuelo_suave)
        ents.append(ent)
    e['entradas'] = ents
    e['corona_capa'] = _corona(0.8 * ents[-1]['chica'].width, u) if e['corona'] else None
    if e['corona']:
        _caida_corona(c, e, ents[-1])


def _corona_mov(kc):
    """La corona mientras cae (kc de 0 a 1): (cuánto le falta por caer, de 1 a 0, con un rebote corto; escala; giro)."""
    return 1 - B.rebote(kc, 0.8), 1 + 0.05 * (1 - B.sale(kc)), -14 - 4 * (1 - B.sale(kc))


def _caida_corona(c, e, ent):
    """Desde cuánto cae la corona: 40 px como mucho, y menos si girada y crecida (al empezar a caer) tocaría el título."""
    u = c.u
    capa = e['corona_capa']
    ys, xs = np.where(np.asarray(capa.split()[3]) > 60)                # la corona de verdad (sin su sombra suave)
    px, py = xs - capa.width / 2, ys - capa.height / 2
    ch = ent['chica']
    D = ch.width
    reposo = e['ys'][ent['i']] - ch.height / 2 - 0.28 * D
    techo = TECHO * u
    if e['cabecera']:                                                   # lo de abajo del título que se ve (sin su sombra)
        con, pad, _ = e['cabecera']
        filas = np.where((np.asarray(con.split()[3]) > 150).any(1))[0]
        techo = TECHO * u - pad + (float(filas.max()) if len(filas) else con.height - pad)
    techo += 6 * u
    caida = 40 * u
    for kc in np.linspace(0, 1, 61):
        falta, esc, giro = _corona_mov(kc)
        th = math.radians(giro)
        arriba = float((esc * (math.sin(th) * px + math.cos(th) * py)).min())   # lo más alto, girada y crecida
        if falta > 1e-3:
            caida = min(caida, (reposo + arriba - techo) / falta)
    e['corona_caida'] = max(0.0, caida)
    e['corona_techo'] = techo


def _pintar_vuelo_suave(c, ent, tt, sal, fuera):
    """La que entra: grande abajo, con un rebote corto y despacio; flota un momento y vuela a su sitio arrancando y frenando
    suave, encogiéndose y sin pasar por la cara (ni salirse de la zona segura por la izquierda)."""
    u = c.u
    t_in, t_vuela, t_llega = ent['t_in'], ent['t_vuela'], ent['t_llega']
    if not (t_in <= tt < t_llega + 0.1):
        return
    p0, p1, p2 = ent['camino']
    if tt < t_vuela:
        kp = B.tramo(tt, t_in, t_in + ENTRA_S)
        esc = 0.72 + 0.28 * B.rebote(kp, 0.7)
        flota = math.sin(math.pi * (tt - t_in) / (t_vuela - t_in)) * 5 * u
        x, y = p0[0], p0[1] + (1 - B.sale(kp)) * 36 * u - flota
        giro = 0.0
    else:
        kf = B.tramo(tt, t_vuela, t_llega)
        x, y, esc = _vuelo_suave(kf, p0, p1, p2, ent['fin'])
        giro = -5 * math.sin(math.pi * kf)
        x = max(x, IZQ * u + ent['chica'].width / ent['fin'] * esc / 2 + 4 * u)
    a = B.tramo(tt, t_in, t_in + 0.25) * (1 - B.tramo(tt, t_llega, t_llega + 0.1)) * fuera
    B.poner(c, ent['grande'], x + sal, y, escala=esc, giro=giro, alfa=a)


def _dibujar_seguidas(c):
    """La tier list: las filas entran deslizándose y después, una detrás de otra, las que entran: grande abajo con un rebote
    corto, su fila late, vuela en arco suave sin pasar por la cara y aterriza con un saltito suave. Las de `antes` llevan la
    ficha normal y al aterrizar solo un brillo suave del color de su fila; la nueva, la del color de acento: su fila se
    enciende, la letra da un fogonazo suave, sale su aro, saltan chispas y, si va a la S, le cae la corona."""
    e = c.estado
    u = c.u
    tt = c.t / e['f']
    h, ancho, n, r = e['h'], e['ancho'], e['n'], e['r']
    fuera = B.suave(B.tramo(c.queda, 0, 0.35))
    sal = -(1 - fuera) * 34 * u
    parada = abs(sal) < 0.01
    _pintar_titulo(c, e, tt, fuera, sal, parada)

    ents = e['entradas']
    saltos = [1.0] * n
    for ent in ents:
        tl = ent['t_llega']
        ent['k_on'] = B.tramo(tt, tl - 0.04, tl + 0.16)
        kb = B.tramo(tt, tl, tl + 0.7)
        ent['salto'] = 1 + 0.045 * math.sin(math.pi * kb) * (1 - kb)        # un saltito suave, sin tirón
        saltos[ent['i']] *= ent['salto']
    X0, Y0, X1, Y1 = e['recuadro']
    bx, bw = e['cuerpo']
    vid = None
    for i in range(n):
        t0 = 0.1 + 0.08 * i
        k = B.sale(B.tramo(tt, t0, t0 + 0.42))
        alfa = B.tramo(tt, t0, t0 + 0.22) * fuera
        if alfa <= 0.003:
            continue
        cx = e['x0'] + ancho / 2 - (1 - k) * 48 * u + sal
        cy = e['ys'][i]
        sc = saltos[i]
        quieta = k >= 1 and parada and sc == 1.0
        if vid is None:
            vid = _vidrio(c, X0, Y0, X1, Y1)
        mias = [(j, ent) for j, ent in enumerate(ents) if ent['i'] == i]
        for j, ent in mias:                                              # el brillo de su color, por fuera
            tl = ent['t_llega']
            if ent['nueva']:
                kd = B.tramo(tt, tl - 0.03, tl + 1.0)
                brillo = (0.3 + 0.45 * (1 - B.suave(kd))) * ent['k_on']
            else:                                                       # las de antes: sube y se apaga, suave
                brillo = 0.5 * math.sin(math.pi * B.tramo(tt, tl - 0.05, tl + 1.1))
            if brillo > 0.003:
                _poner(c, f'brillo{j}', ent['brillo'], cx, cy, quieta, brillo * alfa, escala=sc)
        _poner(c, 'sombra', e['sombra'], cx, cy, quieta, alfa, escala=sc)
        _cristal_en(c, vid, ('cuerpo', i), cx + (bx + bw / 2 - ancho / 2) * sc, cy, bw / 2 * sc, h / 2 * sc, r * sc,
                    alfa, quieta)
        on = max([ent['k_on'] for _, ent in mias if ent['nueva']], default=0.0)
        _poner(c, f'fila{i}', e['capas'][i], cx, cy, quieta, alfa * (1 - B.tramo(on, 0.6, 1.0)), escala=sc)
        for j, ent in mias:
            t_in = ent['t_in']
            if t_in + 0.25 < tt and ent['k_on'] < 1:                    # mientras llega, su fila late (despacio)
                late = 0.5 - 0.5 * math.cos(2 * math.pi * (tt - t_in - 0.25) / 0.9)
                a_late = (0.3 + 0.6 * late) * B.tramo(tt, t_in + 0.25, t_in + 0.55) * (1 - ent['k_on'])
                _poner(c, 'late' if ent['nueva'] else 'late_suave', e['late' if ent['nueva'] else 'late_suave'], cx, cy,
                       False, alfa * a_late, escala=sc)
                _poner(c, f'hueco{j}', ent['hueco'], cx + ent['chica_dx'] * sc, cy, False, alfa * a_late, escala=sc)
            if ent['nueva'] and ent['k_on'] > 0:
                _poner(c, f'encendida{j}', ent['encendida'], cx, cy, quieta, alfa * ent['k_on'], escala=sc)
                kf = B.tramo(tt, ent['t_llega'] - 0.05, ent['t_llega'] + 0.6)
                if 0 < kf < 1:                                          # la letra da un fogonazo suave
                    _poner(c, 'flash', e['flash'], cx + e['flash_dx'] * sc, cy + e['flash_dy'] * sc, False,
                           alfa * 0.4 * math.sin(math.pi * kf) ** 2, escala=sc)

    for j, ent in enumerate(ents):
        sc = saltos[ent['i']]
        fx = e['x0'] + ancho / 2 + sal + ent['chica_dx'] * sc
        fy = e['ys'][ent['i']]
        a_chica = B.tramo(tt, ent['t_llega'] - 0.03, ent['t_llega'] + 0.08) * fuera
        if a_chica > 0.003:
            _poner(c, f'chica{j}', ent['chica'], fx, fy, sc == 1.0 and parada, a_chica, escala=sc)
        _pintar_vuelo_suave(c, ent, tt, sal, fuera)
        if not ent['nueva']:
            continue
        _onda(c, ent, fx, fy, B.tramo(tt, ent['t_llega'], ent['t_llega'] + 0.7), fuera)
        ch = ent['chica']
        _chispas(c, ent, fx, fy, ch.width, ch.height, tt - ent['t_llega'] + 0.02, fuera, SITIOS_FICHA)
        if e.get('corona'):                                             # la corona cae sobre la ficha, suave
            kc = B.tramo(tt, ent['t_llega'] + 0.05, ent['t_llega'] + 0.6)
            if kc > 0:
                capa = e['corona_capa']
                D = ch.width
                reposo = fy - ch.height / 2 * sc - 0.28 * D          # posada encima, sin tapar el logo de la ficha
                # cae de poco (el título está justo encima): de 40 px como mucho, y nunca lo toca (`_caida_corona`)
                falta, esc, giro = _corona_mov(kc)
                y = reposo - e['corona_caida'] * falta
                B.poner(c, capa, fx - 0.04 * D, y, escala=esc, giro=giro, alfa=B.tramo(kc, 0, 0.25) * fuera)
                _chispas(c, ent, fx, reposo, D, 0.8 * D, tt - ent['t_llega'] - 0.45, fuera,
                         [(-0.66, 0.05, 0.9, 0.0), (0.64, -0.15, 0.75, 0.12), (0.5, 0.35, 0.6, 0.26)])
