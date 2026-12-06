import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

AbstractButton {
    id: card

    property var module: ({})
    property bool hero: false
    readonly property bool available: !module.reason
    readonly property string category: module.category || ""
    readonly property color accentColor: {
        if (category === "Visão") return theme.catVision
        if (category === "Linguagem") return theme.catLang
        if (category === "ML") return theme.catMl
        if (category === "Agentes") return theme.catAgents
        return theme.blue
    }

    focusPolicy: Qt.TabFocus
    implicitWidth: hero ? 440 : 304
    implicitHeight: hero ? 164 : 112
    Accessible.name: module.title || ""
    Accessible.description: module.reason || module.summary || ""
    scale: card.down ? 0.985 : 1.0
    Behavior on scale { NumberAnimation { duration: 70; easing.type: Easing.OutQuad } }

    background: Item {
        Rectangle {
            anchors.fill: parent
            anchors.topMargin: 2
            anchors.bottomMargin: -2
            radius: 10
            color: theme.shadow
            visible: !card.down
        }

        Rectangle {
            id: surface
            anchors.fill: parent
            radius: 10
            color: card.down ? theme.aiBubble : theme.card
            border.width: card.visualFocus ? 2 : 1
            border.color: card.visualFocus ? theme.focusRing : theme.divider
            clip: true
            Behavior on color { ColorAnimation { duration: 80 } }

            Rectangle {
                anchors.left: parent.left
                anchors.leftMargin: 4
                anchors.top: parent.top
                anchors.topMargin: 12
                anchors.bottom: parent.bottom
                anchors.bottomMargin: 12
                width: 4
                radius: 2
                color: card.available ? card.accentColor : theme.divider
            }
        }
    }

    contentItem: RowLayout {
        spacing: 12

        Rectangle {
            Layout.leftMargin: 16
            Layout.alignment: Qt.AlignVCenter
            implicitWidth: card.hero ? 56 : 44
            implicitHeight: card.hero ? 56 : 44
            radius: 9
            color: card.available ? theme.accentSoft : theme.aiBubble

            Image {
                anchors.centerIn: parent
                source: card.module.icon || ""
                sourceSize.width: card.hero ? 32 : 24
                sourceSize.height: card.hero ? 32 : 24
                opacity: card.available ? 0.94 : 0.4
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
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

            Label {
                visible: card.available && card.category !== "" && card.category !== "Outros"
                text: card.category
                font.pixelSize: theme.tiny
                font.weight: Font.Medium
                color: card.accentColor
            }
        }

        Label {
            Layout.rightMargin: 14
            Layout.alignment: Qt.AlignVCenter
            text: "›"
            font.pixelSize: 22
            color: card.available ? theme.hint : theme.divider
        }
    }
}
