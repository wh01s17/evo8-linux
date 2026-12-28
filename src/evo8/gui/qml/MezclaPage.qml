import QtQuick
import QtQuick.Controls
import "."
import "format.js" as F

// The virtual microphone, and only it: the switch that turns it on or off,
// then (while on) what goes into it -- the interface inputs and other
// microphones chosen with + / ✕, Compartido, which apps play through Compartido -- and the Mezcla master with
// its monitor.
ScrollView {
    id: page
    clip: true
    contentWidth: Math.max(availableWidth, gapsFor(shareBeside) + unitsFor(shareBeside) * unit)

    readonly property var m: mixer.model
    readonly property var meters: mixer.meters
    readonly property var gains: m.gains
    readonly property string service: m.mezclaService || ""
    readonly property bool on: service === "on" || service === "legacy"
    readonly property bool ready: on && gains !== null && gains !== undefined
    readonly property bool canSwitch: !m.mezclaBusy && (service === "on" || service === "off" || service === "failed")
    readonly property bool monitorOn: m.monitor === "on"

    // Interface inputs in the Mezcla (1-4), and the ones that could be added.
    readonly property int inputCount: 4
    readonly property var members: m.mezclaInputs || []
    readonly property var missing: {
        var out = []
        for (var i = 1; i <= inputCount; i++) if (members.indexOf(i) < 0) out.push(i)
        return out
    }
    // The other microphones: the ones in the Mezcla, each with its slot, and
    // what the + offers. A virtual microphone started from an older config has
    // no slots for them.
    readonly property int ownGains: 6
    readonly property bool takesMics: ready && gains.length > ownGains
    readonly property var micSlots: m.mezclaMics || []
    readonly property var micMembers: {
        var out = []
        for (var i = 0; i < micSlots.length; i++)
            if (micSlots[i]) out.push({ slot: i, name: micSlots[i].name, label: micSlots[i].label })
        return out
    }
    readonly property var otherMics: (m.mics || []).filter(function(d) {
        return !page.micMembers.some(function(x) { return x.name === d.name })
    })
    readonly property bool micsFull: micSlots.length > 0 && micMembers.length === micSlots.length
    readonly property var addable: missing.map(function(n) { return { input: n, label: "IN " + n } })
        .concat(takesMics && !micsFull ? otherMics : [])
    readonly property string addNote: otherMics.length === 0 || !ready ? ""
        : !takesMics ? "Para agregar otros micrófonos, apaga y enciende el micrófono virtual. "
                       + "Si instalaste con pipx, antes corre «evoctl setup»."
        : micsFull ? "Ya hay " + micSlots.length + " micrófonos aparte de los de la EVO: quita uno para agregar otro."
        : ""
    function add(what) {
        if (what.input) mixer.setMezclaInput(what.input, true)
        else mixer.setMezclaMic(what.name, what.label, true)
    }
    function micDevice(name) {
        return (m.mics || []).find(function(d) { return d.name === name }) || null
    }
    // Index in the gains list and the "suma" meter: inputs 1-2, Compartido
    // L/R, inputs 3-4, then the microphone slots.
    function gainIndex(inp) { return inp <= 2 ? inp - 1 : inp + 1 }

    // Standard positions the reset buttons return to.
    readonly property real standardInputGain: 1
    readonly property real standardSharedGain: 0.5
    readonly property real standardVolume: 1

    function clip(name, ch) {
        var c = mixer.clips ? mixer.clips[name] : null
        return !!(c && c[ch])
    }

    function peak(name, ch) {
        var p = meters ? meters[name] : null
        return p && ch < p.length ? p[ch] : 0
    }

    readonly property string stateText: {
        if (m.mezclaBusy) return on ? "ENCENDIENDO…" : "APAGANDO…"
        switch (service) {
        case "on": return "ENCENDIDO"
        case "off": return "APAGADO"
        case "failed": return "NO ARRANCÓ"
        case "legacy": return "SIEMPRE ENCENDIDO (INSTALACIÓN ANTERIOR)"
        case "missing": return "SIN INSTALAR"
        default: return ""
        }
    }
    readonly property string helpText: {
        switch (service) {
        case "legacy": return "La Mezcla de una versión anterior está cargada dentro de PipeWire y no se puede apagar. "
                            + "Si instalaste con pipx, corre «evoctl setup»; después reinicia PipeWire "
                            + "(systemctl --user restart pipewire pipewire-pulse wireplumber)."
        case "missing": return "Falta el servicio evo8-mezcla.service: corre «evoctl setup»."
        case "failed": return "El servicio no arrancó: journalctl --user -u evo8-mezcla.service dice por qué."
        // What to do now that it is on; what you get by turning it on.
        default: return page.on
            ? "Elige <b>Mezcla</b> como micrófono en cualquier app (OBS, un DAW, Discord, el navegador). "
              + "Suma las entradas de la EVO y los otros micrófonos que agregues abajo, y lo que mandes a Compartido."
            : "Enciéndelo para tener un micrófono más, <b>Mezcla</b>, que junta tus entradas de la EVO, "
              + "otros micrófonos y música o apps. Apagado no existe y no cambia nada del resto del sonido."
        }
    }

    // Strip width: fills the window, but these few strips never grow huge.
    readonly property bool addVisible: addable.length > 0 || addNote !== ""
    // In a narrow window the list of apps goes below, so that the Mezcla's own
    // strip never ends up out of sight.
    readonly property bool shareBeside: unitFor(true) >= Theme.stripWidth
    readonly property int inputStripCount: members.length + micMembers.length
    function gapsFor(share) {
        return Math.max(0, inputStripCount + (addVisible ? 1 : 0) - 1) * 6 + (share ? 5 : 4) * 14 + 2 + 4
    }
    function unitsFor(share) {
        return inputStripCount + (addVisible ? 0.6 : 0) + 1 + (share ? 1.9 : 0) + 1.3
    }
    function unitFor(share) { return (availableWidth - gapsFor(share)) / unitsFor(share) }
    readonly property real unit: Math.min(Theme.stripWidth * 1.7, Math.max(Theme.stripWidth, unitFor(shareBeside)))
    readonly property real faderHeight: Math.max(140, availableHeight - 30 - header.height - 14 - (shareBeside ? 0 : 70)
                                                 - Math.max(compStrip.chromeHeight, masterStrip.chromeHeight))

    Column {
        width: Math.max(page.availableWidth, consoleRow.implicitWidth + 4)
        spacing: 14

        // ---- the switch ----
        Rectangle {
            id: header
            width: page.availableWidth - 4
            x: 2
            height: headerRow.implicitHeight + 20
            radius: Theme.radius
            color: Theme.alpha(page.on ? Theme.accent : Theme.foreground, page.on ? 0.08 : 0.04)
            border.width: 1
            border.color: Theme.alpha(page.on ? Theme.accent : Theme.foreground, page.on ? 0.45 : 0.2)

            Row {
                id: headerRow
                x: 14
                anchors.verticalCenter: parent.verticalCenter
                spacing: 16
                Toggle {
                    anchors.verticalCenter: parent.verticalCenter
                    checked: page.on
                    busy: !!page.m.mezclaBusy
                    enabled: page.canSwitch
                    tip: page.on ? "Apagar el micrófono virtual" : "Encender el micrófono virtual (queda encendido al reiniciar)"
                    onToggled: mixer.setMezclaEnabled(!page.on)
                }
                Column {
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 3
                    Text {
                        text: "MICRÓFONO VIRTUAL · " + page.stateText
                        color: page.service === "failed" || page.service === "missing" ? Theme.urgent
                             : page.on ? Theme.accent : Theme.foreground
                        font.family: Theme.font
                        font.pixelSize: Theme.body
                        font.bold: true
                        font.letterSpacing: 1.2
                    }
                    Text {
                        width: header.width - 120
                        wrapMode: Text.WordWrap
                        text: page.helpText
                        textFormat: Text.StyledText
                        color: page.service === "legacy" ? Theme.warn : Theme.dim
                        font.family: Theme.font
                        font.pixelSize: Theme.caption
                    }
                }
            }
        }

        Item {
            width: 1
            height: consoleRow.implicitHeight
            // Off: the strips stay laid out (no relayout on every switch),
            // just hidden and inert.
            opacity: page.ready ? 1 : 0
            enabled: page.ready

            Row {
                id: consoleRow
                x: 2
                spacing: 14

                // ---- inputs into the Mezcla ----
                StripGroup {
                    title: "ENTRADAS A LA MEZCLA"
                    Repeater {
                        id: inputStrips
                        model: page.members
                        Strip {
                            unit: page.unit
                            faderHeight: page.faderHeight
                            required property int modelData
                            readonly property int g: page.gainIndex(modelData)
                            title: "IN " + modelData
                            iconInput: modelData - 1
                            subtitle: "a la Mezcla"
                            removeVisible: true
                            removeTip: "Quitar de la Mezcla"
                            onRemoveClicked: mixer.setMezclaInput(modelData, false)
                            faderTip: "Cuánto entra esta entrada a la Mezcla"
                            faderEnabled: page.ready
                            maximum: 2
                            standard: page.standardInputGain
                            value: page.ready ? page.gains[g] : 0
                            valueText: page.ready ? F.gainDb(page.gains[g]) : "—"
                            meterLeft: F.meterLevel(page.peak("suma", g))
                            clipped: page.clip("suma", g)
                            muted: page.ready && page.gains[g] === 0
                            onMoved: function(v) { mixer.setGain(g, v) }
                            onMuteToggled: mixer.toggleGainMute(g)
                        }
                    }

                    Repeater {
                        model: page.micMembers
                        Strip {
                            objectName: "mezclaMic"
                            unit: page.unit
                            faderHeight: page.faderHeight
                            required property var modelData
                            readonly property int g: page.ownGains + modelData.slot
                            readonly property var device: page.micDevice(modelData.name)
                            readonly property real gain: page.takesMics ? page.gains[g] : 0
                            title: modelData.label.replace(/ Microphone$/, "")
                            subtitle: !device ? "desconectado" : device.mute ? "silenciado" : "a la Mezcla"
                            removeVisible: true
                            removeTip: "Quitar de la Mezcla"
                            onRemoveClicked: mixer.setMezclaMic(modelData.name, modelData.label, false)
                            faderTip: "Cuánto entra " + modelData.label + " a la Mezcla. "
                                + (device && device.mute ? "Está silenciado: actívalo en OTROS DISPOSITIVOS."
                                                         : "Su propio volumen está en OTROS DISPOSITIVOS.")
                            faderEnabled: page.takesMics
                            maximum: 2
                            standard: page.standardInputGain
                            value: gain
                            valueText: page.takesMics ? F.gainDb(gain) : "—"
                            meterLeft: F.meterLevel(page.peak("suma", g))
                            clipped: page.clip("suma", g)
                            muted: page.takesMics && gain === 0
                            onMoved: function(v) { mixer.setGain(g, v) }
                            onMuteToggled: mixer.toggleGainMute(g)
                        }
                    }

                    // + : add an interface input or another microphone.
                    Rectangle {
                        visible: page.addVisible
                        width: page.unit * 0.6
                        // As tall as an input strip (or Compartido's, with none left).
                        height: inputStrips.count > 0 && inputStrips.itemAt(0)
                            ? inputStrips.itemAt(0).height : compStrip.height
                        radius: Theme.radius
                        color: addMouse.containsMouse || addMenu.opened
                            ? Theme.alpha(Theme.foreground, 0.07) : "transparent"
                        border.width: 1
                        border.color: Theme.alpha(Theme.foreground, 0.18)

                        Column {
                            anchors.centerIn: parent
                            spacing: 6
                            Text {
                                anchors.horizontalCenter: parent.horizontalCenter
                                text: "󰐕"
                                color: Theme.foreground
                                font.family: Theme.font
                                font.pixelSize: 28
                            }
                            Text {
                                anchors.horizontalCenter: parent.horizontalCenter
                                text: "ENTRADA"
                                color: Theme.dim
                                font.family: Theme.font
                                font.pixelSize: Theme.caption
                                font.letterSpacing: 1.2
                            }
                        }
                        MouseArea {
                            id: addMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: page.addable.length === 1 && page.addNote === ""
                                ? page.add(page.addable[0]) : addMenu.open()
                        }
                        Tip {
                            visible: addMouse.containsMouse && !addMenu.opened
                            text: page.addable.length === 1 && page.addNote === ""
                                ? "Agregar " + page.addable[0].label + " a la Mezcla"
                                : "Agregar a la Mezcla una entrada de la EVO u otro micrófono"
                        }

                        Popup {
                            id: addMenu
                            objectName: "addMenu"
                            x: parent.width + 6
                            y: (parent.height - height) / 2
                            padding: 6
                            background: Rectangle {
                                color: Theme.surface
                                radius: Theme.radius
                                border.color: Theme.alpha(Theme.foreground, 0.3)
                            }
                            contentItem: Column {
                                spacing: 2
                                Repeater {
                                    model: page.addable
                                    Rectangle {
                                        objectName: "addable"
                                        required property var modelData
                                        width: 250
                                        height: itemLabel.implicitHeight + 10
                                        radius: Theme.radius
                                        color: itemMouse.containsMouse ? Theme.alpha(Theme.foreground, 0.1) : "transparent"
                                        signal chosen()
                                        onChosen: {
                                            addMenu.close()
                                            page.add(modelData)
                                        }
                                        Text {
                                            id: itemLabel
                                            x: 8
                                            width: parent.width - 16
                                            anchors.verticalCenter: parent.verticalCenter
                                            text: "󰐕  " + modelData.label
                                            textFormat: Text.PlainText
                                            elide: Text.ElideRight
                                            color: Theme.foreground
                                            font.family: Theme.font
                                            font.pixelSize: Theme.caption
                                            font.bold: true
                                        }
                                        MouseArea {
                                            id: itemMouse
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            cursorShape: Qt.PointingHandCursor
                                            onClicked: parent.chosen()
                                        }
                                        Tip {
                                            visible: itemMouse.containsMouse && !!modelData.bluetooth
                                            text: "Mientras esté en la Mezcla, este dispositivo Bluetooth suena con calidad de llamada"
                                        }
                                    }
                                }
                                Text {
                                    objectName: "addNote"
                                    visible: text !== ""
                                    width: 250
                                    leftPadding: 8
                                    rightPadding: 8
                                    topPadding: 4
                                    bottomPadding: 4
                                    wrapMode: Text.WordWrap
                                    text: page.addNote
                                    color: Theme.dim
                                    font.family: Theme.font
                                    font.pixelSize: Theme.caption
                                }
                            }
                        }
                    }
                }

                Divider { height: page.faderHeight + 220 }

                // ---- Compartido ----
                StripGroup {
                    title: "COMPARTIDO"
                    Strip {
                        id: compStrip
                        unit: page.unit
                        faderHeight: page.faderHeight
                        readonly property var esc: page.m.escucha
                        title: "COMP"
                        subtitle: "música y apps"
                        topLabel: "OÍR"
                        topTip: "Cuánto oyes Compartido (no cambia lo que entra a la Mezcla)"
                        topEnabled: !page.monitorOn && !!esc
                        topValue: esc ? esc.volume : 0
                        topText: page.monitorOn ? "monitor" : F.percent(topValue)
                        topStandard: page.standardVolume
                        onTopMoved: function(v) { mixer.setListenVolume(v) }
                        faderTip: "Cuánto entra Compartido a la Mezcla"
                        faderEnabled: page.ready
                        maximum: 2
                        standard: page.standardSharedGain
                        value: page.ready ? page.gains[2] : 0
                        valueText: page.ready ? F.gainDb(page.gains[2]) : "—"
                        meterLeft: F.meterLevel(page.peak("suma", 2))
                        meterRight: F.meterLevel(page.peak("suma", 3))
                        clipped: page.clip("suma", 2) || page.clip("suma", 3)
                        muted: page.ready && page.gains[2] === 0
                        onMoved: function(v) { mixer.setSharedGain(v) }
                        onMuteToggled: mixer.toggleGainMute(2)
                        bottomLabel: "SINC"
                        bottomTip: "Retrasa Compartido hacia la Mezcla para alinearlo con lo que tocas"
                        bottomEnabled: page.m.delayMs !== null && page.m.delayMs !== undefined
                        bottomValue: bottomEnabled ? page.m.delayMs : 0
                        bottomMaximum: 500
                        bottomStep: 1
                        bottomText: F.delayText(bottomValue)
                        bottomStandard: 0
                        onBottomMoved: function(v) { mixer.setDelay(v) }
                        actionText: page.m.calibrating ? "Escuchando…" : "Calibrar"
                        actionEnabled: !page.m.calibrating && bottomEnabled
                        actionTip: "Suena un click por Compartido: toca un golpe corto en cada uno y se mide el desfase"
                        onActionClicked: mixer.calibrate()
                    }
                }

                // ---- which apps play through Compartido ----
                StripGroup {
                    visible: page.shareBeside
                    title: "APPS A COMPARTIDO"
                    AppShare { streams: page.m.streams; unit: page.unit; height: compStrip.height }
                }

                Divider { height: page.faderHeight + 220 }

                // ---- Mezcla master ----
                StripGroup {
                    title: "MEZCLA"
                    Strip {
                        id: masterStrip
                        unit: page.unit
                        faderHeight: page.faderHeight
                        readonly property var mz: page.m.mezcla
                        master: true
                        title: "MEZCLA"
                        subtitle: "hacia las apps"
                        faderTip: "Volumen del micrófono virtual: lo que reciben las apps"
                        faderEnabled: !!mz
                        standard: page.standardVolume
                        value: mz ? mz.volume : 0
                        valueText: F.percent(value)
                        meterLeft: F.meterLevel(page.peak("mezcla", 0))
                        clipped: page.clip("mezcla", 0)
                        muted: !!mz && mz.mute
                        onMoved: function(v) { mixer.setMezclaVolume(v) }
                        onMuteToggled: mixer.toggleMezclaMute()
                        monitorVisible: true
                        monitorEnabled: page.m.monitor === "on" || page.m.monitor === "off"
                        monitorChecked: page.monitorOn
                        monitorTip: "Escuchar la Mezcla completa en la salida"
                        onMonitorToggled: mixer.toggleMonitor()
                    }
                }
            }
        }

        StripGroup {
            x: 2
            visible: page.ready && !page.shareBeside
            title: "APPS A COMPARTIDO"
            AppShare { streams: page.m.streams; width: page.availableWidth - 4 }
        }
    }
}
