import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: bar

    implicitHeight: 44
    color: theme.card

    Rectangle {
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        height: 1
        color: theme.divider
    }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 20
        anchors.rightMargin: 20
        spacing: 10

        Rectangle {
            implicitWidth: 26
            implicitHeight: 26
            radius: 6
            color: theme.blue

            Label {
                anchors.centerIn: parent
                text: "H"
                font.pixelSize: 14
                font.bold: true
                color: "#ffffff"
            }
        }

        Label {
            text: "HAI Lab"
            font.pixelSize: theme.body
            font.weight: Font.DemiBold
            color: theme.text
        }

        Label {
            text: "·"
            font.pixelSize: theme.body
            color: theme.hint
        }

        Label {
            text: "Inteligência Artificial"
            font.pixelSize: theme.small
            color: theme.muted
            Layout.fillWidth: true
            elide: Text.ElideRight
        }

        AbstractButton {
            id: modePill
            objectName: "llmModeButton"
            text: app.llmModeLabel
            visible: app.llmModeLabel !== ""
            focusPolicy: Qt.TabFocus
            leftPadding: 12
            rightPadding: 14
            topPadding: 0
            bottomPadding: 0
            implicitHeight: 32
            implicitWidth: pillRow.implicitWidth + leftPadding + rightPadding
            onClicked: app.cycleLlmMode()

            readonly property bool isOffline: text.indexOf("Local") !== -1 || text.indexOf("Offline") !== -1

            background: Rectangle {
                radius: 16
                color: modePill.down ? theme.pressed : theme.blockBg
                border.width: modePill.visualFocus ? 2 : 1
                border.color: modePill.visualFocus ? theme.focusRing : theme.divider
            }

            contentItem: Row {
                id: pillRow
                anchors.centerIn: parent
                spacing: 7

                Rectangle {
                    width: 8
                    height: 8
                    radius: 4
                    anchors.verticalCenter: parent.verticalCenter
                    color: modePill.isOffline ? theme.amber : theme.green
                }

                Label {
                    text: modePill.text
                    font.pixelSize: theme.small
                    font.weight: Font.Medium
                    color: theme.text
                    anchors.verticalCenter: parent.verticalCenter
                }
            }
        }
    }
}
