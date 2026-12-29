<p align="center"><img src="https://raw.githubusercontent.com/wh01s17/evo8-linux/main/src/evo8/data/evo8-mixer.svg" width="112" alt="Logo de evo8-linux: un 8 en píxeles con los colores de un medidor de nivel"></p>

<h1 align="center">evo8-linux</h1>

<p align="center">
<a href="https://pypi.org/project/evo8-linux/"><img src="https://img.shields.io/pypi/v/evo8-linux?label=PyPI" alt="Versión en PyPI"></a>
<a href="https://github.com/wh01s17/evo8-linux/actions/workflows/ci.yml"><img src="https://github.com/wh01s17/evo8-linux/actions/workflows/ci.yml/badge.svg" alt="Estado del CI"></a>
<img src="https://img.shields.io/badge/licencia-MIT-blue" alt="Licencia MIT">
</p>

Control del **Audient EVO 8** en Linux: una ventana tipo consola y un CLI.

En Linux la EVO 8 funciona como interfaz de audio estándar, pero el kernel no
expone su mezcla de monitoreo interna, el ruteo del loop-back ni el phantom.
evo8-linux los controla hablando con la interfaz directamente por USB. Además
trae un mezclador para tus apps y llamadas y, si lo necesitas, un micrófono
virtual que junta tus entradas con el audio de otras apps. Cada una de esas
tres partes tiene su pestaña en la ventana, y otra reúne los demás micrófonos y
salidas del computador.

![La pestaña APPS Y LLAMADAS: las cuatro entradas como las reciben los programas, con volumen, medidor y monitor, cada app, el volumen de todas juntas y los perfiles de cada tarjeta](https://raw.githubusercontent.com/wh01s17/evo8-linux/main/docs/img/sonido.png)

## Índice

- [Qué hace](#qué-hace)
  - [Las apps y las llamadas](#las-apps-y-las-llamadas)
  - [El micrófono virtual (opcional)](#el-micrófono-virtual-opcional)
  - [El hardware de la EVO 8](#el-hardware-de-la-evo-8)
  - [Otros dispositivos](#otros-dispositivos)
- [Instalación](#instalación)
  - [Arch Linux](#arch-linux)
  - [Otras distribuciones (pipx)](#otras-distribuciones-pipx)
  - [Desde el código](#desde-el-código)
  - [Primeros pasos](#primeros-pasos)
  - [Al actualizar o desinstalar](#al-actualizar-o-desinstalar)
- [Uso](#uso)
  - [La ventana](#la-ventana)
  - [La línea de comandos](#la-línea-de-comandos)
  - [Si el audio se corta](#si-el-audio-se-corta)
- [Cómo funciona](#cómo-funciona)
- [El repositorio](#el-repositorio)
- [Advertencia](#advertencia)
- [Licencia](#licencia)

## Qué hace

### Las apps y las llamadas

Pestaña **APPS Y LLAMADAS**. Un mezclador para el audio del sistema, con una
tira por canal. No necesita el micrófono virtual: funciona aunque esté
apagado.

- **Tus entradas en llamadas y grabaciones**: qué tan fuerte reciben los
  programas cada entrada de la EVO, con solo (S), silencio (M), medidor y
  monitor (escucharla por la salida seleccionada, con latencia baja). Vale para
  todo lo que use la entrada: el micrófono virtual, el monitor y cualquier app.
- **Apps**: cada una con su volumen y su silencio, y si suena por la salida o
  por Compartido.
- **Todas las apps**: volumen y silencio de todas juntas. El preamp y el
  volumen de los audífonos están en
  [ENTRADAS Y SALIDAS](#el-hardware-de-la-evo-8).
- **Perfiles de tarjeta**: cómo usa el sistema cada tarjeta de sonido, con lo
  que hace cada opción.
- Los navegadores no pueden cambiar por su cuenta el volumen de los
  micrófonos (el control automático de ganancia de las videollamadas lo
  hacía).

### El micrófono virtual (opcional)

Pestaña **MICRÓFONO VIRTUAL**. Un micrófono más, **Mezcla**, que cualquier
app puede usar: OBS, un DAW, Discord o el navegador. Se **enciende y se
apaga** con el interruptor de arriba de la pestaña. Apagado no existe: no
aparece en las apps y el resto del sonido no cambia.

- **Qué suma**: las entradas de la EVO y los otros micrófonos que elijas, y
  **Compartido**, una salida virtual. Lo que mandes a Compartido (música, un
  metrónomo, un backing track) lo escuchas tú y además entra en la Mezcla.
- **Entradas a elección**: empieza con la 1 y la 2. **+** agrega la 3, la 4 u
  otro micrófono del computador (USB, webcam, integrado, Bluetooth; hasta
  cuatro) y ✕ quita cualquiera, al instante y sin cortes, aunque una app esté
  usando el micrófono. Si desenchufas uno, el resto sigue y él vuelve solo al
  conectarlo. Llegan unos milisegundos después que las entradas de la EVO, y
  uno Bluetooth baja a calidad de llamada mientras esté elegido.
- **Ganancia en vivo** de cada entrada y de Compartido, cuánto oyes
  Compartido, y qué apps suenan por Compartido, con un interruptor por app.
- **Sincronía**: quien toca sobre la música la oye con retraso, y su
  instrumento llega con otro. *Calibrar* mide ese desfase mientras tocas
  sobre un click y lo compensa retrasando la música solo hacia la Mezcla.
- **Monitor de la Mezcla**: escuchar el micrófono tal como lo reciben las
  apps. Si sumaste un micrófono que no es de la EVO, tarda cerca de 1,7
  segundos en sonar: espera a que ese micrófono se asiente, para que no se oiga
  un ruido.

![La pestaña MICRÓFONO VIRTUAL encendida: el interruptor arriba, las entradas 1-2 y un micrófono USB con la ✕ para quitarlos y el + para agregar otro, cuánto entra de Compartido, el retardo de sincronía con Calibrar, las apps que se pueden mandar a Compartido y la Mezcla con su monitor](https://raw.githubusercontent.com/wh01s17/evo8-linux/main/docs/img/mezcla.png)

### El hardware de la EVO 8

Pestaña **ENTRADAS Y SALIDAS**. Un **diagrama** de la interfaz: lo que entra a
la izquierda, las dos salidas a la derecha y, entre medio, un cable por cada
fuente que suena en cada salida. Los controles están sobre lo que controlan. Al
pasar el mouse por una entrada o una salida se destacan sus cables; los
punteados son cambios sin aplicar.

El preamp y el volumen de las salidas cambian al instante. Lo demás va por USB
y cada envío corta el audio un momento, así que esos cambios quedan en espera
hasta que pulsas *Aplicar a la EVO*.

- **Salidas**: un volumen y un silencio para cada una, los mismos que mueve la
  perilla. **Audífonos 1** va con las salidas 1-2 y **Audífonos 2** con las
  3-4: los parlantes conectados a esas salidas comparten su volumen.
- **Entradas**: preamp, phantom 48 V y silencio.
- **Qué suena en cada salida, y qué tan fuerte**: cada entrada y las apps tienen
  su propio volumen en cada salida, además del volumen general. El botón (IN 1-4,
  APPS) la quita o la devuelve. Las entradas se oyen sin pasar por el PC y sin
  latencia.
- **Mezcla fina** (la otra vista): cuánto de cada fuente llega a cada salida.
  Es la matriz de 10 entradas (4 analógicas y
  6 del PC) × 4 salidas, con fader, paneo y silencio, y atajos como «Como de
  fábrica» u «Oír entradas 1 y 2».
- **Loop-back**: qué llega a los canales de captura 5-6. Puede ser el par de
  fábrica, todas las apps (salidas 1-2), las salidas 3-4 o las
  entradas 1-2 / 3-4.
- **Al conectarla**: la EVO olvida sus ajustes cuando se apaga. Un servicio
  restaura los preamps, la mezcla interna y el loop-back al conectarla. El
  phantom nunca se enciende solo.
- **Reiniciar la EVO 8** (en ACERCA DE): para cuando no suena o no responde,
  sin tocar el cable. Conserva sus ajustes.

![La pestaña ENTRADAS Y SALIDAS: un diagrama con las cuatro entradas y las apps a la izquierda, la EVO al centro y audífonos 1 y 2 a la derecha, con un volumen por cada fuente, unidos por cables que muestran qué suena en cada salida](https://raw.githubusercontent.com/wh01s17/evo8-linux/main/docs/img/evo.png)

### Otros dispositivos

Pestaña **OTROS DISPOSITIVOS**. Lo que no es la EVO: micrófonos USB, la webcam,
la tarjeta integrada, la pantalla, el Bluetooth.

- **Micrófonos**: volumen, silencio y medidor de cada uno. El medidor solo
  escucha mientras la pestaña está a la vista, y nunca abre un micrófono
  Bluetooth, porque eso le baja la calidad al audífono.
- **Grabar en REAPER**: graba un micrófono USB a la vez que las entradas de la
  EVO, cada uno en su pista. El interruptor le da su propia entrada en REAPER y
  muestra el número que hay que elegir en la pista. Guíate por ese número:
  REAPER puede mostrar ahí el nombre de otro micrófono (el que tomó al abrir).
  En REAPER se configura una
  sola vez: *Preferences → Audio → Device*, **JACK** y 8 entradas (necesita
  `pipewire-jack`). Los micrófonos elegidos se vuelven a conectar solos cada vez
  que abres REAPER con esta ventana abierta, o con `evoctl devices connect`.
- **Dónde se oyen las apps**: elegir la salida, con su volumen y silencio.

Cada dispositivo tiene su propio reloj y su propia latencia. PipeWire evita que
se separen durante la toma, pero puede quedar un desfase fijo de unos
milisegundos: graba un aplauso con ambos y alinea las pistas.

![La pestaña OTROS DISPOSITIVOS: qué lleva cada entrada de REAPER, los micrófonos con volumen, medidor y el interruptor para grabarlos en REAPER, y las salidas donde se pueden oír las apps](https://raw.githubusercontent.com/wh01s17/evo8-linux/main/docs/img/otros.png)

## Instalación

Solo para la **Audient EVO 8** (no la EVO 4 ni la EVO 16). El control por USB
se probó con el firmware 1.4c.

Hay tres formas de instalarla. Elige una sola: si mezclas dos, los comandos
de una tapan a los de la otra. `evoctl --version` dice qué versión tienes.

### Arch Linux

**Instalar**

```sh
git clone https://github.com/wh01s17/evo8-linux
cd evo8-linux/packaging/arch
makepkg -si
```

Instala todo en el sistema y trae las dependencias, incluida la fuente de los
íconos. Después, desconecta y vuelve a conectar la EVO una vez.

**Actualizar**

```sh
cd evo8-linux/packaging/arch
git pull
makepkg -si
```

El paquete se compila siempre desde lo último de GitHub. `git pull` trae el
PKGBUILD al día, por si cambió.

**Desinstalar**

```sh
evoctl mezcla off
sudo pacman -Rns evo8-linux-git
```

`evoctl mezcla off` va antes: desactiva el micrófono virtual en tu usuario.

### Otras distribuciones (pipx)

**Instalar**

```sh
pipx install "evo8-linux[gui,usb]"
evoctl setup
```

pip solo instala Python. `evoctl setup` copia a tu usuario lo demás: la
config y el servicio del micrófono virtual, el servicio que restaura los
ajustes al conectar la EVO y la entrada del menú. Para la regla udev (control
por USB sin root) te da el comando `sudo` exacto. También avisa si falta algo
del sistema (PipeWire, WirePlumber, `pactl`, `amixer` o la fuente
*JetBrainsMono Nerd Font*) y si el portal de escritorio quedó con 0 µs de
tiempo real (ver [Si el audio se corta](#si-el-audio-se-corta)).

**Actualizar**

```sh
pipx upgrade evo8-linux
evoctl setup
```

`evoctl setup` va después de cada actualización: deja al día los archivos que
copió a tu usuario.

**Desinstalar**

```sh
evoctl setup --remove
pipx uninstall evo8-linux
sudo rm /etc/udev/rules.d/70-audient-evo8.rules
```

`evoctl setup --remove` apaga el micrófono virtual y quita los archivos de tu
usuario. La regla udev la pusiste con `sudo`, así que se quita igual.

### Desde el código

Requisitos: PipeWire + WirePlumber, `pactl`, `amixer`, Python ≥ 3.11,
`python-pyusb`, `pyside6`, `qt6-svg` y *JetBrainsMono Nerd Font*
(`ttf-jetbrains-mono-nerd`).

**Instalar**

```sh
git clone https://github.com/wh01s17/evo8-linux
cd evo8-linux
make install      # evoctl y evo8-mixer en ~/.local/bin, apuntando a esta carpeta
sudo make udev    # control por USB sin root
```

**Actualizar**

```sh
cd evo8-linux
git pull
make install
```

Los comandos y la config de PipeWire apuntan a la carpeta, así que `git pull`
basta para ellos. `make install` actualiza las copias: los servicios y la
entrada del menú.

**Desinstalar**

```sh
cd evo8-linux
make uninstall
sudo rm /etc/udev/rules.d/70-audient-evo8.rules
```

### Primeros pasos

1. Pon la EVO 8 en el perfil **Pro Audio**, desde la pestaña APPS Y LLAMADAS
   (columna PERFILES) o con
   `evoctl profiles set alsa_card.usb-Audient_EVO8-00 pro-audio`.
2. Si quieres el micrófono virtual, enciéndelo con el interruptor de la
   pestaña MICRÓFONO VIRTUAL o con `evoctl mezcla on`. Viene apagado.
3. En la app, elige **Mezcla** como micrófono. Si la app tiene supresión de
   ruido o control automático de ganancia, desactívalos: alteran la música
   que mandas por Compartido.

### Al actualizar o desinstalar

- Reabre la ventana para usar la versión nueva.
- Si la actualización cambió el micrófono virtual y lo usas, apágalo y
  enciéndelo para cargarlo: `evoctl mezcla off && evoctl mezcla on`. No corta
  el resto del audio. El [CHANGELOG](https://github.com/wh01s17/evo8-linux/blob/main/CHANGELOG.md)
  avisa cuando hace falta.
- **Desde la versión 0.2 o anterior**, la Mezcla estaba dentro de PipeWire y
  no se podía apagar. Tras actualizar (y `evoctl setup` con pipx), reinicia
  PipeWire una vez (corta el audio un momento):
  `systemctl --user restart pipewire pipewire-pulse wireplumber`. Con pipx o
  desde el código queda encendida como antes; con el paquete de Arch,
  enciéndela con `evoctl mezcla on`.
- Desinstalar no borra tus ajustes guardados (ganancias, retardo, preamps y
  mezcla interna). Si no vas a volver a instalarla:
  `rm -r ~/.local/state/evo8`.

## Uso

### La ventana

`evo8-mixer`, o *Mezclador EVO 8* en el menú de aplicaciones. Las pestañas
están descritas en [Qué hace](#qué-hace); estos controles valen en todas:

- **Volver al estándar**: 󰑐 junto al control, o doble clic en el fader o en
  el control deslizante.
- **Escribir el valor**: en ENTRADAS Y SALIDAS, un clic en los dB del PRE o del
  volumen de una salida permite escribirlos. Se ajustan al rango del control
  (el preamp, −8 a +50 dB) en pasos de 0,5 dB. Enter o un
  clic afuera aplican; Esc cancela.
- **Rueda del mouse**: sobre un control, sube o baja su valor. Dentro de una
  lista o una pestaña que se desplaza solo la desplaza, para no cambiar un
  volumen sin querer.
- **Listas largas** (perfiles, apps, micrófonos, salidas): se desplazan solas,
  con su barra a la vista. Si no caben todas las apps en una fila, ocupan más.
- **Silenciar**: el ícono del parlante (**M** en las entradas), o clic derecho
  en el fader.
- **Solo**: **S** deja sonando esa entrada y calla las demás; otro clic lo
  quita. Con varias en S suenan todas ellas.
- **Íconos**: un clic en la esquina de una entrada (＋) elige qué hay conectado:
  micrófono, guitarra, teclado, consola… Se ve en todas las pestañas.
- **Ayuda**: cada control explica qué hace en un globo al pasar el mouse.

`evo8-mixer --mezcla`, `--evo` y `--otros` abren directo en MICRÓFONO VIRTUAL,
ENTRADAS Y SALIDAS y OTROS DISPOSITIVOS. Hay
una sola ventana: volver a lanzarla la trae al frente.

### La línea de comandos

```sh
# Preamps, salidas, monitor y perfiles (sin cortes)
evoctl preamp set 2 24.5          # preamp de la entrada 2 en dB
evoctl output get                 # volumen de cada salida de la EVO en dB
evoctl output set 2 -20           # audífonos 2 (y salidas 3-4) a -20 dB
evoctl output mute 1 toggle       # silenciar audífonos 1 o devolverle su volumen
evoctl monitor input 1 on         # escuchar la entrada 1 en la salida
evoctl profiles list              # perfiles de cada tarjeta

# Micrófono virtual (sin cortes)
evoctl mezcla on                  # encenderlo (queda así al reiniciar); off para apagarlo
evoctl mezcla status              # on, off, failed, missing o legacy
evoctl mezcla add 3               # sumar la entrada 3 (remove para quitarla)
evoctl mezcla add fifine          # sumar otro micrófono, por parte de su nombre
evoctl mezcla inputs              # entradas en la Mezcla: [1,2,3]; mics para los otros
evoctl mix get                    # ganancias: [entrada 1, 2, Compartido L, R, entrada 3, 4]
evoctl mix set 1 0.8              # entrada 1 al 80 % (lineal, 0..4)
evoctl share list                 # apps que están en Compartido
evoctl share on <node-id>         # mandar una app a Compartido
evoctl delay set 40               # retrasar Compartido 40 ms hacia la Mezcla
evoctl calibrate --apply          # medir el desfase tocando sobre un click
evoctl monitor toggle             # escuchar la Mezcla completa
evoctl apply                      # restaurar lo guardado (lo hace solo al encender la Mezcla)

# Otros dispositivos (sin cortes)
evoctl devices list               # micrófonos, salidas y entradas de REAPER
evoctl devices reaper fifine on   # grabar ese micrófono en REAPER
evoctl devices connect            # reconectar a REAPER los elegidos
evoctl devices use evo            # oír las apps por la EVO

# Hardware de la EVO (cada comando corta el audio ~0,1 s)
evoctl hw input phantom 2 on      # 48 V en la entrada 2
evoctl hw input mute 3 on         # silenciar la entrada 3 en la EVO
evoctl hw loopback set pc12       # loop-back = lo que suena por las salidas 1-2
evoctl hw mix get                 # mezcla interna (dB)
evoctl hw mix set 1 1 -6          # entrada 1 → salida 1 a -6 dB
evoctl hw mix set 5 3 off         # PC 1 → salida 3 apagado
evoctl hw restart                 # reiniciar la EVO y devolverle sus ajustes (~1 s)

evoctl --help                     # todos los comandos
```

La salida es JSON o un valor por línea, para usarla en scripts o en una barra
de escritorio.

### Si el audio se corta

- **La EVO no suena o no responde**: en la pestaña ACERCA DE, *Reiniciar la
  EVO 8* (o `evoctl hw restart`). Corta su audio cerca de un segundo y le
  devuelve sus ajustes, menos los 48 V, que nunca se encienden solos. No le
  quita la corriente: si sigue igual, desconecta y vuelve a conectar su cable
  USB.
- **PERFILES pide Pro Audio cada vez, o no hay medidores en las entradas**:
  mira si `pactl list short cards` muestra la EVO terminada en `.2`. Podía pasar
  al reiniciarla con la versión 0.9.0. Se arregla cerrando sesión o con
  `systemctl --user restart wireplumber` (corta el audio un momento).
- **Se corta en todas las apps y los reproductores se cierran solos** (mpv
  muere y vuelve a abrir): suele ser el portal de escritorio. Si `rtkit` se
  instaló con la sesión ya abierta, el portal se queda informando 0 µs de
  tiempo real y el kernel mata cada programa de audio que pide tiempo real.
  `evoctl setup` lo detecta. Se arregla con
  `systemctl --user restart xdg-desktop-portal` (o cerrando sesión) y
  volviendo a abrir esos programas.
- **Con un monitor encendido** (de entrada o de la Mezcla): el monitor baja la
  latencia de *todo* PipeWire (quantum 128). En una salida Bluetooth no lo
  hace, porque esa salida necesita búferes grandes y se entrecortaría; ahí el
  monitor funciona igual, con la latencia propia del Bluetooth.

## Cómo funciona

![Diagrama: arriba, el audio. Las entradas de la EVO y los otros micrófonos que elijas y Compartido se suman en mezcla.suma, que aplica la sincronía y las ganancias y entrega el micrófono virtual Mezcla a cualquier app; Compartido también va a la salida para que lo escuches, y el monitor lleva la Mezcla o una entrada a la salida. Abajo, el control. La ventana y evoctl usan la librería evo8, que ajusta PipeWire y ALSA al instante y habla por USB con la EVO para la mezcla interna, el loop-back, el phantom y el silencio.](https://raw.githubusercontent.com/wh01s17/evo8-linux/main/docs/img/como-funciona.svg)

Cada parte se controla por un camino distinto:

- **Las apps y las llamadas** son PipeWire y ALSA: volúmenes, monitor y perfiles con
  `pactl` y `pw-link`, y el preamp y el volumen de las salidas de la EVO con
  `amixer`. Todo cambia al instante, sin
  cortes.
- **El micrófono virtual** es un proceso aparte de PipeWire, el servicio de
  usuario `evo8-mezcla.service` (`pipewire -c evo8-mezcla.conf`). Crea
  **Compartido** (una salida virtual), **mezcla.suma** (un *filter-chain* que
  retrasa Compartido y aplica una ganancia por canal) y la **Mezcla** (el
  micrófono). Encenderlo es activar el servicio; apagarlo, detenerlo. Como no
  vive dentro del daemon, ninguna de las dos cosas reinicia PipeWire. Las
  cuatro entradas están siempre conectadas a la suma: las que no elegiste van
  con ganancia 0, por eso agregarlas o quitarlas es instantáneo.
  Los otros micrófonos ocupan cuatro lugares vacíos cuyo origen se cambia en
  vivo.
- **El hardware de la EVO** no pasa por PipeWire. Se controla con peticiones
  USB estándar de audio (UAC2) que el kernel no expone. Linux no deja
  enviarlas mientras el driver de audio tiene la interfaz, así que evo8-linux
  suelta el driver, envía y lo devuelve. El audio se corta ~0,1 s; por eso la
  ventana agrupa los cambios y espera a que pulses *Aplicar a la EVO*.

El protocolo USB y lo verificado en el dispositivo están en
[`docs/protocolo-usb.md`](https://github.com/wh01s17/evo8-linux/blob/main/docs/protocolo-usb.md).

## El repositorio

| Ruta | Qué hay |
|---|---|
| [`src/evo8/`](https://github.com/wh01s17/evo8-linux/tree/main/src/evo8) | La librería y `evoctl`. Apps y llamadas: `pw.py`, `monitor.py`, `apps.py`, `profiles.py`, `alsa.py` (preamps y volumen de las salidas). Otros dispositivos y REAPER: `devices.py`. Micrófono virtual: `mix.py` (encendido, entradas, ganancias, sincronía) y `calibrate.py`. Hardware: `usb.py`, `hw.py`, `restart.py`. `evoctl setup`: `user_setup.py` |
| [`src/evo8/gui/`](https://github.com/wh01s17/evo8-linux/tree/main/src/evo8/gui) | La ventana: PySide6 y QML (`SystemPage`, `MezclaPage`, `HardwarePage`, `DevicesPage`, `AboutPage`) |
| [`src/evo8/data/`](https://github.com/wh01s17/evo8-linux/tree/main/src/evo8/data) | Config de PipeWire (`evo8-mezcla.conf`: el micrófono virtual), servicios de systemd, regla udev, entrada del menú e ícono |
| [`packaging/arch/`](https://github.com/wh01s17/evo8-linux/tree/main/packaging/arch) | El PKGBUILD |
| [`docs/`](https://github.com/wh01s17/evo8-linux/tree/main/docs) | El protocolo USB de la EVO 8 (`protocolo-usb.md`) y las imágenes de este README |
| [`tools/`](https://github.com/wh01s17/evo8-linux/tree/main/tools) | Generador del diagrama, notas de versión y scripts de ingeniería inversa |
| [`plan.md`](https://github.com/wh01s17/evo8-linux/blob/main/plan.md) | Arquitectura, estado y próximos pasos |
| [`CHANGELOG.md`](https://github.com/wh01s17/evo8-linux/blob/main/CHANGELOG.md) | Cambios de cada versión |
| [`PUBLISH.md`](https://github.com/wh01s17/evo8-linux/blob/main/PUBLISH.md) | Cómo publicar una versión |

Los tests corren con `make test`, sin necesidad de tener la EVO conectada.

## Advertencia

Proyecto independiente, sin relación con Audient. EVO es una marca de
Audient. El control por USB se basa en ingeniería inversa para
interoperabilidad y no incluye código ni binarios de Audient. Se probó en una
EVO 8 con firmware 1.4c. Úsalo bajo tu responsabilidad: si la interfaz deja de
responder, desconéctala y vuelve a conectarla.

## Licencia

MIT
