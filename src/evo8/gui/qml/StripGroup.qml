import QtQuick
import "."

// A labelled group of strips side by side.
Column {
    id: group
    property string title: ""
    property string tip: ""
    default property alias strips: row.data
    spacing: 10

    Text {
        id: heading
        // As wide as its strips, whatever the font: a longer title must not
        // push the groups beside it. The whole of it is in the tip.
        width: row.width
        elide: Text.ElideRight
        text: group.title
        color: Theme.dim
        font.family: Theme.font
        font.pixelSize: Theme.caption
        font.letterSpacing: 1.4
        font.bold: true
        HoverHandler { id: titleHover }
        Tip {
            visible: titleHover.hovered && text !== ""
            text: (heading.truncated ? group.title + (group.tip !== "" ? ": " : "") : "") + group.tip
        }
    }
    Row {
        id: row
        spacing: 6
    }
}
