import QtQuick
import QtQuick.Shapes
import "."
import "format.js" as F

// The EVO 8 as a diagram: what comes in on the left, what goes out on the
// right, and through the box a cable for every source that sounds in an
// output, in that output's colour. Each control sits on what it controls.
// "Avanzado", in each output, gives every source a level of its own there.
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
    readonly property real outputWidth: Math.max(270, Math.min(420, width * 0.33))
    readonly property real levelHeight: 20
    readonly property real levelGap: 3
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

    // Whether a source sounds in an output.
    component RoutePill: Pill {
        property int source: 0
        property int out: 0
        readonly property var src: root.routes.sources[source]
        label: ["IN 1", "IN 2", "IN 3", "IN 4", "APPS"][source]
        onColor: root.outColors[out]
        on: root.known && root.sounds(source, out)
        waiting: root.known && root.routes.isPending(src, out)
        enabled: root.known && !root.owner.hw.busy
        tip: (on ? "Dejar de oír " : "Oír ") + label + " en esta salida. Se envía con «Aplicar»"
        onClicked: root.routes.toggleMute(src, out)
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
            readonly property real y2: root.headerHeight + o * (root.outputHeight + 14)
                + (card && card.advanced ? card.levelsY + src * (root.levelHeight + root.levelGap) + root.levelHeight / 2
                                         : root.outputHeight / 2 + (src - 2) * 12)
            readonly property var card: outputCards.count > o ? outputCards.itemAt(o) : null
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
                        text: source.pc ? "APPS" : "IN " + (source.index + 1)
                        color: Theme.foreground
                        font.family: Theme.font
                        font.pixelSize: Theme.body
                        font.bold: true
                    }
                    Text {
                        visible: source.pc
                        x: 74
                        anchors.verticalCenter: parent.verticalCenter
                        text: root.pcHere ? "todas juntas" : "salen por otra parte"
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
                            tip: source.pc ? "Silenciar todas las apps (lo mismo que en APPS Y LLAMADAS)"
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
        id: outputCards
        model: 2
        Rectangle {
            id: output
            objectName: "evoOutput"
            required property int index
            readonly property color tint: root.outColors[index]
            readonly property bool muted: !!root.out && root.out.muted[index]
            property bool advanced: false
            readonly property real levelsY: controls.y + levels.y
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
                id: controls
                anchors.verticalCenter: parent.verticalCenter
                x: 14
                width: parent.width - 28
                spacing: 7
                Item {
                    width: parent.width
                    height: 30
                    Text {
                        id: headphones
                        anchors.verticalCenter: parent.verticalCenter
                        text: "󰋋"
                        color: output.tint
                        font.family: Theme.font
                        font.pixelSize: 26
                    }
                    Column {
                        anchors.left: headphones.right
                        anchors.leftMargin: 10
                        anchors.right: outputMute.left
                        anchors.rightMargin: 6
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 1
                        Text {
                            width: parent.width
                            elide: Text.ElideRight
                            text: "AUDÍFONOS " + (output.index + 1)
                            color: Theme.foreground
                            font.family: Theme.font
                            font.pixelSize: Theme.body
                            font.bold: true
                        }
                        Text {
                            width: parent.width
                            elide: Text.ElideRight
                            text: "y salidas " + (output.index ? "3-4" : "1-2")
                            color: Theme.dim
                            font.family: Theme.font
                            font.pixelSize: Theme.caption
                        }
                    }
                    Pill {
                        id: outputMute
                        objectName: "outputMute"
                        anchors.right: parent.right
                        anchors.verticalCenter: parent.verticalCenter
                        label: "SILENCIO"
                        onColor: Theme.urgent
                        on: output.muted
                        enabled: !!root.out
                        tip: on ? "Devolverle su volumen" : "Silenciar esta salida"
                        onClicked: mixer.toggleOutputMute(output.index)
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
                Item {
                    width: parent.width
                    height: advancedPill.height
                    Caption {
                        anchors.left: parent.left
                        anchors.right: advancedPill.left
                        anchors.rightMargin: 6
                        anchors.verticalCenter: parent.verticalCenter
                        elide: Text.ElideRight
                        text: "QUÉ SUENA AQUÍ"
                    }
                    Pill {
                        id: advancedPill
                        objectName: "outputAdvanced"
                        anchors.right: parent.right
                        height: 20
                        label: (output.advanced ? "▾" : "▸") + " Avanzado"
                        tip: output.advanced ? "Ocultar los volúmenes por separado"
                                             : "Un volumen para cada entrada y para las apps, solo en esta salida"
                        onClicked: output.advanced = !output.advanced
                    }
                }
                Row {
                    id: routeRow
                    visible: !output.advanced
                    width: parent.width
                    spacing: 5
                    Repeater {
                        model: 5
                        RoutePill {
                            required property int index
                            objectName: "route"
                            source: index
                            out: output.index
                            width: Math.min(48, (routeRow.width - 4 * routeRow.spacing) / 5)
                        }
                    }
                }
                // The same buttons, each with how loud it sounds here.
                Column {
                    id: levels
                    visible: output.advanced
                    width: parent.width
                    spacing: root.levelGap
                    Repeater {
                        model: 5
                        Row {
                            id: route
                            required property int index
                            readonly property var src: root.routes.sources[index]
                            readonly property var st: root.known ? root.routes.stateOf(src, output.index) : null
                            readonly property bool on: !!st && !st.muted
                            width: levels.width
                            height: root.levelHeight
                            spacing: 8
                            function setLevel(v) { root.routes.write(src, v, on ? st.pan : 0, output.index) }
                            RoutePill {
                                id: routePill
                                objectName: "levelRoute"
                                source: route.index
                                out: output.index
                                anchors.verticalCenter: parent.verticalCenter
                                width: 48
                                height: 20
                            }
                            PixelSlider {
                                id: routeSlider
                                objectName: "routeLevel"
                                anchors.verticalCenter: parent.verticalCenter
                                width: parent.width - routePill.width - routeValue.width - 2 * parent.spacing
                                enabled: root.known && !root.owner.hw.busy
                                minimum: root.owner.offPosition
                                maximum: 0
                                step: 1
                                standard: 0
                                value: route.on ? Math.max(minimum, route.st.level) : minimum
                                onMoved: function(v) { route.setLevel(v) }
                                onRightClicked: root.routes.toggleMute(route.src, output.index)
                            }
                            ValueField {
                                id: routeValue
                                anchors.verticalCenter: parent.verticalCenter
                                width: 62
                                align: Text.AlignRight
                                text: !route.st ? "—" : route.on ? Math.round(route.st.level) + " dB" : "apagado"
                                active: routeSlider.enabled
                                value: routeSlider.value
                                minimum: routeSlider.minimum
                                maximum: routeSlider.maximum
                                step: routeSlider.step
                                onChanged: function(v) { route.setLevel(v) }
                            }
                        }
                    }
                }
            }
        }
    }
}
