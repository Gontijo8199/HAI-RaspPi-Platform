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
        anchors.topMargin: 12
        anchors.bottomMargin: 12
        spacing: 10

        PageHeader {
            Layout.fillWidth: true
            title: page.controller ? page.controller.title : ""
            onBack: page.controller.back()
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 16

            ColumnLayout {
                Layout.preferredWidth: 360
                Layout.fillWidth: false
                Layout.fillHeight: true
                spacing: 10

                Label {
                    text: "Escolha a missão"
                    font.pixelSize: theme.body
                    font.bold: true
                    color: theme.text
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8

                    HaiButton {
                        objectName: "missionButton1"
                        Layout.fillWidth: true
                        text: "Missão 1"
                        textSize: theme.small
                        kind: page.controller && page.controller.missionIndex === 0 ? "primary" : "secondary"
                        enabled: page.controller && !page.controller.busy
                        onClicked: page.controller.selectMission(0)
                    }
                    HaiButton {
                        objectName: "missionButton2"
                        Layout.fillWidth: true
                        text: "Missão 2"
                        textSize: theme.small
                        kind: page.controller && page.controller.missionIndex === 1 ? "primary" : "secondary"
                        enabled: page.controller && !page.controller.busy
                        onClicked: page.controller.selectMission(1)
                    }
                    HaiButton {
                        objectName: "missionButton3"
                        Layout.fillWidth: true
                        text: "Missão 3"
                        textSize: theme.small
                        kind: page.controller && page.controller.missionIndex === 2 ? "primary" : "secondary"
                        enabled: page.controller && !page.controller.busy
                        onClicked: page.controller.selectMission(2)
                    }
                }

                Label {
                    Layout.fillWidth: true
                    Layout.topMargin: 6
                    text: "Ligue ou desligue as ferramentas da IA"
                    font.pixelSize: theme.body
                    font.bold: true
                    color: theme.text
                }

                HaiButton {
                    objectName: "toolDocs"
                    Layout.fillWidth: true
                    text: "📄 Busca em Documentos"
                    kind: page.controller && page.controller.toolDocs ? "success" : "secondary"
                    enabled: page.controller && !page.controller.busy
                    onClicked: page.controller.toggleTool("docs")
                }
                HaiButton {
                    objectName: "toolCalc"
                    Layout.fillWidth: true
                    text: "🧮 Calculadora"
                    kind: page.controller && page.controller.toolCalc ? "success" : "secondary"
                    enabled: page.controller && !page.controller.busy
                    onClicked: page.controller.toggleTool("calc")
                }
                HaiButton {
                    objectName: "toolAgenda"
                    Layout.fillWidth: true
                    text: "📅 Agenda da Escola"
                    kind: page.controller && page.controller.toolAgenda ? "success" : "secondary"
                    enabled: page.controller && !page.controller.busy
                    onClicked: page.controller.toggleTool("agenda")
                }

                Item { Layout.fillHeight: true }

                HaiButton {
                    objectName: "askButton"
                    Layout.fillWidth: true
                    text: page.controller && page.controller.busy ? "Pensando…" : "Perguntar à IA"
                    enabled: page.controller && !page.controller.busy
                    onClicked: page.controller.ask()
                }
                Label {
                    objectName: "status"
                    Layout.fillWidth: true
                    Layout.minimumHeight: 24
                    text: page.controller ? page.controller.status : ""
                    wrapMode: Text.Wrap
                    font.pixelSize: theme.small
                    color: page.controller && page.controller.error ? theme.errorFg : theme.muted
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 10

                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 128
                    radius: 12
                    color: theme.infoBg
                    border.width: 1
                    border.color: theme.border

                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 4

                        Label {
                            objectName: "missionTitle"
                            Layout.fillWidth: true
                            text: page.controller ? page.controller.missionTitle : ""
                            font.pixelSize: theme.body
                            font.bold: true
                            color: theme.infoFg
                        }
                        Label {
                            objectName: "missionQuestion"
                            Layout.fillWidth: true
                            text: page.controller ? page.controller.missionQuestion : ""
                            wrapMode: Text.Wrap
                            font.pixelSize: theme.small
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
                }

                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 148
                    radius: 12
                    color: theme.card

                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 6

                        Label {
                            text: "Passos das ferramentas"
                            font.pixelSize: theme.small
                            font.bold: true
                            color: theme.text
                        }

                        Flickable {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            clip: true
                            contentHeight: stepsColumn.implicitHeight
                            boundsBehavior: Flickable.StopAtBounds

                            ColumnLayout {
                                id: stepsColumn
                                width: parent.width
                                spacing: 6

                                Repeater {
                                    model: page.controller ? page.controller.steps : null
                                    delegate: ColumnLayout {
                                        required property string title
                                        required property string detail
                                        Layout.fillWidth: true
                                        spacing: 2

                                        Label {
                                            objectName: "stepTitle"
                                            Layout.fillWidth: true
                                            text: title
                                            wrapMode: Text.Wrap
                                            font.pixelSize: theme.small
                                            font.bold: true
                                            font.family: "monospace"
                                            color: theme.infoFg
                                        }
                                        Label {
                                            objectName: "stepDetail"
                                            Layout.fillWidth: true
                                            visible: detail !== ""
                                            text: detail
                                            wrapMode: Text.Wrap
                                            font.pixelSize: theme.small
                                            color: theme.muted
                                        }
                                    }
                                }

                                Label {
                                    objectName: "stepsEmpty"
                                    visible: page.controller && page.controller.steps.count === 0
                                    text: "Nenhuma ferramenta usada ainda."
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
                    radius: 12
                    color: theme.card

                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 6

                        Label {
                            text: "Resposta da IA"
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
                                spacing: 8

                                Label {
                                    objectName: "answer"
                                    Layout.fillWidth: true
                                    text: page.controller && page.controller.hasResult
                                          ? page.controller.answer
                                          : "Escolha uma missão, ligue as ferramentas e toque em Perguntar à IA."
                                    wrapMode: Text.Wrap
                                    font.pixelSize: theme.body
                                    color: page.controller && page.controller.hasResult ? theme.text : theme.hint
                                }
                                Label {
                                    objectName: "verdict"
                                    Layout.fillWidth: true
                                    visible: page.controller && page.controller.hasResult
                                    text: page.controller ? page.controller.verdict : ""
                                    wrapMode: Text.Wrap
                                    font.pixelSize: theme.body
                                    font.bold: true
                                    color: page.controller && page.controller.answerCorrect ? theme.green : theme.errorFg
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
        }
    }
}
