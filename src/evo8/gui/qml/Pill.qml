import QtQuick
import "."

// A small labelled button that lights up while on; outlined in the accent
// colour while its change waits for "Aplicar".
Rectangle {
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
