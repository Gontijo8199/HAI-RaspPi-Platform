import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

AbstractButton {
    id: card

    property var module: ({})
    property bool hero: false
    readonly property bool available: !module.reason

    focusPolicy: Qt.TabFocus
    implicitWidth: hero ? 440 : 304
    implicitHeight: hero ? 164 : 104
    Accessible.name: module.title || ""
    Accessible.description: module.reason || module.summary || ""

    background: Rectangle {
        radius: 8
        color: card.down ? theme.aiBubble : theme.card
        border.width: card.visualFocus ? 2 : 1
        border.color: card.visualFocus ? theme.focusRing : theme.divider
        Behavior on color { ColorAnimation { duration: 80 } }
    }

    contentItem: RowLayout {
        spacing: 14

        Rectangle {
            Layout.leftMargin: 14
            Layout.alignment: Qt.AlignVCenter
            implicitWidth: card.hero ? 56 : 44
            implicitHeight: card.hero ? 56 : 44
            radius: 8
            color: theme.aiBubble
            border.width: 1
            border.color: theme.divider

            Image {
                anchors.centerIn: parent
                source: card.module.icon || ""
                sourceSize.width: card.hero ? 34 : 26
                sourceSize.height: card.hero ? 34 : 26
                opacity: card.available ? 0.92 : 0.4
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            Layout.rightMargin: 14
            Layout.alignment: Qt.AlignVCenter
            spacing: 3

            Label {
                Layout.fillWidth: true
                text: card.module.title || ""
                font.pixelSize: card.hero ? theme.title : theme.body
                font.weight: Font.DemiBold
                color: card.available ? theme.text : theme.muted
                elide: Text.ElideRight
            }

            Label {
                Layout.fillWidth: true
                visible: text !== ""
                text: card.available ? (card.module.summary || "") : card.module.shortReason
                font.pixelSize: theme.small
                color: card.available ? theme.muted : theme.errorFg
                wrapMode: Text.Wrap
                maximumLineCount: 2
                elide: Text.ElideRight
            }
        }
    }
}
