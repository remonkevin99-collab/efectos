"""El gráfico con las barras DETRÁS de ti: el estilo «detras» del efecto «grafico», el de fábrica (empieza por «_» y no
cuenta como efecto).

La pantalla no se divide: te quedas en tu cuarto, que baja la luz y toma un tono frío, y a los lados de tu cabeza suben
unas columnas en 3D (la cara de delante con su degradado y su brillo arriba, el costado, el techo y su sombra en la pared).
Están detrás de ti: si mueves la cabeza o la mano por encima, las tapas.

  - Es una carrera: todas salen a la vez y cada una tarda según su tamaño. La grande sube despacio; la pequeña llega
    enseguida, con un rebote. El número de encima va contando mientras sube y, encima del número, su etiqueta.
  - La destacada va en el naranja de Claude: cuando llega, se enciende un halo que ilumina la pared y salta su insignia.
  - El título va arriba y centrado, por encima de tu cabeza (si no cabe, queda detrás de ella, nunca encima de la cara).
  - Todo se coloca al empezar, según dónde están la cabeza y los hombros, y ya no la persigue (como un decorado).
  - Las barras son proporcionales de verdad a sus números (la más alta llena el sitio libre entre el título y los hombros).
Pensado para 2 a 4 barras: la mitad a cada lado de la cabeza (con una, a la izquierda).
"""
import math

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import base as B
from efectos import _dividida as D

# Los colores de fábrica de este estilo. Si `color` y `color_destacado` se quedan vacíos (los de fábrica del gráfico), aquí
# se usan estos: las barras en gris frío y la destacada en el naranja de Claude (#D97757).
COLOR = '#2B3546,#A9B6C8'
COLOR_DESTACADO = '#A8482B,#F3A27E'
CLAUDE = (217, 119, 87)            # #D97757
TINTE = '#062430'                  # el tono del cuarto a oscuras (petróleo hondo: con el naranja, un tono de cine)
OSCURO = 0.64                      # cuánto baja la luz del cuarto
DESATURA = 0.55                    # cuánto color pierde la pared (para que mande el de las barras)

# Medidas a 1080 de ancho (se multiplican por u)
ARRIBA = 250                       # dónde empieza el título (la cabecera de Instagram tapa hasta y 220)
TITULO_MAX, TITULO_MIN = 96, 62    # el tamaño del título
AIRE_CABEZA = 26                   # entre la cabeza y la columna más cercana
ANCHO_MAX = 185                    # el ancho máximo de la cara de delante de una columna (más, y parecen cajas)
FONDO_SOBRE_HOMBRO = 22            # el suelo de las columnas queda esto por encima del hombro más alto
BOTONES = 990                      # desde aquí, abajo a la derecha, lo tapan los botones de Instagram
ENTRA, SALE = 0.28, 0.30


# ── Utilidades ──────────────────────────────────────────────────────────────────────────────────────────────────────
def _poligono(pts, X0, Y0, X1, Y1):
    """La parte de cada píxel de la ventana X0..X1 × Y0..Y1 que cubre un polígono convexo (con decimales y el borde
    suavizado, sin dibujar a más tamaño): en cada píxel, la distancia con signo al lado más cercano."""
    xs = np.arange(X0, X1, dtype=np.float32) + 0.5
    ys = np.arange(Y0, Y1, dtype=np.float32) + 0.5
    mx = sum(p[0] for p in pts) / len(pts)
    my = sum(p[1] for p in pts) / len(pts)
    dist = None
    for i in range(len(pts)):
        (ax, ay), (bx, by) = pts[i], pts[(i + 1) % len(pts)]
        nx, ny = -(by - ay), bx - ax
        largo = math.hypot(nx, ny)
        if largo < 1e-6:
            continue
        nx, ny = nx / largo, ny / largo
        if (mx - ax) * nx + (my - ay) * ny < 0:          # la normal, hacia dentro
            nx, ny = -nx, -ny
        d = (ys[:, None] - ay) * ny + (xs[None, :] - ax) * nx
        dist = d if dist is None else np.minimum(dist, d)
    if dist is None:
        return np.zeros((Y1 - Y0, X1 - X0), np.float32)
    return np.clip(dist + 0.5, 0, 1).astype(np.float32)


def _sin_filo(img, m, u, banda=8, sigma=0.075):
    """El recorte, sin el filo de pared que trae pegado. Al bajar la luz del cuarto, los píxeles de pared que el recorte
    cuenta como persona (un hilo de 2–5 px por fuera de las mangas y la gorra) se quedan con su luz y salen como un borde
    claro. Aquí, solo en una franja de `banda` px por dentro del borde, cada píxel deja de ser persona en la medida en que
    su color es el de la pared de al lado (la media de la pared de alrededor). No encoge el recorte: donde el color es el
    de la persona (la piel, la gorra, la camiseta), no cambia nada."""
    dentro = (m > 0.5).astype(np.uint8)
    if not dentro.any():
        return m
    d = cv2.distanceTransform(dentro, cv2.DIST_L2, 3)
    franja = np.clip(1.0 - d / (banda * u), 0, 1) * (m > 0.02)
    if not franja.any():
        return m
    k = max(3, int(round(31 * u)) | 1)
    fuera = (1.0 - m).astype(np.float32)
    peso = cv2.blur(fuera, (k, k))
    pared = cv2.blur(img * fuera[..., None], (k, k)) / (peso[..., None] + np.float32(1e-4))
    dif = ((img - pared) ** 2).sum(axis=2)
    parecido = np.exp(-dif / np.float32(2 * sigma * sigma)) * np.clip((peso - 0.04) / 0.1, 0, 1)
    return (m * (1.0 - franja * parecido)).astype(np.float32)


def _pantalla(rgb, col, k):
    """Aclara como una luz (modo «pantalla»): rgb ← 1 − (1 − rgb)·(1 − col·k)."""
    rgb[:] = 1 - (1 - rgb) * (1 - np.asarray(col, np.float32) * k[..., None])


def _colores(op, clave, de_fabrica, aqui):
    """Los dos colores de una opción; si se quedó vacía (o como la de fábrica del gráfico), los de este estilo."""
    v = str(op.get(clave) or '').replace(' ', '')
    if not v or v.lower() == str(de_fabrica).replace(' ', '').lower():
        v = aqui
    return D._dos_colores(v, aqui)


def _insignia(texto_, tam, u):
    """La pastilla naranja que señala la destacada, con su piquito abajo y una sombra suave. → (capa RGBA, dónde cae la
    punta del piquito, en fracción del alto de la capa)"""
    rt = D.Rotulo(texto_, tam, 'bold', (255, 255, 255, 255))
    h = int(round(tam * 1.9))
    w = int(round(rt.ancho + tam * 1.4))
    pico = int(round(tam * 0.45))
    k = D.SS
    im = Image.new('RGBA', (w * k, (h + pico) * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w * k - 1, h * k - 1], radius=h * k / 2, fill=CLAUDE + (255,))
    cx = w * k / 2
    d.polygon([(cx - pico * 1.1 * k, h * k - 2 * k), (cx + pico * 1.1 * k, h * k - 2 * k), (cx, (h + pico) * k - 1)],
              fill=CLAUDE + (255,))
    im = im.resize((w, h + pico), Image.LANCZOS)
    # un filo de luz arriba (el brillo de la pastilla)
    brillo = D.alfa_caja(2 * u, 2 * u, w - 2 * u, h * 0.55, h * 0.45, 0, 0, w, h + pico)
    arr = np.asarray(im, np.float32)
    arr[..., :3] += (255 - arr[..., :3]) * (brillo * 0.16)[..., None]
    im = Image.fromarray(np.clip(arr + 0.5, 0, 255).astype(np.uint8), 'RGBA')
    im.alpha_composite(rt.capa, rt.esquina(w / 2, h / 2, 'centro'))
    con = B.con_sombra(im, desenfoque=10 * u, dy=6 * u, alfa=110)
    pad = (con.width - im.width) // 2
    return con, (pad + h + pico) / con.height       # la capa y dónde cae la punta del piquito (en fracción del alto)


# ── Dónde va cada cosa (una vez) ────────────────────────────────────────────────────────────────────────────────────
def _cabeza(c):
    """Lo más alto de la cabeza y hasta dónde llega a los lados (de la coronilla a las orejas: más abajo ya salen los
    hombros), mirando solo el trozo de silueta que pasa por el centro de la cara (una mano suelta al lado no cuenta).
    → (lo más alto, su lado izquierdo, su lado derecho, la fila desde la que se buscan los hombros)"""
    cx, cy, ac = (float(v) for v in c.cara)
    arriba = D._coronilla(c)
    m = c.mascara > 0.5
    x_c = int(min(c.W - 1, max(0, cx)))
    izq, der = cx - 0.85 * ac, cx + 0.85 * ac
    hallado = False
    for y in range(int(arriba), int(min(c.H, cy + 0.15 * ac)), 2):          # de la coronilla a las orejas
        fila = m[y]
        if not fila[x_c]:
            continue
        fuera_i = np.nonzero(~fila[:x_c])[0]
        fuera_d = np.nonzero(~fila[x_c:])[0]
        a = (fuera_i[-1] + 1) if len(fuera_i) else 0
        b = (x_c + fuera_d[0]) if len(fuera_d) else c.W
        if not hallado:
            izq, der, hallado = a, b, True
        else:
            izq, der = min(izq, a), max(der, b)
    return float(arriba), float(izq), float(der), cy + 0.15 * ac


def _hombro(c, x0, x1, desde):
    """La primera fila (por debajo de `desde`) en la que la persona ya cubre algo de la franja x0..x1."""
    a, b = int(max(0, x0)), int(min(c.W, x1))
    if b <= a:
        return c.H * 0.7
    cubre = (c.mascara[int(desde):, a:b] > 0.5).mean(axis=1)
    filas = np.nonzero(cubre > 0.06)[0]
    return float(desde + filas[0]) if len(filas) else c.H * 0.7


def _preparar(c, de_fabrica):
    u, W, H, op = c.u, c.W, c.H, c.op
    L = {}
    datos = D.leer_datos(op.get('datos'))
    n = len(datos)
    unidad = str(op.get('unidad') or '').strip().lower()
    L['unidad'] = unidad = 'min' if unidad in ('min', 'mins', 'minuto', 'minutos') else ''
    L['dest'] = dest = D._que_destacar(op.get('destacar'), datos)
    ab, ar = _colores(op, 'color', de_fabrica.get('color'), COLOR)
    ab_d, ar_d = _colores(op, 'color_destacado', de_fabrica.get('color_destacado'), COLOR_DESTACADO)
    fondo = str(op.get('fondo') or 'auto').strip()
    try:
        tinte = B.color(TINTE if fondo.lower() in ('', 'auto') else fondo.split(',')[0])
    except ValueError:
        tinte = B.color(TINTE)
    L['tinte'] = np.asarray(tinte[:3], np.float32) / 255.0

    # la cabeza y los dos lados libres
    arriba, hx0, hx1, menton = _cabeza(c)
    izq, der = B.zona_segura(c)
    zonas = [(izq, max(izq + 120 * u, hx0 - AIRE_CABEZA * u)), (min(der - 120 * u, hx1 + AIRE_CABEZA * u), der)]
    a_izq = (n + 1) // 2                                   # las primeras van a la izquierda; las demás, a la derecha
    reparto = [(0, i) for i in range(a_izq)] + [(1, i) for i in range(n - a_izq)]
    por_zona = [a_izq, n - a_izq]
    bw = ANCHO_MAX * u
    for z, k in enumerate(por_zona):
        if k:
            zw = zonas[z][1] - zonas[z][0]
            bw = min(bw, (zw - 10 * u) / (k * 1.14 + (k - 1) * 0.22))
    bw = max(70 * u, bw)
    prof, alza = 0.14 * bw, 0.075 * bw                    # el costado (de lado) y el techo (hacia arriba)
    barras = []
    for i, (z, j) in enumerate(reparto):
        k = por_zona[z]
        za, zb = zonas[z]
        paso = bw * 1.14 + 0.22 * bw
        total = k * bw * 1.14 + (k - 1) * 0.22 * bw
        x_ini = za + (zb - za - total) / 2 + j * paso
        lado = 1 if z == 0 else -1                         # el costado mira hacia el centro (hacia ti)
        x0 = x_ini if lado > 0 else x_ini + prof
        barras.append({'x0': x0, 'x1': x0 + bw, 'lado': lado, 'zona': (za, zb)})

    # el suelo: un poco por encima del hombro más alto de las columnas (así se ven enteras)
    hombros = [_hombro(c, min(b['x0'], b['x0'] - prof), max(b['x1'], b['x1'] + prof), menton) for b in barras]
    suelo = min(hombros) - FONDO_SOBRE_HOMBRO * u
    suelo = min(0.66 * H, max(arriba + 280 * u, suelo))
    # y nunca donde lo tapan los botones de Instagram (de x 928 y desde y 990): el suelo y su reflejo acaban antes
    suelo = min(suelo, BOTONES * u - 30 * u)
    L['suelo'] = suelo

    # el título: lo más grande que quepa a lo ancho y, si se puede, por encima de la cabeza
    titulo = str(op.get('titulo') or '').replace('{n}', str(n))
    t1, _, t2 = titulo.partition('/')
    t1, t2 = t1.strip(), t2.strip()
    f100 = B.fuente('extrabold', 100)
    w100 = max(f100.getlength(t1), f100.getlength(t2) if t2 else 0) / 100.0 or 1.0
    tam_t = min(TITULO_MAX * u, (der - izq) / w100)

    def alto_titulo(tam):
        r1 = D.Rotulo(t1, tam, 'extrabold', (255, 255, 255, 255))
        return r1.mayus * (1.0 + (1.18 if t2 else 0.0)) + 0.16 * tam      # de lo alto de la 1.ª a lo bajo de la 2.ª
    libre = arriba - 18 * u - ARRIBA * u
    if t1 and alto_titulo(tam_t) > libre:
        tam_t = max(TITULO_MIN * u, tam_t * libre / alto_titulo(tam_t))
    L['titulo'] = _capa_titulo(c, t1, t2, tam_t) if t1 else None
    fondo_titulo = ARRIBA * u + alto_titulo(tam_t) if t1 else ARRIBA * u - 26 * u

    # los números (el mismo tamaño para todos, el que quepa mientras cuentan; el destacado, algo más grande)
    fr_v = [v for _, v in datos]
    vmax = max(fr_v) or 1.0
    fr = [v / vmax for v in fr_v]

    def mas_ancho(v):
        return max(D.ancho_trozos(D.trozos_de(v * e, unidad), 'extrabold', True) for e in np.linspace(0, 1, 97))
    anchos = [mas_ancho(v) for v in fr_v]
    sitio = []
    for b in barras:
        cxb = (b['x0'] + b['x1']) / 2 + b['lado'] * prof / 2
        b['cx'] = cxb
        sitio.append(2 * min(cxb - b['zona'][0] + 14 * u, b['zona'][1] - cxb + 14 * u, cxb - izq, der - cxb))
    tam_num = min(92 * u, min((s - 8 * u) / max(w, 1e-3) for s, w in zip(sitio, anchos)))
    tams = [tam_num] * n
    if dest >= 0:
        tams[dest] = min(tam_num * 1.12, (sitio[dest] - 8 * u) / max(anchos[dest], 1e-3))
    tam_lab = min(38 * u, min((s - 10 * u) / max(B.fuente('bold', 100).getlength(et) / 100, 1e-3)
                              for s, (et, _) in zip(sitio, datos)))
    texto_ins = str(op.get('insignia') or '').strip()
    L['insignia'] = None
    if texto_ins and dest >= 0:
        ins, L['pico_k'] = _insignia(texto_ins, (30 if n <= 3 else 26) * u, u)
        rgbp_i, a_i = D.premult(ins)
        L['insignia'] = (rgbp_i.copy(), a_i.copy())
    L['gap_num'], L['gap_lab'] = 16 * u, 12 * u

    # lo que va encima de cada columna (número, etiqueta y, en la destacada, la insignia) y el alto de la más alta
    pila = []
    for i, (et, _) in enumerate(datos):
        es = i == dest
        rt = D.Rotulo(et, tam_lab, 'bold' if es else 'medium', (255, 200, 176, 255) if es else (196, 208, 220, 255))
        barras[i]['etiqueta'] = rt
        caja_ = B.fuente('extrabold', tams[i]).getbbox('0')
        barras[i]['mayus_num'] = caja_[3] - caja_[1]
        alto = L['gap_num'] + barras[i]['mayus_num'] + L['gap_lab'] + rt.mayus * 1.25
        if es and L['insignia'] is not None:
            alto += L['insignia'][1].shape[0] * L['pico_k'] + 10 * u
        pila.append(alto)
    hmax = 1e9
    for i in range(n):
        if fr[i] > 0:
            hmax = min(hmax, (suelo - alza - (fondo_titulo + 26 * u) - pila[i]) / fr[i])
    hmax = max(120 * u, hmax)
    minimo = 22 * u
    for i, ((et, v), b) in enumerate(zip(datos, barras)):
        es = i == dest
        b.update(v=v, alto=max(minimo, hmax * fr[i]), dest=es, tam=tams[i], prof=prof, alza=alza,
                 abajo=ab_d if es else ab, arriba=ar_d if es else ar)
    L['barras'] = barras
    L['cifras'] = {}

    # la carrera: todas salen a la vez; cada una tarda según su tamaño (la grande, despacio; la pequeña llega enseguida)
    esc = min(1.0, max(0.5, (c.dur - 0.5) / 1.5))
    L['tiempos'] = [(0.12 * esc, (0.32 + 0.62 * f) * esc) for f in fr]

    # el halo de la destacada: ilumina la pared alrededor cuando llega
    if dest >= 0:
        L['halo'] = _halo(c, barras[dest], suelo)

    # la viñeta: el cuarto, algo más oscuro hacia las esquinas y arriba (da hondura y deja leer el título)
    ys = (np.arange(H, dtype=np.float32)[:, None] + 0.5) / H
    xs = (np.arange(W, dtype=np.float32)[None, :] + 0.5) / W
    r2 = ((xs - 0.5) / 0.62) ** 2 + ((ys - 0.47) / 0.62) ** 2
    L['vineta'] = (1 - 0.42 * np.clip(r2, 0, 1.6) / 1.6).astype(np.float32)[..., None]

    # la banda donde se pinta todo (del título al suelo, con aire)
    L['y0'] = int(max(0, ARRIBA * u - 60 * u))
    L['y1'] = int(min(H, suelo + 70 * u))
    c.estado['barras_detras'] = L
    return L


def _capa_titulo(c, t1, t2, tam):
    """El título en dos líneas centradas (la 2.ª en el naranja claro de Claude) con una sombra suave. → (rgbp, a, x, y)"""
    u, W = c.u, c.W
    r1 = D.Rotulo(t1, tam, 'extrabold', (255, 255, 255, 255))
    r2 = D.Rotulo(t2, tam, 'extrabold', (255, 168, 130, 255)) if t2 else None
    c1 = ARRIBA * u + r1.mayus / 2
    c2 = c1 + r1.mayus * 1.18 + (r2.mayus - r1.mayus) / 2 if r2 else c1
    alto = int(math.ceil((c2 if r2 else c1) + tam * 0.9 - (ARRIBA * u - 40 * u)))
    y_capa = int(ARRIBA * u - 40 * u)
    capa = Image.new('RGBA', (W, alto), (0, 0, 0, 0))
    sombra = Image.new('RGBA', (W, alto), (0, 0, 0, 0))
    for r, cc in ((r1, c1), (r2, c2)):
        if r is None:
            continue
        x, y = r.esquina(W / 2, cc - y_capa, 'centro')
        capa.alpha_composite(r.capa, (x, y))
        negro = Image.new('RGBA', r.capa.size, (0, 0, 0, 0))
        negro.putalpha(r.capa.split()[3].point(lambda v: v * 150 // 255))
        sombra.alpha_composite(negro, (x, y + int(round(5 * u))))
    sombra = sombra.filter(ImageFilter.GaussianBlur(12 * u))
    sombra.alpha_composite(capa)
    rgbp, a = D.premult(sombra)
    return rgbp.copy(), a.copy(), 0, y_capa


def _halo(c, b, suelo):
    """La luz de la destacada en la pared: un brillo cercano y otro muy ancho, del naranja de Claude. → (luz, x, y)"""
    u = c.u
    sg1, sg2 = 26 * u, 120 * u
    pad = int(3 * sg2)
    x0 = int(math.floor(min(b['x0'], b['x0'] - b['prof']) - pad))
    x1 = int(math.ceil(max(b['x1'], b['x1'] + b['prof']) + pad))
    y0 = int(math.floor(suelo - b['alto'] - b['alza'] - pad))
    y1 = int(math.ceil(suelo + pad * 0.5))
    forma = _poligono(_contorno(b, suelo - b['alto'], suelo), x0, y0, x1, y1)
    red = 4                                                    # lo ancho se desenfoca pequeño (es suave: no se nota)
    peq = cv2.resize(forma, ((x1 - x0) // red, (y1 - y0) // red), interpolation=cv2.INTER_AREA)
    ancho = cv2.GaussianBlur(peq, (0, 0), sg2 / red)
    ancho = cv2.resize(ancho, (x1 - x0, y1 - y0), interpolation=cv2.INTER_LINEAR)
    cerca = cv2.GaussianBlur(forma, (0, 0), sg1)
    k = 0.75 * cerca / max(1e-3, float(cerca.max())) + 0.42 * ancho / max(1e-3, float(ancho.max()))
    luz = (k[..., None] * (np.asarray(CLAUDE, np.float32) / 255.0)).astype(np.float32)
    return luz, x0, y0


# ── Las columnas en 3D ──────────────────────────────────────────────────────────────────────────────────────────────
def _contorno(b, yt, yb):
    """El contorno de la columna entera (cara de delante, costado y techo): un hexágono convexo."""
    x0, x1, d, dy = b['x0'], b['x1'], b['prof'], b['alza']
    if b['lado'] > 0:
        return [(x0, yb), (x0, yt), (x0 + d, yt - dy), (x1 + d, yt - dy), (x1 + d, yb - dy), (x1, yb)]
    return [(x0 - d, yt - dy), (x1 - d, yt - dy), (x1, yt), (x1, yb), (x0, yb), (x0 - d, yb - dy)]


def _columna(b, h, suelo, u):
    """La columna con la cara de delante de alto `h` (con decimales). → (rgb premultiplicado, a, X0, Y0)"""
    x0, x1, d, dy, s = b['x0'], b['x1'], b['prof'], b['alza'], b['lado']
    yb, yt = suelo, suelo - h
    X0 = int(math.floor(min(x0, x0 - d) - 1)) if s < 0 else int(math.floor(x0 - 1))
    X1 = int(math.ceil(x1 + d + 1)) if s > 0 else int(math.ceil(x1 + 1))
    Y0, Y1 = int(math.floor(yt - dy - 1)), int(math.ceil(yb + 1))
    if s > 0:
        costado = [(x1, yt), (x1 + d, yt - dy), (x1 + d, yb - dy), (x1, yb)]
        techo = [(x0, yt), (x0 + d, yt - dy), (x1 + d, yt - dy), (x1, yt)]
    else:
        costado = [(x0 - d, yt - dy), (x0, yt), (x0, yb), (x0 - d, yb - dy)]
        techo = [(x0 - d, yt - dy), (x1 - d, yt - dy), (x1, yt), (x0, yt)]
    a = _poligono(_contorno(b, yt, yb), X0, Y0, X1, Y1)
    cf = _poligono([(x0, yt), (x1, yt), (x1, yb), (x0, yb)], X0, Y0, X1, Y1)
    cs = _poligono(costado, X0, Y0, X1, Y1)
    ct = _poligono(techo, X0, Y0, X1, Y1)
    xs = (np.arange(X0, X1, dtype=np.float32) + 0.5)[None, :]
    ys = (np.arange(Y0, Y1, dtype=np.float32) + 0.5)[:, None]
    abajo, arriba = b['abajo'], b['arriba']
    kk = np.clip((yb - ys) / max(h, 1.0), 0, 1)                # 0 en el suelo, 1 arriba
    base = abajo + (arriba - abajo) * (kk ** 0.85)[..., None]   # alto × 1 × 3
    forma = (Y1 - Y0, X1 - X0)
    # la cara de delante: el degradado, una franja de brillo de cristal, el canto de la derecha algo más hondo, el filo
    # de luz arriba y un poco de sombra donde toca el suelo
    frente = np.broadcast_to(base, forma + (3,)).copy()
    xx = (xs - x0) / max(1.0, x1 - x0)
    _pantalla(frente, (1, 1, 1), np.broadcast_to(0.20 * np.exp(-((xx - 0.22) / 0.10) ** 2), forma))
    frente *= (1 - 0.16 * np.clip((xx - 0.72) / 0.28, 0, 1) ** 1.5)[..., None]
    _pantalla(frente, (1, 1, 1), np.broadcast_to(0.55 * np.exp(-np.clip(ys - yt, 0, None) / (3.2 * u)), forma))
    frente *= (1 - 0.30 * np.exp(-np.clip(yb - ys, 0, None) / (18 * u)))[..., None]
    lado = np.broadcast_to(base * 0.56, forma + (3,)).copy()
    techo_c = arriba + (1 - arriba) * 0.42
    col = (frente * cf[..., None] + lado * cs[..., None] + techo_c * ct[..., None]) / (cf + cs + ct + 1e-5)[..., None]
    col = np.clip(col, 0, 1)
    a3 = a[..., None]
    return np.ascontiguousarray(col * a3), np.ascontiguousarray(a3), X0, Y0


def _cifra(L, trozos, tam, dest):
    clave = (tuple(trozos), round(tam, 2), dest)
    hecho = L['cifras'].get(clave)
    if hecho is None:
        if dest:
            col_n, col_u = (255, 172, 134, 255), (255, 172, 134, 215)
        else:
            col_n, col_u = (236, 240, 246, 255), (236, 240, 246, 185)
        im, px, base, ancho = D.capa_trozos(trozos, tam, 'extrabold', col_n, col_u)
        sombra = B.con_sombra(im, desenfoque=8 * tam / 84, dy=3 * tam / 84, alfa=120)
        pad = (sombra.width - im.width) // 2
        rgbp, a = D.premult(sombra)
        hecho = (rgbp.copy(), a.copy(), px + pad, base + pad, ancho, D.ancho_trozos(trozos, 'extrabold', True) * tam)
        if len(L['cifras']) > 500:
            L['cifras'].clear()
        L['cifras'][clave] = hecho
    return hecho


# ── Cada cuadro ─────────────────────────────────────────────────────────────────────────────────────────────────────
def dibujar(c, de_fabrica):
    L = c.estado.get('barras_detras') or _preparar(c, de_fabrica)
    u, t, H, W = c.u, c.t, c.H, c.W
    luz = B.suave(B.tramo(t, 0, ENTRA)) * B.suave(B.tramo(c.queda, 0, SALE))
    if luz <= 1e-4:
        return
    vis = B.tramo(c.queda, 0, SALE)                          # todo lo que se pinta se va con un fundido al final
    m = _sin_filo(c.img, np.clip(c.mascara, 0, 1).astype(np.float32, copy=False), u)
    F, _ = B.color_persona(c.img, m, u)
    m3 = m[..., None]
    persona = F * m3
    fp = c.img - persona                                     # lo que el cuadro tiene de fondo (ya por 1 − m)
    np.maximum(fp, 0, out=fp)

    # 1. el cuarto baja la luz, pierde color y toma el tono frío (la persona, no)
    k = np.float32(OSCURO * luz)
    gris = fp @ np.float32([0.299, 0.587, 0.114])
    fp += (gris[..., None] - fp) * np.float32(DESATURA * luz)
    fp *= (1 - k)
    fp += (1.0 - m3) * (L['tinte'] * k)
    fp *= 1 - (1 - L['vineta']) * np.float32(luz)

    y0, y1 = L['y0'], L['y1']
    suelo = L['suelo']
    # 2. cuánto ha crecido cada columna
    alturas = []
    for (i0, dc), b in zip(L['tiempos'], L['barras']):
        x = B.tramo(t, i0, i0 + dc)
        e = B.rebote(x, 1.4) if b['dest'] else 1 - (1 - x) ** 2.2
        alturas.append(b['alto'] * e)

    # 3. la luz de la destacada en la pared (cuando llega) y la sombra de cada columna en la pared
    dest = L['dest']
    if 'halo' in L:
        i0, dc = L['tiempos'][dest]
        g = B.suave(B.tramo(t, i0 + dc * 0.75, i0 + dc + 0.35)) * vis
        g *= 1 + 0.12 * math.sin(2 * math.pi * 1.1 * max(0.0, t - i0 - dc - 0.35))   # respira despacio, con vida
        if g > 0.003:
            hl, hx, hy = L['halo']
            X0, Y0 = max(0, hx), max(0, hy)
            X1, Y1 = min(W, hx + hl.shape[1]), min(H, hy + hl.shape[0])
            if X1 > X0 and Y1 > Y0:
                fp[Y0:Y1, X0:X1] += hl[Y0 - hy:Y1 - hy, X0 - hx:X1 - hx] * (np.float32(g) * (1.0 - m3[Y0:Y1, X0:X1]))
    for b, h in zip(L['barras'], alturas):
        if h > 0.5:
            xa = min(b['x0'], b['x0'] - b['prof']) + 14 * u
            xb = max(b['x1'], b['x1'] + b['prof']) + 14 * u
            D.sombra_caja(fp, xa, suelo - h - b['alza'], xb, suelo, 16 * u, 16 * u, 0.42 * vis)

    # 4. lo que va delante de la pared (y detrás de ti): el suelo, las columnas, sus números, la insignia y el título
    col = np.zeros((y1 - y0, W, 3), np.float32)
    alf = np.zeros((y1 - y0, W, 1), np.float32)

    def poner(rgbp, a, x, y, alfa=1.0, recorte=None):
        rec = None if recorte is None else (recorte[0], recorte[1] - y0, recorte[2], recorte[3] - y0)
        D.sobre(col, rgbp, a, x, y - y0, alfa, rec)
        D.sobre(alf, a, a, x, y - y0, alfa, rec)

    # el suelo: una línea de luz que pasa por detrás de ti, de lado a lado, que se apaga en las puntas
    izq, der = B.zona_segura(c)
    xs = np.arange(int(izq), int(der), dtype=np.float32)
    perfil = np.clip(np.minimum(xs - izq, der - xs) / (90 * u), 0, 1) ** 1.5
    grosor = max(1, int(round(2 * u)))
    linea_a = np.repeat((perfil * 0.38 * luz)[None, :, None], grosor, axis=0).astype(np.float32)
    poner(linea_a * np.float32([0.85, 0.9, 1.0]), linea_a, int(izq), suelo)

    tope_dest = None
    for (i0, dc), b, h in zip(L['tiempos'], L['barras'], alturas):
        if h <= 0.3:
            continue
        rgbp, a, X0, Y0 = _columna(b, h, suelo, u)
        poner(rgbp, a, X0, Y0, vis)
        # el reflejo en el suelo: el color de abajo de la columna, que se apaga hacia abajo
        refl = int(round(26 * u))
        kk = ((1 - (np.arange(refl, dtype=np.float32) + 0.5) / refl) ** 2 * 0.22 * min(1.0, h / refl))[:, None, None]
        ancho = int(round(b['x1'] - b['x0']))
        ra = np.repeat(kk, ancho, axis=1).astype(np.float32)
        poner(b['abajo'] * ra, ra, b['x0'], suelo + grosor, vis)
        # el número cuenta mientras sube (nunca pasa de su valor, aunque la columna rebote)
        x = B.tramo(t, i0, i0 + dc)
        frac = min(1.0, h / max(b['alto'], 1e-3)) if x < 1 else 1.0
        rgbp_n, a_n, px, base, ancho_t, ancho_tab = _cifra(L, D.trozos_de(b['v'] * frac, L['unidad']), b['tam'],
                                                          b['dest'])
        kc = B.suave(B.tramo(t, i0 + 0.8 * dc, i0 + dc + 0.15))
        yb_num = suelo - h - b['alza'] - L['gap_num']
        aparece = B.tramo(t, i0, i0 + 0.15) * vis
        poner(rgbp_n, a_n, round(b['cx'] - px - (ancho_tab + (ancho_t - ancho_tab) * kc) / 2), yb_num - base, aparece)
        # la etiqueta, encima del número
        rt = b['etiqueta']
        y_lab = yb_num - b['mayus_num'] - L['gap_lab'] - rt.mayus / 2
        ex, ey = rt.esquina(b['cx'], y_lab, 'centro')
        rgbp_l, a_l = D.premult(rt.capa)
        poner(rgbp_l, a_l, ex, ey, aparece)
        if b['dest']:
            tope_dest = y_lab - rt.mayus / 2

    # la insignia de la destacada: salta cuando la columna llega
    ins = L['insignia']
    if ins is not None and tope_dest is not None:
        i0, dc = L['tiempos'][dest]
        q = B.tramo(t, i0 + dc * 0.85, i0 + dc * 0.85 + 0.35)
        if q > 0:
            esc = 0.5 + 0.5 * B.rebote(q, 1.6)
            rgbp_i, a_i = L['insignia']
            w, h = a_i.shape[1], a_i.shape[0]
            if abs(esc - 1) > 1e-3:
                tam = (max(1, round(w * esc)), max(1, round(h * esc)))
                rgbp_i = cv2.resize(rgbp_i, tam, interpolation=cv2.INTER_AREA if esc < 1 else cv2.INTER_LINEAR)
                a_i = cv2.resize(a_i, tam, interpolation=cv2.INTER_AREA if esc < 1 else cv2.INTER_LINEAR)[..., None]
            punta = tope_dest - 10 * u                         # la punta del piquito se queda quieta: crece desde ahí
            poner(rgbp_i, a_i, L['barras'][dest]['cx'] - a_i.shape[1] / 2, punta - a_i.shape[0] * L['pico_k'],
                  B.tramo(q, 0, 0.4) * vis)

    # el título entra subiendo un poco y con un fundido
    if L['titulo'] is not None:
        rgbp_t, a_t, tx, ty = L['titulo']
        ent = B.sale(B.tramo(t, 0.0, 0.38))
        poner(rgbp_t, a_t, tx, ty + (1 - ent) * 26 * u, ent * vis)

    # 5. todo eso, detrás de ti: va sobre la pared y tú quedas delante (con tu color de verdad en el borde)
    fondo_banda = fp[y0:y1]
    fondo_banda *= (1.0 - alf)
    fondo_banda += (1.0 - m3[y0:y1]) * col
    np.clip(fp, 0, 1, out=fp)
    c.img[:] = persona + fp
