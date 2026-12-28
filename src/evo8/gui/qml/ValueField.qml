import QtQuick
import "."
import "format.js" as F

// A control's value; a click turns it into a field to type it: Enter applies
// (clamped to the range, on the step grid), Esc cancels.
Item {
    id: root
    property string text: ""        // as shown; typed in the control's units
    property real value: 0
    property real minimum: 0
    property real maximum: 1
    property real step: 0.01
    property bool active: true
    property int align: Text.AlignHCenter
    signal changed(real v)
    implicitHeight: valueLabel.implicitHeight
    Text {
        id: valueLabel
        anchors.fill: parent
        visible: !field.visible
        horizontalAlignment: root.align
        text: root.text
        color: root.active ? Theme.foreground : Theme.dim
        font.family: Theme.font
        font.pixelSize: Theme.caption
        font.bold: true
        font.underline: root.active && valueMouse.containsMouse
    }
    MouseArea {
        id: valueMouse
        anchors.fill: parent
        enabled: root.active
        hoverEnabled: true
        cursorShape: Qt.IBeamCursor
        onClicked: {
            field.text = String(Math.round(root.value * 100) / 100)
            field.visible = true
            field.forceActiveFocus()
            field.selectAll()
        }
    }
    Tip {
        visible: valueMouse.containsMouse && !field.visible
        text: "Clic para escribir el valor (" + root.minimum + " a " + root.maximum + ")"
    }
    Rectangle {
        anchors.fill: field
        anchors.margins: -2
        visible: field.visible
        color: Theme.surface
        radius: Theme.radius
        border.color: field.invalid ? Theme.urgent : Theme.accent
    }
    TextInput {
        id: field
        objectName: "typedValue"
        property bool invalid: text !== "" && F.parseTyped(text, root.minimum, root.maximum, root.step) === null
        anchors.fill: parent
        visible: false
        horizontalAlignment: root.align
        color: Theme.foreground
        selectionColor: Theme.alpha(Theme.accent, 0.5)
        font.family: Theme.font
        font.pixelSize: Theme.caption
        font.bold: true
        selectByMouse: true
        function commit() {
            var v = F.parseTyped(text, root.minimum, root.maximum, root.step)
            visible = false
            if (v !== null) root.changed(v)
        }
        onAccepted: commit()
        onActiveFocusChanged: if (!activeFocus && visible) commit()
        // Esc here cancels the edit instead of closing the window.
        Keys.onShortcutOverride: function(e) { e.accepted = (e.key === Qt.Key_Escape) }
        Keys.onEscapePressed: visible = false
    }
    // While editing, a click anywhere else in the window applies, like
    // Enter (clicking empty space takes no focus, so focus loss is not
    // enough). The click still reaches whatever is under it.
    MouseArea {
        parent: field.visible && field.Window.window ? field.Window.window.contentItem : field
        anchors.fill: parent
        z: 10000
        enabled: field.visible
        visible: field.visible
        onPressed: function(mouse) {
            var p = mapToItem(field, mouse.x, mouse.y)
            if (p.x < 0 || p.y < 0 || p.x > field.width || p.y > field.height)
                field.commit()
            mouse.accepted = false
        }
    }
}
