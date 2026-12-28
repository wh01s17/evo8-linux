import QtQuick
import QtQuick.Controls
import "."
import "format.js" as F

// Sound on the PC, without the virtual microphone: how loud each
// input of the interface reaches it, the apps playing, the overall volume and the
// card profiles. The physical inputs and outputs (preamps, headphones) are in
// HardwarePage only, so nothing here looks like them. Nothing here depends on
// the Mezcla being on.
ScrollView {
    id: page
    clip: true

    readonly property var m: mixer.model
    readonly property var meters: mixer.meters
    readonly property var source: m.source
    readonly property bool monitorOn: m.monitor === "on"

    // Standard positions the reset buttons return to.
    readonly property real standardVolume: 1

    function clip(name, ch) {
        var c = mixer.clips ? mixer.clips[name] : null
        return !!(c && c[ch])
    }

    function peak(name, ch) {
        var p = meters ? meters[name] : null
        return p && ch < p.length ? p[ch] : 0
    }

    // The EVO's channels are what the PC sends, not its physical outputs, so
    // they show as one overall volume.
    readonly property bool isEvo: !!m.sink && m.sink.name.indexOf("Audient_EVO8") >= 0

    // Strips of the selected output: one, or a pair of channels each on
    // another multichannel interface.
    readonly property var outputGroups: {
        var s = m.sink
        if (!s) return []
        var n = s.volumes.length
        if (!s.isPro || n <= 2 || isEvo) {
            var all = []
            for (var c = 0; c < n; c++) all.push(c)
            return [{ label: "VOLUMEN", channels: all }]
        }
        var groups = []
        for (var i = 0; i < n; i += 2)
            groups.push({ label: "OUT " + (i + 1) + (i + 1 < n ? "-" + (i + 2) : ""),
                          channels: i + 1 < n ? [i, i + 1] : [i] })
        return groups
    }

    // Strip width that fills the window: the room left after gaps and
    // dividers, shared by every strip (profiles count 1.9). The outputs and the
    // profiles stop shrinking first, to keep their texts whole; the rest share
    // what is left. When that is under minUnit (a browser alone can open ten
    // streams) the apps take one more row, rather than scroll sideways, and in
    // a narrow window the profiles go below.
    readonly property int nInputs: 4
    readonly property int nApps: m.streams.length
    readonly property bool showProfiles: m.cards.length > 0
    readonly property int minUnit: 88
    readonly property int minOutputUnit: 116    // its title and "sale por …"
    readonly property bool profilesBeside: showProfiles && unitFor(Math.min(1, nApps), true) >= minUnit
    readonly property bool profilesBelow: showProfiles && !profilesBeside
    function unitFor(columns, profiles) {
        var outs = outputGroups.length
        var profileUnits = profiles ? 1.9 : 0
        var nGroups = 2 + (nApps > 0 ? 1 : 0) + (profiles ? 1 : 0)
        var gaps = (nInputs - 1) + Math.max(0, columns - 1) + Math.max(0, outs - 1)
        var room = availableWidth - (2 * nGroups - 2) * 14 - (nGroups - 1) - gaps * 6 - 4
        var strips = nInputs + columns
        var fit = room / (strips + outs + profileUnits)
        if (fit < minOutputUnit)
            fit = (room - outs * minOutputUnit) / (strips + profileUnits)
        if (fit < Theme.stripWidth)
            fit = (room - outs * minOutputUnit - profileUnits * Theme.stripWidth) / strips
        return fit
    }
    readonly property int appRows: {
        var rows = 1
        while (rows < nApps && unitFor(Math.ceil(nApps / rows), profilesBeside) < minUnit) rows++
        return rows
    }
    readonly property int appColumns: Math.ceil(nApps / appRows)
    readonly property real unit: Math.max(minUnit, unitFor(appColumns, profilesBeside))
    // Fader height that fills the window below the group titles; the input
    // strips (MONITOR below) are the tallest.
    readonly property real faderHeight: Math.max(140, availableHeight - 30 - inputChrome
        - (profilesBelow ? 70 : 0))     // so that they peek in
    readonly property real stripHeight: faderHeight + inputChrome
    readonly property real inputChrome: inputs.count > 0 && inputs.itemAt(0) ? inputs.itemAt(0).chromeHeight : 330
    // In several rows, the apps share the height of an input strip.
    readonly property real appFaderHeight: appRows === 1 ? faderHeight
        : Math.max(80, (stripHeight - (appRows - 1) * 6) / appRows
                   - (apps.count > 0 && apps.itemAt(0) ? apps.itemAt(0).chromeHeight : 120))

    function groupVolume(channels) {
        var v = 0
        for (var i = 0; i < channels.length; i++) v = Math.max(v, m.sink.volumes[channels[i]] || 0)
        return v
    }

    Item {
        implicitWidth: Math.max(page.availableWidth, consoleRow.implicitWidth)
        implicitHeight: consoleRow.implicitHeight + (page.profilesBelow ? below.implicitHeight + 18 : 0)

        StripGroup {
            id: below
            visible: page.profilesBelow
            x: 2
            y: consoleRow.implicitHeight + 18
            title: "PERFILES"
            tip: "Cómo usa el sistema cada tarjeta de sonido: elige una opción"
            CardProfiles { cards: page.profilesBelow ? page.m.cards : []; width: page.availableWidth - 4 }
        }

        Row {
            id: consoleRow
            x: 2
            spacing: 14

            // ---- inputs ----
            StripGroup {
                title: "TUS ENTRADAS EN LLAMADAS Y GRABACIONES"
                tip: "Qué tan fuerte reciben tus entradas los programas (Discord, OBS, la Mezcla). El preamp está en ENTRADAS Y SALIDAS"
                Repeater {
                    id: inputs
                    model: page.nInputs
                    Strip {
                        unit: page.unit
                        faderHeight: page.faderHeight
                        required property int index
                        readonly property bool hasChannel: !!page.source && index < page.source.volumes.length
                        title: "IN " + (index + 1)
                        iconInput: index
                        compact: true
                        faderTip: "Qué tan fuerte reciben los programas la entrada " + (index + 1) + ": llamadas, grabaciones, la Mezcla y el monitor"
                        faderEnabled: hasChannel
                        maximum: 1.5
                        standard: page.standardVolume
                        value: hasChannel ? page.source.volumes[index] : 0
                        valueText: hasChannel ? F.percent(value) : "—"
                        meterLeft: hasChannel ? F.meterLevel(page.peak("entradas", index)) : -1
                        clipped: page.clip("entradas", index)
                        // Muted = its channel at 0, or the whole source muted by the system.
                        muted: hasChannel && (page.source.mute || (page.source.volumes[index] === 0 && !soloCut))
                        showMute: hasChannel
                        soloVisible: true
                        soloOn: page.m.inputSolo.indexOf(index) >= 0
                        soloCut: page.m.inputCut.indexOf(index) >= 0
                        onMuteToggled: mixer.toggleInputMute(index)
                        onSoloToggled: mixer.toggleInputSolo(index)
                        monitorVisible: index < page.m.inputMonitors.length
                        monitorChecked: page.monitorOn || !!page.m.inputMonitors[index]
                        monitorEnabled: !page.monitorOn
                        monitorTip: page.monitorOn
                            ? "Suena el Monitor del micrófono virtual: apágalo para oír la entrada sola"
                            : "Escuchar esta entrada en la salida"
                        onTopMoved: function(v) { mixer.setPreamp(index, v) }
                        onMoved: function(v) { mixer.setSourceChannel(index, v) }
                        onMonitorToggled: mixer.toggleInputMonitor(index)
                    }
                }
            }

            Divider { height: page.stripHeight + 22; visible: page.nApps > 0 }

            // ---- apps ----
            StripGroup {
                visible: page.nApps > 0
                title: "APPS"
                ScrollList {
                    objectName: "appsScroll"
                    width: appGrid.implicitWidth
                    height: Math.min(contentHeight, page.stripHeight)
                    contentHeight: appGrid.implicitHeight
                    Grid {
                        id: appGrid
                        columns: Math.max(1, page.appColumns)
                        spacing: 6
                        Repeater {
                            id: apps
                            model: page.m.streams
                            Strip {
                                unit: page.unit
                                faderHeight: page.appFaderHeight
                                required property var modelData
                                title: modelData.label
                                subtitle: modelData.shared ? "por Compartido" : "a la salida"
                                compact: true
                                faderTip: "Volumen de esta app"
                                maximum: 1.5
                                standard: page.standardVolume
                                value: modelData.volume
                                valueText: F.percent(modelData.volume)
                                muted: modelData.mute
                                onMoved: function(v) { mixer.setStreamVolume(modelData.index, v) }
                                onMuteToggled: mixer.toggleStreamMute(modelData.index)
                            }
                        }
                    }
                }
            }

            Divider { height: page.stripHeight + 22 }

            // ---- selected output ----
            StripGroup {
                title: "TODAS LAS APPS"
                tip: "El volumen de todas las apps juntas. El volumen de los audífonos está en ENTRADAS Y SALIDAS"
                Repeater {
                    model: page.outputGroups
                    Strip {
                        unit: Math.max(page.unit, page.minOutputUnit)
                        faderHeight: page.faderHeight
                        required property var modelData
                        required property int index
                        title: modelData.label
                        compact: true
                        subtitle: page.m.sink ? "sale por " + page.m.sink.label : ""
                        faderTip: "Volumen de todas las apps juntas" + (page.m.sink ? ", que salen por " + page.m.sink.label : "")
                        standard: page.standardVolume
                        value: page.m.sink ? page.groupVolume(modelData.channels) : 0
                        valueText: F.percent(value)
                        muted: !!page.m.sink && page.m.sink.mute
                        showMute: index === 0
                        onMoved: function(v) { mixer.setSinkChannels(modelData.channels, v) }
                        onMuteToggled: mixer.toggleSinkMute()
                    }
                }
            }

            Divider { height: page.stripHeight + 22; visible: page.profilesBeside }

            // ---- card profiles ----
            StripGroup {
                visible: page.profilesBeside
                title: "PERFILES"
                tip: "Cómo usa el sistema cada tarjeta de sonido: elige una opción"
                CardProfiles {
                    cards: page.m.cards
                    unit: Math.max(page.unit, Theme.stripWidth)
                    maxHeight: page.stripHeight      // as tall as an input strip
                }
            }
        }
    }
}
