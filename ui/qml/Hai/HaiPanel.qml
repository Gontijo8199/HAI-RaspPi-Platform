import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: panel

    property string heading: ""
    default property alias content: body.data

    radius: 10
    color: theme.card
    border.width: 1
    border.color: theme.divider

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        Item {
            visible: panel.heading !== ""
            Layout.fillWidth: true
            implicitHeight: visible ? 36 : 0

            Label {
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                anchors.leftMargin: 14
                anchors.rightMargin: 14
                text: panel.heading.toUpperCase()
                font.pixelSize: theme.tiny
                font.weight: Font.DemiBold
                font.letterSpacing: 0.6
                color: theme.muted
                elide: Text.ElideRight
            }

            Rectangle {
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.bottom: parent.bottom
                height: 1
                color: theme.divider
            }
        }

        ColumnLayout {
            id: body
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.margins: 14
            spacing: 10
        }
    }
}
