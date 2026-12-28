import QtQuick
import QtQuick.Controls
import "."

// A part of a page that scrolls on its own, up and down, so the rest stays put.
// Its bar goes in the margin at its right and stays in sight while there is more.
Item {
    id: root
    default property alias items: flick.flickableData
    property alias contentHeight: flick.contentHeight
    property alias contentY: flick.contentY
    readonly property bool scrolls: contentHeight > height + 0.5

    Flickable {
        id: flick
        anchors.fill: parent
        contentWidth: width
        clip: true
        interactive: root.scrolls
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar {
            id: bar
            parent: root
            x: root.width + 2
            height: root.height
            padding: 0
            policy: root.scrolls ? ScrollBar.AlwaysOn : ScrollBar.AlwaysOff
            contentItem: Rectangle {
                implicitWidth: 4
                radius: 2
                color: Theme.alpha(Theme.foreground, bar.pressed || bar.hovered ? 0.6 : 0.3)
            }
        }
    }
}
