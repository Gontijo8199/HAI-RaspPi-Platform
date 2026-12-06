import QtQuick
import QtQuick.Controls

Button {
    id: control

    property string kind: "primary"
    property int textSize: theme.button

    readonly property var colors: ({
        "primary": [theme.blue, theme.blueDark, "#ffffff"],
        "success": [theme.green, theme.greenDark, "#ffffff"],
        "danger": [theme.red, theme.redDark, "#ffffff"],
        "secondary": [theme.card, theme.pressed, theme.text],
        "ghost": ["transparent", theme.pressed, theme.muted]
    })[kind] || [theme.blue, theme.blueDark, "#ffffff"]

    focusPolicy: Qt.TabFocus
    font.pixelSize: textSize
    font.weight: kind === "ghost" ? Font.Medium : Font.DemiBold
    leftPadding: 14
    rightPadding: 14
    topPadding: 8
    bottomPadding: 8
    implicitWidth: Math.max(theme.touchMin, implicitContentWidth + leftPadding + rightPadding)
    implicitHeight: Math.max(theme.touchMin, implicitContentHeight + topPadding + bottomPadding)
    Accessible.name: text

    contentItem: Text {
        text: control.text
        font: control.font
        color: control.enabled ? control.colors[2] : theme.hint
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }

    background: Rectangle {
        radius: 6
        color: !control.enabled ? (control.kind === "ghost" ? "transparent" : theme.disabledBg)
             : control.down ? control.colors[1] : control.colors[0]
        border.width: control.visualFocus ? 2 : (control.kind === "secondary" ? 1 : 0)
        border.color: control.visualFocus ? theme.focusRing : theme.divider
        Behavior on color { ColorAnimation { duration: 80 } }
    }
}
