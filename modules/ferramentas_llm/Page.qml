import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Hai

Item {
    id: page
    objectName: "toolsLabPage"

    property var controller

    ColumnLayout {
        anchors.fill: parent
        anchors.leftMargin: 20
        anchors.rightMargin: 20
        anchors.topMargin: 8
        anchors.bottomMargin: 8
        spacing: 8

        PageHeader {
            Layout.fillWidth: true
            title: page.controller ? page.controller.title : ""
            onBack: page.controller.back()
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 8

            HaiButton {
                objectName: "missionButton1"
                text: "Missão 1"
                textSize: theme.small
                kind: page.controller && page.controller.missionIndex === 0 ? "primary" : "secondary"
                enabled: page.controller && !page.controller.busy
                onClicked: page.controller.selectMission(0)
            }
            HaiButton {
                objectName: "missionButton2"
                text: "Missão 2"
                textSize: theme.small
                kind: page.controller && page.controller.missionIndex === 1 ? "primary" : "secondary"
                enabled: page.controller && !page.controller.busy
                onClicked: page.controller.selectMission(1)
            }
            HaiButton {
                objectName: "missionButton3"
                text: "Missão 3"
                textSize: theme.small
                kind: page.controller && page.controller.missionIndex === 2 ? "primary" : "secondary"
                enabled: page.controller && !page.controller.busy
                onClicked: page.controller.selectMission(2)
            }

            Item { Layout.fillWidth: true }

            HaiButton {
                objectName: "toolDocs"
                text: (page.controller && page.controller.toolDocs ? "✓ " : "") + "📄 Documentos"
                textSize: theme.small
                kind: page.controller && page.controller.toolDocs ? "success" : "secondary"
                enabled: page.controller && !page.controller.busy
                onClicked: page.controller.toggleTool("docs")
            }
            HaiButton {
                objectName: "toolCalc"
                text: (page.controller && page.controller.toolCalc ? "✓ " : "") + "🧮 Calculadora"
                textSize: theme.small
                kind: page.controller && page.controller.toolCalc ? "success" : "secondary"
                enabled: page.controller && !page.controller.busy
                onClicked: page.controller.toggleTool("calc")
            }
            HaiButton {
                objectName: "toolAgenda"
                text: (page.controller && page.controller.toolAgenda ? "✓ " : "") + "📅 Agenda"
                textSize: theme.small
                kind: page.controller && page.controller.toolAgenda ? "success" : "secondary"
                enabled: page.controller && !page.controller.busy
                onClicked: page.controller.toggleTool("agenda")
            }
        }

        Rectangle {
            Layout.fillWidth: true
            implicitHeight: questionRow.implicitHeight + 24
            radius: 14
            color: theme.infoBg
            border.width: 1
            border.color: theme.divider

            RowLayout {
                id: questionRow
                anchors.fill: parent
                anchors.margins: 12
                spacing: 16

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 4

                    Label {
                        objectName: "missionTitle"
                        Layout.fillWidth: true
                        text: page.controller ? page.controller.missionTitle : ""
                        font.pixelSize: theme.small
                        font.bold: true
                        color: theme.infoFg
                    }
                    Label {
                        objectName: "missionQuestion"
                        Layout.fillWidth: true
                        text: page.controller ? page.controller.missionQuestion : ""
                        wrapMode: Text.Wrap
                        font.pixelSize: theme.body
                        font.bold: true
                        color: theme.text
                    }
                    Label {
                        objectName: "missionHint"
                        Layout.fillWidth: true
                        text: page.controller ? page.controller.missionRequiredHint : ""
                        wrapMode: Text.Wrap
                        font.pixelSize: theme.small
                        color: theme.muted
                    }
                }

                HaiButton {
                    objectName: "askButton"
                    Layout.preferredWidth: 220
                    Layout.preferredHeight: 60
                    text: page.controller && page.controller.busy ? "Pensando…" : "✨ Perguntar à IA"
                    enabled: page.controller && !page.controller.busy
                    onClicked: page.controller.ask()
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 12

            Rectangle {
                Layout.preferredWidth: 320
                Layout.fillHeight: true
                radius: 14
                color: theme.card
                border.width: 1
                border.color: theme.divider

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 12
                    spacing: 8

                    Label {
                        text: "🔧 Ferramentas usadas pela IA"
                        font.pixelSize: theme.small
                        font.bold: true
                        color: theme.text
                    }

                    Flickable {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        contentHeight: badges.implicitHeight
                        boundsBehavior: Flickable.StopAtBounds

                        Flow {
                            id: badges
                            width: parent.width
                            spacing: 8

                            Repeater {
                                model: page.controller ? page.controller.steps : null
                                delegate: Rectangle {
                                    required property string title
                                    required property string detail
                                    radius: 10
                                    color: theme.infoBg
                                    border.width: 1
                                    border.color: theme.divider
                                    implicitWidth: badgeRow.implicitWidth + 20
                                    implicitHeight: badgeRow.implicitHeight + 12

                                    RowLayout {
                                        id: badgeRow
                                        anchors.centerIn: parent
                                        spacing: 6

                                        Label {
                                            objectName: "stepTitle"
                                            text: title
                                            font.pixelSize: theme.small
                                            font.bold: true
                                            font.family: "monospace"
                                            color: theme.infoFg
                                        }
                                        Label {
                                            objectName: "stepDetail"
                                            visible: detail !== ""
                                            text: detail
                                            font.pixelSize: theme.small
                                            color: theme.muted
                                        }
                                    }
                                }
                            }

                            Label {
                                objectName: "stepsEmpty"
                                visible: page.controller && page.controller.steps.count === 0
                                text: page.controller && page.controller.busy
                                      ? "Consultando as ferramentas…"
                                      : "Nenhuma ferramenta usada ainda."
                                font.pixelSize: theme.small
                                color: theme.hint
                            }
                        }
                    }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                radius: 14
                color: theme.card
                border.width: 1
                border.color: theme.divider

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 14
                    spacing: 8

                    Label {
                        text: "🤖 Resposta da IA"
                        font.pixelSize: theme.small
                        font.bold: true
                        color: theme.text
                    }

                    Flickable {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        contentHeight: answerColumn.implicitHeight
                        boundsBehavior: Flickable.StopAtBounds

                        ColumnLayout {
                            id: answerColumn
                            width: parent.width
                            spacing: 10

                            Label {
                                objectName: "answer"
                                Layout.fillWidth: true
                                text: page.controller && page.controller.hasResult
                                      ? page.controller.answer
                                      : "Ligue as ferramentas e toque em ✨ Perguntar à IA."
                                wrapMode: Text.Wrap
                                font.pixelSize: theme.body
                                color: page.controller && page.controller.hasResult ? theme.text : theme.hint
                            }
                            Rectangle {
                                Layout.fillWidth: true
                                visible: page.controller && page.controller.hasResult
                                implicitHeight: verdictLabel.implicitHeight + 16
                                radius: 10
                                color: page.controller && page.controller.answerCorrect
                                       ? theme.infoBg : theme.errorBg

                                Label {
                                    id: verdictLabel
                                    objectName: "verdict"
                                    anchors.fill: parent
                                    anchors.margins: 8
                                    text: page.controller ? page.controller.verdict : ""
                                    wrapMode: Text.Wrap
                                    font.pixelSize: theme.body
                                    font.bold: true
                                    color: page.controller && page.controller.answerCorrect
                                           ? theme.infoFg : theme.errorFg
                                }
                            }
                            Label {
                                objectName: "lesson"
                                Layout.fillWidth: true
                                visible: page.controller && page.controller.hasResult
                                text: page.controller ? page.controller.lesson : ""
                                wrapMode: Text.Wrap
                                font.pixelSize: theme.small
                                color: theme.muted
                            }
                        }
                    }
                }
            }
        }

        Label {
            objectName: "status"
            Layout.fillWidth: true
            text: page.controller ? page.controller.status : ""
            wrapMode: Text.Wrap
            font.pixelSize: theme.small
            color: page.controller && page.controller.error ? theme.errorFg : theme.muted
        }
    }
}
