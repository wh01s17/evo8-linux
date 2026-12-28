"""evoctl: command-line control of the Audient EVO 8 setup.

Output stays machine-friendly (JSON or one bare value per line) so the mixer
window and shell widgets can read it; messages for people go to stderr.
"""

from __future__ import annotations

import argparse
import json
import sys

from . import about, alsa, apps, calibrate, devices, mix, monitor


def _json(value) -> None:
    print(json.dumps(value, separators=(",", ":"), ensure_ascii=False))


def _remember_hw(result: dict) -> None:
    """Save what the EVO holds after a change, as the window does, so the
    restore at plug-in brings back this and not an older matrix."""
    import time
    from . import hw, state
    state.save("hw", hw.saved_form(result, time.strftime("%H:%M:%S")))


def _on_off(word: str) -> bool | None:
    return {"on": True, "off": False, "toggle": None}[word]


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="evoctl", description="Control del Audient EVO 8 y la Mezcla en Linux.")
    p.add_argument("--version", action="version", version=f"evo8-linux {about.version()}")
    sub = p.add_subparsers(dest="cmd", required=True)

    mz = sub.add_parser("mezcla", help="encender o apagar el micrófono virtual y elegir sus entradas")
    mzs = mz.add_subparsers(dest="action", required=True)
    mzs.add_parser("status", help="on, off, failed, missing (sin instalar) o legacy (instalación anterior)")
    for name, text in (("on", "encender (queda encendida al reiniciar)"), ("off", "apagar"),
                       ("toggle", "cambiar")):
        mzs.add_parser(name, help=text)
    mzs.add_parser("inputs", help="entradas de la EVO que están en la Mezcla, en JSON")
    mzs.add_parser("mics", help="otros micrófonos que están en la Mezcla, en JSON")
    for name, text in (("add", "agregar una entrada de la EVO u otro micrófono a la Mezcla"),
                       ("remove", "quitar una entrada o un micrófono de la Mezcla")):
        mzs.add_parser(name, help=text).add_argument(
            "input", help=f"entrada de la EVO (1-{mix.INPUTS}) o parte del nombre de otro micrófono")

    m = sub.add_parser("mix", help="ganancias de la Mezcla (1-2 entradas 1-2, 3-4 Compartido L/R, 5-6 entradas 3-4, "
                                   "7-10 otros micrófonos)")
    ms = m.add_subparsers(dest="action", required=True)
    ms.add_parser("get", help="todas las ganancias, en JSON")
    s = ms.add_parser("set", help="una ganancia, lineal 0..4")
    s.add_argument("n", type=int, choices=range(1, mix.GAIN_COUNT + 1))
    s.add_argument("gain", type=float)

    d = sub.add_parser("delay", help="compensación de sincronía de Compartido hacia la Mezcla")
    ds = d.add_subparsers(dest="action", required=True)
    ds.add_parser("get", help="retardo actual en ms")
    s = ds.add_parser("set", help="retardo en ms (0..500)")
    s.add_argument("ms", type=float)

    l = sub.add_parser("listen", help="nivel de escucha de Compartido")
    l.add_subparsers(dest="action", required=True).add_parser("save", help="guardar el nivel actual")

    ap = sub.add_parser("apply", help="restaurar lo guardado: ganancias, retardo, escucha y preamps")
    ap.add_argument("--wait", action="store_true", help="esperar a que aparezca la Mezcla (recién encendida)")
    sub.add_parser("restore", help="al conectar la EVO: preamps, mezcla interna y loop-back guardados")

    mo = sub.add_parser("monitor", help="escuchar la Mezcla o entradas sueltas por la salida")
    mos = mo.add_subparsers(dest="action", required=True)
    for name in ("status", "on", "off", "toggle", "follow"):
        mos.add_parser(name)
    mos.add_parser("inputs", help="una marca 0/1 por entrada, en JSON")
    s = mos.add_parser("input", help="monitorear una entrada sola")
    s.add_argument("n", type=int)
    s.add_argument("state", choices=("on", "off", "toggle"))

    pr = sub.add_parser("preamp", help="ganancia de preamp por entrada (dB)")
    prs = pr.add_subparsers(dest="action", required=True)
    prs.add_parser("get")
    s = prs.add_parser("set")
    s.add_argument("n", type=int)
    s.add_argument("db", type=float)

    ou = sub.add_parser("output", help="volumen de cada salida: 1 = audífonos 1 y salidas 1-2, 2 = audífonos 2 y salidas 3-4")
    ous = ou.add_subparsers(dest="action", required=True)
    ous.add_parser("get", help="niveles en dB y silencios, JSON")
    s = ous.add_parser("set", help="volumen en dB (-127..0)")
    s.add_argument("n", type=int, choices=range(1, alsa.OUTPUTS + 1))
    s.add_argument("db", type=float)
    s = ous.add_parser("mute", help="silenciar una salida o devolverle su volumen")
    s.add_argument("n", type=int, choices=range(1, alsa.OUTPUTS + 1))
    s.add_argument("state", choices=("on", "off", "toggle"))

    sh = sub.add_parser("share", help="enviar una app a Compartido o devolverla")
    shs = sh.add_subparsers(dest="action", required=True)
    shs.add_parser("list", help="node ids en Compartido, uno por línea")
    for name in ("on", "off"):
        shs.add_parser(name).add_argument("node_id")

    dv = sub.add_parser("devices", help="otros micrófonos y salidas, y cuáles se graban en REAPER")
    dvs = dv.add_subparsers(dest="action", required=True)
    dvs.add_parser("list", help="micrófonos, salidas y sus entradas en REAPER, JSON")
    dvs.add_parser("use", help="oír las apps en esta salida").add_argument("name", help="parte del nombre")
    s = dvs.add_parser("reaper", help="grabar un micrófono en REAPER, en su propia entrada")
    s.add_argument("name", help="parte del nombre")
    s.add_argument("state", choices=("on", "off"))
    dvs.add_parser("connect", help="volver a conectar a REAPER los micrófonos elegidos")

    pf = sub.add_parser("profiles", help="perfiles de las tarjetas de sonido")
    pfs = pf.add_subparsers(dest="action", required=True)
    pfs.add_parser("list")
    s = pfs.add_parser("set")
    s.add_argument("card")
    s.add_argument("profile")

    hw = sub.add_parser("hw", help="ajustes del hardware por USB (corta el audio ~1 s)")
    hws = hw.add_subparsers(dest="area", required=True)
    lb = hws.add_parser("loopback", help="fuente de los canales 5-6 de captura")
    lbs = lb.add_subparsers(dest="action", required=True)
    lbs.add_parser("get")
    lbs.add_parser("set").add_argument("source", help="loopback | pc12 | pc34 | in12 | in34")
    hi = hws.add_parser("input", help="phantom 48 V y mute por entrada")
    his = hi.add_subparsers(dest="action", required=True)
    his.add_parser("get", help="estado de las 4 entradas, JSON")
    for name in ("phantom", "mute"):
        s = his.add_parser(name, help=f"{name} de una entrada")
        s.add_argument("n", type=int)
        s.add_argument("state", choices=("on", "off"))
    hm = hws.add_parser("mix", help="mezcla de monitoreo interna (10 entradas × 4 salidas)")
    hms = hm.add_subparsers(dest="action", required=True)
    hms.add_parser("get", help="matriz en dB, JSON")
    s = hms.add_parser("set", help="un cruce: entrada (1-10) salida (1-4) dB u off")
    s.add_argument("input", type=int)
    s.add_argument("output", type=int)
    s.add_argument("db")

    hws.add_parser("restart", help="reiniciar la EVO 8 y devolverle sus ajustes (corta su audio ~1 s)")

    st = sub.add_parser("setup", help="instalar la config de PipeWire, el servicio y el menú en tu usuario (tras pip/pipx)")
    st.add_argument("--remove", action="store_true", help="quitar lo que instaló setup")
    st.add_argument("--dry-run", action="store_true", help="mostrar qué haría sin tocar nada")

    c = sub.add_parser("calibrate", help="medir la sincronía tocando sobre un click")
    c.add_argument("--apply", action="store_true", help="aplicar el valor medido")
    c.add_argument("--recording", help="analizar una grabación de 4 canales existente")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return _dispatch(args)
    except (mix.MixError, monitor.MonitorError, alsa.AlsaError, apps.AppsError,
            calibrate.CalibrationError, RuntimeError, ValueError) as e:
        print(str(e), file=sys.stderr)
        return 1


def _dispatch(a) -> int:
    if a.cmd == "setup":
        from . import user_setup
        return user_setup.run(remove_files=a.remove, dry_run=a.dry_run)
    if a.cmd == "mezcla":
        if a.action == "status":
            print(mix.service_status())
        elif a.action == "inputs":
            _json(mix.inputs())
        elif a.action == "mics":
            _json([m["label"] for m in mix.mics() if m])
        elif a.action in ("on", "off", "toggle"):
            on = {"on": True, "off": False}.get(a.action, mix.service_status() != "on")
            mix.set_enabled(on)
        elif a.input.isdigit():
            mix.set_input(int(a.input), a.action == "add")
        elif a.action == "add":
            from .gui import snapshot
            mic = devices.find(snapshot.take()["mics"], a.input)
            mix.set_mic(mic["name"], mic["label"], True)
        else:           # from the Mezcla's own list: it may be unplugged
            mic = devices.find([m for m in mix.mics() if m], a.input)
            mix.set_mic(mic["name"], mic["label"], False)
    elif a.cmd == "mix":
        if a.action == "get":
            _json(mix.gains())
        else:
            mix.set_gain(a.n, a.gain)
    elif a.cmd == "delay":
        if a.action == "get":
            print(mix.delay_ms())
        else:
            mix.set_delay_ms(a.ms)
    elif a.cmd == "listen":
        mix.save_listen_level()
    elif a.cmd == "apply":
        if a.wait:
            mix.wait_ready()
        mix.apply()
        alsa.restore_preamp()
    elif a.cmd == "restore":
        import time
        from . import hw, state
        for _ in range(20):            # the card's controls appear a moment after plugging
            try:
                alsa.preamp()
                break
            except alsa.AlsaError:
                time.sleep(0.5)
        alsa.restore_preamp()
        _remember_hw(hw.restore(state.load().get("hw") or {}))
        mix.apply()
    elif a.cmd == "monitor":
        if a.action == "status":
            print(monitor.status())
        elif a.action == "on":
            monitor.turn_on()
        elif a.action == "off":
            monitor.turn_off()
        elif a.action == "toggle":
            monitor.toggle()
        elif a.action == "follow":
            monitor.follow()
        elif a.action == "inputs":
            _json(monitor.inputs())
        else:
            monitor.set_input(a.n, _on_off(a.state))
    elif a.cmd == "preamp":
        if a.action == "get":
            _json(alsa.preamp())
        else:
            alsa.set_preamp(a.n, a.db)
    elif a.cmd == "output":
        if a.action == "get":
            _json(alsa.outputs())
        elif a.action == "set":
            alsa.set_output(a.n, a.db)
        else:
            alsa.set_output_mute(a.n, _on_off(a.state))
    elif a.cmd == "share":
        if a.action == "list":
            for nid in apps.shared_streams():
                print(nid)
        else:
            apps.share(a.node_id, a.action == "on")
    elif a.cmd == "devices":
        from .gui import snapshot
        now = snapshot.take()
        if a.action == "list":
            _json({"mics": now["mics"], "speakers": now["speakers"], "reaper": devices.reaper()})
        elif a.action == "use":
            devices.use_speaker(devices.find(now["speakers"], a.name)["name"])
        elif a.action == "reaper":
            _json(devices.set_reaper(devices.find(now["mics"], a.name)["name"], a.state == "on"))
        else:
            _json(devices.sync_reaper())
    elif a.cmd == "profiles":
        if a.action == "list":
            _json(apps.card_profiles())
        else:
            apps.set_card_profile(a.card, a.profile)
    elif a.cmd == "hw":
        from . import hw
        if a.area == "restart":
            from . import restart
            result = restart.restart()
            _remember_hw(result["hw"])
            print(restart.summary(result))
        elif a.area == "input":
            if a.action == "get":
                _json(hw.inputs_get())
            else:
                flags = {a.n - 1: a.state == "on"}
                _remember_hw(hw.apply([], None, **{a.action: flags}))
        elif a.area == "loopback":
            if a.action == "get":
                _json(hw.loopback_get())
            else:
                _remember_hw(hw.loopback_set(a.source))
        elif a.action == "get":
            _json(hw.mixer_get())
        else:
            db = hw.MIXER_OFF_DB if a.db == "off" else float(a.db)
            _remember_hw(hw.mixer_set([(a.input - 1, a.output - 1, db)]))
    elif a.cmd == "calibrate":
        if a.recording:
            from pathlib import Path
            result = calibrate.analyse(Path(a.recording))
            if a.apply:
                mix.set_delay_ms(result.median_ms)
        else:
            result = calibrate.run(apply=a.apply)
        print(result.summary)
        if a.apply:
            print(f"Compensación aplicada: {result.median_ms} ms.")
        print(f"RESULT {result.median_ms}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
