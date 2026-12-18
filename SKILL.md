---
name: efectos
description: Pone efectos de edición a un vídeo vertical de alguien hablando a cámara. Son 30 (tarjetas de cristal a su alrededor, órbita de portadas, gráfico de barras, palabra gigante detrás de la cabeza, panel de edición, letrero LED, fondo nuevo con botón de seguir, comentario que se escribe solo, lista que se marca sola, línea de tiempo con color de cine, portada de revista, botón de seguir, tier list, sus Reels en un carrusel, gráfica sobre el hombro, muro de texto, mensajes que llegan, interruptores, su perfil en cuadrícula, ranking de malo a excelente, top 10, billetes que llueven, dos apps cara a cara con un VS, etiquetas que se destapan, los iconos de sus apps girando a su alrededor, seguidores que llueven, avisos de pago que se apilan, palabras que vuelan hacia la cámara, copias suyas en fila y un antes y después) y todo se puede cambiar. Úsala cuando la persona escriba /efectos o te pida uno de estos efectos para su vídeo.
argument-hint: "[efecto] [del segundo X al Y]"
---

# Efectos para tus vídeos

Un motor que le pone efectos a un vídeo vertical de alguien hablando a cámara: cosas que pasan **detrás** de la persona
(su cabeza las tapa), tarjetas y letreros. Todo corre en la computadora de la persona: el vídeo no sale de ella. Su voz y
su audio se quedan igual.

En un Mac (macOS 14 o más nuevo) recorta a la persona con el recorte del propio sistema, más fino en orejas, pelo y dedos
(`--recorte normal` usa el de Windows y Linux).

**La carpeta de esta skill** es la que sale arriba como «Base directory». Todo se corre desde ahí:

- Mac y Linux: `.venv/bin/python efectos.py …`
- Windows: `.venv\Scripts\python.exe efectos.py …`

Aquí lo llamamos `PY efectos.py`.

## Antes de nada (una vez por conversación)

1. `PY efectos.py --comprobar`. Si dice «Todo bien.», sigue.
2. Si no existe `.venv` o algo sale «MAL»: corre la instalación y vuelve a comprobar.
   - Mac y Linux: `bash instalar.sh`
   - Windows: `powershell -ExecutionPolicy Bypass -File instalar.ps1`

   La primera vez tarda unos minutos. Dile a la persona que espere.

## Cómo lo pide la persona

- `/efectos órbita del segundo 2 al 5`
- `/efectos palabra-detrás con la palabra NEGOCIO del 1 al 3, y la lista del 5 al 8`
- O con sus palabras: «ponle la portada al principio», «el comentario cuando digo "comenta"».

## Paso a paso

1. **El vídeo.** Es el que arrastró a la conversación (su ruta). Si no hay ninguno, pídeselo.
   - Si es horizontal, avisa: los efectos están pensados para vertical (9:16).
2. **Qué dice y en qué segundo.** Si habla de palabras («cuando digo…») o no dio segundos, saca la transcripción con
   `PY motor/palabras.py video.mp4`. Deja `video.palabras.json`, con el segundo de cada palabra. Úsala para que cada
   efecto caiga justo en lo que dice y para sacar los textos de lo que cuenta.
3. **El plan.** Escribe `plan.json` al lado del vídeo:
   ```json
   {"efectos": [
     {"efecto": "orbita", "desde": 1.2, "hasta": 4.0, "opciones": {"imagenes": "portadas"}},
     {"efecto": "palabra-detras", "desde": 5, "hasta": 8, "opciones": {"texto": "NEGOCIO"}}
   ]}
   ```
   - Los nombres valen con tilde o sin ella (órbita = orbita).
   - Sin `hasta`, cada efecto dura lo suyo (la tabla de abajo).
   - Que no se pisen dos efectos que ocupan el mismo sitio.
   - **Antes de pintar, pregúntale en UN solo mensaje lo que te falte** para los efectos que pidió (su nombre, su @, los
     números del gráfico, la palabra, los pasos…). Si no contesta algo, quita esa tarjeta (texto vacío): nunca sale «TU
     NOMBRE» ni «@tu_usuario» en su vídeo.
   - **Los textos, de la persona.** Los de fábrica son de ejemplo: cámbialos por lo suyo.
     - `comentario`: `creador` es su cuenta (pregúntasela una vez si no la sabes) y `texto`, la palabra que pide comentar.
     - `lista`: los pasos de lo que explica.
     - `tier-list` y `portada`: su tema. La portada pone sola el mes de hoy (`numero`).
     - `palabra-detras` y `letrero-led`: la palabra clave de lo que dice en ese momento.
     - `orbita`: una carpeta con sus imágenes (sus portadas, sus productos, capturas). Sin carpeta, usa cuadros del
       propio vídeo.
     - `grafico`: sus números de verdad (`datos`). Pregúntaselos; los de fábrica son de ejemplo.
     - `fondo`: su nombre y su cuenta (`nombre`, `usuario`) y su titular (`lineas`).
     - `cristal`: su nombre y su cuenta y lo que cuenta el contador (`numero`, `texto_numero`). El calendario sale con
       la fecha de hoy (`fecha`=hoy) y `evento`; si lo sube otro día, pon ese día (`dia`, `fecha`), o `fecha` vacía y no
       sale.
     - `carrusel` y `cuadricula`: sus portadas (una carpeta) y sus vistas de verdad, en el mismo orden. Sin vistas,
       sin números. En el carrusel, además, dónde está su móvil (`movil`), mirándolo en un cuadro.
     - `sobre-el-hombro`: su número de verdad (`final`) y qué cuenta (`titulo`).
     - `mensajes` e `interruptores`: frases suyas y cortas. `muro`: la palabra que se resalta.
     - `ranking`: lo que compara (`nombres`, las tres cosas de mala a excelente) y sus logos (`logo_1`, `logo_2`,
       `logo_3`: la ruta de una imagen PNG o JPG; o `logos`, la carpeta con uno por cosa: mira «Los logos de las apps»,
       abajo). Sin logo sale la inicial. `momentos`: el segundo en que dice cada palabra («malo», «bueno», «excelente»),
       contado desde que empieza el efecto (míralo en `video.palabras.json`).
     - `top-10`: de qué es el top (`titulo`; lo de antes de «·» va en la pastilla de color: «TOP 10 · APPS PARA EDITAR»),
       los puestos que ya están llenos (`lista`, `2=CapCut|4=Premiere`: 4 o 5 quedan bien), la palabra que entra
       (`nueva`) y su puesto (`puesto`). `momento`: el segundo en que la dice, contado desde que empieza el efecto. Con
       `cuantos=5`, la lista corta del 1 al 5. Con `estilo=tiers`, la tier list (`lista="A=CapCut|B=Premiere"`,
       `puesto=S`, y `antes` para que entren otras antes que la nueva); con `estilo=podio`, un top 5 con medallas.
     - `dinero`: la cantidad de la que habla (`cantidad`, «$5.000»; la suya, nunca una inventada; vacía, solo los
       billetes) y `momento`: el segundo en que la dice, contado desde que empieza el efecto (míralo en
       `video.palabras.json`). Al subirlo, le va muy bien el sonido de una caja registradora («ka-ching») justo cuando
       sale la cantidad: el motor no pone sonidos, va en su editor. Díselo.
     - `vs`: las dos cosas que compara (`izquierda`, `derecha`), cuál gana (`gana`) y `momento`: cuando lo dice.
     - `etiquetas`: las cabeceras (`izquierda`, `derecha`: «SIN CLAUDE», «CON CLAUDE»; la primera palabra va en color) y
       sus frases (`filas`, cada fila `izquierda|derecha` y las filas separadas por «;»). `momentos`: el segundo en que
       dice cada frase, para que su barra salga justo ahí (míralo en `video.palabras.json`). Con `columnas=1`, una lista
       tapada que se destapa. `destapar=2`: solo se destapan las dos primeras y las demás se quedan tapadas (intriga).
     - `apps-orbita`: sus apps (`apps`, de 3 a 7) y la que sale delante al final (`estrella`).
     - `seguidores`: su cifra de verdad (`cantidad`), nunca una inventada; vacía, solo lo que cae.
     - `pagos`: sus importes (`pagos`) y su app de cobros (`app`); si no habla de cifras suyas, pregúntale cuáles poner.
     - `palabras-que-vuelan`: las palabras clave de lo que dice (`palabras`, separadas por «|», hasta 8). Con
       `salida=lados` nacen detrás de su cuerpo y no pasan nunca por su cara (mejor si gesticula o la cara está en el
       centro).
     - `antes-y-despues`: los rótulos (`antes`, `despues`), si no quiere «ANTES» y «DESPUÉS».
     - Nunca te inventes cifras, nombres o resultados que la persona no te dio.
   - **Los logos de las apps** (`vs`, `apps-orbita`, `pagos`, `ranking`, `top-10`): no vienen con los efectos, porque
     cada logo es de su marca. Sin logos, cada app sale con su inicial. Si la persona los quiere, baja el icono oficial de
     cada app (el de su página de la App Store, por ejemplo) a una carpeta `logos` junto a su vídeo, cada uno con el
     nombre de la app (`capcut.png`, `claude.png`; las tildes y los espacios no importan), y pásala con `logos=<carpeta>`.
     Si tiene los suyos, usa esos. Si uno es SVG, pásalo a PNG antes. En `apps-orbita` los iconos no llevan nombre:
     sin logos, varias apps con la misma inicial se confunden, así que ahí ofrécele bajarlos.
4. **Revisa antes de hacer el vídeo.** Saca fotos de 2 o 3 momentos de cada efecto: el principio, la mitad y el final.
   ```
   PY efectos.py video.mp4 --plan plan.json --fotos 1.5,2.8,3.9
   ```
   Salen como `video_efectos_1.50s.png`. **Míralas tú** y comprueba:
   - que nada le tape la cara;
   - que los textos se lean enteros y sin faltas;
   - que nada se corte en los bordes (Instagram se come un poco de cada lado al abrir el vídeo).

   Si algo falla, cambia el plan y repite.
5. **El vídeo.**
   ```
   PY efectos.py video.mp4 --plan plan.json
   ```
   - **Cada pedido, su propio archivo**, al lado del original (que nunca se toca): `--salida video_<efecto>.mp4` (con
     varios efectos, sus nombres). Así un `/efectos` nuevo no borra el anterior. Si dice «añádelo al de antes», el vídeo
     de entrada es el último que hiciste.
   - Dile dónde está y que lo mire antes de subirlo.
   - **Sale a 1080 de ancho.** Si su vídeo es 4K, pregúntale si lo quiere en 4K: `--ancho 2160` (tarda unas 4 veces más).
6. **Los cambios, con sus palabras.** **Se puede cambiar todo**: el color, los textos, los logos, el tamaño, el sitio,
   lo que dura y cómo entra. Primero mira si el efecto tiene una opción para eso (la tabla de abajo o
   `PY efectos.py --lista`); si no la tiene, cambia el código del efecto. Nunca le digas que algo no se puede: cada efecto
   es código y se puede tocar.
   - «más largo» o «más corto»: mueve `desde` y `hasta`.
   - «otro color»: la opción `color` (o `color_izq` y `color_der` en `etiquetas`: «pon las barras en azul y verde»),
     en hexadecimal (#FF3B30).
   - «cambia SIN y CON por ANTES y AHORA»: los textos son opciones (`izquierda`, `derecha`…).
   - «más despacio»: `salida` en `etiquetas` (lo que tarda cada barra), `velocidad` en las órbitas, `intervalo` en `pagos`.
   - «más grande» o «más rápido» en la órbita: `tamano` y `velocidad`; «más separadas»: `radio`; «que se aceleren cuando
     hago el gesto»: `acelera` con el segundo del gesto (míralo en los cuadros).
   - Lo que no tenga opción («más arriba», «la letra más gorda», «el contador más pequeño», «que entre desde arriba»):
     cada efecto es un archivo en `motor/efectos/`, con sus medidas comentadas (arriba o en la función de cada tarjeta).
     Cambia el número o el código, haz fotos y dile qué cambiaste. Ese cambio queda para sus vídeos siguientes; antes
     de actualizar con `git pull`, guárdalo con `git stash` (y `git stash pop` después) o se pisará.

## Los 30 efectos

| Efecto | Qué hace | Dura | Opciones (y lo que traen) |
|---|---|---|---|
| `cristal` | 8 tarjetas grandes de cristal a su alrededor, varias por detrás (su cabeza y sus brazos pasan por delante): el número enorme, la barra de exportar, su ficha con su foto, un calendario, lo que se está editando, el anillo 4K, una marca que se dibuja y la pastilla de abajo | 3,5 s | `marca`, `numero`=30, `texto_numero`, `exportando`, `resolucion`=4K, `fps`=30, `nombre`, `usuario`, `dia`, `fecha`=hoy, `evento`, `editando_titulo`, `editando`, `etiqueta`, `pastilla`, `color` (un texto vacío quita su tarjeta) |
| `fondo` | Le cambia el fondo entero: en blanco y negro, con un aro de luz, su titular, su nombre y un botón de Seguir que se pulsa | 3,5 s | `lineas` (`UNO.\|DOS.\|TRES.`), `nombre`, `usuario`, `color`, `boton`=si, `texto`, `texto_hecho`, `momento`, `lado`, `color_persona`=no, `letras`, `techo`=210 (250 si es para la portada) |
| `orbita` | De 3 a 6 tarjetas con fotos giran alrededor de su cabeza: pasan por detrás y por delante, sin taparle la cara; empiezan pegadas y se abren, y si se pide se aceleran en el segundo de un gesto suyo | 4 s | `imagenes` (carpeta), `cantidad`=5, `tamano`=300, `velocidad`=1, `radio`=1.3, `radio_inicio`=1, `acelera` (segundos desde que empieza; vacío = nunca), `acelera_por`=3, `acelera_dura`=1.2 |
| `grafico` | De fábrica (`estilo`=detras): su cuarto baja la luz y toma un tono frío, y a los lados de su cabeza suben columnas en 3D con sus números, por detrás de ella (su cabeza y su mano las tapan); la destacada, en naranja, ilumina la pared y le salta la insignia. Con `estilo`=dividida (el de antes), la pantalla se divide: arriba, el gráfico en su panel; abajo, la persona, con la cabeza saliendo del corte | 3,5 s | `estilo`=detras (o dividida), `titulo` (`primera línea/segunda`), `datos` (`etiqueta:número\|…`), `unidad`=min (minutos: «3 h», «30 min»; vacía = números sueltos), `destacar`=ultima (o menor, mayor, un número, ninguna), `insignia`, `color` y `color_destacado` (`#abajo,#arriba`; vacíos: los de su estilo), `fondo`; solo en dividida: `alto`=0.5, `zoom`=auto, `asoma`=120 |
| `letrero-led` | Se apaga la luz y detrás de su cabeza se enciende un letrero de neón, letra a letra | 4 s | `texto`=SIN EDITOR, `color`=#FFA43A, `persona`=0.2 (cuánto se apaga también la persona: 0 = nada) |
| `tier-list` | Una tabla de la S a la F, y lo suyo entra volando hasta su fila | 4,5 s | `titulo`, `filas` (`S:\|A:\|B:cosa, otra\|…`), `elemento`, `fila`=S, `color` |
| `linea-tiempo` | Color de cine cálido, un título y una línea de edición que avanza | 5 s | `titulo`=EDITADO, `subtitulo`, `color` |
| `edicion` | La pantalla se divide: arriba, el panel de edición (pasos que se marcan, línea de tiempo, 100 %); abajo, la persona | 3,5 s | `titulo` (`Claude/lo edita`), `pasos` (`paso::dato\|…`), `subtitulos` (`texto\|texto\|texto`), `color`, `fondo`, `alto`, `zoom`, `asoma` |
| `palabra-detras` | Una palabra gigante detrás de su cabeza | 3 s | `texto`=EFECTOS, `color`=#FFFFFF |
| `comentario` | Alguien comenta una palabra, le dan corazón y llega la respuesta (encima de su cabeza; si ahí no cabe, en un plano medio, debajo de su barbilla) | 6 s | `texto`=EFECTOS, `usuario`, `creador`, `respuesta`, `color` |
| `lista` | Una tarjeta con los pasos de una tarea que se van marcando uno a uno | 6 s | `titulo`, `pasos` (`paso::dato\|paso::dato`), `marcas` (el segundo en que se marca cada paso: `1,2\|2\|3,1`), `color`, `estilo`=notificacion (o progreso, cristal) |
| `portada` | Le convierte en la portada de una revista, con el título detrás de la cabeza | 4 s | `titulo`, `numero`, `lineas` (`grande\|otra\|otra`), `color`, `lado` (izquierda, derecha o auto), `zoom`=1.2 |
| `boton-seguir` | Aparece un botón de Seguir junto a su cara y alguien lo pulsa | 3 s | `texto`=Seguir, `texto_hecho`=Siguiendo, `color`, `momento` (el segundo, o `mitad`), `lado` |
| `carrusel` | Sus Reels salen de la pantalla de su móvil y giran en un anillo alrededor de la parte de arriba (unos por delante y otros por detrás), rápido al principio y frenando hasta que el que se pida queda delante con su número grande y dorado. Hace falta un plano con el móvil (de pie en la mesa o en la mano quieta, con la pantalla hacia la cámara) | 3 s | `imagenes` (carpeta: sus portadas), `vistas` (`1M\|244K\|…`), `destaca`, `movil`=540,1350 (el centro de la pantalla a 1080 × 1920), `ancho_movil`=240, `alto_movil`, `cantidad`=8 (5–10), `tamano`=260, `proporcion`=9:16 (o 3:4), `velocidad`=1 |
| `sobre-el-hombro` | La cámara se acerca a un lado y aparece una tarjeta de cristal con su número subiendo y su gráfica; con `barras` o `portadas`, vuelve y se acerca al otro lado con una segunda tarjeta (barras, o sus Reels más vistos en miniatura con sus vistas). Las tarjetas quedan un poco detrás de la cabeza. De fábrica (`estilo`=oscuro), de cristal oscuro con un halo de su color, el número enorme con degradado y la línea con resplandor; con `estilo`=claro (el de antes), de cristal claro con el texto oscuro | 3,5 s | `titulo`=VISTAS, `inicio`=0, `final` («125000», «125K», «1,2M»), `color`, `barras` (`40,65,52,…`), `portadas` (carpeta) y `vistas_portadas` (`1M\|244K\|…`), `total` (el número grande de la segunda; vacío: la suma), `titulo_barras`, `lado`=auto, `zoom`=1.75, `empieza`=0, `estilo`=oscuro (o claro) |
| `muro` | Detrás de la persona, páginas de texto que cambian de golpe cada pocos cuadros, cada una con otra letra, y la palabra resaltada siempre en su caja de color, en el mismo sitio encima de su cabeza | 3 s | `resalta`=Claude, `color`=#CE2C29, `modo`=paginas (o deriva: el periódico que se desliza de antes), `tipos`, `cambio`=0.2, `entra`=0.15, `texto` (el párrafo del muro) |
| `mensajes` | Le llegan mensajes como las notificaciones del iPhone: cada uno nuevo entra abajo, pegado al móvil, y empuja los demás hacia arriba. Queda muy bien sobre un plano del móvil en la mesa | 3 s | `mensajes` (`uno\|otro\|…`), `app`=Mensajes, `hora`=ahora (vacío: nada), `primero`=0.15, `intervalo`=0.4, `maximo`=4, `lugar`=auto, `movil` (la y del borde de arriba del móvil a 1080; vacío: lo busca), `color` |
| `interruptores` | Encima de su cabeza, una tarjeta de ajustes con interruptores que se encienden uno a uno; la cabeza tapa un poco su parte de abajo y la cámara empieza abierta y se acerca | 3 s | `lineas` (`Un clip\|Escribo /efectos\|Cero apps de edición`), `color`=#34C759, `primero`=0.5, `cada`=0.33, `detras`=si, `zoom`=auto, `zoom_lento`=1.08 |
| `cuadricula` | Se encoge al centro de su perfil y sus Reels llegan uno a uno a su alrededor, con aire entre ellos y sus vistas | 3 s | `imagenes` (carpeta: sus portadas), `vistas` (`1M\|114K\|…`), `fondo`=video (u oscuro, claro o un color), `icono`=reproducir (u ojo, o nada), `color` (el borde de su casilla), `alejar`=1.04, `hueco`=20, `margen`=60, `esquinas`=9, `forma`=9:16 (o 3:4), `filas`=3 (o 5), `entrada`=una (o juntas) |
| `ranking` | Arriba se oscurece y suben tres tarjetas de cristal en fila encima de su cabeza, con MALO, BUENO y EXCELENTE encima; cada una se destapa a su momento (el logo se enfoca, sale su nombre, se enciende de su color y la cruza un reflejo), y la excelente brilla, sube y crece mientras las otras se apagan un poco. Nunca le tapan la cara: si la cabeza está alta, suben y se hacen algo más pequeñas | 4 s | `etiquetas`=`MALO\|BUENO\|EXCELENTE`, `nombres`=`InShot\|CapCut\|Claude`, `logo_1`, `logo_2`, `logo_3` (rutas) o `logos` (carpeta; sin imagen, la inicial), `momentos` (`1.1\|1.85\|2.85`, segundos desde que empieza; vacío: repartidos), `color`=#32D74B (el brillo de la excelente), `oscurecer`=si, `arriba`=auto (o la y de su borde de arriba a 1080 × 1920) |
| `top-10` | A su izquierda, la lista de los «rankings» de TikTok: los números del 1 al 10 en filas de cristal, unos con su palabra y otros vacíos, y el título arriba. La palabra nueva entra grande abajo (debajo de la barbilla) y vuela hasta su puesto, que se enciende del color con chispas. Nunca le tapa la cara: a la altura de la cara la columna acaba antes de ella y, si no cabe, se hace más pequeña. Con `estilo=tiers`, la tier list de TikTok (filas S, A, B, C, D con fichas de logo y nombre); con `estilo=podio`, un top 5 con medallas de oro, plata y bronce, y corona si va al 1 | 4 s | `estilo`=lista (o tiers, podio), `titulo`=`TOP 10 · APPS PARA EDITAR`, `lista`=`2=CapCut\|4=Premiere\|6=InShot\|9=Canva` (en tiers, `A=CapCut\|B=Premiere`), `nueva`=Claude, `puesto`=1 (en tiers, una letra: S), `antes` (tiers: las que entran antes de la nueva, una detrás de otra, `A=CapCut\|B=VN`), `color`=#FFC21A, `cuantos`=10 (o 5; en tiers, de 3 a 6 filas), `momento` (el segundo en que entra la palabra, desde que empieza el efecto; vacío: a los 0,75 s), `logos` (tiers y podio: carpeta; sin logo, la inicial) |
| `dinero` | Llueven billetes de dólar por detrás de la persona (su cabeza y su cuerpo los tapan), girando en 3D, bamboleándose, de varios tamaños y con su sombra; unos pocos caen por delante, más grandes y desenfocados, por los lados y sin taparle la cara. A la vez sale la cantidad en verde, grande, con rebote, brillo y un reflejo que la cruza: encima de la cabeza si cabe grande y, si no, debajo de la barbilla. El fondo se queda (algo más oscuro) | 4 s | `cantidad`=$5.000 (vacío: sin texto), `color`=#22C55E, `billetes`=40 (por detrás, de 0 a 80), `delante`=3 (de 0 a 8), `momento`=0 (el segundo en que arranca, desde que empieza el efecto: cuando dice la cifra), `lugar`=auto (o arriba, abajo) |
| `vs` | Dos apps cara a cara: la pantalla se parte en diagonal detrás de la persona (fría a un lado, cálida al otro, con una línea de luz), cada icono en 3D entra girando por su lado de su cabeza, «VS» cae encima con un golpe de luz y al final gana uno (el que pierde se apaga a gris; el que gana crece con brillo). Los iconos van detrás de ella | 3,3 s | `izquierda`=CapCut, `derecha`=Claude, `gana`=derecha (o izquierda, ninguno), `momento` (cuándo gana; vacío: al 60 %), `logos` (carpeta; sin logo, la inicial), `nombres`=si, `color`=#FFC21A |
| `etiquetas` | Las etiquetas que se destapan («No digas / Mejor di», «Sin / Con»): dos columnas sobre su pecho, debajo de la cara, con su cabecera; cada frase tapada por una barra de color en 3D que sale de lado (con estela) cuando la dice, y debajo queda la frase en blanco. Con una columna, un top de respuestas tapadas. Va delante de ella | 3,3 s | `izquierda`=`SIN CLAUDE`, `derecha`=`CON CLAUDE` (vacía: sin cabecera), `filas`=`Horas editando\|Minutos;Pagar un editor\|Lo hace Claude;…` (de 1 a 8 filas), `momentos` (el segundo de cada barra, en orden izq 1, der 1, izq 2…; vacío: se reparten), `color_izq`=#E0242B, `color_der`=#FFC21A, `columnas`=2 (o 1), `destapar` (cuántas barras se destapan; las demás se quedan tapadas; vacío: todas), `salida`=0.35 (lo que tarda cada barra en salir: más, más despacio) |
| `apps-orbita` | Los iconos de sus apps (fichas en 3D) giran en un anillo inclinado a su alrededor: por detrás (más pequeños y desenfocados, su silueta los tapa) y por delante sobre el pecho, sin taparle la cara; al final la `estrella` sale delante, grande, con brillo, un aro y chispas, y las demás se apagan | 3,6 s | `logos` (carpeta; sin logo, la inicial), `apps`=`CapCut\|Premiere\|InShot\|Canva\|Claude` (de 3 a 7), `estrella`=Claude (vacío: ninguna), `momento` (cuándo sale; vacío: al 50 %), `sitio`=pecho (o izquierda, derecha), `tamano`=160, `velocidad`=1 (negativo: al revés), `luz`=#FFE7A3 |
| `seguidores` | Le llueven los seguidores: avatares redondos en 3D (con iniciales o una silueta, nunca una cara real) y botones de «Seguir» que al girar pasan a «Siguiendo» caen por detrás, se apilan abajo a los lados y alguno pasa por delante desenfocado; sale su cifra grande con rebote y brillo, encima de la cabeza o debajo de la barbilla | 3,5 s | `cantidad`=+10.000 (vacía: sin cifra), `texto`=SEGUIDORES, `color`=#FFC21A, `avatares`=24 (0–50), `botones`=8 (0–20), `pila`=6 (0–6), `delante`=2 (0–4), `iniciales`, `momento`=0, `lugar`=auto (o arriba, abajo) |
| `pagos` | Avisos de pago del iPhone (de cristal oscuro, en 3D) caen encima de su cabeza uno tras otro y se apilan como en el móvil; el más viejo se queda detrás de su gorra y uno grande pasa por delante, desenfocado, por debajo de la barbilla. Para cuando habla de vender o cobrar | 3,3 s | `pagos`=`$49,00\|$97,00\|$49,00\|$199,00` (de 1 a 8), `titulo`=Pago recibido, `texto`=`Nuevo pago de {pago}`, `app`=Stripe, `cuando`=ahora, `icono` (una imagen) o `logos` (carpeta donde buscar el de la app; sin él, uno morado con su inicial), `intervalo`=0.62, `delante`=si, `momento`=0 |
| `palabras-que-vuelan` | Palabras gigantes que nacen detrás de su cabeza, pequeñas, y vuelan hacia la cámara por los lados, cada vez más grandes, hasta salirse del cuadro. Con `salida=lados`, nacen detrás de su cuerpo, la mayoría van hacia los lados y alguna sube por encima de la cabeza, y nunca pasan por su cara | 5 s | `palabras`=`MÁS\|RÁPIDO\|MÁS\|BARATO\|MÁS\|SIMPLE` (hasta 8), `colores`=`#FFFFFF\|#FFE14A` (se reparten en orden), `detras`=si, `salida`=cabeza (o lados) |
| `copias-en-fila` | Copias de la persona, cada vez más pequeñas y apagadas, salen de detrás de ella y se quedan en fila hacia el fondo, como un desfile de clones (se mueven igual que ella) | 4,5 s | `cantidad`=4 (de 2 a 6), `lado`=ambos (o izq, der) |
| `antes-y-despues` | Una raya vertical con un botón recorre el cuadro de lado a lado: a un lado la toma tal cual (apagada, con poco color) y al otro la editada (más contraste y color), con los rótulos arriba. Sirve con cualquier plano | 4 s | `antes`=ANTES, `despues`=DESPUÉS |

**Que la mano señale lo que sale**: si la persona señala arriba, a un lado o levanta el pulgar, mira los cuadros y pon
el efecto justo ahí (el gráfico cuando señala arriba, el botón de seguir del lado al que apunta, en `ranking` cada tarjeta cuando la señala o la nombra, en `etiquetas` cada barra cuando dice su frase).

`PY efectos.py --lista` enseña los mismos, con sus opciones al día.

## Si te pide subtítulos

No son uno de los 30 efectos, pero se pueden poner sobre el último vídeo que hiciste (o el que diga):
1. Las palabras con su segundo: `PY motor/palabras.py video.mp4`. **Enséñale el texto y que lo corrija** antes de
   quemarlo (los nombres y las palabras raras salen mal a veces). Si sale «No he entendido ninguna palabra», su audio está
   muy bajo: díselo.
2. Quémalos con el ffmpeg del motor (`imageio_ffmpeg.get_ffmpeg_exe()`; el del sistema puede no tener el filtro), filtro
   `subtitles=...:fontsdir=fuentes` (Poppins), el audio igual. Frases cortas, abajo y sin taparle la cara.
3. Una foto antes del vídeo entero.

## Si algo falla

- Los errores salen en español y dicen qué hacer: léelos y arréglalo.
- Si un efecto falla en un cuadro, ese tramo sale sin él y el resto del vídeo se guarda igual. Avisa a la persona.
- **Vídeo en HDR** (el iPhone graba así por defecto): los colores pueden salir lavados. Para la próxima vez:
  Ajustes › Cámara › Formatos › Vídeo HDR, desactivado.
- **El recorte de la persona sale mal** (fondo muy parecido a su ropa, una silla de respaldo alto detrás): elige otro
  tramo o un efecto que vaya delante (lista, comentario, botón de seguir, tier list, ranking, top-10, etiquetas,
  antes-y-despues).

## Un efecto nuevo

Cada efecto es un archivo en `motor/efectos/`. El motor los encuentra solos.

1. Copia `_ejemplo.py` con otro nombre, sin «_» delante (los que empiezan por «_» no cuentan).
2. Cambia `NOMBRE`, `DESCRIPCION`, `OPCIONES` y `DURACION`.
3. Escribe su función `dibujar(c)`, que pinta sobre el cuadro. Las piezas están en `motor/base.py`:
   - texto, cajas, cristal y sombras;
   - `poner(…, detras=True)`, que lo pone detrás de la persona;
   - las curvas de entrada y salida.
4. Pruébalo con `--fotos` antes de hacer el vídeo.
