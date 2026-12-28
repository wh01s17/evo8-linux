import QtQuick
import "."

// A level on one line: label, slider and its value (click to type it).
Row {
    id: lvl
    property string label: ""
    property string text: ""
    property alias slider: slider
    property bool editable: true
    signal moved(real v)
    spacing: 8
    Text {
        id: lvlLabel
        width: 28
        anchors.verticalCenter: parent.verticalCenter
        text: lvl.label
        color: Theme.dim
        font.family: Theme.font
        font.pixelSize: Theme.caption
        font.letterSpacing: 1.2
        font.bold: true
    }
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
