"""seguidores: te llueven los seguidores. Caen avatares redondos en 3D (como monedas, con el aro amarillo y una silueta o
unas iniciales, nunca una cara de verdad) y botones de «Seguir», por detrás de la persona, y se apilan abajo a los lados.
Arriba sale la cifra grande («+10.000» y «SEGUIDORES» debajo), en blanco con borde negro, canto amarillo y brillo.

Sale del efecto `dinero` (la caída en 3D, lo de detrás y lo de delante, la cifra con su rebote), con lo suyo:
  - cada pieza tiene grosor de verdad: su cara delante, su canto (la misma forma repetida hacia atrás, más oscura) y su
    dorso. Los botones giran de cara: por delante dicen «Seguir» (azul) y por detrás «Siguiendo» (negro, con un visto
    amarillo), así que al dar la vuelta cambian;
  - la pila: unas cuantas caen hasta abajo, a los lados de la persona, se paran con un botecito y se quedan amontonadas,
    acostadas, una encima de otra. Las demás siguen cayendo por detrás;
  - por delante pasan un avatar y un botón grandes y desenfocados, por los lados y nunca por la cara (si la pisarían, se
    apartan lo justo);
  - la cifra va encima de la cabeza si cabe grande y, si no, debajo de la barbilla, siempre dentro de la zona segura de
    Instagram (x de 60 a 1020, y de 236 a 1590). Entra con rebote, con un reflejo que la cruza y unas chispas;
  - al final, todo se va con un fundido.

Las iniciales y las siluetas son inventadas: ningún avatar es de una persona real.

    .venv/bin/python efectos.py seguidores tu_video.mp4 --desde 1 --hasta 4.3 --op cantidad="+10.000"
"""
import math
import re

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import base as B

NOMBRE = 'seguidores'
DESCRIPCION = ('Te llueven los seguidores: avatares y botones de «Seguir» en 3D caen detrás de ti, se apilan abajo, y sale '
               '«+10.000 SEGUIDORES» grande con rebote y brillo')
OPCIONES = {
    'cantidad': '+10.000',          # el número grande; vacío: sin cifra, solo lo que cae
    'texto': 'SEGUIDORES',          # lo que va debajo del número; vacío: solo el número
    'color': '#FFC21A',             # el amarillo: el canto de la cifra, su brillo y el aro de los avatares
    'avatares': '24',               # cuántos avatares caen por detrás (de 0 a 50), sin contar los de la pila
    'botones': '8',                 # cuántos botones caen por detrás (de 0 a 20)
    'pila': '6',                    # cuántos se apilan a cada lado, abajo (de 0 a 6)
    'delante': '2',                 # cuántos pasan por delante, grandes y desenfocados (de 0 a 4)
    'iniciales': 'JM|AR|LC|DS|MV|RG|EP|NT|CB|IF',   # las de los avatares (los demás llevan una silueta)
    'momento': '0',                 # el segundo (desde que empieza el efecto) en que arranca
    'lugar': 'auto',                # dónde va la cifra: auto (encima de la cabeza si cabe grande), arriba o abajo
}
DURACION = 3.5

# ── Las medidas (a 1080 × 1920; todo se multiplica por la escala) ──────────────────────────────────────────────────────
FOCAL = 1500.0
OBTURADOR = 0.5
OSCURO = 0.16
SOMBRA = 0.32
SALE = 0.35
ANTES = 1.0
TECHO, SUELO = 236.0, 1590.0
MARGEN = 60.0
LUZ = np.array([-0.38, -0.72, -0.58]) / np.linalg.norm([-0.38, -0.72, -0.58])
MIRA = np.array([0.0, 0.0, -1.0])
MEDIO = (LUZ + MIRA) / np.linalg.norm(LUZ + MIRA)
BOTON = 0.30                    # alto ÷ ancho de un botón
FONDOS = [('#454B57', '#1A1D24'), ('#2F4560', '#121A25'), ('#505050', '#1C1C1C'), ('#3B3550', '#16141F'),
          ('#2E4A47', '#121C1B')]
AZUL = ((59, 176, 255), (0, 149, 246), (0, 120, 216))
NEGRO = ((69, 69, 75), (42, 42, 47), (27, 27, 31))
CANTO_AZUL, CANTO_NEGRO = (0, 80, 143), (6, 6, 8)
BORDE_CIFRA = (18, 18, 23)


# ── Leer las opciones ───────────────────────────────────────────────────────────────────────────────────────────────
def _num(v, defecto):
    try:
        return float(str(v).strip().replace(',', '.'))
    except (TypeError, ValueError):
        return float(defecto)


def _entero(v, defecto, lo, hi):
    return int(max(lo, min(hi, round(_num(v, defecto)))))


def _color(v, defecto='#FFC21A'):
    try:
        return B.color(v)[:3]
    except (TypeError, ValueError):
        return B.color(defecto)[:3]


def _hex(h):
    return B.color(h)[:3]


def _mezcla(col, otro, k):
    return tuple(int(round(col[i] + (otro[i] - col[i]) * k)) for i in range(3))


# ── Dónde está la cabeza (como en `dinero`) ─────────────────────────────────────────────────────────────────────────
def _cabeza(c):
    """(coronilla, barbilla, izquierda, derecha), medida una vez sobre la silueta junto a la cara."""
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


# ── Las piezas, dibujadas (a 3 veces su tamaño y reducidas: bordes limpios) ────────────────────────────────────────────
def _degradado(paradas, t):
    """Colores (0–1) a lo largo de t (array 0–1), entre las paradas [(pos, (r, g, b)), …]."""
    pos = np.array([p for p, _ in paradas], np.float32)
    cols = np.array([c for _, c in paradas], np.float32) / 255.0
    return np.stack([np.interp(t, pos, cols[:, i]) for i in range(3)], -1)


def _reducir(arr, n):
    """De N × N (o N × M) RGBA float premultiplicado a su tamaño final, con filtro de área."""
    return cv2.resize(arr, (n[0], n[1]), interpolation=cv2.INTER_AREA)


def _tex_avatar(S, quien, n, amarillo):
    """Un avatar: el aro amarillo (degradado alrededor), un filo oscuro, dentro el fondo con su luz y una silueta o unas
    iniciales, un brillo arriba y una línea de luz en el canto de arriba. Premultiplicado, S × S."""
    k = 3
    N = S * k
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32) + 0.5
    c0 = N / 2.0
    r = np.hypot(xx - c0, yy - c0) / c0
    ang = np.arctan2(yy - c0, xx - c0)
    rgb = np.zeros((N, N, 3), np.float32)
    claro = _mezcla(amarillo, (255, 255, 255), 0.5)
    oscuro = _mezcla(amarillo, (0, 0, 0), 0.12)
    t = ((ang - math.radians(200)) % (2 * math.pi)) / (2 * math.pi)
    aro = _degradado([(0, claro), (0.25, amarillo), (0.5, _mezcla(oscuro, (240, 154, 0), 0.6)),
                      (0.75, _mezcla(amarillo, (255, 255, 255), 0.2)), (1, claro)], t)
    aro *= (1.0 + 0.10 * np.clip(-(yy - c0) / c0, -1, 1))[..., None]          # más claro arriba
    r_aro, r_dentro = 0.85, 0.786
    rgb[:] = aro
    rgb[r <= r_aro] = np.array([13, 13, 17], np.float32) / 255
    c1, c2 = FONDOS[n % len(FONDOS)]
    dist = np.hypot(xx - 0.35 * N, yy - 0.28 * N) / (0.75 * N)
    fondo = _degradado([(0, _hex(c1)), (1, _hex(c2))], np.clip(dist, 0, 1))
    dentro = r <= r_dentro
    rgb[dentro] = fondo[dentro]
    # la silueta o las iniciales, en blanco
    capa = Image.new('L', (N, N), 0)
    d = ImageDraw.Draw(capa)
    if quien == '·':
        d.ellipse([0.5 * N - 0.17 * N, 0.39 * N - 0.17 * N, 0.5 * N + 0.17 * N, 0.39 * N + 0.17 * N], fill=230)
        d.chord([0.16 * N, 0.58 * N, 0.84 * N, 1.26 * N], 180, 360, fill=230)
    else:
        f = B.fuente('extrabold', 0.32 * N)
        d.text((0.5 * N, 0.5 * N), quien, font=f, fill=255, anchor='mm')
    blanco = np.asarray(capa, np.float32) / 255.0 * (r <= r_dentro)
    rgb = rgb * (1 - blanco[..., None]) + blanco[..., None]
    # el brillo de arriba y la línea de luz del canto
    gy = np.clip((yy - 0.05 * N) / (0.38 * N), 0, 1)
    elipse = ((xx - 0.5 * N) / (0.35 * N)) ** 2 + ((yy - 0.24 * N) / (0.19 * N)) ** 2 <= 1
    brillo = 0.42 * (1 - gy) * elipse
    rgb = rgb + (1 - rgb) * brillo[..., None]
    filo = np.clip((r - 0.975) / 0.02, 0, 1) * np.clip(-np.sin(ang), 0, 1) * 0.5
    rgb = rgb + (1 - rgb) * filo[..., None]
    alfa = np.clip((1.0 - r) * c0 + 0.5, 0, 1)
    out = np.dstack([rgb * alfa[..., None], alfa]).astype(np.float32)
    return _reducir(out, (S, S))


def _forma_boton(Wt, Ht, k):
    m = Image.new('L', (Wt * k, Ht * k), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, Wt * k - 1, Ht * k - 1], radius=0.30 * Ht * k, fill=255)
    return np.asarray(m, np.float32) / 255.0


def _tex_boton(Wt, Ht, siguiendo, amarillo):
    """Un botón de Instagram: «Seguir» en azul o «Siguiendo» en negro con un visto amarillo; su brillo arriba y su filo."""
    k = 3
    N, M = Wt * k, Ht * k
    alfa = _forma_boton(Wt, Ht, k)
    t = np.linspace(0, 1, M, dtype=np.float32)[:, None].repeat(N, 1)
    c0, c1, c2 = NEGRO if siguiendo else AZUL
    rgb = _degradado([(0, c0), (0.52, c1), (1, c2)], t)
    brillo = np.clip(1 - t / 0.47, 0, 1) * 0.36 * (t > 0.04)
    rgb = rgb + (1 - rgb) * brillo[..., None]
    capa = Image.new('L', (N, M), 0)
    d = ImageDraw.Draw(capa)
    tam = 0.42 * M
    txt = 'Siguiendo' if siguiendo else 'Seguir'
    f = B.fuente('bold', tam)
    w_txt = f.getlength(txt)
    visto = 0.40 * M if siguiendo else 0
    hueco = 0.12 * M if siguiendo else 0
    x0 = (N - (w_txt + visto + hueco)) / 2
    d.text((x0 + visto + hueco, 0.5 * M), txt, font=f, fill=255, anchor='lm')
    blanco = np.asarray(capa, np.float32) / 255.0
    rgb = rgb * (1 - blanco[..., None]) + blanco[..., None]
    if siguiendo:
        v = Image.new('L', (N, M), 0)
        ImageDraw.Draw(v).line([(x0 + 0.06 * visto, 0.53 * M), (x0 + 0.36 * visto, 0.53 * M + 0.30 * visto),
                                (x0 + 0.95 * visto, 0.53 * M - 0.36 * visto)], fill=255, width=int(0.13 * visto),
                               joint='curve')
        va = np.asarray(v, np.float32)[..., None] / 255.0
        rgb = rgb * (1 - va) + np.array(amarillo, np.float32) / 255 * va
    # el filo: una línea fina de luz por dentro del borde
    er = cv2.erode(alfa, np.ones((5, 5), np.uint8))
    filo = np.clip(alfa - er, 0, 1) * 0.30
    rgb = rgb + (1 - rgb) * filo[..., None]
    out = np.dstack([rgb * alfa[..., None], alfa]).astype(np.float32)
    return _reducir(out, (Wt, Ht))


def _forma_disco(S):
    k = 3
    N = S * k
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32) + 0.5
    r = np.hypot(xx - N / 2, yy - N / 2) / (N / 2)
    a = np.clip((1.0 - r) * N / 2 + 0.5, 0, 1)
    return cv2.resize(a, (S, S), interpolation=cv2.INTER_AREA)


def _niveles(hacer, ancho, alto_rel):
    """La pieza en varios tamaños (cada uno √2 más pequeño): al encoger mucho de golpe una textura, parpadea. Se dibuja
    una vez, a lo más grande, y las demás salen de reducirla."""
    w = int(math.ceil(ancho))
    grande = hacer(w, max(4, int(round(w * alto_rel))))
    out = [(w, grande)]
    w = int(round(w / math.sqrt(2)))
    while w >= 20:
        h = max(4, int(round(w * alto_rel)))
        out.append((w, tuple(np.ascontiguousarray(cv2.resize(t, (w, h), interpolation=cv2.INTER_AREA))
                             for t in grande)))
        w = int(round(w / math.sqrt(2)))
    return out


def _texturas(c, op, ancho_avatar, ancho_boton):
    amarillo = _color(op.get('color'))
    ini = [s.strip() for s in str(op.get('iniciales') or '').split('|') if s.strip()][:12]
    variantes = []
    for i, quien in enumerate(ini + ['·', '·', '·']):
        def hacer(w, h, q=quien, n=i):
            caraf = _tex_avatar(w, q, n, amarillo)
            return caraf, np.ascontiguousarray(caraf[:, ::-1]), _forma_disco(w)
        variantes.append(_niveles(hacer, ancho_avatar, 1.0))

    def hacer_boton(w, h):
        f = _tex_boton(w, h, False, amarillo)
        b = _tex_boton(w, h, True, amarillo)
        m = cv2.resize(_forma_boton(w, h, 3), (w, h), interpolation=cv2.INTER_AREA)
        return f, np.ascontiguousarray(b[:, ::-1]), m
    return {'avatares': variantes, 'boton': _niveles(hacer_boton, ancho_boton, BOTON)}


# ── Cómo cae cada pieza ─────────────────────────────────────────────────────────────────────────────────────────────
def _rot(a, b, g):
    ca, sa, cb, sb, cg, sg = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(g), math.sin(g)
    Rx = np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]])
    Ry = np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]])
    Rz = np.array([[cg, -sg, 0], [sg, cg, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def _nueva(rng, tipo, largo, vy, x0, llega, desenfoque, brillo, delante=False, variante=0):
    """Los números de una pieza: con ellos, dónde está y cómo gira sale de una cuenta (sin estado)."""
    w_baile = 2 * math.pi * rng.uniform(0.3, 0.6)
    gira = rng.random() < (0.5 if tipo == 'boton' else 0.4)
    return {
        'tipo': tipo, 'var': variante, 'L': largo, 'vy': vy, 'x0': x0, 'llega': llega, 'sigma': desenfoque,
        'brillo': brillo, 'delante': delante,
        'amp': rng.uniform(0.10, 0.24) * largo, 'w': w_baile, 'fase': rng.uniform(0, 2 * math.pi),
        'deriva': rng.uniform(-0.2, 0.2) * largo,
        'g0': math.radians(rng.uniform(-30, 30)), 'g_amp': math.radians(rng.uniform(8, 20)),
        'g_vel': math.radians(rng.uniform(-25, 25)),
        'a0': math.radians(rng.uniform(-30, 30)), 'a_amp': math.radians(rng.uniform(15, 35)),
        'a_w': 2 * math.pi * rng.uniform(0.4, 0.9),
        # el giro de cara (sobre el alto): los que giran dan vueltas enteras (los botones cambian de «Seguir» a
        # «Siguiendo»); los demás se balancean
        'b0': rng.uniform(0, 2 * math.pi) if gira else math.radians(rng.uniform(-35, 35)),
        'b_vel': (2 * math.pi * rng.uniform(0.35, 0.8) * rng.choice((-1, 1))) if gira else 0.0,
        'b_amp': 0.0 if gira else math.radians(rng.uniform(20, 45)), 'b_w': 2 * math.pi * rng.uniform(0.3, 0.7),
        'pila': None,
    }


def _libre(o, s):
    """(dx, ángulos) de la caída libre, `s` segundos después de que llega."""
    fw = o['w'] * s + o['fase']
    dx = o['amp'] * math.sin(fw) + o['deriva'] * s
    a = o['a0'] + o['a_amp'] * math.sin(o['a_w'] * s + o['fase'])
    b = o['b0'] + o['b_vel'] * s + o['b_amp'] * math.sin(o['b_w'] * s + 1.3 * o['fase'])
    g = o['g0'] + o['g_amp'] * math.cos(fw) + o['g_vel'] * s
    return dx, a, b, g


def _sitio(o, tau, y0):
    """(x, y, vx, vy, a, b, g) de la pieza `tau` segundos después de que empieza a llover. `y0`: de dónde sale. Las de la
    pila caen hasta su sitio, frenan el giro, botan una vez y se quedan."""
    s = tau - o['llega']
    p = o['pila']
    if p is None:
        dx, a, b, g = _libre(o, s)
        dx1, _, _, _ = _libre(o, s + 0.01)
        return o['x0'] + dx, y0 + o['vy'] * s, (dx1 - dx) / 0.01, o['vy'], a, b, g
    xl, yl, tl, (ar, br, gr) = p
    falta = tl - tau                                    # lo que le queda para posarse
    if falta > 0:
        k = B.suave(min(1.0, falta / 0.55))             # el baile se apaga al llegar: se posa sin tirón
        dx, a, b, g = _libre(o, s)
        dxl, al, bl, gl = _libre(o, tl - o['llega'])
        x = xl + (dx - dxl) * k
        y = yl - o['vy'] * falta
        a, b, g = ar + (a - al) * k, br + (b - bl) * k, gr + (g - gl) * k
        return x, y, 0.0, o['vy'], a, b, g
    q = -falta
    bote = 0.11 * o['L'] * math.sin(math.pi * min(1.0, q / 0.24)) * (q < 0.24)
    return xl, yl - bote, 0.0, 0.0, ar, br, gr


_NUCLEOS = {}


def _nucleo(dx, dy):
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


def _pintar_pieza(o, tau, e, c, cara=None):
    """La pieza en su capa premultiplicada: (capa, x0, y0) o None. Su cara, su canto (la forma repetida hacia atrás, más
    oscura) y su dorso; la luz según hacia dónde mira. `cara`: (x0, y0, x1, y1) que no puede pisar (las de delante)."""
    u = c.u
    L = o['L']
    rel = 1.0 if o['tipo'] == 'avatar' else BOTON
    hw, hh = L / 2, L * rel / 2
    hondo = (0.085 if o['tipo'] == 'avatar' else 0.13 * BOTON) * L
    alcance = 0.75 * L
    y_sale = -alcance * 1.3
    x, y, vx, vy, a, bb, g = _sitio(o, tau, y_sale)
    if tau < o['llega'] or y - alcance > c.H + 20 * u or x + alcance < -20 * u or x - alcance > c.W + 20 * u:
        return None
    R = _rot(a, bb, g)
    f = FOCAL * u
    niveles = e['tex']['avatares'][o['var']] if o['tipo'] == 'avatar' else e['tex']['boton']
    w_tex, (t_cara, t_dorso, t_forma) = niveles[0]
    for nivel in niveles:
        if nivel[0] >= 0.85 * L:
            w_tex, (t_cara, t_dorso, t_forma) = nivel
    th, tw = t_forma.shape[:2]

    def esquinas(z):
        pts = []
        for xl, yl in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)):
            P = R @ np.array([xl, yl, z])
            k = f / (f + P[2])
            pts.append((x + P[0] * k, y + P[1] * k))
        return np.array(pts, np.float32)

    frente = R[2, 2] > 0                                  # se ve la cara (no el dorso)
    z_vis, z_esc = (-hondo / 2, hondo / 2) if frente else (hondo / 2, -hondo / 2)
    normal = -R[:, 2] if frente else R[:, 2]             # hacia la cámara
    luz = max(0.0, float(normal @ LUZ))
    destello = max(0.0, float(normal @ MEDIO)) ** 30
    cara_p = esquinas(z_vis)
    capas_z = [z_esc + (z_vis - z_esc) * i / max(1, int(math.ceil(hondo))) for i in range(int(math.ceil(hondo)))]
    todas = np.concatenate([cara_p, esquinas(z_esc)])

    # las de delante: si pisarían la cara, se apartan lo justo hacia su lado (entra poco a poco: no salta)
    corre = np.float32([0, 0])
    if cara is not None:
        fx0, fy0, fx1, fy1 = cara
        bx0, bx1 = float(todas[:, 0].min()), float(todas[:, 0].max())
        solape_y = min(float(todas[:, 1].max()), fy1) - max(float(todas[:, 1].min()), fy0)
        if solape_y > 0:
            mover = min(0.0, fx0 - bx1) if x < (fx0 + fx1) / 2 else max(0.0, fx1 - bx0)
            mover *= B.suave(min(1.0, solape_y / (60 * u)))
            corre = np.float32([mover, 0])
            todas = todas + corre

    dx, dy = vx * OBTURADOR / c.fps, vy * OBTURADOR / c.fps
    aire = int(math.ceil(3 * o['sigma'] + 0.5 * math.hypot(dx, dy) + 4))
    X0, Y0 = int(math.floor(todas[:, 0].min())) - aire, int(math.floor(todas[:, 1].min())) - aire
    X1, Y1 = int(math.ceil(todas[:, 0].max())) + aire, int(math.ceil(todas[:, 1].max())) + aire
    if X1 <= 0 or Y1 <= 0 or X0 >= c.W or Y0 >= c.H:
        return None
    cw, ch = X1 - X0, Y1 - Y0
    origen = np.float32([[0, 0], [tw - 1, 0], [tw - 1, th - 1], [0, th - 1]])
    desplaza = np.float32([X0, Y0]) - corre

    def plasmar(tex, pts):
        try:
            M = cv2.getPerspectiveTransform(origen, pts - desplaza)
        except cv2.error:
            return None
        return cv2.warpPerspective(tex, M, (cw, ch), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                                   borderValue=0)

    capa = np.zeros((ch, cw, 4), np.float32)
    # el canto: la forma repetida desde el dorso hasta la cara, más oscura atrás
    if o['tipo'] == 'avatar':
        col_canto = np.array(e['canto_aro'], np.float32) / 255
    else:
        col_canto = np.array(CANTO_AZUL if frente else CANTO_NEGRO, np.float32) / 255
    n = len(capas_z)
    for i, z in enumerate(capas_z):
        al = plasmar(t_forma, esquinas(z))
        if al is None:
            continue
        tono = col_canto * np.float32((0.55 + 0.45 * (i + 1) / n) * (0.75 + 0.35 * luz))
        capa *= (1.0 - al[..., None])
        capa[..., :3] += al[..., None] * tono
        capa[..., 3] += al
    hecha = plasmar(t_cara if frente else t_dorso, cara_p)
    if hecha is not None:
        k = o['brillo'] * (0.70 + 0.36 * luz)
        hecha[..., :3] *= np.float32(k)
        if destello > 0.01:
            hecha[..., :3] += hecha[..., 3:4] * np.float32(0.25 * destello)
        capa = hecha + capa * (1.0 - hecha[..., 3:4])
    if o['sigma'] > 0.35:
        capa = cv2.GaussianBlur(capa, (0, 0), o['sigma'])
    if math.hypot(dx, dy) > 1.2:
        capa = cv2.filter2D(capa, -1, _nucleo(dx, dy), borderType=cv2.BORDER_CONSTANT)
    return capa, X0, Y0


def _sobre(lienzo, capa, x0, y0):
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


def _detras(c, lienzo, sombra, caja, fade, sdx, sdy):
    """Pone el lienzo (premultiplicado) detrás de la persona, con su sombra en la pared y el borde de la persona con su
    color de verdad donde algo pasa por detrás (sin el filo de la pared). Como en `dinero`."""
    u, W, H = c.u, c.W, c.H
    X0, Y0, X1, Y1 = caja
    X1, Y1 = min(W, X1 + sdx + int(30 * u)), min(H, Y1 + sdy + int(30 * u))
    zona = c.img[Y0:Y1, X0:X1]
    m = c.mascara[Y0:Y1, X0:X1]
    fuera = (1.0 - m)[..., None]
    if sombra is not None:
        sm = cv2.GaussianBlur(sombra[Y0:Y1, X0:X1], (0, 0), 9 * u)
        zona *= 1.0 - (np.float32(SOMBRA * fade) * sm)[..., None] * fuera
    capa = lienzo[Y0:Y1, X0:X1]
    al = capa[..., 3] * np.float32(fade)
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


# ── La cifra (como la del dinero, en blanco con borde negro y canto amarillo, y con su línea debajo) ────────────────
def _cifra(texto, tam, amarillo, espacio=0.0):
    """Una línea de la cifra en capas: (brillo de detrás, cuerpo RGBA, máscara de la cara, dónde va la línea de base, alto
    de las mayúsculas, ancho, lo que baja el canto)."""
    f = B.fuente('extrabold', tam)
    mayus = -f.getbbox('5', anchor='ls')[1]
    anchos = [f.getlength(ch) for ch in texto]
    ancho = sum(anchos) + espacio * tam * max(0, len(texto) - 1)
    pad = int(0.62 * tam)
    W, H = int(math.ceil(ancho)) + 2 * pad, int(math.ceil(mayus + 0.3 * tam)) + 2 * pad
    linea = pad + mayus + 0.06 * tam
    cara = Image.new('L', (W, H), 0)
    dc = ImageDraw.Draw(cara)
    x = pad
    for ch, a in zip(texto, anchos):
        dc.text((x, linea), ch, font=f, fill=255, anchor='ls')
        x += a + espacio * tam
    a = np.asarray(cara, np.float32) / 255.0
    r_borde = max(2, int(round(0.045 * tam)))
    borde = cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r_borde + 1, 2 * r_borde + 1)))
    hondo = max(3, int(round(0.065 * tam)))
    canto = borde.copy()
    for k in range(1, hondo + 1):
        canto[k:] = np.maximum(canto[k:], borde[:-k])
    sombra = cv2.GaussianBlur(np.roll(canto, int(0.07 * tam), axis=0), (0, 0), 0.07 * tam)
    gordo = cv2.dilate(canto, np.ones((5, 5), np.uint8))
    brillo = 1.4 * cv2.GaussianBlur(gordo, (0, 0), 0.14 * tam) + 0.7 * cv2.GaussianBlur(gordo, (0, 0), 0.4 * tam)
    ys = np.where(a.max(1) > 0.5)[0]
    y0, y1 = (int(ys[0]), int(ys[-1])) if len(ys) else (0, H - 1)
    t = np.clip((np.arange(H, dtype=np.float32) - y0) / max(1, y1 - y0), 0, 1)[:, None, None]
    blanco = np.array([1.0, 1.0, 1.0], np.float32)
    crema = np.array(_mezcla(amarillo, (255, 255, 255), 0.78), np.float32) / 255
    degradado = np.where(t < 0.6, blanco, blanco + (crema - blanco) * ((t - 0.6) / 0.4))
    # el canto: amarillo, más oscuro abajo (la luz viene de arriba)
    yy = np.arange(H, dtype=np.float32)[:, None, None]
    k_c = np.clip((yy - linea + mayus) / max(1.0, mayus + hondo), 0, 1)
    canto_col = (np.array(_mezcla(amarillo, (0, 0, 0), 0.08), np.float32) / 255 * (1 - k_c)
                 + np.array(_mezcla(amarillo, (0, 0, 0), 0.38), np.float32) / 255 * k_c)
    oscuro = np.array(BORDE_CIFRA, np.float32) / 255
    cuerpo = np.zeros((H, W, 4), np.float32)

    def encima(rgb, alfa):
        al = alfa[..., None]
        cuerpo[..., :3] = cuerpo[..., :3] * (1 - al) + rgb * al
        cuerpo[..., 3:4] = cuerpo[..., 3:4] * (1 - al) + al

    encima(np.zeros(3, np.float32), np.clip(sombra * 0.6, 0, 1))
    encima(canto_col, canto)
    encima(oscuro, borde)
    encima(degradado, a)
    halo = np.zeros((H, W, 4), np.float32)
    halo[..., :3] = np.array(_mezcla(amarillo, (255, 255, 255), 0.15), np.float32) / 255
    halo[..., 3] = np.clip(brillo, 0, 1)
    return halo, cuerpo, a, linea, mayus, ancho, hondo + r_borde, pad


def _chispa(tam):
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


def _preparar_cifra(c):
    op, u = c.op, c.u
    numero = str(op.get('cantidad') or '').strip()
    if not numero:
        return None
    rotulo = str(op.get('texto') or '').strip()
    amarillo = _color(op.get('color'))
    corona, barbilla, _, _ = _cabeza(c)
    lugar = str(op.get('lugar') or 'auto').strip().lower()
    f100 = B.fuente('extrabold', 100)
    mayus100 = -f100.getbbox('5', anchor='ls')[1]
    K = 0.34                                              # el rótulo, a esta parte del tamaño del número
    ESP = 0.08                                            # y algo más abierto
    largo100 = f100.getlength(numero)
    if rotulo:
        f34 = B.fuente('extrabold', 100 * K)
        largo100 = max(largo100, sum(f34.getlength(ch) for ch in rotulo) + ESP * 100 * K * (len(rotulo) - 1))
    alto_rel = (mayus100 / 100) * (1 + (K if rotulo else 0)) + 0.13 + (0.16 if rotulo else 0)   # el bloque ÷ tamaño
    tam_ancho = 100 * 820 * u / max(1.0, largo100)
    hueco_arriba = (corona - 34 * u) - TECHO * u
    tam_arriba = min(tam_ancho, 260 * u, hueco_arriba / alto_rel)
    desde_abajo = max(barbilla + 50 * u, 1180 * u)
    hueco_abajo = SUELO * u - desde_abajo
    tam_abajo = min(tam_ancho, 260 * u, hueco_abajo / alto_rel)
    if lugar == 'arriba' or (lugar != 'abajo' and tam_arriba >= 150 * u):
        tam, arriba = max(tam_arriba, 110 * u), True
        hueco0, hueco1 = TECHO * u, corona - 34 * u
    else:
        tam, arriba = max(tam_abajo, 110 * u), False
        hueco0, hueco1 = desde_abajo, SUELO * u
    # el número y, debajo, el rótulo: en una sola capa (se mueven juntos)
    h1, c1, a1, lin1, may1, an1, baja1, pad1 = _cifra(numero, tam, amarillo)
    W = c1.shape[1]
    partes = [(h1, c1, a1, 0, (W - c1.shape[1]) // 2)]
    arriba_tinta = lin1 - may1
    abajo_tinta = lin1 + baja1
    if rotulo:
        t2 = tam * K
        h2, c2, a2, lin2, may2, an2, baja2, pad2 = _cifra(rotulo, t2, amarillo, ESP)
        y2 = int(round(lin1 + baja1 + 0.16 * tam - (lin2 - may2)))
        W = max(W, c2.shape[1])
        partes = [(h1, c1, a1, 0, None), (h2, c2, a2, y2, None)]
        abajo_tinta = y2 + lin2 + baja2
    Hc = max(p[1].shape[0] + p[3] for p in partes)
    halo = np.zeros((Hc, W, 4), np.float32)
    cuerpo = np.zeros((Hc, W, 4), np.float32)
    cara = np.zeros((Hc, W), np.float32)
    for hl, cu, ca, y, _ in partes:
        x = (W - cu.shape[1]) // 2
        hz, cz = halo[y:y + cu.shape[0], x:x + cu.shape[1]], cuerpo[y:y + cu.shape[0], x:x + cu.shape[1]]
        hz[..., :3] = hl[..., :3]
        hz[..., 3] = np.maximum(hz[..., 3], hl[..., 3])
        al = cu[..., 3:4]
        cz[..., :3] = cz[..., :3] * (1 - al) + cu[..., :3] * al
        cz[..., 3:4] = cz[..., 3:4] * (1 - al) + al
        cara[y:y + cu.shape[0], x:x + cu.shape[1]] = np.maximum(cara[y:y + cu.shape[0], x:x + cu.shape[1]], ca)
    halo_im = Image.fromarray((np.clip(halo, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')
    cuerpo_u8 = (np.clip(cuerpo, 0, 1) * 255 + 0.5).astype(np.uint8)
    bloque = abajo_tinta - arriba_tinta
    sobra = max(0.0, (hueco1 - hueco0) - bloque)
    medio = (hueco1 - bloque / 2 - 0.3 * sobra) if arriba else (hueco0 + bloque / 2 + 0.3 * sobra)
    # el centro de la capa, a partir del centro de la tinta
    cy = medio - ((arriba_tinta + abajo_tinta) / 2 - Hc / 2)
    ancho_vis = max(an1, an2 if rotulo else 0)
    cx = c.W / 2
    lim0, lim1 = MARGEN * u + 0.5 * ancho_vis, c.W - MARGEN * u - 0.5 * ancho_vis
    cx = min(max(cx, lim0), lim1) if lim0 <= lim1 else c.W / 2
    chispas = [(-0.52, -0.40, 1.0, 0.0), (0.54, -0.46, 0.8, 0.12), (0.47, 0.40, 0.65, 0.24), (-0.46, 0.44, 0.75, 0.36),
               (0.06, -0.58, 0.55, 0.48)]
    return {'halo': halo_im, 'cuerpo': cuerpo_u8, 'cara': cara, 'cx': cx, 'cy': cy, 'tam': tam,
            'ancho': ancho_vis, 'alto': bloque, 'chispa': _chispa(26 * u), 'chispas': chispas}


def _pintar_cifra(c, e, tau):
    z = e['cifra']
    if z is None:
        return
    u = c.u
    tt = tau - 0.08
    if tt <= 0:
        return
    entra = B.tramo(tt, 0, 0.55)
    escala = 0.3 + 0.7 * B.rebote(entra, 1.7)
    # ya posada, quieta: el rótulo tiene letras finas y, si respira, centellea al recolocarlo en cada cuadro
    sale = B.suave(B.tramo(c.queda, 0, SALE))
    escala *= 0.86 + 0.14 * sale
    alfa = B.tramo(tt, 0, 0.12) * sale
    giro = -6.0 + 4.0 * B.sale(B.tramo(tt, 0, 0.6))
    y = z['cy'] - 34 * u * (1 - B.sale(B.tramo(tt, 0, 0.45)))
    golpe = math.exp(-((tt - 0.42) / 0.22) ** 2)
    halo = (0.5 + 0.45 * golpe + 0.08 * math.sin(2 * math.pi * 0.9 * tt)) * alfa
    B.poner(c, z['halo'], z['cx'], y, escala=escala, giro=giro, alfa=min(1.0, halo))
    cuerpo = z['cuerpo']
    pasa = (tt - 0.5) % 1.8 if tt > 0.5 else -1
    if 0 <= pasa <= 0.55:
        H, W = cuerpo.shape[:2]
        pos = -0.2 * W + 1.4 * W * B.suave(pasa / 0.55)
        xx = np.arange(W, dtype=np.float32)[None, :]
        yy = np.arange(H, dtype=np.float32)[:, None]
        banda = np.exp(-((xx + 0.45 * yy - pos) / (0.07 * W)) ** 2) * z['cara'] * 0.6
        arr = cuerpo.astype(np.float32)
        arr[..., :3] += (255 - arr[..., :3]) * banda[..., None]
        capa = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA')
    else:
        capa = Image.fromarray(cuerpo, 'RGBA')
    B.poner(c, capa, z['cx'], y, escala=escala, giro=giro, alfa=alfa)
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
    na = _entero(op.get('avatares'), 24, 0, 50)
    nb = _entero(op.get('botones'), 8, 0, 20)
    npila = _entero(op.get('pila'), 6, 0, 6)
    nd = _entero(op.get('delante'), 2, 0, 4)
    momento = max(0.0, _num(op.get('momento'), 0.0))
    amarillo = _color(op.get('color'))
    cara_w = min(max(float(c.cara[2]), 150 * u), 320 * u)   # el ancho de la cara: la medida de las piezas
    lluvia = max(0.6, c.dur - momento - 0.55)
    rng = np.random.default_rng(2010)
    n_var = len([s for s in str(op.get('iniciales') or '').split('|') if s.strip()][:12]) + 3
    piezas = []
    # las de detrás: la profundidad (0 = pegada a la pared, 1 = junto a la persona) manda en el tamaño, la velocidad,
    # la luz y el desenfoque
    total = na + nb
    hondos = (np.arange(total) + rng.uniform(0, 1, total)) / max(1, total)
    rng.shuffle(hondos)
    tipos = ['avatar'] * na + ['boton'] * nb
    orden = rng.permutation(total)
    for j, i in enumerate(orden):
        d = float(hondos[j])
        tipo = tipos[i]
        if tipo == 'avatar':
            largo = cara_w * (0.36 + 0.42 * d) * rng.uniform(0.92, 1.08)
        else:
            largo = cara_w * (0.62 + 0.42 * d) * rng.uniform(0.92, 1.08)
        vy = (480 + 400 * d) * u * rng.uniform(0.9, 1.1)
        x0 = (((j * 0.618034) % 1.0) * 1.1 - 0.05 + rng.uniform(-0.03, 0.03)) * c.W
        llega = -ANTES + (lluvia + ANTES) * ((j + rng.uniform(0, 0.9)) / max(1, total)) ** 1.25
        sigma = 1.8 * u * (1 - d) ** 1.6
        o = _nueva(rng, tipo, largo, vy, x0, llega, sigma, 0.8 + 0.2 * d, variante=int(rng.integers(0, n_var)))
        o['hondo'] = d
        piezas.append(o)
    piezas.sort(key=lambda o: o['L'])
    # la pila: abajo a los lados, por filas (la de abajo primero), cada una acostada y algo girada
    pila = []
    if npila:
        tam = cara_w * 0.52
        base = min(c.H - 0.6 * tam, 1560 * u)
        filas = [(0, [0.0, 0.92, 1.84]), (1, [0.46, 1.38]), (2, [0.92])]
        sitios = [(fila, dx) for fila, xs in filas for dx in xs][:npila]
        for lado in (-1, 1):
            for k, (fila, dx) in enumerate(sitios):
                borde_x = MARGEN * u + 0.5 * tam if lado < 0 else c.W - MARGEN * u - 0.5 * tam
                xl = borde_x - lado * dx * tam * 0.92
                yl = base - fila * tam * 0.62 + rng.uniform(-4, 4) * u
                # se posan una detrás de otra, la de abajo primero, repartidas en la primera parte del efecto
                tl = 0.35 + (lluvia - 0.9) * ((k + (0.5 if lado > 0 else 0.0)) / max(1, len(sitios)))
                vy = rng.uniform(700, 820) * u
                o = _nueva(rng, 'avatar', tam * rng.uniform(0.94, 1.06), vy, xl, 0.0, 0.0, 1.0,
                           variante=int(rng.integers(0, n_var)))
                o['llega'] = tl - (yl + 0.75 * o['L'] * 1.3) / vy
                o['pila'] = (xl, yl, tl, (math.radians(rng.uniform(34, 52)), math.radians(rng.uniform(-18, 18)),
                                          math.radians(rng.uniform(-22, 22))))
                o['hondo'] = 1.0
                pila.append(o)
        pila.sort(key=lambda o: o['pila'][2])
    # las de delante: grandes, rápidas y desenfocadas, por los lados (un avatar y un botón, y así)
    frente = []
    cx = float(c.cara[0])
    primero = -1 if cx > c.W / 2 else 1
    for j in range(nd):
        tipo = 'avatar' if j % 2 == 0 else 'boton'
        largo = cara_w * (rng.uniform(1.0, 1.2) if tipo == 'avatar' else rng.uniform(1.4, 1.55))
        lado = primero * (1 if j % 2 == 0 else -1)
        borde = 0.13 if tipo == 'avatar' else 0.24          # los botones son anchos: más hacia dentro, sin salirse
        x0 = (borde + rng.uniform(-0.02, 0.03)) * c.W if lado < 0 else (1 - borde + rng.uniform(-0.03, 0.02)) * c.W
        llega = lluvia * (0.12 + 0.75 * (j + rng.uniform(0.1, 0.5)) / max(1, nd))
        vy = rng.uniform(1000, 1200) * u
        o = _nueva(rng, tipo, largo, vy, x0, llega, rng.uniform(4.6, 5.6) * u, 1.02, delante=True,
                   variante=int(rng.integers(0, n_var)))
        o['amp'] *= 0.5
        o['deriva'] = -lado * abs(o['deriva']) * 0.4
        frente.append(o)
    todas = piezas + pila + frente
    mayor_av = max([o['L'] for o in todas if o['tipo'] == 'avatar'] or [cara_w])
    mayor_bo = max([o['L'] for o in todas if o['tipo'] == 'boton'] or [cara_w])
    e = {'piezas': piezas, 'pila': pila, 'frente': frente, 'momento': momento,
         'canto_aro': _mezcla(amarillo, (0, 0, 0), 0.42),
         'tex': _texturas(c, op, min(mayor_av * 1.05, 600 * u), min(mayor_bo * 1.05, 700 * u))}
    e['cifra'] = _preparar_cifra(c)
    return e


def dibujar(c):
    if 'seguidores' not in c.estado:
        c.estado['seguidores'] = _preparar(c)
    e = c.estado['seguidores']
    u = c.u
    tau = c.t - e['momento']
    if tau < 0:
        return
    fade = B.tramo(tau, 0, 0.3) * B.suave(B.tramo(c.queda, 0, SALE))
    if fade <= 0.002:
        return
    B.oscurecer(c, OSCURO * fade)

    H, W = c.H, c.W
    if 'lienzo' not in e or e['lienzo'].shape[:2] != (H, W):
        e['lienzo'] = np.zeros((H, W, 4), np.float32)
        e['sombra'] = np.zeros((H, W), np.float32)
    lienzo, sombra = e['lienzo'], e['sombra']
    lienzo.fill(0)
    sombra.fill(0)
    caja = None
    sdx, sdy = int(round(10 * u)), int(round(22 * u))
    for o in e['piezas'] + e['pila']:
        r = _pintar_pieza(o, tau, e, c)
        if r is None:
            continue
        capa, x0, y0 = r
        hecho = _sobre(lienzo, capa, x0, y0)
        if hecho is None:
            continue
        X0, Y0, X1, Y1 = hecho
        caja = hecho if caja is None else (min(caja[0], X0), min(caja[1], Y0), max(caja[2], X1), max(caja[3], Y1))
        h, w = capa.shape[:2]
        sx0, sy0 = x0 + sdx, y0 + sdy
        A0, B0, A1, B1 = max(0, sx0), max(0, sy0), min(W, sx0 + w), min(H, sy0 + h)
        if A1 > A0 and B1 > B0:
            s = sombra[B0:B1, A0:A1]
            np.maximum(s, capa[B0 - sy0:B1 - sy0, A0 - sx0:A1 - sx0, 3] * np.float32(0.55 + 0.45 * o['hondo']), out=s)
    if caja is not None:
        _detras(c, lienzo, sombra, caja, fade, sdx, sdy)

    # las de delante: encima de todo, sin pisar la cara
    if e['frente']:
        cx, cy, ac = (float(v) for v in c.cara)
        corona, barbilla, h_izq, h_der = _cabeza(c)
        cara = (min(h_izq, cx - 0.7 * ac) - 24 * u, corona - 30 * u, max(h_der, cx + 0.7 * ac) + 24 * u, barbilla + 20 * u)
        for o in sorted(e['frente'], key=lambda o: o['L']):
            r = _pintar_pieza(o, tau, e, c, cara=cara)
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

    _pintar_cifra(c, e, tau)
