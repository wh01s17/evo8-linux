# evo8-linux — plan del proyecto

Documento de traspaso: con esto cualquier agente (o persona) puede retomar el
proyecto sin el historial de la conversación. Mantenerlo al día al cerrar cada
etapa.

---

## 1. Objetivo

Reemplazar en Linux lo que hace **EVO Control** (la app oficial de Audient para
Windows/macOS) para la interfaz **Audient EVO 8**, y sumar lo que hace falta
para **dar clases de guitarra por videollamada** (Google Meet en Chrome):

1. Un micrófono virtual (**Mezcla**) con guitarra + voz + audio compartido
   (YouTube, metrónomo, backing tracks), con ganancias ajustables en vivo.
2. Escucharse sin latencia (monitor por hardware o por software).
3. Sincronía entre la música compartida y lo que se toca encima.
4. Control del hardware de la EVO: mezcla de monitoreo interna, loop-back,
   preamps, y lo que falte de EVO Control.
5. Una ventana de mezclador (estilo consola) y un CLI (`evoctl`).

Prioridad del usuario: **mantener las funciones del driver original** de la
forma más mantenible. Por eso todo vive en una librería Python; la interfaz es
un cliente delgado.

---

## 2. Contexto del usuario y del equipo

- Arch Linux, PipeWire + WirePlumber, Hyprland, shell propio en Quickshell
  ("wh01s17", dotfiles en `~/dotfiles`, gestionados con stow).
- Audient **EVO 8** (USB 2708:0007, firmware bcdDevice 1.4c), perfil de tarjeta
  **Pro Audio** (obligatorio: expone las entradas por separado).
- Entrada 1: pedal Mooer GE150 (guitarra, directo a la interfaz).
  Entrada 2: micrófono SE X1A (48 V). Audífonos M50x en la salida de
  audífonos 1 (sigue a las salidas 1-2).
- El usuario habla español. **Toda la interfaz y los mensajes van en español.**

### Reglas de producto que pidió el usuario (respetarlas)

- Nombres **directos y simples** de lo que hace cada cosa; nada de nombres o
  descripciones "de clases" (no "Alumno", "Clase", etc.).
- Las entradas se rotulan **solo por número** ("Entrada 1", "IN 1"), nunca
  "Guitarra"/"Micro": los puertos pueden cambiar.
- El monitor siempre suena por la **salida seleccionada** (la por defecto).
- **Uso general.** evo8-linux es el control de la EVO 8 y un mezclador para
  Linux; el micrófono virtual (la Mezcla) es una opción más, para cualquier
  app. No atar textos de la app ni de la documentación a un uso concreto
  («llamada», «clase», Meet, «calidad de teléfono»…). Los ejemplos de apps van
  juntos y variados (OBS, un DAW, Discord, el navegador).
- **No aludir a la app oficial de Audient** en textos para el usuario (app,
  README, changelog, paquete): nada de «como en EVO Control». Solo la
  documentación técnica (`docs/protocolo-usb.md`, comentarios del código,
  §3.4 y ingeniería inversa de este plan) la nombra, como fuente del
  protocolo y de las reglas de seguridad del USB.
- Cada control de la ventana tiene un botón **󰑐 restablecer** a su valor
  estándar.
- Los archivos Python no deben pasar de **1000 líneas** (dividir en módulos).
- **Tres partes separadas** (pedido del 2026-11-27): el hardware de la EVO,
  el sonido del PC y el micrófono virtual. Cada una con su pestaña, y el
  micrófono virtual **opcional**, con un interruptor que lo apaga del todo.
  Nada del sonido del PC debe depender de que la Mezcla esté encendida.
- En la ventana, nombrar por lo que es («APPS», «AUDÍFONOS 1»), no por «PC»:
  «suena en el PC» se entendía como la tarjeta de sonido del PC (2026-12-28).

---

## 3. Arquitectura

```
                ┌──────────────── evo8 (librería Python) ────────────────┐
 evoctl (CLI) ──┤ pw.py       pw-dump / pw-cli / pw-link / pactl wrappers   │
 ventana (Qt) ──┤ mix.py      Mezcla: encendido, ganancias, sincronía       │
 shell/barra  ──┤ monitor.py  monitor general y por entrada (enlaces)       │
                │ alsa.py     controles que ya expone el kernel (preamps)   │
                │ apps.py     apps → Compartido, perfiles de tarjeta        │
                │ calibrate.py medición de sincronía (click + onsets)       │
                │ usb.py      transporte UAC2 (suelta/devuelve el driver)   │
                │ hw.py       loop-back y mezcla interna (unidades 51, 60)  │
                │ profiles.py perfiles de tarjeta curados                   │
                │ about.py    versión, firmware (sysfs), instalación        │
                │ gui/        ventana PySide6: backend.py (QObject + worker │
                │             thread), snapshot.py (pactl JSON → modelo),   │
                │             meters.py (pw-record --raw), qml/             │
                │ state.py    estado persistente (~/.local/state/evo8)      │
                └───────────────────────────────────────────────────────────┘
 src/evo8/data/    config de PipeWire, udev, servicio, .desktop, ícono
```

### 3.1 Micrófono virtual: grafo de audio (src/evo8/data/pipewire/evo8-mezcla.conf)

- **No es un drop-in del daemon** (lo era hasta 0.2: `pipewire.conf.d/20-mezcla.conf`,
  siempre encendido). Es una config completa de cliente que corre
  `evo8-mezcla.service` (`pipewire -c evo8-mezcla.conf`, como el
  `filter-chain.service` de PipeWire): `BindsTo=pipewire.service`,
  `WantedBy=pipewire.service`. **Habilitado = encendido**: arranca con
  PipeWire y también tras reiniciarlo. `evoctl mezcla on|off` =
  `systemctl --user enable|disable --now`; no reinicia PipeWire ni corta otro
  audio. `ExecStartPost=-evoctl apply --wait` restaura ganancias, retardo y
  escucha.
- `mix.service_status()`: `on`, `off`, `failed`, `missing` (sin unidad) o
  `legacy` (nodos presentes sin el servicio = drop-in viejo cargado; no se
  puede apagar hasta reiniciar PipeWire). Apagar corta antes el monitor de la
  Mezcla (deshace el silencio de la escucha y el quantum).
- Migración: `evoctl setup` borra el drop-in viejo copiado y hace
  `systemctl --user enable` (sin `--now`, para no duplicar nodos) → tras
  reiniciar PipeWire vuelve encendida. `make install` igual con su enlace. El
  paquete de Arch solo avisa (pacman ya quita el archivo).
- Instalación nueva: apagado.


```
EVO capture AUX0/AUX1 ─► mezcla.entradas (loopback) ─► mezcla.suma FL/FR
Otro micrófono ─► mezcla.mic1-4 (loopback, async) ─► mezcla.suma FC/LFE/TC/RC
Apps ─► "Compartido" (sink virtual) ─► mezcla.compartido.escucha ─► salida por defecto
                                   └► mezcla.compartido (loopback) ─► mezcla.suma RL/RR
mezcla.suma = filter-chain: compL/compR (delay) ─► mix (Gain 1-4) ─► "Mezcla" (fuente mono)
```

- `mix:Gain 1/2` = entradas 1/2; `mix:Gain 3/4` = Compartido L/R (0.5 = -6 dB);
  `mix:Gain 5/6` = entradas 3/4 (al final, para no cambiar el significado de
  1-4 ni de lo guardado). El sink es de 10 canales: FL FR = entradas 1-2,
  RL RR = Compartido, SL SR = entradas 3-4; `mezcla.entradas` captura
  AUX0-AUX3. El builtin `mixer` admite 8 entradas.
- Entradas en la Mezcla (botón + y ✕, `evoctl mezcla add|remove`): las 4
  están siempre conectadas; la lista va en `state.json` (`inputs`, por
  defecto `[1, 2]`) y las que no están van con ganancia 0. Es solo un cambio
  de ganancia: instantáneo y sin que la Mezcla desaparezca.
- Otros micrófonos (`mix.set_mic`, `evoctl mezcla add NOMBRE`): un segundo
  `mixer` (`mics:Gain 1-4`, ganancias 7-10 de `mix.py`) entra por `mix:In 7`, y
  cuatro puentes `mezcla.mic1-4` llegan a FC LFE TC RC del sink. Elegir uno es
  cambiar el metadato `target.object` de su puente (por nombre: al volver a
  enchufarlo WirePlumber lo reconecta). Lugares en `state.json` (`mezclaMics`),
  niveles por micrófono (`micLevels`).
  - **`node.async = true` en la salida de esos puentes es imprescindible**: sin
    eso, un puente sin micrófono (vacío o desenchufado) frena el sumador y la
    Mezcla entera queda muda. Cuesta un quantum de retardo (medido: 10,67 ms
    con 512). `mezcla.entradas` no lo lleva: sin la EVO la Mezcla no suena.
  - Al quitar uno no basta con borrar el destino: con `node.linger` el enlace
    viejo queda y el micrófono sigue abierto; hay que desconectarlo.
  - Con la Mezcla encendida, los elegidos se abren siempre que la EVO esté
    sonando (igual que sus entradas), aunque ninguna app use la Mezcla.
  - Micrófonos USB y cambios de quantum (el monitor fuerza 128; REAPER pide el
    suyo): PipeWire reabre el dispositivo y a veces queda desenganchado del
    reloj de la EVO, resincronizando ~250 veces por segundo (columna ERR de
    `pw-top`; `follower delay … resync` en el registro). Medido con el FIFINE:
    ~6 de 47 cambios. Ni más `headroom` ni un `period-size` fijo lo arreglan y
    `disable-tsched` lo empeora; `api.alsa.disable-batch = true` sí (ninguno sostenido en 44).
    Se pone en vivo por Props (`pw.steady_usb_mics`) a los micrófonos USB
    elegidos para la Mezcla o REAPER; se pierde al desenchufar y se repone.
  - Una config anterior en marcha no tiene los lugares: `gains()` devuelve 6 y
    la ventana pide apagar y encender.
- `compL/compR:Delay (s)` = compensación de sincronía (solo hacia la suma).
- Las posiciones del sink deben ser estándar (FL FR RL RR): con AUX0/AUX1 el
  filter-chain entregaba silencio.
- Los puentes con destino fijo usan `node.dont-fallback` + `node.linger` (esperan
  a que vuelva el destino) y `state.restore-props = false` (WirePlumber no debe
  restaurar silencios/volúmenes viejos).
- `pipewire-pulse.conf.d/20-bloquear-volumen-micro.conf`: quirk
  `block-source-volume` para chrome/chromium/firefox (el AGC de Meet bajaba el
  micrófono).
- Los parámetros del filter-chain se pierden al reiniciar PipeWire →
  `evoctl apply` los restaura desde `~/.local/state/evo8/state.json`.

### 3.2 Monitor (monitor.py)

- General: `pw-link Mezcla:capture_MONO` → primeros 2 puertos `playback_*` de la
  salida por defecto; silencia `mezcla.compartido.escucha` (ya va en la mezcla) y
  fuerza `clock.force-quantum` = 128 (`EVO8_MONITOR_QUANTUM`), salvo si la
  salida es Bluetooth (`bluez_output.*`): el quantum es global y ahí
  entrecortaba todo. `status` lo revisa también con el general encendido.
  El quantum se baja **antes** de enlazar: un micrófono que no es de la EVO
  chasquea mientras se reacomoda (medido con el FIFINE: casi siempre los
  primeros 0,1 s, a veces hasta 1,1 s; con la EVO sola, nada). Con uno en la
  Mezcla se esperan 1,2 s (`SETTLE_S`); `evo8-monitor-starting` evita que otro
  proceso devuelva el quantum durante la espera.
- Por entrada: enlaza `…pro-input-0:capture_AUXn` a la salida; las entradas
  pedidas se guardan en `$XDG_RUNTIME_DIR/evo8-monitor-inputs`; mientras el
  general está encendido se suspenden.
- **Regla crítica**: los enlaces se sincronizan tocando solo lo que difiere
  (`_sync_port`). Re-enlazar lo ya enlazado dispara cambios en el nodo de salida;
  el shell llama a `follow` en esos cambios y se formaba un **bucle** que
  re-enlazaba varias veces por segundo (probable causa de xruns en una clase).
- `pw-link --wait` al enlazar, para que la lectura siguiente vea el enlace.
- `status` se auto-repara (marcador en `$XDG_RUNTIME_DIR/evo8-monitor`).
- Tiempo real (`rt.py`): si `xdg-desktop-portal` arrancó antes de que rtkit
  existiera, informa `RTTimeUSecMax` = 0 y PipeWire deja a los clientes con
  RLIMIT_RTTIME 0: el kernel mata con SIGKILL a mpv y compañía al azar (cortes
  de audio). `evoctl setup` lo detecta; arreglo: reiniciar el portal.

### 3.3 Ventana (src/evo8/gui)

- `backend.Backend` es el objeto `mixer` en QML: propiedades `model`,
  `meters`, `hardware` (QVariant) y slots de escritura.
- Todo lo lento corre en un único hilo de trabajo, en orden. Sondeo: 1 s para
  pactl (dispositivos, streams, volúmenes), 3 s para ganancias, retardo,
  preamps, monitor y perfiles. Las escrituras se aplican al modelo al instante,
  se agrupan 60 ms por clave y el valor sondeado de esa clave se ignora 1,5 s.
- Volúmenes en la escala de PulseAudio (raw/65536), como pavucontrol.
- Pestañas: APPS Y LLAMADAS (`SystemPage.qml`, antes SONIDO DEL PC: solo los
  programas, sin preamp
  ni salidas físicas, que se confundían con las de la EVO; entradas con volumen de
  canal de la fuente `pro-input-0`, S y M (`gui/inputs.py`: silencio = canal a
  0), ícono (`icons.js`), medidor y monitor; apps; volumen de todas las apps;
  perfiles), MICRÓFONO VIRTUAL (`MezclaPage.qml`: interruptor arriba;
  encendido, ganancias 1-2, COMP con OÍR/SINC/Calibrar, `AppShare.qml` para
  mandar apps a Compartido, MEZCLA con su monitor), ENTRADAS Y SALIDAS
  (`HardwarePage.qml`, antes EVO 8: vista Diagrama (`IoDiagram.qml`) con
  entradas, salidas (*Avanzado* en cada una: un nivel por fuente, celdas de la mezcla interna, en
  espera hasta «Aplicar») y un cable por fuente que suena en cada una; vista Mezcla
  fina con la mezcla interna y Avanzado), OTROS DISPOSITIVOS
  (`DevicesPage.qml`, `devices.py`), ACERCA DE.
  `--mezcla` / `--evo` / `--otros` abren en esas pestañas.
- Medidores: un `pw-record --raw` por fuente, con `node.name = evo8.meter.*`:
  las 4 entradas de la EVO directo (`--channel-map AUX0..3`, **no pasivo**,
  para que se muevan con la Mezcla apagada; mezcla.suma 10 canales y Mezcla
  1 canal (pasivos). Todos con `node.dont-fallback`, `node.linger` y
  `node.dont-move`: sin su destino esperan y al volver se reconectan. Sin el
  primero WirePlumber los manda al micrófono predeterminado, y si es el de unos
  audífonos Bluetooth los baja a calidad de llamada (pasó el 2026-12-29 con un
  JBL). Sin `linger` cierra el stream ("defined target not found"). Sin
  `dont-move`, a un stream conectado a la fuente predeterminada le anota
  `target.node = -1` (seguir a la predeterminada) y ya no busca la EVO.
- **Nombre de la tarjeta**: si la EVO se va antes de que WirePlumber termine de
  crearla, `monitors/alsa.lua` (0.5.21) no libera su nombre y queda como
  `…EVO8-00.2` **hasta reiniciar WirePlumber**: pierde el perfil Pro Audio y
  nadie encuentra `pro-input-0`. Reconectar el cable no lo arregla. Por eso
  `usb.session()` espera a ver la tarjeta antes de soltarla, y `hw.restart()`
  hace todo en una sola sesión.
- Hardware: cambios en espera; "Aplicar a la EVO" hace una sola sesión USB y
  relee. El último estado leído se guarda en `state.json` (`hw`).
- Reiniciar la EVO 8 (`restart.py`, `RestartEvo.qml` en ACERCA DE, `evoctl hw
  restart`): reset estándar del puerto USB, sin peticiones de clase y sin
  cortar la corriente. Antes lee los niveles **en vivo** (la perilla los cambia
  sin que `state.json` se entere) y después los repone, los volúmenes de salida
  primero. Los 48 V no se reponen: se avisa. Probado con la EVO sana y sin
  sonar (firmware 1.4c, 5 seguidos el 2026-12-29): ~0,75 s, vuelve con el mismo
  nombre, perfil, volúmenes y preamps, y no dispara `evo8-restore`. Falta verlo
  con la EVO colgada, con 48 V y con el monitor encendido.
- QML sin dependencias del shell: `Theme.qml` (singleton), `PixelSlider`,
  `Toggle`, `Segments`, `Pill`, `Level`, `ValueField`, `GlyphButton`,
  `VMeter`, `Strip`, `StripGroup`, `ScrollList`, `CardProfiles`, `AppShare`,
  `IoDiagram`, y una página por pestaña (`SystemPage`, `MezclaPage`,
  `HardwarePage`, `DevicesPage`, `AboutPage`).
- ACERCA DE (`about.py`): solo lee archivos (metadatos, sysfs para el
  firmware, rutas de config). No habla con la EVO por USB, salvo su botón Reiniciar. La versión sale
  de `evo8.__version__` (pyproject la toma de ahí); `evoctl --version`.
- Las pestañas reciben el tamaño del contenedor mediante anclas. Los
  `ScrollView` calculan el tamaño de su contenido a partir del espacio
  disponible. Con `StackLayout` las vistas juntas bloqueaban Qt antes del
  primer fotograma. `make test` comprueba el arranque y el paso por cada
  pestaña si está instalado PySide6.
- **Desplazamiento**: a su tamaño normal cada pestaña cabe entera; lo que crece
  (perfiles, apps, micrófonos, salidas) va en un `ScrollList`, que se desplaza
  solo. Con la ventana angosta los grupos pasan abajo, no hacia el lado. La
  rueda no mueve un `PixelSlider` que está dentro de algo que se desplaza.
- Se cambia de pestaña con `opacity` + `enabled`, **no** con `visible`:
  `visible` avisa a los ~2000 elementos de la página y cada `Row`/`Column` de
  celdas (faders de puntos, medidores) se reordena una vez por hijo. Medido:
  ~450 ms por cambio con `visible`, ~20 ms así. Nada sobre las pestañas debe
  cambiar de altura al cambiar de pestaña: todas las tiras se recalcularían
  (por eso ya no hay línea de leyenda; lo explican los globos de ayuda,
  `faderTip` y `tip` de `StripGroup`). En reposo no gasta más CPU: el renderer se
  salta los nodos con opacidad 0.
- Instancia única por `QLocalServer`: un segundo `evo8-mixer` manda `raise`
  y espera `ok` (1 s). Si la ventana anterior está colgada, el kernel igual
  acepta la conexión, por eso se exige la respuesta; sin ella se abre otra.
  Así quedaba muerto el botón "Abrir mezclador" de la barra cuando la ventana
  se congelaba. El servidor lee el pedido antes de responder: cerrar un
  socket Unix con datos sin leer resetea al cliente y pierde el `ok`.

### 3.3.1 Otros dispositivos y REAPER (devices.py)

- REAPER con JACK toma al abrir los puertos de captura en el orden de
  `jack_get_ports`: los 6 de la EVO y luego el primer micrófono que haya (la
  webcam). `plan_reaper` (puro, con tests) le da a cada micrófono elegido una
  entrada propia desde la 7 y solo desplaza a micrófonos que nadie pidió;
  nunca toca otros enlaces ni comparte una entrada.
- Los enlaces viven en PipeWire; `sync_reaper` repone los que falten en el
  sondeo de 3 s de la ventana. Los elegidos van en `state.json` (`reaperMics`).
- Confirmado con REAPER 7.86 (puertos `REAPER:inN`): con 8 entradas toma la
  webcam en la 7-8 y el K690 elegido la reemplaza en la 7. El menú de entradas
  de REAPER nombra cada una por el puerto que tomó al abrir y puede quedar con el
  de la webcam: por eso la pestaña dice que hay que guiarse por el número.

### 3.4 Control del hardware por USB (usb.py, hw.py)

Detalle completo en `docs/protocolo-usb.md`. Resumen:

- EVO Control usa **peticiones UAC2 de clase estándar** a la interfaz 0:
  `bmRequestType 0x21/0xA1`, `bRequest` CUR(1)/RANGE(2),
  `wValue = (selector<<8)|canal`, `wIndex = (unidad<<8)|0`.
- Linux bloquea peticiones de clase a la interfaz 0 mientras `snd-usb-audio` la
  tiene (`EBUSY`). `usb.session()` suelta el driver de las interfaces 0-2,
  reclama la 0, envía, y reengancha la 0 (el driver vuelve a tomar 1-2).
  Retención medida: **~0,12 s**; la tarjeta y la Mezcla vuelven solas.
- **NUNCA** enviar peticiones de clase a la interfaz 3 (DFU): colgó el firmware
  y la EVO cayó del bus; solo se recuperó desconectando el USB.

| Unidad | Qué es | Estado |
|--------|--------|--------|
| 51, selector 6 | Ruteo de captura (1 byte/canal 0-5). Fuentes 0-5 = entradas, 6-11 = PC 1-6. Fábrica `[0,1,2,3,10,11]` | **Confirmado con audio** |
| 60, selector 1 | Mezcla de monitoreo 10×4, canal = `entrada*4+salida`, s16 dB×256, -128 = off | **Lectura/escritura confirmadas**; orden de entradas por confirmar con audio |
| 58 | Controles por entrada, 4 bytes, canal = entrada-1: CS0 phantom 48 V, CS1 ganancia (dB×256), CS2 mute, CS3 link estéreo, CS4 bitmask (bit0 Smart Gain) | CS0, CS1 y CS2 **confirmados** (phantom con el botón físico; mute escritura/lectura); CS3/CS4 según la app |
| 59 | Salida, 4 bytes: CS0 volumen (dB×256), CS1 mute (según la app). Lee CS0=-127 dB y CS2=1 sin interpretar | **CS ≥ 3 cuelga el firmware** |
| 11 / 10 | FU: preamp ("Mic Playback Volume") / volumen de salida ("EVO8  Playback Volume": canales 1-2 = audífonos 1 y salidas 1-2, 3-4 = audífonos 2 y salidas 3-4) | Ya en ALSA, sin cortes (`alsa.py`). **Confirmado** girando la perilla con cada salida elegida |
| 50, 57 | XU sin mapear (50 alimenta al Mixer Unit) | Pendiente |

Los selectores de los envoltorios de EVO.exe (0x6589e0…0x658f10) están
listados en `docs/protocolo-usb.md`; los de 0x485xxx-0x486xxx pertenecen al
MonitorController del EVO 16 (no aplica al EVO 8).

---

## 4. Estado actual

### Hecho

- Paquete `evo8` + CLI `evoctl` (equivalente probado de los scripts bash que
  había en los dotfiles; salidas JSON idénticas).
- Monitor general y por entrada, con el bug del bucle corregido.
- Calibración de sincronía (análisis probado con señal sintética: 85 ms → 85 ms).
- Transporte USB y `evoctl hw loopback get|set`, `evoctl hw mix get|set`.
- Tests (`make test`): parseo de pw-link/amixer, preamp, calibración,
  snapshot de la ventana, perfiles y la ventana (en un subproceso con límite
  de tiempo; requiere PySide6): arranque de todas las pestañas, que quepan a
  720, 960 y 1640 px, y que la rueda desplace las listas sin tocar volúmenes.
  El CI usa otras tipografías que esta máquina: un texto más ancho no debe
  empujar nada (ya frenó dos versiones).
- Repo público: https://github.com/wh01s17/evo8-linux
- Preamps guardados: la EVO vuelve a -8 dB tras un corte de energía;
  `evoctl apply` los restaura.
- **Ventana del mezclador** (`evo8-mixer`, PySide6 + QML en
  `src/evo8/gui/`): pestañas APPS Y LLAMADAS y MICRÓFONO VIRTUAL (ver §3.3;
  hasta 0.2 eran una sola, CONSOLA) y pestaña EVO 8 (loop-back y mezcla interna 10×4 con
  cambios en espera y "Aplicar a la EVO"). `evo8-mixer --evo` abre en la
  pestaña de hardware. App id Wayland: `evo8-mixer`. Una sola ventana;
  `EVO8_MIXER_INSTANCE=<nombre>` abre una instancia aparte (pruebas).
- **Logo** (aprobado por el usuario, opción B de tres): un 8 en píxeles con los
  colores de un medidor (rojo, ámbar, verde). Fuente única:
  `src/evo8/data/evo8-mixer.svg` (va en el paquete Python; `make install` y el
  PKGBUILD lo copian a `hicolor/scalable/apps`; `.desktop` usa
  `Icon=evo8-mixer`). Necesita `qt6-svg`, que `pyside6` no arrastra.

### En los dotfiles (`~/dotfiles`)

Migración hecha (commits 9e3a02b, 942f1bf, 2dd4ed4): el panel de audio de la
barra muestra "Abrir mezclador" solo si `evo8-mixer` está instalado, lo lanza
(una sola ventana; la enfoca con `hyprctl dispatch 'hl.dsp.focus(...)'`) y
llama a `evoctl apply; evoctl monitor follow` cuando reaparece `mezcla.suma`
y a `evoctl monitor follow` cuando cambia la salida. Se borraron los scripts
`wh01s17-audio-*` de la Mezcla, el plugin Quickshell `wh01s17.mixer` y la
copia de `20-mezcla.conf`. Hyprland: regla `class ^evo8-mixer$` flotante
1640×640. En `shell.json` quedan cambios ajenos del usuario: no commitearlos.

---

## 5. Próximos pasos (en orden)

1. **Confirmar el monitoreo de la guitarra**: con la mezcla interna en 0 dB
   (estado tras reconectar), preguntar al usuario si oye la entrada 1 directa.
   Si no, investigar unidades 58/59 (posible mute/monitor por entrada o bypass
   de salida).
2. **Mapear unidades 58 y 59** desde EVO.exe: leer los llamadores de
   `InputControlModel` (0x47c0a0…) y `OutputControlModel` (0x47ebc0…) y los
   envoltorios `FUN_00658cb0`, `0x658c80`, `0x658d00`, `0x658b40`. Probar
   primero con GET, después SET reversibles a volumen bajo.
3. **Hecho**: `evoctl hw input get|phantom|mute`, presets de mezcla interna
   en la ventana (fábrica, sin monitoreo directo, entradas 1-2 a audífonos) y
   `evoctl restore` + `evo8-restore.service` (lo arranca la regla udev con
   `SYSTEMD_USER_WANTS` al conectar la EVO): restaura preamps, mezcla interna y
   loop-back guardados. El phantom nunca se restaura solo. Requiere reinstalar
   la regla udev (`sudo make udev`).
   Pendiente: verificar con audio el orden de las entradas de la mezcla
   interna (apagar IN 1 → OUT 1-2 y escuchar).
4. **Ventana**: hecha, con el botón Calibrar en la tira COMP y los presets
   de la mezcla interna. Pendiente: atajos de teclado (hoy solo Esc cierra)
   y tema leído desde el shell wh01s17 si existe.
5. **Migrar los dotfiles**: hecho (ver §4).
6. **Ruta sin cortes (opcional, a futuro)**: que `snd-usb-audio` exponga el
   Mixer Unit 60 como controles ALSA. Los descriptores son válidos; averiguar
   por qué el kernel no crea los controles (recargar el módulo con
   `dyndbg` y mirar `dmesg`; requiere sudo y corta el audio). Posible parche o
   quirk upstream.
7. Calibrar la sincronía con el usuario tocando (`evoctl calibrate --apply`).
8. ~~Commit inicial y publicar el repo~~: hecho (ver §4).

---

## 6. Cómo trabajar

```
make test                          # tests sin hardware
PYTHONPATH=src python3 -m evo8.cli <comando>   # el CLI del checkout, sin instalar
EVO8_MIXER_INSTANCE=dev PYTHONPATH=src python3 -m evo8.gui.app   # la ventana del checkout, aparte
```

- **La máquina del usuario usa la versión publicada** (desde 2026-11-21):
  `pipx install "evo8-linux[gui,usb]"` + `evoctl setup`, como cualquier
  usuario. Los comandos están en `~/.local/bin` (pipx) y la barra de los
  dotfiles los llama por nombre. **No correr `make install` ahí**: sus
  lanzadores reemplazarían a los de pipx. Para probar cambios, usar el
  checkout sin instalar (arriba). Tras publicar una versión:
  `pipx upgrade evo8-linux && evoctl setup`. La regla udev
  (`/etc/udev/rules.d`) ya está instalada.
- `make install` / `sudo make udev` siguen sirviendo para desarrollar en otra
  máquina (enlaces al checkout).

- Paquete Arch: `packaging/arch/PKGBUILD` (`evo8-linux-git`, compila desde
  GitHub; `makepkg -si`). El servicio instalado usa `/usr/bin/evoctl`.
- CI (`.github/workflows/ci.yml`): tests en contenedor `archlinux`;
  `makepkg` del commit exacto + `namcap` + instalación y prueba de humo; y el
  wheel en Ubuntu (Python 3.11 y 3.13): `twine check`, instalación en un venv
  con `[gui,usb]`, tests contra el paquete instalado y `evoctl setup` en un
  home vacío.
- Archivos del sistema dentro del paquete (`src/evo8/data/`), para que pip los
  lleve. `evoctl setup` (`user_setup.py`) los copia al usuario (config de la
  Mezcla, drop-in de pipewire-pulse, servicios con la ruta absoluta de
  `evoctl`, `.desktop`, ícono),
  imprime el `sudo` de la regla udev y no reinicia PipeWire. No pisa una
  config que ya instala el sistema (`/usr/share/pipewire`) ni los enlaces de
  `make install`. `evoctl setup --remove` deshace.
- **Publicar una versión**: seguir `PUBLISH.md` (changelog, versión, tag).
  El tag `vX.Y.Z` dispara `.github/workflows/release.yml`: PyPI (trusted
  publishing, entorno `pypi`) y la release de GitHub con la sección de
  `CHANGELOG.md` (`tools/release_notes.py`). Última publicada: **0.10.0**
  (2026-12-29, https://pypi.org/project/evo8-linux/).
- Mientras se trabaja, anotar los cambios visibles en `## [Sin publicar]` de
  `CHANGELOG.md`.

### Reglas de seguridad con el hardware

- Antes de escribir algo nuevo: leer (GET) y anotar el valor original.
- Probar escrituras reversibles, a volumen bajo (tonos ≤ -30 dBFS), y
  restaurar al terminar. Avisar al usuario cuando algo suene.
- Agrupar escrituras en una sola `session()`: cada sesión corta el audio.
- Nunca durante una clase/llamada; nunca reiniciar PipeWire ni el shell si el
  usuario está en llamada.
- **Solo enviar peticiones (incluso GET) a selectores que EVO.exe usa.** Un
  GET a un selector inexistente (unidad 59, CS 3) no se rechaza: queda sin
  respuesta (`ETIMEDOUT`) y el firmware deja de atender el control; la tarjeta
  vuelve con `cannot get min/max` y sin nodos en PipeWire. Pasó dos veces.
- Si la EVO deja de responder (`-71`/`-110` en `journalctl -k`, o PipeWire
  sin "EVO8 Pro"), pedir al usuario que la desconecte y reconecte; no
  insistir con resets. Tras reconectar: preamps a -8 dB, mezcla interna en
  0 dB y quizá phantom apagado → `evoctl apply` restaura los preamps.

### Ingeniería inversa (para seguir mapeando)

- Instalador: `~/Downloads/EVO-v4.4.0a.exe` (NSIS) → `7z x` → `EVO/EVO.exe`
  (PE32, JUCE, SHA-256 `d49e1189…c0ce15`).
- Descompilación completa: REA (`npx -y rea-agents@6.9.0 decompile-all EVO.exe
  --output <dir> --provider ghidra`, con `GHIDRA_INSTALL_DIR=/opt/ghidra`);
  ~17 000 funciones, ~15 min.
- Vtables y llamadores: `tools/ghidra/DumpUacVtables.java` con
  `/opt/ghidra/support/analyzeHeadless <proj> evo -import EVO.exe
  -scriptPath tools/ghidra -postScript DumpUacVtables.java <salida.txt>`.
- Claves: `FUN_00658570(req, selector, canal, datos, largo)` = petición a una
  XU; `FUN_00658f10` = cruce del Mixer Unit; `FUN_00658ed0` = volumen de FU;
  constructores de modelos con el id de unidad (`FUN_00656310(…, 0x3a)` etc.).

### Convenciones de código

- Python ≥ 3.11, sin dependencias obligatorias (pyusb y PySide6 opcionales).
- Comentarios y docstrings en inglés; textos para el usuario en español.
- Salida del CLI apta para máquinas (JSON o un valor por línea); mensajes de
  error a stderr.
- Máximo 1000 líneas por archivo Python.
- Commits: Conventional Commits; el usuario decide cuándo commitear/pushear.
