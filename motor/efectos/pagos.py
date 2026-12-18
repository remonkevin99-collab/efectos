"""pagos: avisos de pago del iPhone que caen encima de tu cabeza, uno tras otro, y se apilan como en el teléfono: el nuevo
entra arriba con un botecito y empuja a los demás hacia abajo; el más viejo acaba detrás de tu gorra y se apaga. Uno grande
y desenfocado cae por delante, por debajo de la barbilla. Para cuando hablas de vender, de cobrar o de tus ingresos.

Cómo se ve:
  - cada aviso es el del iPhone en modo oscuro, de cristal: lo que tiene detrás (la pared, nunca la persona) se ve borroso
    y oscurecido a través de él, con su brillo arriba y su filo. Lleva el icono de la app (de fábrica, el de Stripe), su
    nombre, «ahora», el título («Pago recibido») y el texto con el importe en negrita;
  - en 3D: van un poco inclinados hacia atrás, con su canto (el grosor, más oscuro) y su sombra en la pared; al entrar
    bajan girando hasta quedarse en su sitio;
  - todos van por DETRÁS de la persona: encima de la cabeza no cambia nada, y el que baja hasta la gorra queda tapado por
    ella. Así nunca hay nada encima de la cara;
  - los dos de arriba caben entre la cabecera de Instagram (y 236) y la cabeza: el tamaño se ajusta a ese hueco;
  - al final, todo se va con un fundido.

El icono: `icono=<imagen>`; si no se da, busca el de la app (`stripe.png`, o el de `app`: `paypal.png`…) en `logos=<carpeta>`,
en la carpeta `logos` del motor o en `recursos/logos-apps/` de la carpeta desde la que se corre. Si no lo encuentra, uno
morado con la inicial de la app (la «S» de Stripe).

    .venv/bin/python efectos.py pagos tu_video.mp4 --desde 1 --hasta 4.3 --op "pagos=$49,00|$97,00|$49,00|$199,00"
"""
import math
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw

import base as B

NOMBRE = 'pagos'
DESCRIPCION = ('Avisos de pago del iPhone (de Stripe) caen encima de tu cabeza uno tras otro y se apilan; el más viejo se '
               'queda detrás de tu gorra y uno grande pasa por delante, desenfocado')
OPCIONES = {
    'pagos': '$49,00|$97,00|$49,00|$199,00',   # los importes, uno por aviso y en el orden en que llegan (de 1 a 8)
    'titulo': 'Pago recibido',                  # el título de cada aviso (o uno por aviso, separados por «|»)
    'texto': 'Nuevo pago de {pago}',            # el texto; {pago} es el importe (va en negrita)
    'app': 'Stripe',                            # el nombre de la app, arriba a la izquierda
    'cuando': 'ahora',                          # arriba a la derecha (o uno por aviso: «hace 2 min|hace 1 min|ahora»)
    'icono': '',                                # la imagen del icono; vacío: el de la app (de fábrica, Stripe)
    'logos': '',                                # la carpeta donde buscar el icono de la app (stripe.png…)
    'intervalo': '0.62',                        # segundos entre un aviso y el siguiente
    'delante': 'si',                            # uno grande y desenfocado cae por delante, por debajo de la barbilla
    'momento': '0',                             # el segundo (desde que empieza el efecto) en que llega el primero
}
DURACION = 3.3

# ── Las medidas (a 1080 × 1920) ─────────────────────────────────────────────────────────────────────────────────────
FOCAL = 1700.0
TECHO = 236.0               # la cabecera de Instagram
ALTO_MAX = 142.0            # el alto de un aviso (si cabe)
PROP = 0.158                # alto ÷ ancho de un aviso (como el del iPhone)
HUECO = 12.0                # entre aviso y aviso
INCLINA = -9.0              # grados: un poco hacia atrás (la parte de arriba, más lejos)
OSCURO = 0.14
SOMBRA = 0.36
SALE = 0.35
TINTE = np.array([30, 30, 36], np.float32) / 255     # el cristal oscuro
CANTO = np.array([34, 34, 40], np.float32) / 255     # el grosor: gris muy oscuro (se ve contra la pared)


def _num(v, defecto):
    try:
        return float(str(v).strip().replace(',', '.'))
    except (TypeError, ValueError):
        return float(defecto)


def _lista(v, n):
    partes = [s.strip() for s in str(v or '').split('|')]
    partes = [p for p in partes if p] or ['']
    return [partes[i % len(partes)] for i in range(n)]


# ── Dónde está la cabeza (como en `dinero`) ─────────────────────────────────────────────────────────────────────────
def _cabeza(c):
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
    c.estado['_cabeza'] = (corona, barbilla)
    return c.estado['_cabeza']


# ── El aviso, dibujado ──────────────────────────────────────────────────────────────────────────────────────────────
def _buscar_icono(op):
    ruta = str(op.get('icono') or '').strip()
    if ruta and os.path.isfile(ruta):
        return Image.open(ruta).convert('RGBA')
    sitios = []
    if str(op.get('logos') or '').strip():
        sitios.append(str(op.get('logos')).strip())
    sitios += [os.path.join(B.RAIZ, 'logos'), os.path.join(os.path.dirname(os.path.dirname(B.RAIZ)), 'recursos',
                                                             'logos-apps'),
               os.path.join(os.getcwd(), 'recursos', 'logos-apps')]
    app = str(op.get('app') or 'Stripe')
    clave = ''.join(ch for ch in app.lower() if ch.isalnum())
    for s in sitios:
        for nombre in (f'{clave}.png', f'{clave}.jpg', f'{clave}.webp'):
            p = os.path.join(s, nombre)
            if os.path.isfile(p):
                return Image.open(p).convert('RGBA')
    letra = next((ch.upper() for ch in app if ch.isalnum()), 'S')
    im = Image.new('RGBA', (512, 512), (99, 91, 255, 255))           # uno de repuesto: morado con la inicial de la app
    ImageDraw.Draw(im).text((256, 262), letra, font=B.fuente('extrabold', 320), fill=(255, 255, 255, 255), anchor='mm')
    return im


def _forma(w, h, r, k=3):
    m = Image.new('L', (w * k, h * k), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * k - 1, h * k - 1], radius=r * k, fill=255)
    return cv2.resize(np.asarray(m, np.float32) / 255.0, (w, h), interpolation=cv2.INTER_AREA)


def _contenido(w, h, icono, app, cuando, titulo, texto, pago):
    """Lo de dentro del aviso (sin el cristal): el icono, la app, la hora, el título y el texto, el brillo de arriba y el
    filo. Premultiplicado, h × w."""
    k = 3
    W, H = w * k, h * k
    e = h / 142.0 * k
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # el brillo de arriba (un degradado suave, en numpy) y el filo
    t = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    brillo = np.clip(1 - t / 0.48, 0, 1) * 0.10
    capa = np.zeros((H, W, 4), np.float32)
    capa[..., :3] = 1.0
    capa[..., 3] = np.broadcast_to(brillo, (H, W))
    forma = np.asarray(Image.fromarray((_forma(W, H, 40 * e, 1) * 255).astype(np.uint8)), np.float32) / 255
    er = cv2.erode(forma, np.ones((int(3 * e / k * 2) | 1, int(3 * e / k * 2) | 1), np.uint8))
    filo = np.clip(forma - er, 0, 1) * (0.10 + 0.14 * (1 - t))
    capa[..., 3] = np.maximum(capa[..., 3], filo) * forma
    base = Image.fromarray((np.dstack([capa[..., :3], capa[..., 3:]]) * 255).astype(np.uint8), 'RGBA')
    im = Image.alpha_composite(im, base)
    d = ImageDraw.Draw(im)
    # el icono, con sus esquinas redondas y una sombrita
    s_ic = int(round(84 * e))
    x_ic, y_ic = int(round(26 * e)), int((H - s_ic) / 2)
    ic = icono.resize((s_ic, s_ic), Image.LANCZOS)
    mascara = Image.new('L', (s_ic, s_ic), 0)
    ImageDraw.Draw(mascara).rounded_rectangle([0, 0, s_ic - 1, s_ic - 1], radius=int(0.225 * s_ic), fill=255)
    ic.putalpha(Image.fromarray(np.minimum(np.asarray(ic.split()[3]), np.asarray(mascara))))
    sombra = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sombra).rounded_rectangle([x_ic, y_ic + 3 * e, x_ic + s_ic, y_ic + s_ic + 3 * e],
                                             radius=int(0.225 * s_ic), fill=(0, 0, 0, 90))
    from PIL import ImageFilter
    im = Image.alpha_composite(im, sombra.filter(ImageFilter.GaussianBlur(4 * e)))
    im.alpha_composite(ic, (x_ic, y_ic))
    d = ImageDraw.Draw(im)
    x_txt = 130 * e
    derecha = W - 30 * e
    f_app = B.fuente('medium', 25 * e)
    d.text((x_txt, 22 * e), app, font=f_app, fill=(169, 169, 178, 255), anchor='lt')
    d.text((derecha, 22 * e), cuando, font=f_app, fill=(169, 169, 178, 255), anchor='rt')
    f_tit = B.fuente('bold', 31 * e)
    d.text((x_txt, 53 * e), titulo, font=f_tit, fill=(255, 255, 255, 255), anchor='lt')
    # el texto, con el importe en negrita
    f_txt, f_neg = B.fuente('medium', 27 * e), B.fuente('bold', 27 * e)
    x = x_txt
    trozos = texto.split('{pago}')
    for i, tr in enumerate(trozos):
        if tr:
            d.text((x, 93 * e), tr, font=f_txt, fill=(214, 214, 220, 255), anchor='lt')
            x += f_txt.getlength(tr)
        if i < len(trozos) - 1:
            d.text((x, 93 * e), pago, font=f_neg, fill=(255, 255, 255, 255), anchor='lt')
            x += f_neg.getlength(pago)
    a = np.asarray(im, np.float32) / 255.0
    a[..., :3] *= a[..., 3:4]
    return cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)


# ── Cómo se mueve cada aviso ────────────────────────────────────────────────────────────────────────────────────────
def _rot(a, g):
    ca, sa, cg, sg = math.cos(a), math.sin(a), math.cos(g), math.sin(g)
    Rx = np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]])
    Rz = np.array([[cg, -sg, 0], [sg, cg, 0], [0, 0, 1]])
    return Rz @ Rx


def _estado_aviso(e, i, tau):
    """(dónde está: el centro y, la escala, el giro hacia atrás, el giro en el plano, la opacidad, el desenfoque) del aviso
    `i`, o None si aún no ha llegado o ya se fue. El nuevo entra arriba y empuja a los demás un puesto hacia abajo."""
    t0 = e['llegadas'][i]
    if tau < t0:
        return None
    p = B.tramo(tau, t0, t0 + 0.55)
    puesto = sum(B.sale(B.tramo(tau, tj, tj + 0.45)) for tj in e['llegadas'][i + 1:])
    paso = e['h'] + e['hueco']
    y = e['y0'] + puesto * paso - (1 - B.rebote(p, 1.2)) * 1.05 * paso
    escala = (0.9 + 0.1 * B.sale(p)) * (1 - 0.06 * B.tramo(puesto, 2.0, 3.0))
    rx = math.radians(INCLINA + (1 - B.sale(min(1.0, p * 1.4))) * -48)
    rz = math.radians(e['ladeo'][i] * (1 - B.sale(p)))
    alfa = B.tramo(tau, t0, t0 + 0.16) * (1 - B.suave(B.tramo(puesto, 2.05, 2.9)))
    sigma = 2.2 * B.tramo(puesto, 2.0, 3.0)
    if alfa <= 0.003:
        return None
    return y, escala, rx, rz, alfa, sigma


def _fondo_sin_persona(c, X0, Y0, X1, Y1):
    """Lo que hay detrás del cristal, sin la persona: la pared borrosa (para que su cabeza no manche el vidrio)."""
    u = c.u
    aire = int(40 * u)
    a0, b0, a1, b1 = max(0, X0 - aire), max(0, Y0 - aire), min(c.W, X1 + aire), min(c.H, Y1 + aire)
    img = c.img[b0:b1, a0:a1]
    fuera = (1.0 - c.mascara[b0:b1, a0:a1])[..., None]
    f = 4
    pw, ph = max(1, (a1 - a0) // f), max(1, (b1 - b0) // f)
    pi = cv2.resize(img * fuera, (pw, ph), interpolation=cv2.INTER_AREA)
    pm = cv2.resize(fuera, (pw, ph), interpolation=cv2.INTER_AREA)
    if pm.ndim == 2:
        pm = pm[..., None]
    s = 7 * u
    pi = cv2.GaussianBlur(pi, (0, 0), s)
    pm = cv2.GaussianBlur(pm, (0, 0), s)
    if pm.ndim == 2:
        pm = pm[..., None]
    borroso = pi / np.maximum(pm, 1e-3)
    borroso = cv2.resize(borroso, (a1 - a0, b1 - b0), interpolation=cv2.INTER_LINEAR)
    return borroso[Y0 - b0:Y1 - b0, X0 - a0:X1 - a0]


def _pintar_aviso(c, e, tex, cx, cy, escala, rx, rz, sigma):
    """El aviso en su capa premultiplicada (capa, x0, y0): el canto, el cristal y lo de dentro. None si no se ve."""
    u = c.u
    w, h = e['w'] * escala, e['h'] * escala
    hondo = 10 * u
    R = _rot(rx, rz)
    f = FOCAL * u

    def esquinas(z):
        pts = []
        for xl, yl in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
            P = R @ np.array([xl, yl, z])
            k = f / (f + P[2])
            pts.append((cx + P[0] * k, cy + P[1] * k))
        return np.array(pts, np.float32)

    cara = esquinas(0.0)
    atras = esquinas(hondo)
    todas = np.concatenate([cara, atras])
    aire = int(math.ceil(3 * sigma + 4))
    X0, Y0 = int(math.floor(todas[:, 0].min())) - aire, int(math.floor(todas[:, 1].min())) - aire
    X1, Y1 = int(math.ceil(todas[:, 0].max())) + aire, int(math.ceil(todas[:, 1].max())) + aire
    X0c, Y0c, X1c, Y1c = max(0, X0), max(0, Y0), min(c.W, X1), min(c.H, Y1)
    if X1c <= X0c or Y1c <= Y0c:
        return None
    cw, ch = X1 - X0, Y1 - Y0
    th, tw = e['forma'].shape[:2]
    origen = np.float32([[0, 0], [tw - 1, 0], [tw - 1, th - 1], [0, th - 1]])

    def plasmar(t, pts):
        M = cv2.getPerspectiveTransform(origen, pts - np.float32([X0, Y0]))
        return cv2.warpPerspective(t, M, (cw, ch), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                                   borderValue=0)

    capa = np.zeros((ch, cw, 4), np.float32)
    n = max(3, int(math.ceil(hondo)))
    for i in range(n):
        z = hondo * (1 - i / n)
        al = plasmar(e['forma'], esquinas(z))
        tono = CANTO * np.float32(0.45 + 0.55 * (i + 1) / n)
        capa *= (1.0 - al[..., None])
        capa[..., :3] += al[..., None] * tono
        capa[..., 3] += al
    # el cristal: la pared borrosa y oscurecida, solo donde está el aviso
    M = plasmar(e['forma'], cara)
    fondo = np.zeros((ch, cw, 3), np.float32)
    fondo[Y0c - Y0:Y1c - Y0, X0c - X0:X1c - X0] = _fondo_sin_persona(c, X0c, Y0c, X1c, Y1c)
    cristal = fondo * np.float32(0.30) + TINTE * np.float32(0.70)
    capa *= (1.0 - M[..., None])
    capa[..., :3] += cristal * M[..., None]
    capa[..., 3] += M
    dentro = plasmar(tex, cara)
    capa = dentro + capa * (1.0 - dentro[..., 3:4])
    if sigma > 0.35:
        capa = cv2.GaussianBlur(capa, (0, 0), sigma)
    return capa, X0, Y0


def _sobre(lienzo, capa, x0, y0, alfa=1.0):
    H, W = lienzo.shape[:2]
    h, w = capa.shape[:2]
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if X1 <= X0 or Y1 <= Y0:
        return None
    trozo = capa[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] * np.float32(alfa)
    zona = lienzo[Y0:Y1, X0:X1]
    zona *= (1.0 - trozo[..., 3:4])
    zona += trozo
    return X0, Y0, X1, Y1


def _detras(c, lienzo, sombra, caja, fade, sdx, sdy):
    """El lienzo detrás de la persona, con su sombra en la pared y el borde de la persona con su color de verdad donde
    algo pasa por detrás (como en `dinero`)."""
    u, W, H = c.u, c.W, c.H
    X0, Y0, X1, Y1 = caja
    X1, Y1 = min(W, X1 + sdx + int(30 * u)), min(H, Y1 + sdy + int(30 * u))
    zona = c.img[Y0:Y1, X0:X1]
    m = c.mascara[Y0:Y1, X0:X1]
    fuera = (1.0 - m)[..., None]
    sm = cv2.GaussianBlur(sombra[Y0:Y1, X0:X1], (0, 0), 12 * u)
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


# ── Preparar y pintar ───────────────────────────────────────────────────────────────────────────────────────────────
def _preparar(c):
    u, op = c.u, c.op
    pagos = [p.strip() for p in str(op.get('pagos') or '').split('|') if p.strip()][:8] or ['$49,00']
    n = len(pagos)
    titulos = _lista(op.get('titulo'), n)
    cuandos = _lista(op.get('cuando'), n)
    texto = str(op.get('texto') or '{pago}')
    if '{pago}' not in texto:
        texto = texto + ' {pago}'
    app = str(op.get('app') or 'Stripe')
    momento = max(0.0, _num(op.get('momento'), 0.0))
    intervalo = max(0.25, _num(op.get('intervalo'), 0.62))
    corona, barbilla = _cabeza(c)
    hueco = HUECO * u
    # los dos de arriba caben entre la cabecera y la cabeza
    libre = corona - 14 * u - TECHO * u
    h = max(70 * u, min(ALTO_MAX * u, (libre - hueco) / 2))
    w = min(900 * u, h / PROP)
    h = w * PROP
    wi, hi = int(round(w)), int(round(h))
    icono = _buscar_icono(op)
    texs = [_contenido(wi, hi, icono, app, cuandos[i], titulos[i], texto, pagos[i]) for i in range(n)]
    rng = np.random.default_rng(49)
    e = {'w': wi, 'h': hi, 'hueco': hueco, 'y0': TECHO * u + 2 * u + h / 2, 'texs': texs,
         'forma': _forma(wi, hi, 40 * hi / 142.0),
         'llegadas': [0.12 + i * intervalo for i in range(n)],
         'ladeo': [float(rng.uniform(2.5, 4.0)) * (1 if i % 2 == 0 else -1) for i in range(n)],
         'momento': momento, 'barbilla': barbilla, 'corona': corona}
    # el de delante: grande, desenfocado, cae por debajo de la barbilla (nunca pasa por la cara)
    delante = str(op.get('delante') or 'si').strip().lower() not in ('no', '0', 'false', 'nada')
    if delante and n:
        wf = min(960 * u, w * 1.02)
        hf = wf * PROP
        e['frente'] = {'w': int(round(wf)), 'h': int(round(hf)),
                       'tex': _contenido(int(round(wf)), int(round(hf)), icono, app, cuandos[-1], titulos[-1], texto,
                                         pagos[(n // 2) % n]),
                       'forma': _forma(int(round(wf)), int(round(hf)), 40 * hf / 142.0),
                       't0': 0.12 + 1.5 * intervalo, 'dura': 1.05,
                       'y_ini': max(barbilla + 70 * u + hf / 2, 1080 * u), 'y_fin': c.H + hf}
    return e


def dibujar(c):
    if 'pagos' not in c.estado:
        c.estado['pagos'] = _preparar(c)
    e = c.estado['pagos']
    u = c.u
    tau = c.t - e['momento']
    if tau < 0:
        return
    fade = B.tramo(tau, 0, 0.25) * B.suave(B.tramo(c.queda, 0, SALE))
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
    sdx, sdy = int(round(8 * u)), int(round(18 * u))
    # del más viejo (más abajo) al más nuevo (encima)
    for i in range(len(e['texs'])):
        st = _estado_aviso(e, i, tau)
        if st is None:
            continue
        y, escala, rx, rz, alfa, sigma = st
        r = _pintar_aviso(c, e, e['texs'][i], W / 2, y, escala, rx, rz, sigma)
        if r is None:
            continue
        capa, x0, y0 = r
        hecho = _sobre(lienzo, capa, x0, y0, alfa)
        if hecho is None:
            continue
        X0, Y0, X1, Y1 = hecho
        caja = hecho if caja is None else (min(caja[0], X0), min(caja[1], Y0), max(caja[2], X1), max(caja[3], Y1))
        h, w = capa.shape[:2]
        sx0, sy0 = x0 + sdx, y0 + sdy
        A0, B0, A1, B1 = max(0, sx0), max(0, sy0), min(W, sx0 + w), min(H, sy0 + h)
        if A1 > A0 and B1 > B0:
            s = sombra[B0:B1, A0:A1]
            np.maximum(s, capa[B0 - sy0:B1 - sy0, A0 - sx0:A1 - sx0, 3] * np.float32(alfa), out=s)
    if caja is not None:
        _detras(c, lienzo, sombra, caja, fade, sdx, sdy)

    # el de delante: cae por debajo de la barbilla, grande y desenfocado
    fr = e.get('frente')
    if fr:
        s = (tau - fr['t0']) / fr['dura']
        if 0 <= s <= 1:
            y = fr['y_ini'] + (fr['y_fin'] - fr['y_ini']) * (s ** 1.35)
            alfa = B.tramo(s, 0, 0.12) * fade
            sub = {'w': fr['w'], 'h': fr['h'], 'forma': fr['forma']}
            r = _pintar_aviso(c, sub, fr['tex'], W / 2 + 20 * u, y, 1.0, math.radians(14 - 10 * s),
                              math.radians(-4 + 2 * s), 5.0 * u)
            if r is not None:
                capa, x0, y0 = r
                h, w = capa.shape[:2]
                X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
                if X1 > X0 and Y1 > Y0:
                    trozo = capa[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] * np.float32(alfa)
                    zona = c.img[Y0:Y1, X0:X1]
                    zona *= (1.0 - trozo[..., 3:4])
                    zona += trozo[..., :3]
