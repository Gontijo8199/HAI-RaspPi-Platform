import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: seg

    property var options: []
    property int currentIndex: 0
    signal selected(int index)

    radius: 6
    color: theme.aiBubble
    border.width: 1
    border.color: theme.divider
    implicitHeight: 40
    implicitWidth: row.implicitWidth + 6

    RowLayout {
        id: row
        anchors.fill: parent
        anchors.margins: 3
        spacing: 2

        Repeater {
            model: seg.options

            AbstractButton {
                id: opt
                required property int index
                required property var modelData
                readonly property bool active: index === seg.currentIndex
                readonly property string labelText: typeof modelData === "string" ? modelData : (modelData.label || "")
                objectName: modelData && modelData.name ? modelData.name : ""

                Layout.fillWidth: true
                Layout.fillHeight: true
                implicitWidth: Math.max(64, lbl.implicitWidth + 20)
                focusPolicy: Qt.TabFocus
                Accessible.name: labelText
                onClicked: seg.selected(index)

                background: Rectangle {
                    radius: 4
                    color: opt.active ? theme.card : (opt.down ? theme.pressed : "transparent")
                    border.width: opt.active ? 1 : 0
                    border.color: theme.divider
                }

                contentItem: Text {
                    id: lbl
                    text: opt.labelText
                    font.pixelSize: theme.small
                    font.weight: opt.active ? Font.DemiBold : Font.Normal
                    color: opt.active ? theme.text : theme.muted
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    elide: Text.ElideRight
                }
            }
        }
    }
}
