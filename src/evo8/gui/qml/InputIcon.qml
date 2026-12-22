import QtQuick
import QtQuick.Controls
import "."
import "icons.js" as Icons

// What is plugged into an interface input, as an icon chosen by the user. A
// click opens the choices; the same icon shows wherever the input does.
GlyphButton {
    id: root
    property int input: 0           // 0-based
    property int size: 20
    readonly property string key: mixer.model.inputIcons[input] || ""
    readonly property var icon: Icons.find(key)

    width: size + 2
    height: 26
    font.pixelSize: icon ? size : Theme.body
    text: icon ? icon.glyph : "󰐕"
    color: icon ? Theme.accent : Theme.dim
    tip: menu.opened ? "" : icon ? icon.label + " · clic para cambiar" : "Elegir un ícono para la entrada " + (input + 1)
    onClicked: menu.open()

    Popup {
        id: menu
        y: root.height + 4
        margins: 6
        padding: 8
        background: Rectangle {
            color: Theme.surface
            radius: Theme.radius
            border.color: Theme.alpha(Theme.foreground, 0.3)
        }
        contentItem: Column {
            spacing: 6
            Grid {
                columns: 5
                spacing: 2
                Repeater {
                    model: Icons.ALL
                    Rectangle {
                        required property var modelData
                        readonly property bool current: modelData.key === root.key
                        width: 36
                        height: 36
                        radius: Theme.radius
                        color: current || choice.containsMouse ? Theme.alpha(Theme.foreground, 0.12) : "transparent"
                        Text {
                            anchors.centerIn: parent
                            text: modelData.glyph
                            color: parent.current ? Theme.accent : Theme.foreground
                            font.family: Theme.font
                            font.pixelSize: 22
                        }
                        MouseArea {
                            id: choice
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: {
                                mixer.setInputIcon(root.input, modelData.key)
                                menu.close()
                            }
                        }
                        Tip { visible: choice.containsMouse; text: modelData.label }
                    }
                }
            }
            GlyphButton {
                visible: root.key !== ""
                text: "󰅖  Sin ícono"
                font.pixelSize: Theme.caption
                onClicked: {
                    mixer.setInputIcon(root.input, "")
                    menu.close()
                }
            }
        }
    }
}
