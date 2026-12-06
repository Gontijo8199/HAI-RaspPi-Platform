import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Hai

Item {
    id: page
    objectName: "toolsLabPage"

    property var controller
    readonly property var missionOptions: [
        { label: "Missão 1", name: "missionButton1" },
        { label: "Missão 2", name: "missionButton2" },
        { label: "Missão 3", name: "missionButton3" }
    ]
    readonly property var tools: [
        { key: "docs", name: "toolDocs", label: "Documentos", glyph: "\uD83D\uDCC4" },
        { key: "calc", name: "toolCalc", label: "Calculadora", glyph: "" },
        { key: "agenda", name: "toolAgenda", label: "Agenda", glyph: "" }
    ]

    function toolActive(key) {
        if (!page.controller)
            return false
        if (key === "docs")
            return page.controller.toolDocs
        if (key === "calc")
            return page.controller.toolCalc
        return page.controller.toolAgenda
    }

    function cleanLine(value) {
        return (value || "").replace(/\uD83D\uDD27\s*/, "")
    }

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
            spacing: 12

            HaiSegmented {
                Layout.preferredWidth: 330
                Layout.preferredHeight: 54
                options: page.missionOptions
                currentIndex: page.controller ? page.controller.missionIndex : 0
                enabled: page.controller && !page.controller.busy
                onSelected: function(index) {
                    if (page.controller)
                        page.controller.selectMission(index)
                }
            }

            Item { Layout.fillWidth: true }

            Repeater {
                model: page.tools
                delegate: AbstractButton {
                    id: chip
                    required property var modelData
                    readonly property bool active: page.toolActive(chip.modelData.key)
                    objectName: chip.modelData.name
                    Layout.preferredHeight: 48
                    leftPadding: 14
                    rightPadding: 14
                    implicitWidth: Math.max(132, chipRow.implicitWidth + 28)
                    text: (chip.active ? "✓ " : "")
                          + (chip.modelData.glyph ? chip.modelData.glyph + " " : "")
                          + chip.modelData.label
                    enabled: page.controller && !page.controller.busy
                    onClicked: page.controller.toggleTool(chip.modelData.key)

                    background: Rectangle {
                        radius: 6
                        color: !chip.enabled ? theme.disabledBg
                               : chip.active ? theme.userBubble : theme.card
                        border.width: 1
                        border.color: chip.active ? theme.blue : theme.divider
                    }

                    contentItem: RowLayout {
                        id: chipRow
                        spacing: 8

                        Rectangle {
                            implicitWidth: 6
                            implicitHeight: 6
                            radius: 3
                            Layout.alignment: Qt.AlignVCenter
                            color: chip.active ? theme.blue : theme.border
                        }
                        Label {
                            text: chip.modelData.label
                            font.pixelSize: theme.small
                            font.weight: Font.DemiBold
                            color: chip.active ? theme.text : theme.muted
                            verticalAlignment: Text.AlignVCenter
                        }
                    }
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            implicitHeight: questionRow.implicitHeight + 24
            radius: 8
            color: theme.card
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
                        font.weight: Font.DemiBold
                        color: theme.muted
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
                    Layout.preferredHeight: 52
                    text: page.controller && page.controller.busy ? "Pensando…" : "Perguntar à IA"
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
                Layout.preferredWidth: 340
                Layout.fillHeight: true
                radius: 8
                color: theme.card
                border.width: 1
                border.color: theme.divider

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 12
                    spacing: 8

                    Label {
                        text: "Chamadas"
                        font.pixelSize: theme.small
                        font.weight: Font.DemiBold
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
                                    radius: 6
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
                                            text: page.cleanLine(title)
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
                radius: 8
                color: theme.card
                border.width: 1
                border.color: theme.divider

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 14
                    spacing: 8

                    Label {
                        text: "Resposta"
                        font.pixelSize: theme.small
                        font.weight: Font.DemiBold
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
                                      : "Ligue as ferramentas e toque em Perguntar à IA."
                                wrapMode: Text.Wrap
                                font.pixelSize: theme.body
                                color: page.controller && page.controller.hasResult ? theme.text : theme.hint
                            }
                            Rectangle {
                                Layout.fillWidth: true
                                visible: page.controller && page.controller.hasResult
                                implicitHeight: verdictLabel.implicitHeight + 16
                                radius: 6
                                color: page.controller && page.controller.answerCorrect
                                       ? theme.infoBg : theme.errorBg
                                border.width: 1
                                border.color: theme.divider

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
