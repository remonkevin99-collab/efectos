"""palabras-que-vuelan: palabras gigantes que salen de detrás de la persona, pequeñas, y vuelan hacia la cámara pasando rozando por los lados, cada vez más grandes, hasta salirse del cuadro
(de la galería que Kevin aprobó; el efecto de «viaje» de las palabras).

Cada palabra nace tras la cabeza (oculta por la persona), crece y se separa hacia su lado siguiendo un camino curvo; a mitad de vuelo pasa por delante de la persona y se desvanece al llegar a los
bordes. Las palabras se separan con «|» (`palabras="MÁS|RÁPIDO|MÁS|BARATO"`) y los colores se reparten en orden (`colores="#FFFFFF|#FFE14A"`). Entran una cada 0,45 s.

    python efectos.py palabras-que-vuelan mi-video.mp4 --desde 1 --hasta 6 --op palabras="MÁS|RÁPIDO|MÁS|SIMPLE"

Con `salida="lados"` (Kevin, 17 dic 2026: *"me gusta que la palabra no salga de mi cara. Quiero que salga de atrás de mí… nunca
que pase por mi cara"*; y al ver la primera prueba, en la que todas subían: *"la idea es que vuelen hacia la pantalla, hacia el
frente, pero algunas hacia arriba también… No todas. La mayoría deben ser de los lados hacia adelante, como en la versión que
teníamos"*): la mayoría nacen escondidas detrás de la cabeza y vuelan hacia los lados y hacia la cámara, como las de siempre pero
sin ninguna hacia abajo; y alguna sube por encima de la gorra. **La cara no la tapan nunca**: mientras una palabra toca la cabeza
va detrás de la persona (su silueta la tapa); solo cuando ya la ha dejado atrás pasa por delante, y desde ahí no crece tanto como
para volver a taparla. Las que suben van siempre detrás.

    python efectos.py palabras-que-vuelan mi-video.mp4 --op salida=lados --op palabras="MÁS|VISTAS|MÁS|SEGUIDORES"
"""
import math

import numpy as np

import base as B

NOMBRE = 'palabras-que-vuelan'
DESCRIPCION = 'Palabras gigantes que salen de detrás de la persona y vuelan hacia la cámara por los lados'
OPCIONES = {'palabras': 'MÁS|RÁPIDO|MÁS|BARATO|MÁS|SIMPLE', 'colores': '#FFFFFF|#FFE14A', 'detras': 'si',
            'salida': 'cabeza'}     # cabeza: de detrás de la cabeza hacia los lados (la de siempre); lados: de detrás de la
                                    # persona, por los lados y por encima, sin pasar nunca por la cara
DURACION = 5.0

TAM = 96            # tamaño de la letra de partida, a 1080 de ancho
VUELO = 1.35        # lo que dura cada palabra
ANGULOS = (205, 335, 160, 20, 250, 290, 185, 355)
SALE = 0.3
# salida=lados: por orden, adónde va cada palabra: hacia un lado y hacia la cámara (con su ángulo: 180, a la izquierda; 0, a la
# derecha; casi horizontales y nunca hacia abajo, por el pecho y la cara) o hacia arriba, por encima de la gorra. De cada 8, 6 a
# los lados y 2 arriba: la mayoría, a los lados
SITIOS = (('lado', 172), ('lado', 8), ('arriba', 96), ('lado', 160), ('lado', 20), ('lado', 182), ('lado', 358), ('arriba', 84))


def _cabeza(c):
    """(coronilla, barbilla, izquierda, derecha): la cabeza medida sobre la SILUETA y no sobre la cara (en algunas tomas la cara
    sale grande o corrida y la fórmula de la cara se pasaba: tapaba medio pecho). La coronilla es la primera fila con persona
    junto a la cara; la barbilla, un poco por encima de donde la silueta se ensancha (los hombros); los lados, lo más ancho de
    la persona entre las dos. Se mide una vez por efecto. (Va aquí dentro para que el efecto no dependa de otro archivo.)"""
    if '_cabeza' in c.estado:
        return c.estado['_cabeza']
    cx, cy, ac = (float(v) for v in c.cara)
    m = c.mascara > 0.5
    x0, x1 = int(max(0, cx - 1.2 * ac)), int(min(c.W, cx + 1.2 * ac))
    filas = np.where(m[:, x0:x1].mean(1) > 0.15)[0] if x1 - x0 > 4 else []
    corona = float(filas[0]) if len(filas) else cy - 1.25 * ac
    por_cara = cy + 1.05 * ac
    ancho = np.convolve(m.sum(1).astype(np.float32), np.ones(9, np.float32) / 9, mode='same')
    a, b = int(corona + 0.25 * ac), int(min(c.H - 2, corona + 0.9 * ac))
    barbilla = min(por_cara, corona + 1.5 * ac)
    if b > a + 4:
        cabeza_w = float(ancho[a:b].max())
        hombros = np.where(ancho[int(corona + 0.5 * ac):] > 1.7 * cabeza_w)[0]
        if len(hombros):
            y = corona + 0.5 * ac + float(hombros[0])
            barbilla = min(barbilla, y - 0.10 * (y - corona))
    # los lados de la cabeza: las columnas con persona en la mayoría de las filas de la cabeza, cerca de la cara
    f0, f1 = int(corona), int(max(corona + 4, barbilla))
    c0, c1 = int(max(0, cx - 1.6 * ac)), int(min(c.W, cx + 1.6 * ac))
    col = m[f0:f1, c0:c1].mean(0) if c1 > c0 else np.zeros(1)
    cols = np.where(col > 0.35)[0]
    izq, der = (c0 + float(cols[0]), c0 + float(cols[-1])) if len(cols) else (cx - 0.6 * ac, cx + 0.6 * ac)
    c.estado['_cabeza'] = (corona, barbilla, izq, der)
    return c.estado['_cabeza']


def _preparar_lados(c, palabras, colores):
    """salida=lados: las de los lados nacen detrás de la cabeza y vuelan hacia fuera y hacia la cámara; las de arriba, detrás de
    la gorra y suben. Cada una guarda su camino y, las de los lados, el momento en que dejan atrás la cabeza (`z_libre`)."""
    u, W = c.u, c.W
    cor, bar, h_izq, h_der = _cabeza(c)
    alto = max(40 * u, bar - cor)
    hx = (h_izq + h_der) / 2
    ancho_c = h_der - h_izq
    # la cabeza con aire: lo que una palabra por delante no puede tocar nunca
    cara = (h_izq - 0.03 * W, cor - 0.06 * alto, h_der + 0.03 * W, bar + 0.12 * alto)
    techo = 250 * u
    items = []
    for i, p in enumerate(palabras):
        tipo, ang = SITIOS[i % len(SITIOS)]
        col = B.color(colores[i % len(colores)])
        capa = B.texto(p, TAM * u, 'extrabold', relleno=col, sombra=max(2, round(8 * u)), color_sombra=(0, 0, 0, 170))
        cw, ch = capa.size
        a = math.radians(ang)
        it = {'capa': capa, 'tipo': tipo, 'giro': (-1) ** i * (6 + 3 * (i % 3))}
        if tipo == 'arriba':                   # detrás de la gorra: sube recta por encima de la cabeza y se va por arriba
            signo = 1 if math.cos(a) >= 0 else -1
            it.update(o=(hx + signo * 0.1 * ancho_c, cor + 0.3 * alto), fin=(hx + signo * 0.06 * W, techo - 60 * u),
                      tope=min(2.0, 0.9 * W / cw))
        else:                                  # detrás de la cabeza, hacia su lado y hacia la cámara
            signo = 1 if math.cos(a) >= 0 else -1
            # nace detrás del borde de la cabeza (no del centro): asoma antes y se lee más rato antes de irse por el lado
            it.update(o=(hx + signo * 0.32 * ancho_c, cor + 0.45 * alto), dx=math.cos(a), dy=-math.sin(a), signo=signo)
            it['z_libre'] = 1.0
            for k in range(1, 101):            # cuándo deja la cabeza atrás, a su tamaño de vuelo
                z = k / 100
                x, y, esc = _vuelo_lado(it, z, u)
                if (x + 0.5 * cw * esc <= cara[0]) if signo < 0 else (x - 0.5 * cw * esc >= cara[2]):
                    it['z_libre'] = z
                    break
        items.append(it)
    return {'items': items, 'lados': True, 'cara': cara}


def _vuelo_lado(it, z, u):
    """Dónde va (x, y) y a qué escala una palabra de los lados en el momento z (de 0 a 1): como las de siempre (crece hacia la
    cámara y se aleja de la cabeza), pero subiendo un poco al volar en vez de bajar."""
    dist = (860 * u) * z ** 1.45
    x = it['o'][0] + it['dx'] * dist
    y = it['o'][1] + it['dy'] * dist * 0.75 - 0.1 * dist * z
    return x, y, 0.16 + 2.7 * z ** 2.3


def _preparar(c):
    u, op = c.u, c.op
    palabras = [p.strip().upper() for p in str(op.get('palabras') or '').split('|') if p.strip()][:8]
    colores = [k.strip() for k in str(op.get('colores') or '#FFFFFF').split('|') if k.strip()] or ['#FFFFFF']
    if str(op.get('salida') or 'cabeza').strip().lower() == 'lados':
        return _preparar_lados(c, palabras, colores)
    cor, bar, h_izq, h_der = _cabeza(c)
    cx, cy = (h_izq + h_der) / 2, cor + 0.45 * (bar - cor)
    items = []
    for i, p in enumerate(palabras):
        col = B.color(colores[i % len(colores)])
        capa = B.texto(p, TAM * u, 'extrabold', relleno=col, sombra=max(2, round(8 * u)), color_sombra=(0, 0, 0, 170))
        ang = math.radians(ANGULOS[i % len(ANGULOS)])
        items.append({'capa': capa, 'dx': math.cos(ang), 'dy': -math.sin(ang), 'giro': (-1) ** i * (6 + 3 * (i % 3))})
    return {'items': items, 'cx': cx, 'cy': cy}


def dibujar(c):
    if 'pqv' not in c.estado:
        c.estado['pqv'] = _preparar(c)
    e, u = c.estado['pqv'], c.u
    esc = min(1.0, c.dur / 5.0)
    sale = B.suave(B.tramo(c.queda, 0, SALE))
    detras = str(c.op.get('detras') or 'si').lower() != 'no'
    if e.get('lados'):
        cara = e['cara']
        for i, it in enumerate(e['items']):
            t0 = (0.2 + 0.45 * i) * esc
            z = B.tramo(c.t, t0, t0 + VUELO * esc)
            if z <= 0.001 or z >= 0.999:
                continue
            capa = it['capa']
            if it['tipo'] == 'arriba':          # sube por encima de la gorra, siempre detrás
                s = z ** 1.2
                x = it['o'][0] + (it['fin'][0] - it['o'][0]) * s
                y = it['o'][1] + (it['fin'][1] - it['o'][1]) * s
                alfa = B.tramo(z, 0, 0.08) * (1 - B.tramo(z, 0.74, 1.0)) * sale
                B.poner(c, capa, x, y, escala=0.2 + (it['tope'] - 0.2) * z ** 1.8, giro=0.0, alfa=alfa, detras=True)
                continue
            x, y, escala = _vuelo_lado(it, z, u)
            alfa = B.tramo(z, 0, 0.12) * (1 - B.tramo(z, 0.72, 1.0)) * sale
            giro = it['giro'] * z
            zl = it['z_libre']
            if z < zl:                          # todavía toca la cabeza: detrás de la persona
                B.poner(c, capa, x, y, escala=escala, giro=giro, alfa=alfa, detras=True)
                continue
            # ya la dejó atrás: por delante, sin crecer tanto como para volver a tocar la cabeza (con su aire)
            borde = (cara[0] - x) if it['signo'] < 0 else (x - cara[2])
            escala = min(escala, max(0.05, 2 * borde / capa.size[0]))
            k = B.tramo(z, zl, zl + 0.05)       # el cambio de detrás a delante, en un suspiro (sin salto)
            if k < 1:
                B.poner(c, capa, x, y, escala=escala, giro=giro, alfa=alfa * (1 - k), detras=True)
            B.poner(c, capa, x, y, escala=escala, giro=giro, alfa=alfa * k, detras=False)
        return
    for i, it in enumerate(e['items']):
        t0 = (0.2 + 0.45 * i) * esc
        z = B.tramo(c.t, t0, t0 + VUELO * esc)
        if z <= 0.001 or z >= 0.999:
            continue
        escala = 0.16 + 2.7 * z ** 2.3
        dist = (860 * u) * z ** 1.45
        # un camino un poco curvo: sube o baja a medida que se aleja
        x = e['cx'] + it['dx'] * dist
        y = e['cy'] + it['dy'] * dist * 0.75 + (0.18 * dist if it['dy'] >= 0 else -0.18 * dist) * z
        alfa = B.tramo(z, 0, 0.12) * (1 - B.tramo(z, 0.72, 1.0)) * sale
        B.poner(c, it['capa'], x, y, escala=escala, giro=it['giro'] * z, alfa=alfa, detras=detras and z < 0.42)
