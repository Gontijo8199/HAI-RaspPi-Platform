import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: header

    property alias title: titleLabel.text
    property string subtitle: ""
    property bool busy: false
    default property alias actions: tail.data
    signal back()

    implicitHeight: 54
    radius: 10
    color: theme.card
    border.width: 1
    border.color: theme.divider
    clip: true

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 10
        anchors.rightMargin: 12
        spacing: 10

        HaiButton {
            objectName: "backButton"
            text: "← Menu"
            kind: "ghost"
            onClicked: header.back()
        }

        Rectangle {
            implicitWidth: 1
            implicitHeight: 24
            color: theme.divider
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 1

            Label {
                id: titleLabel
                Layout.fillWidth: true
                font.pixelSize: theme.title
                font.weight: Font.DemiBold
                color: theme.text
                elide: Text.ElideRight
            }

            Label {
                visible: header.subtitle !== ""
                Layout.fillWidth: true
                text: header.subtitle
                font.pixelSize: theme.tiny
                color: theme.muted
                elide: Text.ElideRight
            }
        }

        Row {
            id: tail
            spacing: 8
        }
    }

    Rectangle {
        visible: header.busy
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        height: 3
        color: theme.accentSoft

        Rectangle {
            id: bar
            width: parent.width * 0.32
            height: parent.height
            color: theme.blue

            SequentialAnimation on x {
                running: header.busy
                loops: Animation.Infinite
                NumberAnimation { from: -bar.width; to: header.width; duration: 1100; easing.type: Easing.InOutQuad }
            }
        }
    }
}
