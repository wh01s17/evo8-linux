import QtQuick
import "."

// One joined control to pick one of a few options.
Rectangle {
    id: root
    property var options: []
    property int current: 0
    signal picked(int index)
    width: row.implicitWidth + 2
    height: row.implicitHeight + 2
    radius: Theme.radius
    color: "transparent"
    border.width: 1
    border.color: Theme.alpha(Theme.foreground, 0.35)

    Row {
        id: row
        x: 1
        y: 1
        Repeater {
            model: root.options
            Rectangle {
                required property var modelData
                required property int index
                readonly property bool chosen: root.current === index
                width: label.implicitWidth + 32
                height: label.implicitHeight + 14
                radius: Theme.radius
                color: chosen ? Theme.alpha(Theme.accent, 0.3)
                     : mouse.containsMouse ? Theme.alpha(Theme.foreground, 0.08) : "transparent"
                Text {
                    id: label
                    anchors.centerIn: parent
                    text: (parent.chosen ? "● " : "○ ") + modelData
                    color: parent.chosen ? Theme.foreground : Theme.dim
                    font.family: Theme.font
                    font.pixelSize: Theme.body
                    font.bold: parent.chosen
                }
                MouseArea {
                    id: mouse
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.picked(index)
                }
            }
        }
    }
}
