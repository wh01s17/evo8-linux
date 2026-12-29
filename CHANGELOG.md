# Cambios

Todos los cambios relevantes de evo8-linux. El formato sigue
[Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y las versiones,
[Semantic Versioning](https://semver.org/lang/es/).

Cómo publicar una versión: [`PUBLISH.md`](https://github.com/wh01s17/evo8-linux/blob/main/PUBLISH.md).

## [Sin publicar]

### Cambiado

- El diagrama de ENTRADAS Y SALIDAS ya no dice «todas juntas» al lado de APPS.

## [0.10.0] - 2026-12-29

### Agregado

- En el diagrama de ENTRADAS Y SALIDAS, *Avanzado* abre en cada salida un
  volumen para cada entrada y para las apps: por ejemplo, la guitarra más fuerte
  en Audífonos 1 que en Audífonos 2. Antes solo se podía en
  *Mezcla fina*. Se envían con *Aplicar a la EVO*, como los demás cambios de la
  mezcla interna.

## [0.9.1] - 2026-12-29

### Corregido

- Unos audífonos Bluetooth podían quedar con calidad de llamada, en mono,
  mientras la ventana estaba abierta. Pasaba si la EVO se desconectaba o se
  reiniciaba: el medidor de las entradas se iba al micrófono de los audífonos.
  Ahora espera a que vuelva la EVO, y lo mismo hacen los de los otros
  micrófonos.
- Al reiniciar la EVO 8 desde ACERCA DE, podía volver con otro nombre: perdía el
  perfil Pro Audio y ni los medidores ni el micrófono virtual encontraban sus
  entradas. También podía pasar con dos *Leer* o *Aplicar a la EVO* muy
  seguidos. Si ya te pasó, sigue así hasta que cierres sesión o ejecutes
  `systemctl --user restart wireplumber` (corta el audio un momento).

## [0.9.0] - 2026-12-28

### Agregado

- **Reiniciar la EVO 8** desde ACERCA DE (o con `evoctl hw restart`), sin tocar
  el cable. Pide confirmar, porque corta su audio cerca de un segundo, y después
  le devuelve los volúmenes, los preamps, los silencios, la mezcla interna y el
  loop-back que tenía. Los 48 V no se encienden solos: si se apagaron, avisa en
  qué entrada.

## [0.8.2] - 2026-12-28

### Corregido

- Las listas largas se desplazan solas y con su barra a la vista, sin mover el
  resto de la pestaña: los PERFILES y las apps en APPS Y LLAMADAS, las apps que
  van a Compartido, los micrófonos y las salidas en OTROS DISPOSITIVOS.
- Al bajar con la rueda ya no se cambia el volumen que quede bajo el puntero.
- Las pestañas se acomodan a una ventana angosta en vez de desplazarse hacia el
  lado; solo lo hace MICRÓFONO VIRTUAL, si juntas ahí muchos micrófonos. Antes
  su tira MEZCLA podía quedar fuera de la vista.
- En ENTRADAS Y SALIDAS, el botón *Avanzado* ya no sale cortado.

## [0.8.1] - 2026-12-28

### Corregido

- APPS Y LLAMADAS se pasaba unos píxeles del ancho de la ventana con varias
  apps abiertas, y aparecía el desplazamiento horizontal. Si son tantas que no
  caben, ahora ocupan otra fila.

## [0.8.0] - 2026-12-28

### Agregado

- Volumen propio para cada salida de la EVO: **AUDÍFONOS 1** (y salidas 1-2) y
  **AUDÍFONOS 2** (y salidas 3-4), con silencio. Es el mismo volumen que mueve
  la perilla: cambia al instante, sin cortar el audio, y si giras la perilla
  el fader la sigue.
- `evoctl output get | set | mute` para lo mismo desde la línea de comandos.
- Pestaña **OTROS DISPOSITIVOS**, para lo que no es la EVO:
  - **Micrófonos** USB, de la webcam, integrados y Bluetooth: volumen, silencio
    y medidor.
  - **Grabar en REAPER**: un interruptor le da a cada micrófono su propia
    entrada en REAPER, junto a las de la EVO, y dice cuál es. Antes había que
    conectarlo a mano, y REAPER podía tomar la webcam en su lugar.
  - **Dónde se oyen las apps**: elegir la salida, con su volumen.
- `evoctl devices list | use | reaper | connect` y `evo8-mixer --otros`.
- El **micrófono virtual** acepta otros micrófonos además de las entradas de la
  EVO: USB, de la webcam, integrados y Bluetooth, hasta cuatro. Se eligen en el
  mismo **+ ENTRADA**, cada uno con su nivel, sin cortar la Mezcla; también con
  `evoctl mezcla add NOMBRE`. **Al actualizar**, corre `evoctl setup` si
  instalaste con pipx, y después apaga y enciende el micrófono virtual.
  Con uno de ellos puesto, el **monitor** tarda cerca de 1,7 segundos en sonar:
  espera a que el micrófono se asiente, para que no se oiga un ruido.

### Cambiado

- La pestaña EVO 8 ahora es **ENTRADAS Y SALIDAS** y abre con un **diagrama**
  de la interfaz: lo que entra a la izquierda, las dos salidas a la derecha y
  un cable por cada fuente que suena en cada una. Los controles están en su
  sitio: preamp, 48 V y silencio en cada entrada; volumen, silencio y qué
  suena en cada salida. *Mezcla fina* tiene los niveles y el paneo de la mezcla
  interna, el loop-back y la matriz.
- La pestaña SONIDO DEL PC ahora es **APPS Y LLAMADAS** y trata solo de los
  programas, para no confundirse con las entradas y salidas de la EVO: **tus
  entradas en llamadas y grabaciones**, cada una de las **apps** y el volumen de
  **todas las apps** juntas. El PRE se cambia
  ahora en ENTRADAS Y SALIDAS (también escribiendo el valor). Los faders OUT
  1-2, 3-4 y 5-6 se juntaron en ese volumen: no eran las salidas de la
  interfaz, sino los canales que manda el PC.

## [0.7.1] - 2026-12-22

### Corregido

- Los globos de ayuda vuelven a salir al pasar el mouse. En SONIDO DEL PC,
  MICRÓFONO VIRTUAL y EVO 8 solo aparecían después de un clic: las pestañas
  ocultas quedaban encima y tapaban el mouse.

## [0.7.0] - 2026-12-22

### Agregado

- Botones **S** (solo) y **M** (silencio) en cada entrada de SONIDO DEL PC.
  S deja sonando esa entrada y calla las demás; se pueden dejar varias en
  solo. Al quitarlo vuelven las que calló el solo, no las que ya estaban
  silenciadas a mano.
- Un ícono por entrada (micrófono, guitarra, teclado, consola…) para
  reconocerlas de un vistazo. Se elige con un clic en la esquina de la tira y
  se ve en las tres pestañas.

### Cambiado

- El volumen al que vuelve una entrada silenciada se recuerda aunque cierres
  la ventana; antes volvía al 100 %.

## [0.6.2] - 2026-12-22

### Corregido

- Cada entrada de SONIDO DEL PC tiene su propio botón de silencio. Antes solo
  lo mostraba IN 1, y ese botón (o el clic derecho en cualquier fader)
  silenciaba las cuatro a la vez.

## [0.6.1] - 2026-12-11

### Corregido

- El audio del PC saturaba en los audífonos de la EVO. Al encenderse, la
  mezcla interna manda la izquierda y la derecha del PC a ambos lados a 0 dB:
  el sonido queda mono y lo masterizado fuerte (un video de YouTube) se
  recorta. Ahora, al conectar la EVO, la restauración apaga esos cruces de
  los pares del PC (1-2, 3-4, 5-6) aunque no haya nada guardado, y el atajo
  «Como de fábrica» ya no los vuelve a poner.
- `evoctl hw mix set`, `hw loopback set` y `hw input` guardan lo que queda en
  la EVO, como la ventana: antes, al reconectarla volvía la matriz anterior.
- *Aplicar a la EVO* corta el audio una sola vez (antes, dos: aplicar y
  volver a leer).

## [0.6.0] - 2026-11-27

### Agregado

- Indicador de saturación sobre cada medidor: se enciende en rojo cuando la
  señal llega a 0 dBFS y se apaga solo 2 segundos después del último pico. En
  SONIDO DEL PC mide cada entrada con su volumen de sistema; en MICRÓFONO
  VIRTUAL, lo que entra a la Mezcla y lo que sale hacia las apps (el master,
  con todas las ganancias).

### Documentación

- README reordenado como la ventana (sonido del PC, micrófono virtual,
  hardware), sin la tabla que repetía el índice y sin describir dos veces las
  pestañas. Corrige que el preamp cortara el audio (va por ALSA, sin cortes)
  y suma los controles de la 0.5: escribir el PRE y doble clic.
- El diagrama muestra las entradas 1-4 a elección y el preamp en ALSA, no
  en el USB.

## [0.5.0] - 2026-11-27

### Cambiado

- En SONIDO DEL PC, el globo del fader de cada entrada aclara que ese
  volumen vale para todo el sistema: la Mezcla, el monitor y cualquier app
  que grabe de la EVO.

### Agregado

- PRE: un clic en el valor en dB permite escribirlo. Se ajusta al rango del
  preamp de la EVO (−8 a +50 dB) y a pasos de 0,5 dB. Enter o un clic
  afuera aplican; Esc cancela.
- Doble clic en cualquier fader o control deslizante lo devuelve a su valor
  estándar, igual que 󰑐: volumen al 100 %, preamp a 0 dB, paneo al centro…

## [0.4.0] - 2026-11-27

### Cambiado

- Arriba de la ventana dice «Mezclador EVO 8» con la versión de la app, y
  las pestañas quedan en una línea propia, debajo.

### Agregado

- El micrófono virtual puede usar cualquiera de las 4 entradas de la EVO, no
  solo la 1 y la 2. En MICRÓFONO VIRTUAL, **+** agrega una entrada y ✕ la
  quita; también `evoctl mezcla add|remove N` y `evoctl mezcla inputs`. Es
  instantáneo y no corta el micrófono. Al volver, una entrada recupera su
  nivel. Empieza con las entradas 1 y 2, como antes.
- `evoctl mix get` devuelve 6 ganancias: las 4 de siempre y al final las de
  las entradas 3 y 4 (`mix set 5|6`).
- Tras actualizar, apaga y enciende la Mezcla una vez para cargar su config
  nueva: `evoctl mezcla off && evoctl mezcla on`.

### Documentación

- README: capturas nuevas de SONIDO DEL PC, MICRÓFONO VIRTUAL y EVO 8.

## [0.3.0] - 2026-11-27

### Cambiado

- La ventana separa las tres partes del proyecto en pestañas: **SONIDO DEL
  PC** (entradas, apps, salida y perfiles), **MICRÓFONO VIRTUAL** (la Mezcla,
  Compartido, la sincronía y qué apps van a Compartido) y **EVO 8** (el
  hardware). La pestaña CONSOLA ya no existe.
- En SONIDO DEL PC, el fader de cada entrada es su volumen en el sistema (lo
  que reciben todas las apps). La ganancia hacia la Mezcla está en
  MICRÓFONO VIRTUAL. Las entradas tienen medidor propio, las cuatro, aunque
  la Mezcla esté apagada.
- **El micrófono virtual se enciende y se apaga**: con el interruptor de la
  pestaña MICRÓFONO VIRTUAL o con `evoctl mezcla on|off|toggle|status`.
  Apagado, la Mezcla y Compartido no existen y las apps que estaban en
  Compartido vuelven a la salida. El estado se mantiene al reiniciar.
  Encenderlo o apagarlo no reinicia PipeWire ni corta el resto del audio:
  ahora la Mezcla corre como un servicio propio (`evo8-mezcla.service`) y no
  como parte de PipeWire.
- En una instalación nueva el micrófono virtual viene apagado.
  `evoctl setup` migra una instalación anterior: quita la config vieja y deja
  la Mezcla encendida. Hay que reiniciar PipeWire una vez.
- `evoctl apply --wait` espera a que aparezca la Mezcla antes de restaurar.
- `evo8-mixer --mezcla` abre directo en MICRÓFONO VIRTUAL.
- Se quitó la línea de leyenda bajo las pestañas. Lo que hace cada control
  se explica en un globo de ayuda al pasar el mouse (faders y PERFILES
  incluidos).

### Documentación

- README: un índice, y cómo instalar, actualizar y desinstalar con cada
  método (paquete de Arch, pipx y desde el código), y qué hacer después.

## [0.2.0] - 2026-11-22

### Agregado

- `evoctl setup` avisa cuando el portal de escritorio informa 0 µs de tiempo
  real mientras rtkit permite más. Pasa si rtkit se instala con la sesión
  abierta, y hace que el kernel mate los programas de audio (mpv, navegadores)
  y su sonido se corte. El aviso trae el comando que lo arregla.

### Corregido

- El monitor ya no fuerza el quantum bajo cuando la salida seleccionada es
  Bluetooth: era global y entrecortaba todo lo que sonaba. Si cambias a una
  salida Bluetooth con el monitor encendido, lo suelta en la siguiente
  revisión del estado.

## [0.1.1] - 2026-11-21

### Cambiado

- Los textos de la app y del paquete describen un uso general. En CONSOLA, el
  grupo de la Mezcla se llama «MICRÓFONO VIRTUAL», y la Mezcla se presenta
  como un micrófono para cualquier app.
- En PERFILES, la opción Bluetooth con micrófono dice «con micrófono, menor
  calidad».
- ACERCA DE: la nota de marca dice solo «EVO es una marca de Audient».

### Documentación

- README reorganizado, con capturas de la ventana y un diagrama de cómo viaja
  el audio y quién controla cada parte.
- `CHANGELOG.md` con los cambios de cada versión.

## [0.1.0] - 2026-11-21

Primera versión publicada.

### Hardware de la EVO 8 (por USB)

- Mezcla de monitoreo interna (10 entradas × 4 salidas) con faders, paneo y
  silencio; atajos: de fábrica, sin monitoreo directo, solo la entrada 1,
  entradas 1 y 2.
- Loop-back: elegir qué llega a los canales de captura 5-6.
- Phantom 48 V y silencio por entrada; ganancia de los preamps en dB.
- Los cambios van en una sola sesión USB al pulsar «Aplicar a la EVO».
- Al conectar la EVO, un servicio de usuario restaura preamps, mezcla interna
  y loop-back (el phantom nunca se enciende solo).

### Micrófono virtual para videollamadas (PipeWire)

- **Mezcla**: suma las entradas 1-2 y la salida virtual **Compartido**, con
  ganancia en vivo por canal.
- Monitor de la Mezcla o de una entrada suelta por la salida seleccionada, con
  latencia baja.
- Sincronía: `evoctl calibrate` y el botón *Calibrar* miden el desfase tocando
  sobre un click y retrasan Compartido solo hacia la Mezcla.
- El navegador (Meet, Zoom web) ya no baja el volumen del micrófono por su cuenta.

### Ventana `evo8-mixer`

- Pestañas CONSOLA (entradas, Compartido, apps, Mezcla, salida y perfiles de
  tarjeta), EVO 8 (hardware) y ACERCA DE (versión, firmware, instalación y un
  botón para copiar esos datos al reportar un problema).
- Cada control tiene un botón para volver a su valor estándar.
- Una sola ventana: volver a lanzarla la trae al frente, y abre otra si la
  anterior dejó de responder.
- Los perfiles de tarjeta explican qué hace cada uno.
- Cambio de pestaña en ~20 ms.
- Logo propio.

### CLI `evoctl`

- `mix`, `delay`, `listen`, `apply`, `restore`, `monitor`, `preamp`, `share`,
  `profiles`, `hw` y `calibrate`, con salida apta para scripts.
- `evoctl setup` instala en el usuario lo que pip no puede (config de PipeWire,
  servicio, menú e ícono) y dice qué falta; `--remove` lo deshace.
- `evoctl --version`.

### Instalación

- PyPI: `pipx install "evo8-linux[gui,usb]"` y luego `evoctl setup`.
- Arch Linux: `packaging/arch/PKGBUILD` (`evo8-linux-git`).
- CI en GitHub Actions: tests en Arch, paquete de Arch con `namcap` y el wheel
  instalado y probado en Ubuntu con Python 3.11 y 3.13.

[Sin publicar]: https://github.com/wh01s17/evo8-linux/compare/v0.10.0...HEAD
[0.10.0]: https://github.com/wh01s17/evo8-linux/compare/v0.9.1...v0.10.0
[0.9.1]: https://github.com/wh01s17/evo8-linux/compare/v0.9.0...v0.9.1
[0.9.0]: https://github.com/wh01s17/evo8-linux/compare/v0.8.2...v0.9.0
[0.8.2]: https://github.com/wh01s17/evo8-linux/compare/v0.8.1...v0.8.2
[0.8.1]: https://github.com/wh01s17/evo8-linux/compare/v0.8.0...v0.8.1
[0.8.0]: https://github.com/wh01s17/evo8-linux/compare/v0.7.1...v0.8.0
[0.7.1]: https://github.com/wh01s17/evo8-linux/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/wh01s17/evo8-linux/compare/v0.6.2...v0.7.0
[0.6.2]: https://github.com/wh01s17/evo8-linux/compare/v0.6.1...v0.6.2
[0.6.1]: https://github.com/wh01s17/evo8-linux/compare/v0.6.0...v0.6.1
[0.6.0]: https://github.com/wh01s17/evo8-linux/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/wh01s17/evo8-linux/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/wh01s17/evo8-linux/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/wh01s17/evo8-linux/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/wh01s17/evo8-linux/compare/v0.1.1...v0.2.0
[0.1.1]: https://github.com/wh01s17/evo8-linux/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/wh01s17/evo8-linux/releases/tag/v0.1.0
