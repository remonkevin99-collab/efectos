"""grafico: tus números en barras en 3D que suben a los lados de tu cabeza, DETRÁS de ti.

La pantalla no se divide: te quedas en tu cuarto, que baja la luz y toma un tono frío, y a los lados de tu cabeza suben
unas columnas en 3D, detrás de ti (si mueves la cabeza o la mano por encima, las tapas). Es una carrera: la grande sube
despacio y la pequeña llega enseguida, con un rebote; la destacada va en el naranja de Claude, ilumina la pared al llegar y
le salta la insignia. El título, arriba y centrado. Va bien en 2 segundos: a los 0,3 s ya crecen y a los 1,2 s está todo
dicho. Las barras van en gris frío y la destacada en naranja si no cambias `color` y `color_destacado`; `fondo` es el tono
del cuarto a oscuras (`alto`, `zoom` y `asoma` no cuentan en este estilo). Es el de fábrica desde el 18 dic 2026.

OTRA PUESTA EN ESCENA, `estilo=dividida` (la de antes): la pantalla se divide. Arriba baja un gráfico de barras con tus
números y abajo quedas tú en una tarjeta con las esquinas redondas; tu cabeza sale por encima del corte y queda delante del
gráfico. El panel es oscuro (índigo y violeta con luces magenta, una cuadrícula muy tenue y un brillo de cristal). Las barras
crecen una detrás de otra, con un degradado de violeta a rosa, y el número grande de encima va contando mientras suben.
Una barra va destacada en dorado, con un halo y una insignia encima que la señala. Si una barra es mucho más alta que las
demás, las pequeñas se quedan con un mínimo para que se vean, y con su número. Al empezar, el cuadro se encoge y baja
hasta la tarjeta mientras el gráfico baja desde arriba; al acabar, lo mismo al revés.

LOS DATOS DE FÁBRICA SON DE EJEMPLO: cámbialos por tus números de verdad (`datos`). Nunca publiques un gráfico con cifras
inventadas.

    .venv/bin/python efectos.py grafico tu_video.mp4 --desde 9.5 --hasta 11.5 --fotos 10.2,11
    .venv/bin/python efectos.py grafico tu_video.mp4 --op "datos=A mano:180|Con plantillas:40|Ahora:5"
    .venv/bin/python efectos.py grafico tu_video.mp4 --op "titulo=Mis {n} Reels / más vistos" --op unidad= \\
        --op "datos=Tesla:1043688|Historia:121205|La Fed:9855" --op destacar=0 --op "insignia=el mejor"
    .venv/bin/python efectos.py grafico tu_video.mp4 --op estilo=dividida --fotos 0.2,1.5,3.3
"""
from efectos import _barras_detras as T
from efectos import _dividida as D

NOMBRE = 'grafico'
DESCRIPCION = 'Tus números en barras en 3D que suben a los lados de tu cabeza, detrás de ti, con el cuarto a media luz'
OPCIONES = {
    # cómo se pone en escena: «detras» (la de fábrica: tu cuarto a media luz y las barras en 3D a los lados de tu cabeza,
    # detrás de ti) o «dividida» (la de antes: la pantalla se parte, el gráfico arriba en su panel y tú abajo)
    'estilo': 'detras',
    # lo de antes de «/» va en la primera línea, en blanco; lo de después, en la segunda, en color y subrayado.
    # {n} = cuántas barras hay
    'titulo': '¿Cuánto tardo en / editar un Reel?',
    # cada barra, «etiqueta:número», separadas por «|». DE EJEMPLO: pon tus números de verdad
    'datos': 'A mano:180|Con Claude:30',
    # «min»: los números son minutos y se escriben como se leen («4 h», «1 h 30 min», «45 min», «30 s»);
    # vacío: números sueltos («1 M», «243 mil», «850»)
    'unidad': 'min',
    # qué barra va destacada: «ultima», «menor», «mayor», un número (0 = la primera) o «ninguna»
    'destacar': 'ultima',
    # el texto de la insignia encima de la destacada (vacío = sin insignia)
    'insignia': 'el más rápido',
    # el degradado de las barras, «abajo,arriba» (o un solo color). Vacío: el de su estilo (detras: gris frío;
    # dividida: de violeta a rosa, «#6D28D9,#EC4899»)
    'color': '',
    # el degradado de la destacada. Vacío: el de su estilo (detras: el naranja de Claude; dividida: «#F97316,#FDE68A»)
    'color_destacado': '',
    **D.COMUNES,
}
DURACION = 3.5


def dibujar(c):
    estilo = str(c.op.get('estilo') or 'detras').strip().lower()
    if estilo.startswith('divid'):
        D.dibujar(c, 'grafico')
    else:
        T.dibujar(c, OPCIONES)
