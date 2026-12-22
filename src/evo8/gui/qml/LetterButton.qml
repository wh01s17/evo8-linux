import QtQuick
import "."

// A small lettered console button (S, M) that lights up while it is on.
Rectangle {
    id: btn
    property string letter: ""
    property bool on: false
    property color onColor: Theme.accent
    property bool active: true
    property string tip: ""
    signal clicked()
    width: 24
    height: 22
    radius: Theme.radius
    color: on ? onColor : "transparent"
    border.width: 1
    border.color: on ? onColor : Theme.alpha(Theme.foreground, mouse.containsMouse ? 0.7 : 0.35)
    opacity: active ? 1 : 0.25

    Text {
        anchors.centerIn: parent
        text: btn.letter
        color: btn.on ? Theme.background : Theme.foreground
        font.family: Theme.font
        font.pixelSize: Theme.body
        font.bold: true
    }
    MouseArea {
        id: mouse
        anchors.fill: parent
        anchors.margins: -3
        enabled: btn.active
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: btn.clicked()
    }
    Tip {
        visible: mouse.containsMouse && btn.tip !== ""
        text: btn.tip
    }
}
