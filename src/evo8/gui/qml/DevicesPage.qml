import QtQuick
import QtQuick.Controls
import "."
import "format.js" as F

// Everything that is not the EVO: the other microphones, which of them REAPER
// records and on which of its inputs, and where the apps are heard.
ScrollView {
    id: page
    clip: true
    contentWidth: availableWidth

    readonly property var m: mixer.model
    readonly property var reaper: m.reaper || ({ open: false, count: 0, mics: {}, evo: [0, 0, 0, 0] })
    readonly property var chosen: m.reaperMics || []
    // The EVO's six channels come first, then one input per microphone.
    readonly property int inputsNeeded: Math.max(8, 6 + chosen.length)

    onEnabledChanged: mixer.showDevices(enabled)

    function labelOf(name) {
        for (var i = 0; i < m.mics.length; i++) if (m.mics[i].name === name) return m.mics[i].label
        return name
    }
    // What each REAPER input carries: [{input, label}], in order.
    readonly property var reaperInputs: {
        var list = []
        for (var i = 0; i < reaper.evo.length; i++)
            if (reaper.evo[i]) list.push({ input: reaper.evo[i], label: "IN " + (i + 1) + " de la EVO" })
        for (var name in reaper.mics) list.push({ input: reaper.mics[name], label: labelOf(name) })
        return list.sort(function(a, b) { return a.input - b.input })
    }

    component Title: Text {
        color: Theme.dim
        font.family: Theme.font
        font.pixelSize: Theme.caption
        font.letterSpacing: 1.4
        font.bold: true
    }
    component Note: Text {
        color: Theme.dim
        font.family: Theme.font
        font.pixelSize: Theme.caption
        wrapMode: Text.WordWrap
    }
    component Name: Row {
        property string glyph: ""
        property color tint: Theme.accent
        property alias text: nameText.text
        id: name
        spacing: 10
        Text {
            width: 22
            text: parent.glyph
            color: parent.tint
            font.family: Theme.font
            font.pixelSize: 20
        }
        Text {
            id: nameText
            width: Math.min(implicitWidth, name.width - 32)
            elide: Text.ElideRight
            anchors.verticalCenter: parent.verticalCenter
            color: Theme.foreground
            font.family: Theme.font
            font.pixelSize: Theme.body
            font.bold: true
        }
    }

    Column {
        width: page.contentWidth
        spacing: 8

        // ---- REAPER ----
        Title { text: page.reaper.open ? "REAPER · ABIERTO" : "REAPER · CERRADO O SIN JACK" }
        Note {
            width: parent.width
            visible: !page.reaper.open
            text: "Solo la primera vez, en REAPER: Preferences → Audio → Device, elige JACK y pon "
                  + page.inputsNeeded + " entradas."
        }
        Flow {
            width: parent.width
            spacing: 6
            visible: page.reaper.open
            Repeater {
                model: page.reaperInputs
                Rectangle {
                    required property var modelData
                    width: chip.implicitWidth + 16
                    height: chip.implicitHeight + 10
                    radius: Theme.radius
                    color: Theme.alpha(Theme.foreground, 0.06)
                    Text {
                        id: chip
                        anchors.centerIn: parent
                        textFormat: Text.PlainText
                        text: "entrada " + modelData.input + " = " + modelData.label
                        color: Theme.foreground
                        font.family: Theme.font
                        font.pixelSize: Theme.caption
                    }
                }
            }
        }
        Note {
            width: parent.width
            text: page.reaper.open
                ? "En cada pista, elige como entrada mono el número que aparece aquí. Guíate por el número: REAPER puede mostrar ahí el nombre de otro micrófono."
                : "Los micrófonos elegidos se conectan solos si esta ventana está abierta."
        }

        Item { width: 1; height: 8 }
        Row {
            id: lists
            // Each list scrolls by itself under its title.
            readonly property real listHeight: Math.max(200, page.availableHeight - y - 24)
            width: page.contentWidth - 8        // the bar's margin
            spacing: 24

            // ---- microphones ----
            Column {
                id: micList
                width: Math.floor((parent.width - parent.spacing) * 0.55)
                spacing: 8

                Title { text: "MICRÓFONOS" }
                Note {
                    visible: page.m.mics.length === 0
                    text: "No hay otros micrófonos conectados."
                }
                ScrollList {
                    objectName: "micsScroll"
                    width: parent.width
                    height: Math.min(contentHeight, lists.listHeight)
                    contentHeight: micCards.implicitHeight
                    Column {
                        id: micCards
                        width: parent.width
                        spacing: 8
                        Repeater {
                            model: page.m.mics
                            Rectangle {
                                id: mic
                                objectName: "mic"
                                required property var modelData
                                readonly property bool wanted: page.chosen.indexOf(modelData.name) >= 0
                                readonly property int input: page.reaper.mics[modelData.name] || 0
                                readonly property string meter: (page.m.micMeters || ({}))[modelData.name] || ""
                                readonly property var peaks: meter && mixer.meters ? mixer.meters[meter] : null
                                readonly property var clips: meter && mixer.clips ? mixer.clips[meter] : null
                                width: micList.width
                                height: micColumn.implicitHeight + 20
                                radius: Theme.radius
                                color: Theme.alpha(Theme.foreground, 0.04)
                                border.width: wanted ? 1 : 0
                                border.color: Theme.alpha(Theme.accent, 0.7)

                                Column {
                                    id: micColumn
                                    x: 12
                                    y: 10
                                    width: parent.width - 24
                                    spacing: 8
                                    Item {
                                        width: parent.width
                                        height: 24
                                        Name {
                                            anchors.verticalCenter: parent.verticalCenter
                                            glyph: mic.modelData.bluetooth ? "󰂯" : "󰍬"
                                            anchors.left: parent.left
                                            anchors.right: micMute.left
                                            text: mic.modelData.label
                                        }
                                        Pill {
                                            id: micMute
                                            anchors.right: parent.right
                                            anchors.verticalCenter: parent.verticalCenter
                                            label: "SILENCIO"
                                            onColor: Theme.urgent
                                            on: mic.modelData.mute
                                            tip: "Silenciar este micrófono en todos los programas"
                                            onClicked: mixer.setMicMute(mic.modelData.name, !on)
                                        }
                                    }
                                    Level {
                                        width: parent.width
                                        label: "VOL"
                                        editable: false
                                        text: F.percent(mic.modelData.volume)
                                        slider.maximum: 1.5
                                        slider.standard: 1
                                        slider.value: mic.modelData.volume
                                        onMoved: function(v) { mixer.setMicVolume(mic.modelData.name, v) }
                                    }
                                    // Signal coming in; red when it clips.
                                    Rectangle {
                                        visible: mic.meter !== ""
                                        width: parent.width
                                        height: 4
                                        color: Theme.alpha(Theme.foreground, 0.1)
                                        Rectangle {
                                            height: parent.height
                                            width: parent.width * F.meterLevel(mic.peaks ? Math.max(mic.peaks[0], mic.peaks[1]) : 0)
                                            color: mic.clips && (mic.clips[0] || mic.clips[1]) ? Theme.urgent : Theme.foreground
                                        }
                                    }
                                    Row {
                                        spacing: 10
                                        Toggle {
                                            objectName: "micReaper"
                                            checked: mic.wanted
                                            tip: "Darle a este micrófono su propia entrada en REAPER"
                                            onToggled: mixer.setMicReaper(mic.modelData.name, !mic.wanted)
                                        }
                                        Text {
                                            anchors.verticalCenter: parent.verticalCenter
                                            text: "Grabar en REAPER"
                                            color: Theme.foreground
                                            font.family: Theme.font
                                            font.pixelSize: Theme.caption
                                            font.bold: true
                                        }
                                        Text {
                                            objectName: "micStatus"
                                            width: Math.min(implicitWidth, micColumn.width - x)
                                            elide: Text.ElideRight
                                            anchors.verticalCenter: parent.verticalCenter
                                            text: mic.input ? "→ entrada " + mic.input
                                                : !mic.wanted ? ""
                                                : !page.reaper.open ? "→ se conecta al abrir REAPER"
                                                : "→ faltan entradas: pon " + page.inputsNeeded + " en REAPER"
                                            color: mic.wanted && page.reaper.open && !mic.input ? Theme.urgent
                                                 : mic.wanted ? Theme.accent : Theme.dim
                                            font.family: Theme.font
                                            font.pixelSize: Theme.caption
                                            font.bold: mic.wanted
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }

            // ---- where the apps are heard ----
            Column {
                id: speakerList
                width: Math.floor((parent.width - parent.spacing) * 0.45)
                spacing: 8

                Title { text: "DÓNDE SE OYEN LAS APPS" }
                ScrollList {
                    objectName: "speakersScroll"
                    width: parent.width
                    height: Math.min(contentHeight, lists.listHeight)
                    contentHeight: speakerCards.implicitHeight
                    Column {
                        id: speakerCards
                        width: parent.width
                        spacing: 8
                        Repeater {
                            model: page.m.speakers
                            Rectangle {
                                id: speaker
                                objectName: "speaker"
                                required property var modelData
                                width: speakerList.width
                                height: speakerColumn.implicitHeight + 20
                                radius: Theme.radius
                                color: Theme.alpha(Theme.foreground, modelData.current ? 0.08 : 0.04)
                                border.width: modelData.current ? 1 : 0
                                border.color: Theme.accent

                                Column {
                                    id: speakerColumn
                                    x: 12
                                    y: 10
                                    width: parent.width - 24
                                    spacing: 8
                                    Item {
                                        width: parent.width
                                        height: 24
                                        Name {
                                            anchors.verticalCenter: parent.verticalCenter
                                            glyph: speaker.modelData.bluetooth ? "󰂯" : speaker.modelData.evo ? "󰋋" : "󰓃"
                                            tint: speaker.modelData.current ? Theme.accent : Theme.dim
                                            anchors.left: parent.left
                                            anchors.right: useButton.left
                                            text: speaker.modelData.label
                                        }
                                        Pill {
                                            id: useButton
                                            objectName: "useSpeaker"
                                            anchors.right: parent.right
                                            anchors.verticalCenter: parent.verticalCenter
                                            label: speaker.modelData.current ? "SE OYEN AQUÍ" : "OÍR AQUÍ"
                                            on: speaker.modelData.current
                                            tip: on ? "" : "Pasar el sonido de las apps a esta salida"
                                            onClicked: if (!on) mixer.useSpeaker(speaker.modelData.name)
                                        }
                                    }
                                    Note {
                                        visible: speaker.modelData.evo
                                        width: parent.width
                                        text: "Sus volúmenes están en ENTRADAS Y SALIDAS."
                                    }
                                    Row {
                                        visible: !speaker.modelData.evo
                                        width: parent.width
                                        spacing: 10
                                        Level {
                                            width: parent.width - speakerMute.width - parent.spacing
                                            anchors.verticalCenter: parent.verticalCenter
                                            label: "VOL"
                                            editable: false
                                            text: F.percent(speaker.modelData.volume)
                                            slider.value: speaker.modelData.volume
                                            onMoved: function(v) { mixer.setSpeakerVolume(speaker.modelData.name, v) }
                                        }
                                        Pill {
                                            id: speakerMute
                                            label: "SILENCIO"
                                            onColor: Theme.urgent
                                            on: speaker.modelData.mute
                                            tip: "Silenciar esta salida"
                                            onClicked: mixer.setSpeakerMute(speaker.modelData.name, !on)
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
