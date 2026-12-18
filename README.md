# Efectos para tus vídeos

**30 efectos de edición para tus Reels, con un comando.** Le pasas a Claude tu vídeo hablando a cámara, le dices qué
efecto quieres y en qué segundo, y en un minuto te deja el vídeo editado al lado del original. Tu voz se queda igual.

![Los efectos](ejemplos/efectos.jpg)

- **Gratis** y de código abierto (MIT).
- **Corre en tu computadora**: tu vídeo no se sube a ningún sitio.
- Mac, Windows y Linux. En Mac usa el recorte del propio sistema, más fino en orejas, pelo y dedos.

Hecho por **Kevin Remón** · Instagram [@kevin.rf99](https://www.instagram.com/kevin.rf99/)

---

## Instalarlo (una vez)

1. Abre **Claude** en tu computadora, en la pestaña **Code** (en la pestaña Chat no funciona). Te vale cualquier carpeta.
2. Pégale esto (no tienes que instalar nada tú: Claude lo hace):
   ```
   Instala los efectos de github.com/remonkevin99-collab/efectos en mi carpeta de skills. Antes, lee su README, la parte «Para Claude: cómo se instala», y síguela paso a paso:
   1. Cópialo en mi carpeta de skills con el nombre «efectos» (si no tengo git, baja el zip).
   2. Corre su instalación: crea su propio Python (de 3.10 a 3.12) sin tocar el mío, y si no tengo Python, lo baja. Instala lo que necesita y baja los dos modelos.
   3. Si es un Mac y pide las herramientas de Apple, ábremelas para darle a Instalar y vuelve a correr la instalación.
   4. Comprueba que todo funciona hasta que diga «Todo bien».
   5. Si algo falla, arréglalo tú y explícame qué pasó con palabras sencillas.
   Cuando termines, dime que cierre Claude y lo vuelva a abrir.
   ```
3. **Claude te irá pidiendo permiso** para descargar e instalar lo que hace falta (Python, los modelos…): dale a Permitir. Solo
   pasa la primera vez. En Mac, si te pide instalar las herramientas de Apple, acepta.
4. Cuando te diga que terminó, cierra Claude y vuelve a abrirlo.

## Usarlo

1. En Claude, en la pestaña **Code**, arrastra tu vídeo a la caja donde escribes.
2. Escribe el efecto y cuándo:
   ```
   /efectos órbita del segundo 2 al 5
   ```
   ```
   /efectos palabra-detrás con la palabra NEGOCIO del 1 al 3, y la lista del 5 al 8
   ```
3. Claude mira unos cuadros antes, para que nada te tape la cara, y te deja `tuvideo_efectos.mp4`.

**Casi nunca sale perfecto a la primera:** míralo y pídele retoques con palabras normales («más pequeño», «más lento», «la palabra más arriba») hasta que te guste.

¿Subtítulos? Si quieres, pídele a Claude que se los ponga a tu vídeo. La música y los efectos de sonido no van incluidos: ponlos al subir o en tu editor.

## Los 30 efectos

| | Efecto | Qué hace |
|---|---|---|
| 1 | `cristal` | Ocho tarjetas de cristal a tu alrededor, algunas por detrás de ti: el contador, tu nombre, un calendario, lo que se está editando y «sin editor» |
| 2 | `fondo` | Te cambia el fondo entero: en blanco y negro, con tu nombre, tu titular y un botón de Seguir que alguien pulsa |
| 3 | `órbita` | Tus portadas giran a tu alrededor, por detrás de ti y por delante; se abren y se aceleran con tu gesto |
| 4 | `gráfico` | Tu cuarto baja la luz y a los lados de tu cabeza suben tus números en barras en 3D, por detrás de ti (si lo pides «en pantalla partida», el de antes: las barras arriba y tú abajo, con la cabeza saliendo del corte) |
| 5 | `letrero-led` | Se apaga la luz y se enciende tu letrero detrás de ti, letra a letra |
| 6 | `tier-list` | Una tabla de la S a la F, y lo tuyo vuela hasta la S |
| 7 | `línea-tiempo` | Color de cine y una línea de edición encima, con su título |
| 8 | `edición` | La pantalla se divide: el panel de edición arriba (los pasos, la línea de tiempo y el 100 %) y tú abajo |
| 9 | `palabra-detrás` | Una palabra gigante detrás de tu cabeza |
| 10 | `comentario` | Un comentario que se escribe solo, le dan corazón y llega tu respuesta |
| 11 | `lista` | Una lista que se va marcando sola |
| 12 | `portada` | Te conviertes en la portada de una revista |
| 13 | `botón-seguir` | Aparece un botón de Seguir y alguien lo pulsa |
| 14 | `carrusel` | Tus Reels salen de tu móvil y giran en anillo a su alrededor; el de más vistas queda delante con su número |
| 15 | `sobre-el-hombro` | La cámara se acerca a un lado y luego al otro: tu número subiendo con su gráfica y tus Reels más vistos, en tarjetas de cristal oscuro detrás de tu cabeza (si las pides «en cristal claro», las de antes) |
| 16 | `muro` | Detrás de ti, páginas de texto que cambian de letra, con una palabra resaltada siempre en su sitio |
| 17 | `mensajes` | Te llegan mensajes encima de tu móvil: cada uno nuevo entra abajo y empuja los demás, como en el iPhone |
| 18 | `interruptores` | Encima de tu cabeza, unos interruptores que se encienden uno a uno mientras la cámara se acerca |
| 19 | `cuadrícula` | Caes en el centro de tu perfil y tus Reels llegan uno a uno a tu alrededor, con sus vistas |
| 20 | `ranking` | Tres tarjetas de cristal encima de tu cabeza, malo, bueno y excelente: cada una se destapa con su logo y la excelente brilla y crece |
| 21 | `top-10` | La lista del 1 al 10 a tu izquierda, con unos puestos ya llenos: tu palabra entra grande y vuela hasta su puesto, que se enciende |
| 22 | `dinero` | Llueven billetes de dólar por detrás de ti (y alguno por delante), girando en 3D, y sale tu cantidad grande en verde, con rebote y brillo |
| 23 | `vs` | Dos apps cara a cara: la pantalla se parte detrás de ti, cae un «VS» encima de tu cabeza y al final gana una |
| 24 | `etiquetas` | Dos columnas sobre tu pecho con cada frase tapada por una barra de color: la barra sale de lado cuando la dices («Sin / Con», «No digas / Mejor di») |
| 25 | `apps-órbita` | Los iconos de tus apps giran a tu alrededor, por detrás de ti y por delante, y al final una sale delante, grande y con brillo |
| 26 | `seguidores` | Te llueven seguidores en 3D por detrás, se apilan a los lados y sale tu cifra grande («+10.000 SEGUIDORES») |
| 27 | `pagos` | Avisos de pago del iPhone caen encima de tu cabeza y se apilan, como cuando te llegan ventas |
| 28 | `palabras-que-vuelan` | Tus palabras salen de detrás de ti y vuelan hacia la cámara por los lados, sin taparte la cara |
| 29 | `copias-en-fila` | Copias tuyas, cada vez más pequeñas, en fila hacia el fondo por detrás de ti |
| 30 | `antes-y-después` | Una raya recorre el vídeo: a un lado tu toma tal cual y al otro la editada, con «ANTES» y «DESPUÉS» |

## Todo se puede cambiar

Cada efecto es código, así que Claude le cambia lo que quieras: el color, los textos, los logos, el tamaño, el sitio, lo
que dura y cómo entra. Pídeselo con tus palabras. Si el efecto no trae una opción para eso, Claude cambia el código del
efecto por ti.

- «En las etiquetas, pon las barras en azul y verde»
- «Cambia SIN y CON por ANTES y AHORA»
- «Las palabras que vuelan, más despacio y en amarillo»
- «En el VS, que gane la de la izquierda»

## Los logos de tus apps

`vs`, `apps-órbita`, `pagos`, `ranking` y `top-10` enseñan logos de apps. No vienen incluidos: cada logo es de su marca.
Sin logo, cada app sale con su inicial.

Para ponerlos, pídele a Claude que te baje el icono de cada app (por ejemplo, el de su página de la App Store) a una
carpeta, con el nombre de la app (`capcut.png`, `claude.png`…), y que use esa carpeta en el efecto:
```
/efectos vs entre CapCut y Claude del 2 al 5. Bájame sus iconos de la App Store a una carpeta logos y úsalos
```

## Antes de grabarte

Los efectos recortan tu silueta para poner cosas detrás de ti. Cuanto más fácil se lo pongas, más limpio queda.

1. **En vertical y en 4K**, con el móvil fijo. En iPhone, el HDR apagado: Ajustes › Cámara › Formatos › Vídeo HDR.
2. **De la cintura para arriba**, centrado y con un palmo de aire sobre la cabeza: ahí van los títulos y las tarjetas.
3. **Detrás de ti, poco y lejos:** al menos un metro de espacio y nada pegado a tu cabeza ni a tus hombros.
4. **Sin silla de respaldo alto:** mejor de pie o en un taburete.
5. **La luz, de frente:** una luz fuerte justo detrás de ti te deja un borde brillante que se nota al recortarte.
6. **Ropa que se separe del fondo.**
7. **Las manos, lejos de la cara**, y 3 segundos quieto al empezar y al terminar.
8. **Gestos que los efectos aprovechan:** señala arriba para el gráfico, a un lado para el botón de seguir, o haz como que
   deslizas para que la órbita se acelere.

## Para Claude: cómo se instala

Haz esto en orden y dile a la persona cómo va.

1. **Copia el repositorio en la carpeta de skills de la persona**, con el nombre `efectos`:
   - Mac y Linux: `git clone --depth 1 https://github.com/remonkevin99-collab/efectos.git ~/.claude/skills/efectos`
   - Windows (PowerShell): `git clone --depth 1 https://github.com/remonkevin99-collab/efectos.git "$HOME\.claude\skills\efectos"`
   - Sin git: baja https://github.com/remonkevin99-collab/efectos/archive/refs/heads/main.zip, descomprímelo y deja la
     carpeta como `~/.claude/skills/efectos` (que dentro esté `SKILL.md`, no otra carpeta).
   - Si ya existe, actualízala con `git pull` en vez de clonarla.
2. **Corre la instalación** dentro de esa carpeta. Crea su propio Python (3.10 a 3.12), instala lo necesario y baja dos
   modelos de Google. Tarda unos minutos la primera vez.
   - Mac y Linux: `bash instalar.sh`
   - Windows: `powershell -ExecutionPolicy Bypass -File instalar.ps1`
3. **Comprueba** que dice «Todo bien.»:
   - Mac y Linux: `.venv/bin/python efectos.py --comprobar`
   - Windows: `.venv\Scripts\python.exe efectos.py --comprobar`
4. **Dile a la persona** que cierre Claude y lo vuelva a abrir: después ya puede escribir `/efectos`.

Si la computadora no tiene Python 3.10–3.12, la instalación baja [uv](https://docs.astral.sh/uv/) y con él su propio Python,
sin tocar el del sistema. En Mac, si dice «para tenerlo, corre 'xcode-select --install'», córrelo: se abre una ventana de
Apple y la persona le da a Instalar; al acabar, vuelve a correr la instalación. Cómo se usa después está en `SKILL.md`.

## Sin Claude, desde la terminal

```
.venv/bin/python efectos.py --lista                                  # los efectos y sus opciones
.venv/bin/python efectos.py orbita video.mp4 --desde 2 --hasta 6     # uno suelto
.venv/bin/python efectos.py palabra-detras video.mp4 --op texto=HOLA # con opciones
.venv/bin/python efectos.py video.mp4 --plan plan.json               # varios a la vez
.venv/bin/python efectos.py video.mp4 --plan plan.json --fotos 1,3   # solo unas fotos, para revisar
```

Todas las opciones: `.venv/bin/python efectos.py --ayuda`.

## Licencias

- **El código**: MIT, de Kevin Remón (`LICENSE`).
- **La letra Poppins**: SIL Open Font License (`fuentes/LICENCIA-Poppins.txt`).
- **Los dos modelos de Google** que baja la instalación (la persona y la cara, de MediaPipe): Apache 2.0 (`modelos/AVISO.md`).
