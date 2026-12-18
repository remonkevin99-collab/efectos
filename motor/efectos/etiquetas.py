"""etiquetas: las etiquetas que se destapan («No digas / Mejor di»). Dos columnas sobre tu pecho, debajo de la cara, cada
una con su cabecera; cada frase está tapada por una barra de color y la barra sale de lado cuando la dices. Lo tapado da
curiosidad: por eso engancha. Sirve para comparar («SIN / CON», «Evita / Usa», «No digas / Mejor di») y, con una sola
columna, para un top de respuestas tapadas.

Cómo se ve:
  - detrás de la tabla, un velo oscuro suave (para que se lea sobre la ropa);
  - arriba de cada columna, su cabecera en mayúsculas gruesas, blanca con sombra y la primera palabra en color («SIN» en
    rojo a la izquierda, «CON» en amarillo a la derecha);
  - debajo, una barra por frase, en 3D: un degradado de claro arriba a oscuro abajo, su canto más oscuro debajo, una
    sombra suave y las esquinas redondeadas. Rojas a la izquierda y amarillas a la derecha;
  - al empezar, las cabeceras y las barras aparecen con un fundido y una subida corta (sin rebote);
  - cuando toca, cada barra sale de lado en 0,35 s: arranca despacio y acelera hacia fuera, con su estela y desenfoque
    de movimiento, y se desvanece al salir de la pantalla. La de la izquierda sale hacia la izquierda; la de la derecha,
    hacia la derecha (con una columna, hacia la derecha). Debajo queda la frase en blanco, gruesa y con sombra, que
    aparece con un «pop» muy suave;
  - el orden: fila por fila, primero la izquierda y luego su pareja de la derecha. Con 3 filas y 3,3 s, las barras
    empiezan a salir en 0,55 y 0,70 s (fila 1), 1,20 y 1,35 s (fila 2) y 1,85 y 2,00 s (fila 3), desde que empieza el
    efecto. Con más filas o más duración, se reparten solas; con `momentos`, a mano;
  - al final, la tabla entera se desvanece.

La tabla se coloca sola debajo de tu barbilla (nunca encima de la cara) y todo lo que se lee va dentro de la zona segura
de Instagram (x de 60 a 1020 y nada por debajo de y 1590, a 1080 × 1920). Si una frase no cabe, se achica (y si hace
falta, va en dos líneas). Va delante de ti, sin sonidos (los pone el montaje).

    .venv/bin/python efectos.py etiquetas tu_video.mp4 --desde 3.8 --hasta 7.1
    .venv/bin/python efectos.py etiquetas tu_video.mp4 --desde 3.8 --hasta 7.1 --op izquierda="NO DIGAS"
        --op derecha="MEJOR DI" --op filas="Es caro|Es una inversión;No sé|Lo miro y te digo"
    .venv/bin/python efectos.py etiquetas tu_video.mp4 --op momentos="0.6|0.8|1.4|1.6|2.1|2.3"
"""
import math
import re

import cv2
import numpy as np
from PIL import Image, ImageDraw

import base as B

NOMBRE = 'etiquetas'
DESCRIPCION = ('Las etiquetas que se destapan («No digas / Mejor di»): dos columnas sobre tu pecho con cada frase tapada '
               'por una barra de color, y la barra sale de lado cuando la dices')
OPCIONES = {
    'izquierda': 'SIN CLAUDE',     # la cabecera de la izquierda (la primera palabra va en color); vacía: sin cabecera
    'derecha': 'CON CLAUDE',       # la de la derecha
    'filas': 'Horas editando|Minutos;Pagar un editor|Lo hace Claude;Plantillas de otros|Tus efectos',
                                   # las frases: filas separadas por «;» y, en cada fila, izquierda|derecha (de 1 a 8)
    'momentos': '',                # el segundo (desde que empieza) en que sale cada barra, en orden (izq 1, der 1,
                                   # izq 2…), separados por «|»: «0.55|0.7|1.2|1.35|1.85|2». Vacío: se reparten solas
    'color_izq': '#E0242B',        # el color de las barras de la izquierda
    'color_der': '#FFC21A',        # el de las de la derecha
    'columnas': '2',               # 2, o 1: una sola columna centrada (la cabecera, `izquierda`; las barras, `color_izq`)
    'destapar': '',                # cuántas barras se destapan, en orden (izq 1, der 1, izq 2…); las demás se quedan tapadas.
                                   # Vacío: todas
    'salida': '0.35',              # lo que tarda cada barra en salir, en segundos (más: más despacio)
}
DURACION = 3.3

# ── Las medidas (a 1080 × 1920; todo se multiplica por la escala) ──────────────────────────────────────────────────────
MARGEN = 60.0                 # la zona segura, a los lados
SUELO = 1590.0                # nada que se lea por debajo
X_IZQ, X_DER, ANCHO = 76.0, 564.0, 440.0      # las dos columnas (como la maqueta aprobada)
ANCHO_UNA = 600.0             # la columna sola, centrada
ALTO, HUECO = 86.0, 12.0      # cada barra y lo que las separa
RADIO = 14.0                  # las esquinas
CANTO = 7.0                   # el canto sólido de debajo
SOMBRA_DY, SOMBRA_SIGMA, SOMBRA_ALFA = 12.0, 9.0, 0.45
TAM_CABECERA, TAM_FRASE = 56.0, 46.0
CABECERA_A_BARRAS = 48.0      # del centro de las mayúsculas de la cabecera al borde de arriba de la primera barra
VELO = 0.55                   # lo que oscurece el velo en su centro
ENTRA = 0.30                  # la entrada (fundido y subida corta)
SUBE = 22.0                   # cuánto sube al entrar
SALE_BARRA = 0.35             # lo que tarda una barra en salir
SALE = 0.35                   # el fundido del final
ESTELA = 1.25                 # la estela: cuántos cuadros de recorrido se ven a la vez (desenfoque de movimiento)
PAREJA = 0.15                 # entre la barra de la izquierda y su pareja de la derecha
PRIMERA = 0.55                # cuándo sale la primera
LEER = 1.45                   # lo que se deja al final: la última barra, la lectura y el fundido

# Las paletas probadas (claro arriba → el color → oscuro abajo, el canto y el color de la cabecera). Otro color, se
# calcula con las mismas proporciones.
PALETAS = {
    'FFC21A': ('#FFE68A', '#FFC21A', '#F2AE00', '#A87400', '#FFC21A'),
    'E0242B': ('#FF6A5F', '#E0242B', '#B8141C', '#7A0A10', '#FF3B30'),
}


# ── Leer las opciones ───────────────────────────────────────────────────────────────────────────────────────────────
def _num(v, defecto):
    try:
        return float(str(v).strip().replace(',', '.'))
    except (TypeError, ValueError):
        return float(defecto)


def _paleta(hexa, defecto):
    h = str(hexa or '').strip().lstrip('#').upper()
    if not re.fullmatch(r'[0-9A-F]{6}|[0-9A-F]{3}', h):
        h = defecto.lstrip('#')
    if len(h) == 3:
        h = ''.join(ch * 2 for ch in h)
    if h in PALETAS:
        return tuple(np.array(B.color(x)[:3], np.float32) for x in PALETAS[h])
    base = np.array(B.color(h)[:3], np.float32)
    claro = base + (255 - base) * 0.42
    oscuro = base * np.array([0.88, 0.85, 0.85], np.float32)
    canto = base * 0.56
    cabecera = base + (255 - base) * 0.12
    return claro, base, oscuro, canto, cabecera


def _filas(texto, columnas):
    filas = []
    for trozo in re.split(r'[;\n]', str(texto or '')):
        if not trozo.strip():
            continue
        partes = [p.strip() for p in trozo.split('|')]
        if columnas == 1:
            filas.append([partes[0] if partes else ''])
        else:
            filas.append([partes[0] if partes else '', partes[1] if len(partes) > 1 else ''])
    return filas[:8]


def _momentos(texto):
    s = str(texto or '').strip()
    if not s:
        return []
    if '.' in s:                                   # «0.55,0.7»: la coma separa
        partes = re.split(r'[|;,\s]+', s)
    else:                                          # «0,55|0,7»: la coma es el decimal
        partes = re.split(r'[|;\s]+', s)
    out = []
    for p in partes:
        if p.strip():
            try:
                out.append(float(p.strip().replace(',', '.')))
            except ValueError:
                pass
    return out


def _horario(filas, dur, dados):
    """El segundo en que empieza a salir cada barra: {(fila, lado): segundo}. Fila por fila, la izquierda y su pareja."""
    n = len(filas)
    primera = min(PRIMERA, 0.25 * dur)
    ultima = max(primera, dur - LEER)
    paso = (ultima - primera) / (n - 1) if n > 1 else 0.0
    pareja = min(PAREJA, paso / 2) if n > 1 else PAREJA
    auto = {}
    for i, fila in enumerate(filas):
        for lado, frase in enumerate(fila):
            if frase:
                auto[(i, lado)] = primera + i * paso + (pareja if lado == 1 and fila[0] else 0.0)
    orden = sorted(auto, key=lambda k: (k[0], k[1]))
    horas = {}
    for k, clave in enumerate(orden):
        horas[clave] = max(0.0, dados[k]) if k < len(dados) else auto[clave]
    return horas


# ── Dónde está la cabeza (como en `pagos`) ──────────────────────────────────────────────────────────────────────────
def _barbilla(c):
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
    return barbilla, ac


# ── Las piezas, dibujadas ───────────────────────────────────────────────────────────────────────────────────────────
def _a_capa(prem):
    """Premultiplicada (H × W × 4, float 0–1) → RGBA de PIL (sin premultiplicar)."""
    a = prem[..., 3:4]
    rgb = np.where(a > 1e-4, prem[..., :3] / np.maximum(a, 1e-4), 0.0)
    out = np.concatenate([np.clip(rgb, 0, 1), np.clip(a, 0, 1)], -1)
    return Image.fromarray((out * 255 + 0.5).astype(np.uint8), 'RGBA')


def _encima(lienzo, rgb, alfa, x=0, y=0):
    """Pone (rgb, alfa) encima del lienzo premultiplicado, con su esquina en (x, y) (enteros)."""
    h, w = alfa.shape
    zona = lienzo[y:y + h, x:x + w]
    al = alfa[..., None]
    zona[..., :3] = zona[..., :3] * (1 - al) + rgb * al
    zona[..., 3:4] = zona[..., 3:4] * (1 - al) + al


def _barra(w, h, pal, u):
    """Una barra en 3D: el degradado de claro a oscuro, un filo de luz arriba, el canto sólido debajo y la sombra suave.
    Devuelve (la capa premultiplicada, su ancho de relleno a cada lado, el de arriba)."""
    claro, base, oscuro, canto_col, _ = (p / 255.0 for p in pal)
    w, h = int(round(w)), int(round(h))
    canto = max(2, int(round(CANTO * u)))
    sigma = SOMBRA_SIGMA * u
    pad = int(math.ceil(3 * sigma + SOMBRA_DY * u)) + 2
    W, H = w + 2 * pad, h + canto + 2 * pad
    forma = np.asarray(B.caja(w, h, RADIO * u, (255, 255, 255, 255)).split()[3], np.float32) / 255.0
    lienzo = np.zeros((H, W, 4), np.float32)
    # la sombra: la barra entera (con su canto), desenfocada y más abajo
    toda = np.zeros((H, W), np.float32)
    toda[pad:pad + h, pad:pad + w] = forma
    toda[pad + canto:pad + canto + h, pad:pad + w] = np.maximum(toda[pad + canto:pad + canto + h, pad:pad + w], forma)
    sombra = cv2.GaussianBlur(np.roll(toda, int(round(SOMBRA_DY * u)), axis=0), (0, 0), sigma) * SOMBRA_ALFA
    _encima(lienzo, np.zeros(3, np.float32), sombra)
    # el canto: la misma forma, más abajo y más oscura
    _encima(lienzo, canto_col, forma, pad, pad + canto)
    # la cara: el degradado (claro arriba, el color al 55 %, oscuro abajo) con un brillo suave arriba
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    cara = np.where(t < 0.55, claro + (base - claro) * (t / 0.55), base + (oscuro - base) * ((t - 0.55) / 0.45))
    cara = np.broadcast_to(cara[:, None, :] if cara.ndim == 2 else cara, (h, w, 3)).copy()
    brillo = np.clip(1 - t / 0.42, 0, 1)[..., None] ** 1.6 * 0.10
    cara += (1 - cara) * brillo
    # un filo de luz arriba, por dentro (el bisel), que se apaga hacia los lados
    filo = np.clip(forma - np.roll(forma, max(1, int(round(2.2 * u))), axis=0), 0, 1)
    filo[:max(1, int(round(2.2 * u)))] = forma[:max(1, int(round(2.2 * u)))]
    xs = np.linspace(-1, 1, w, dtype=np.float32)[None, :]
    filo *= np.clip(1.15 - np.abs(xs) ** 4, 0, 1) * 0.38
    cara += (1 - cara) * filo[..., None]
    _encima(lienzo, cara, forma, pad, pad)
    return lienzo, pad


def _letras(lineas, tam, sombras):
    """Un texto en Poppins ExtraBold, centrado, con varias partes de colores por línea: [[(texto, (r, g, b))…]…].
    `sombras`: [(dy, sigma, alfa)] (la dura con sigma 0). Devuelve (la capa RGBA, lo que hay del centro de la capa al
    centro de sus mayúsculas, en vertical)."""
    f = B.fuente('extrabold', tam)
    mayus = -f.getbbox('H', anchor='ls')[1]
    interlinea = 1.12 * tam
    anchos = [sum(f.getlength(s) for s, _ in linea) for linea in lineas]
    pad = int(math.ceil(max([dy + 3 * sg for dy, sg, _ in sombras] + [0]) + 0.12 * tam)) + 2
    W = int(math.ceil(max(anchos))) + 2 * pad
    H = int(math.ceil(mayus + (len(lineas) - 1) * interlinea + 0.32 * tam)) + 2 * pad
    colores = {}
    for i, linea in enumerate(lineas):
        x = (W - anchos[i]) / 2
        y = pad + mayus + i * interlinea
        for s, col in linea:
            m = colores.setdefault(tuple(col), Image.new('L', (W, H), 0))
            ImageDraw.Draw(m).text((x, y), s, font=f, fill=255, anchor='ls')
            x += f.getlength(s)
    masc = {col: np.asarray(m, np.float32) / 255.0 for col, m in colores.items()}
    todo = np.clip(sum(masc.values()), 0, 1)
    lienzo = np.zeros((H, W, 4), np.float32)
    for dy, sg, al in sorted(sombras, key=lambda s: -s[1]):          # la suave primero, la dura encima
        s = np.roll(todo, int(round(dy)), axis=0)
        if sg > 0:
            s = cv2.GaussianBlur(s, (0, 0), sg)
        _encima(lienzo, np.zeros(3, np.float32), s * al)
    for col, m in masc.items():
        _encima(lienzo, np.array(col, np.float32) / 255.0, m)
    centro_mayus = pad + (mayus + (len(lineas) - 1) * interlinea) / 2
    return _a_capa(lienzo), H / 2 - centro_mayus


def _frase(texto, ancho, alto, u):
    """La frase de una barra, al tamaño que quepa: en una línea si se lee bien; si no, en dos."""
    sombras = [(3 * u, 0, 0.6), (6 * u, 7 * u, 0.6)]
    tope = TAM_FRASE * u * min(1.0, alto / (ALTO * u))
    f = B.fuente('extrabold', 100)
    disponible = ancho - 2 * 24 * u
    t1 = min(tope, 100 * disponible / max(1.0, f.getlength(texto)))
    palabras = texto.split()
    if t1 >= 0.72 * tope or len(palabras) < 2:
        return _letras([[(texto, (255, 255, 255))]], t1, sombras)
    mejor = None
    for k in range(1, len(palabras)):                 # dos líneas lo más parejas posible
        a, b = ' '.join(palabras[:k]), ' '.join(palabras[k:])
        largo = max(f.getlength(a), f.getlength(b))
        if mejor is None or largo < mejor[0]:
            mejor = (largo, a, b)
    largo, a, b = mejor
    t2 = min(tope, 100 * disponible / max(1.0, largo), 0.47 * alto)
    if t2 <= t1:
        return _letras([[(texto, (255, 255, 255))]], t1, sombras)
    return _letras([[(a, (255, 255, 255))], [(b, (255, 255, 255))]], t2, sombras)


def _cabecera(texto, color_palabra, tam, u):
    palabras = str(texto or '').split()
    if not palabras:
        return None
    partes = [(palabras[0], tuple(int(v) for v in color_palabra))]
    if len(palabras) > 1:
        partes.append((' ' + ' '.join(palabras[1:]), (255, 255, 255)))
    return _letras([partes], tam, [(3 * u, 0, 0.55), (8 * u, 9 * u, 0.55)])


def _ancho_cabecera(texto, tam):
    f = B.fuente('extrabold', tam)
    return f.getlength(str(texto or '').strip()) or 1.0


# ── Prepararlo todo una vez ─────────────────────────────────────────────────────────────────────────────────────────
def _preparar(c):
    u, op = c.u, c.op
    columnas = 1 if str(op.get('columnas', '2')).strip() == '1' else 2
    filas = _filas(op.get('filas'), columnas)
    if not filas:
        filas = _filas(OPCIONES['filas'], columnas)
    n = len(filas)
    pal = [_paleta(op.get('color_izq'), OPCIONES['color_izq']), _paleta(op.get('color_der'), OPCIONES['color_der'])]

    # las columnas: dos, de lado a lado de la zona segura, o una centrada
    if columnas == 2:
        xs, ancho = [X_IZQ * u, X_DER * u], ANCHO * u
    else:
        ancho = min(ANCHO_UNA * u, c.W - 2 * (MARGEN + 16) * u)
        xs = [(c.W - ancho) / 2]
    cabeceras = [str(op.get('izquierda') or '').strip()] + ([str(op.get('derecha') or '').strip()] if columnas == 2
                                                            else [])
    hay_cabecera = any(cabeceras)

    # el alto: debajo de la barbilla, y que todo quepa por encima de la línea de abajo
    barbilla, cara_w = _barbilla(c)
    suelo = min(SUELO * u, c.H - 60 * u)
    alto, hueco = ALTO * u, HUECO * u
    tam_cab = TAM_CABECERA * u
    if hay_cabecera:                                   # que quepan las dos cabeceras al mismo tamaño
        tam_cab = min([tam_cab] + [tam_cab * (ancho - 10 * u) / _ancho_cabecera(t, tam_cab) for t in cabeceras if t])
    mayus = 0.70 * tam_cab
    arriba_cab = (mayus / 2 + CABECERA_A_BARRAS * u) if hay_cabecera else 0.0   # de la parte de arriba a las barras

    def alto_tabla(al, hu):
        return arriba_cab + n * al + (n - 1) * hu + CANTO * u

    hueco_cara = min(max(0.8 * cara_w, 110 * u), 210 * u)
    top = barbilla + hueco_cara
    if top + alto_tabla(alto, hueco) > suelo:          # no cabe: sube (sin pegarse a la barbilla)…
        top = max(barbilla + 70 * u, suelo - alto_tabla(alto, hueco))
    if top + alto_tabla(alto, hueco) > suelo:          # …y si aún no cabe, las barras más finas
        k = max(0.6, (suelo - top - arriba_cab - CANTO * u) / (n * alto + (n - 1) * hueco))
        alto, hueco = alto * k, hueco * k
        top = min(top, suelo - alto_tabla(alto, hueco))
    y_cab = top + mayus / 2                            # el centro de las mayúsculas de las cabeceras
    y_barras = top + arriba_cab if hay_cabecera else top

    e = {'n': n, 'filas': filas, 'columnas': columnas, 'xs': xs, 'ancho': ancho, 'alto': alto, 'hueco': hueco,
         'y_cab': y_cab, 'y_barras': y_barras, 'horas': _horario(filas, c.dur, _momentos(op.get('momentos'))),
         'salida': min(1.5, max(0.1, _num(op.get('salida'), SALE_BARRA)))}
    # las que no se destapan (`destapar`): su hora, tan lejos que nunca llega
    try:
        cuantas = int(float(str(op.get('destapar', '')).strip().replace(',', '.')))
    except ValueError:
        cuantas = None
    if cuantas is not None:
        for k, clave in enumerate(sorted(e['horas'], key=lambda q: (q[0], q[1]))):
            if k >= max(0, cuantas):
                e['horas'][clave] = 1e6

    # las cabeceras
    e['cabeceras'] = []
    for lado, t in enumerate(cabeceras):
        capa = _cabecera(t, pal[lado][4], tam_cab, u) if t else None
        e['cabeceras'].append(capa)
    # las barras (una capa por lado: todas las de un lado son iguales)
    e['barras'] = []
    for lado in range(columnas):
        prem, pad = _barra(ancho, alto, pal[lado], u)
        e['barras'].append((prem, pad, _a_capa(prem)))
    # las frases
    e['frases'] = {}
    for i, fila in enumerate(filas):
        for lado, t in enumerate(fila):
            if t:
                e['frases'][(i, lado)] = _frase(t, ancho, alto, u)
    # el velo: una elipse oscura suave detrás de toda la tabla
    fondo = y_barras + n * alto + (n - 1) * hueco + CANTO * u
    cy = (top + fondo) / 2
    rx = 640 * u if columnas == 2 else max(ancho * 0.75, 420 * u)
    ry = max(330 * u, (fondo - top) / 2 + 120 * u)
    y0, y1 = int(max(0, cy - ry)), int(min(c.H, cy + ry + 1))
    yy = (np.arange(y0, y1, dtype=np.float32)[:, None] - cy) / ry
    xx = (np.arange(c.W, dtype=np.float32)[None, :] - c.W / 2) / rx
    r = np.clip(np.sqrt(xx * xx + yy * yy), 0, 1)
    e['velo'] = (y0, y1, (VELO * (1 - r * r * (3 - 2 * r)))[..., None].astype(np.float32))
    c.estado['e'] = e
    return e


def _salida(t, s, d=SALE_BARRA):
    """Cuánto se ha ido la barra (de 0 a 1) en el segundo t si empieza a salir en s (y tarda d): arranca despacio y
    acelera."""
    p = B.tramo(t, s, s + d)
    return p * p


def _poner_barra(c, e, lado, x_izq, y_arriba, alfa, s=None):
    """La barra con su esquina de arriba a la izquierda en (x_izq, y_arriba). Si está saliendo (empezó en s), con su
    estela: la media de por dónde ha pasado en el último cuadro y pico."""
    prem, pad, capa = e['barras'][lado]
    H, W = prem.shape[:2]
    cy = y_arriba - pad + H / 2
    if s is None or c.t <= s:
        B.poner(c, capa, x_izq - pad + W / 2, cy, alfa=alfa)
        return
    signo = -1.0 if (lado == 0 and e['columnas'] == 2) else 1.0
    dist = e['dist'][lado]
    ventana = ESTELA / max(1.0, c.fps)
    xs = []
    d = e.get('salida', SALE_BARRA)
    muestras = max(1, min(18, int(math.ceil(dist * (_salida(c.t, s, d) - _salida(c.t - ventana, s, d)) / (3 * c.u)))))
    for k in range(muestras):
        tk = c.t - ventana * k / max(1, muestras - 1) if muestras > 1 else c.t
        xs.append(x_izq + signo * dist * _salida(tk, s, d))
    if muestras == 1:
        B.poner(c, capa, xs[0] - pad + W / 2, cy, alfa=alfa)
        return
    pesos = np.array([(1 - k / muestras) ** 1.4 for k in range(muestras)], np.float32)
    pesos /= pesos.sum()
    x0 = min(xs)
    ancho = int(math.ceil(max(xs) - x0)) + W + 1
    lienzo = np.zeros((H, ancho, 4), np.float32)
    for x, p in zip(xs, pesos):
        d = int(round(x - x0))
        lienzo[:, d:d + W] += prem * p
    B.poner(c, _a_capa(lienzo), x0 - pad + ancho / 2, cy, alfa=alfa)


def dibujar(c):
    e = c.estado.get('e') or _preparar(c)
    u = c.u
    if 'dist' not in e:                    # cuánto anda cada barra al salir: hasta dejar la pantalla del todo
        prem, pad, _ = e['barras'][0]
        if e['columnas'] == 2:
            e['dist'] = [e['xs'][0] + e['ancho'] + pad + 20 * u, c.W - e['xs'][1] + pad + 20 * u]
        else:
            e['dist'] = [c.W - e['xs'][0] + pad + 20 * u]

    fuera = B.suave(B.tramo(c.queda, 0, SALE))          # el fundido del final
    if fuera <= 0.003:
        return
    hunde = (1 - fuera) * 10 * u

    # el velo
    y0, y1, velo = e['velo']
    k = velo * (fuera * B.suave(B.tramo(c.t, 0, ENTRA)))
    if y1 > y0:
        c.img[y0:y1] *= (1 - k)

    n = e['n']
    escalon = min(0.035, 0.12 / max(1, n))

    def entrada(retraso):
        q = B.tramo(c.t, retraso, retraso + ENTRA)
        return B.suave(q), (1 - B.sale(q)) * SUBE * u

    # las cabeceras
    a, dy = entrada(0.0)
    for lado, capa in enumerate(e['cabeceras']):
        if capa is None:
            continue
        img, off = capa
        cx = e['xs'][lado] + e['ancho'] / 2
        B.poner(c, img, cx, e['y_cab'] + off + dy + hunde, alfa=a * fuera)

    # las filas: la frase (cuando su barra empieza a salir) y la barra encima
    for i, fila in enumerate(e['filas']):
        a, dy = entrada(escalon * (i + 1))
        if a <= 0.003:
            continue
        y = e['y_barras'] + i * (e['alto'] + e['hueco']) + dy + hunde
        for lado, texto in enumerate(fila):
            if not texto:
                continue
            x = e['xs'][lado]
            s = e['horas'][(i, lado)]
            if c.t > s:                                   # la frase, con un «pop» muy suave
                img, off = e['frases'][(i, lado)]
                ve = B.suave(B.tramo(c.t, s + 0.04, s + 0.26))
                esc = 0.96 + 0.04 * B.sale(B.tramo(c.t, s, s + 0.32))
                B.poner(c, img, x + e['ancho'] / 2, y + e['alto'] / 2 + off * esc, escala=esc, alfa=a * ve * fuera)
            p = B.tramo(c.t, s, s + e.get('salida', SALE_BARRA))
            if p >= 1:
                continue
            alfa_barra = a * fuera * (1 - B.suave(B.tramo(p, 0.68, 1.0)))
            _poner_barra(c, e, lado, x, y, alfa_barra, s if c.t > s else None)
