import QtQuick
import "."

// "Reiniciar la EVO 8": asks first, because it cuts the EVO's audio, and then
// says how it went.
Column {
    id: root
    property bool connected: false
    property bool asking: false
    property bool used: false       // the message is about this restart
    readonly property var hw: mixer.hardware
    spacing: 8

    onConnectedChanged: if (!connected) asking = false

    Pill {
        objectName: "restartEvo"
        visible: !root.asking
        enabled: root.connected && !root.hw.busy
        label: "Reiniciar la EVO 8"
        tip: "Para cuando no suena o no responde. Conserva sus volúmenes y su mezcla."
        onClicked: root.asking = true
    }
    Text {
        visible: text !== ""
        width: parent.width
        text: root.asking ? "Corta el audio de la EVO cerca de un segundo, también en llamadas y grabaciones. ¿Reiniciar?"
            : root.used ? root.hw.message : ""
        color: !root.asking && String(root.hw.message).indexOf("Error") === 0 ? Theme.urgent : Theme.foreground
        font.family: Theme.font
        font.pixelSize: Theme.caption
        wrapMode: Text.WordWrap
    }
    Row {
        visible: root.asking
        spacing: 8
        Pill {
            objectName: "restartYes"
            label: "Reiniciar"
            on: true
            onColor: Theme.warn
            enabled: root.connected && !root.hw.busy
            onClicked: { root.asking = false; root.used = true; mixer.hwRestart() }
        }
        Pill { objectName: "restartNo"; label: "Cancelar"; onClicked: root.asking = false }
    }
}
