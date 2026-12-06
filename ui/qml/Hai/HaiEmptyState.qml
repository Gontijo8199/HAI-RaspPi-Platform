import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: empty

    property string glyph: "○"
    property string title: ""
    property string hint: ""

    spacing: 10

    Rectangle {
        Layout.alignment: Qt.AlignHCenter
        implicitWidth: 48
        implicitHeight: 48
        radius: 24
        color: theme.accentSoft

        Label {
            anchors.centerIn: parent
            text: empty.glyph
            font.pixelSize: 20
            font.weight: Font.DemiBold
            color: theme.blue
        }
    }

    Label {
        visible: empty.title !== ""
        Layout.alignment: Qt.AlignHCenter
        Layout.fillWidth: true
        horizontalAlignment: Text.AlignHCenter
        text: empty.title
        font.pixelSize: theme.body
        font.weight: Font.DemiBold
        color: theme.text
        wrapMode: Text.Wrap
    }

    Label {
        visible: empty.hint !== ""
        Layout.alignment: Qt.AlignHCenter
        Layout.fillWidth: true
        Layout.maximumWidth: 360
        horizontalAlignment: Text.AlignHCenter
        text: empty.hint
        font.pixelSize: theme.small
        color: theme.muted
        wrapMode: Text.Wrap
    }
}
