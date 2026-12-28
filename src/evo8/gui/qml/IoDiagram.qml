import QtQuick
import QtQuick.Shapes
import "."
import "format.js" as F

// The EVO 8 as a diagram: what comes in on the left, what goes out on the
// right, and through the box a cable for every source that sounds in an
// output, in that output's colour. Each control sits on what it controls.
// `owner` (HardwarePage) knows the staged flags; `routes` (its internal mix)
// says and changes what sounds where.
Item {
    id: root
    property var owner
    property var routes

    readonly property var m: mixer.model
    readonly property var pre: m.preamp
    readonly property var out: m.outputs
    readonly property bool pcHere: !!m.sink && m.sink.isPro && m.sink.name.indexOf("Audient_EVO8") >= 0
    readonly property bool known: !!owner.hw.mix

    readonly property var outColors: [Theme.accent, Theme.warn]
    // What the mouse is on: its cables stay lit and the others fade.
    property int hoverSource: -1
    property int hoverOutput: -1

    readonly property real headerHeight: 24
    readonly property real gap: 6
    readonly property real sourceWidth: Math.max(270, Math.min(380, width * 0.31))
    readonly property real outputWidth: Math.max(240, Math.min(340, width * 0.28))
    readonly property real sourceHeight: (height - headerHeight - 4 * gap) / 5
    readonly property real outputHeight: (height - headerHeight - 14) / 2
    readonly property real wireLeft: sourceWidth
    readonly property real wireRight: width - outputWidth

    function sounds(src, o) {
        var st = routes.stateOf(routes.sources[src], o)
        return !!st && !st.muted
    }
    function silent(src, o) {      // connected, but muted at one of its ends
        return (src < 4 ? owner.flag("mute", src) : pcHere && m.sink.mute) || (!!out && out.muted[o])
    }

    component Caption: Text {
        color: Theme.dim
        font.family: Theme.font
        font.pixelSize: Theme.caption
        font.letterSpacing: 1.2
        font.bold: true
    }

    // A small labelled button that lights up while on; outlined in the accent
    // colour while its change waits for "Aplicar".
    component Pill: Rectangle {
        id: pill
        property string label: ""
        property bool on: false
        property color onColor: Theme.accent
        property bool waiting: false
        property string tip: ""
        signal clicked()
        width: pillText.implicitWidth + 14
        height: 22
        radius: Theme.radius
        color: on ? onColor : "transparent"
        border.width: waiting ? 2 : 1
        border.color: waiting ? Theme.foreground : on ? onColor
            : Theme.alpha(Theme.foreground, pillMouse.containsMouse ? 0.7 : 0.35)
        opacity: enabled ? 1 : 0.35
        Text {
            id: pillText
            anchors.centerIn: parent
            text: pill.label
            color: pill.on ? Theme.background : Theme.foreground
            font.family: Theme.font
            font.pixelSize: Theme.caption
            font.bold: true
        }
        MouseArea {
            id: pillMouse
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: pill.clicked()
        }
        Tip { visible: pillMouse.containsMouse && pill.tip !== ""; text: pill.tip }
    }

    component Level: Row {
        id: lvl
        property string label: ""
        property string text: ""
        property alias slider: slider
        property bool editable: true
        signal moved(real v)
        spacing: 8
        Caption { id: lvlLabel; width: 28; anchors.verticalCenter: parent.verticalCenter; text: lvl.label }
        PixelSlider {
            id: slider
            width: lvl.width - lvlLabel.width - lvlValue.width - 2 * lvl.spacing
            anchors.verticalCenter: parent.verticalCenter
            onMoved: function(v) { lvl.moved(v) }
        }
        ValueField {
            id: lvlValue
            width: 62
            anchors.verticalCenter: parent.verticalCenter
            align: Text.AlignRight
            text: lvl.text
            active: slider.enabled && lvl.editable
            value: slider.value
            minimum: slider.minimum
            maximum: slider.maximum
            step: slider.step
            onChanged: function(v) { lvl.moved(v) }
        }
    }

    // ---- the box and the cables through it ----
    Caption { text: "ENTRA" }
    Caption { x: root.wireRight; text: "SALE" }
    Rectangle {
        x: root.wireLeft + 22
        y: 0
        width: root.wireRight - root.wireLeft - 44
        height: root.height
        radius: 8
        color: Theme.surface
        border.width: 1
        border.color: Theme.alpha(Theme.foreground, 0.35)
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            y: 6
            text: "EVO 8"
            color: Theme.foreground
            font.family: Theme.font
            font.pixelSize: Theme.body
            font.bold: true
        }
        Text {
            visible: !root.known
            anchors.centerIn: parent
            width: parent.width - 20
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            text: "Pulsa «Leer de la EVO» para ver qué suena en cada salida"
            color: Theme.dim
            font.family: Theme.font
            font.pixelSize: Theme.caption
        }
    }
    Repeater {
        model: root.known ? 10 : 0
        Shape {
            id: cable
            objectName: "cable"
            required property int index
            readonly property int src: index % 5
            readonly property int o: Math.floor(index / 5)
            readonly property bool on: root.sounds(src, o)
            readonly property bool waiting: root.routes.isPending(root.routes.sources[src], o)
            readonly property bool faded: (root.hoverSource >= 0 && root.hoverSource !== src)
                                       || (root.hoverOutput >= 0 && root.hoverOutput !== o)
            readonly property real y1: root.headerHeight + src * (root.sourceHeight + root.gap) + root.sourceHeight / 2 + (o ? 5 : -5)
            readonly property real y2: root.headerHeight + o * (root.outputHeight + 14) + root.outputHeight / 2 + (src - 2) * 12
            visible: on || waiting
            opacity: faded ? 0.12 : !on ? 0.35 : root.silent(src, o) ? 0.3 : 1
            anchors.fill: parent
            ShapePath {
                strokeColor: root.outColors[cable.o]
                strokeWidth: 2.5
                strokeStyle: cable.waiting ? ShapePath.DashLine : ShapePath.SolidLine
                dashPattern: [3, 2]
                fillColor: "transparent"
                capStyle: ShapePath.FlatCap
                startX: root.wireLeft
                startY: cable.y1
                PathCubic {
                    x: root.wireRight
                    y: cable.y2
                    control1X: (root.wireLeft + root.wireRight) / 2
                    control1Y: cable.y1
                    control2X: (root.wireLeft + root.wireRight) / 2
                    control2Y: cable.y2
                }
            }
        }
    }

    // ---- what comes in ----
    Repeater {
        model: 5
        Rectangle {
            id: source
            required property int index
            readonly property bool pc: index === 4
            readonly property var peaks: mixer.meters ? mixer.meters["entradas"] : null
            readonly property var clips: mixer.clips ? mixer.clips["entradas"] : null
            y: root.headerHeight + index * (root.sourceHeight + root.gap)
            width: root.sourceWidth
            height: root.sourceHeight
            radius: Theme.radius
            color: Theme.alpha(Theme.foreground, sourceHover.hovered ? 0.08 : 0.04)
            HoverHandler {
                id: sourceHover
                onHoveredChanged: root.hoverSource = hovered ? source.index : (root.hoverSource === source.index ? -1 : root.hoverSource)
            }

            Column {
                anchors.verticalCenter: parent.verticalCenter
                x: 10
                width: parent.width - 20
                spacing: 4
                Item {
                    width: parent.width
                    height: 26
                    InputIcon { visible: !source.pc; input: source.pc ? 0 : source.index }
                    Text {
                        visible: source.pc
                        width: 22
                        height: 26
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                        text: "󰌢"
                        color: Theme.accent
                        font.family: Theme.font
                        font.pixelSize: 20
                    }
                    Text {
                        x: 32
                        anchors.verticalCenter: parent.verticalCenter
                        text: source.pc ? "PC" : "IN " + (source.index + 1)
                        color: Theme.foreground
                        font.family: Theme.font
                        font.pixelSize: Theme.body
                        font.bold: true
                    }
                    Text {
                        visible: source.pc
                        x: 60
                        anchors.verticalCenter: parent.verticalCenter
                        text: root.pcHere ? "las apps" : "las apps suenan en otra parte"
                        color: Theme.dim
                        font.family: Theme.font
                        font.pixelSize: Theme.caption
                    }
                    Row {
                        anchors.right: parent.right
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 8
                        Pill {
                            visible: !source.pc
                            label: "48 V"
                            onColor: Theme.warn
                            on: !source.pc && root.owner.flag("phantom", source.index)
                            waiting: !source.pc && root.owner.flagPending("phantom", source.index)
                            enabled: !root.owner.hw.busy && !!root.owner.hw.phantom
                            tip: "Alimentación para micrófonos de condensador. Se envía con «Aplicar»"
                            onClicked: mixer.hwSetPhantom(source.index, !on)
                        }
                        Pill {
                            label: "SILENCIO"
                            onColor: Theme.urgent
                            on: source.pc ? root.pcHere && root.m.sink.mute : root.owner.flag("mute", source.index)
                            waiting: !source.pc && root.owner.flagPending("mute", source.index)
                            enabled: source.pc ? root.pcHere : !root.owner.hw.busy && !!root.owner.hw.mute
                            tip: source.pc ? "Silenciar todo lo que suena en el PC (lo mismo que TODO EL PC en SONIDO DEL PC)"
                                           : "Silenciar la entrada en la EVO. Se envía con «Aplicar»"
                            onClicked: source.pc ? mixer.toggleSinkMute() : mixer.hwSetMute(source.index, !on)
                        }
                    }
                }
                Level {
                    width: parent.width
                    visible: !source.pc
                    label: "PRE"
                    text: root.pre ? F.signedDb(root.pre.gains[source.index]) : "—"
                    slider.enabled: !!root.pre
                    slider.minimum: root.pre ? root.pre.min : -8
                    slider.maximum: root.pre ? root.pre.max : 50
                    slider.step: root.pre ? root.pre.step : 0.5
                    slider.standard: 0
                    slider.value: root.pre && !source.pc ? root.pre.gains[source.index] : 0
                    onMoved: function(v) { mixer.setPreamp(source.index, v) }
                }
                Level {
                    width: parent.width
                    visible: source.pc
                    label: "VOL"
                    editable: false
                    text: root.pcHere ? F.percent(slider.value) : "—"
                    slider.enabled: root.pcHere
                    slider.standard: 1
                    slider.value: root.pcHere ? Math.max.apply(null, root.m.sink.volumes) : 0
                    onMoved: function(v) { mixer.setSinkChannels(root.m.sink.volumes.map(function(_, i) { return i }), v) }
                }
                // Signal coming in; red when it clips.
                Rectangle {
                    visible: !source.pc
                    width: parent.width
                    height: 4
                    color: Theme.alpha(Theme.foreground, 0.1)
                    Rectangle {
                        height: parent.height
                        width: parent.width * F.meterLevel(source.peaks && !source.pc ? source.peaks[source.index] || 0 : 0)
                        color: source.clips && source.clips[source.index] ? Theme.urgent : Theme.foreground
                    }
                }
            }
        }
    }

    // ---- what goes out ----
    Repeater {
        model: 2
        Rectangle {
            id: output
            objectName: "evoOutput"
            required property int index
            readonly property color tint: root.outColors[index]
            readonly property bool muted: !!root.out && root.out.muted[index]
            x: root.wireRight
            y: root.headerHeight + index * (root.outputHeight + 14)
            width: root.outputWidth
            height: root.outputHeight
            radius: Theme.radius
            color: Theme.alpha(Theme.foreground, outputHover.hovered ? 0.08 : 0.04)
            border.width: 1
            border.color: Theme.alpha(tint, muted ? 0.25 : 0.8)
            HoverHandler {
                id: outputHover
                onHoveredChanged: root.hoverOutput = hovered ? output.index : (root.hoverOutput === output.index ? -1 : root.hoverOutput)
            }

            Column {
                anchors.verticalCenter: parent.verticalCenter
                x: 14
                width: parent.width - 28
                spacing: 10
                Row {
                    spacing: 10
                    Text {
                        text: "󰋋"
                        color: output.tint
                        font.family: Theme.font
                        font.pixelSize: 26
                    }
                    Column {
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 1
                        Text {
                            text: "AUDÍFONOS " + (output.index + 1)
                            color: Theme.foreground
                            font.family: Theme.font
                            font.pixelSize: Theme.body
                            font.bold: true
                        }
                        Text {
                            text: "y monitores en salidas " + (output.index ? "3-4" : "1-2")
                            color: Theme.dim
                            font.family: Theme.font
                            font.pixelSize: Theme.caption
                        }
                    }
                }
                Level {
                    objectName: "outputLevel"
                    width: parent.width
                    label: "VOL"
                    text: !root.out ? "—" : output.muted ? "silencio" : F.signedDb(root.out.levels[output.index])
                    slider.enabled: !!root.out
                    // It goes down to -127 dB, but below -60 nothing is heard:
                    // the end of the slider is off.
                    slider.minimum: root.owner.offPosition
                    slider.maximum: 0
                    slider.step: 0.5
                    slider.value: root.out ? Math.max(root.owner.offPosition, root.out.levels[output.index]) : root.owner.offPosition
                    onMoved: function(v) { mixer.setOutput(output.index, v <= root.owner.offPosition ? root.out.min : v) }
                }
                Pill {
                    objectName: "outputMute"
                    label: "SILENCIO"
                    onColor: Theme.urgent
                    on: output.muted
                    enabled: !!root.out
                    tip: on ? "Devolverle su volumen" : "Silenciar esta salida"
                    onClicked: mixer.toggleOutputMute(output.index)
                }
                Column {
                    width: parent.width
                    spacing: 5
                    Caption { text: "QUÉ SUENA AQUÍ" }
                    Row {
                        id: routeRow
                        width: parent.width
                        spacing: 5
                        Repeater {
                            model: ["IN 1", "IN 2", "IN 3", "IN 4", "PC"]
                            Pill {
                                objectName: "route"
                                required property var modelData
                                required property int index
                                width: Math.min(48, (routeRow.width - 4 * routeRow.spacing) / 5)
                                label: modelData
                                onColor: output.tint
                                on: root.known && root.sounds(index, output.index)
                                waiting: root.known && root.routes.isPending(root.routes.sources[index], output.index)
                                enabled: root.known && !root.owner.hw.busy
                                tip: (on ? "Dejar de oír " : "Oír ") + modelData + " en esta salida. Se envía con «Aplicar»"
                                onClicked: root.routes.toggleMute(root.routes.sources[index], output.index)
                            }
                        }
                    }
                }
            }
        }
    }
}
