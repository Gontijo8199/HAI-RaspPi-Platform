import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Hai

Item {
    id: page
    objectName: "vsAgentPage"

    property var controller
    readonly property bool keyboardOpen: Qt.inputMethod.visible

    function resetFields() {
        argument.text = ""
        finalAnswer.text = ""
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.leftMargin: 14
        anchors.rightMargin: 14
        anchors.topMargin: 8
        anchors.bottomMargin: 8
        spacing: 8

        PageHeader {
            Layout.fillWidth: true
            title: page.controller ? page.controller.title : ""
            onBack: page.controller.back()
        }

        StackLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            currentIndex: page.controller && page.controller.phase === "compare" ? 1 : 0

            Item {
                ColumnLayout {
                    anchors.fill: parent
                    spacing: 8

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 6
                        visible: !page.keyboardOpen

                        Label {
                            text: "Missão:"
                            font.pixelSize: theme.small
                            font.bold: true
                            color: theme.text
                        }
                        HaiButton {
                            objectName: "challenge0"
                            Layout.fillWidth: true
                            text: "Missão 1"
                            kind: page.controller && page.controller.challengeIndex === 0 ? "primary" : "secondary"
                            textSize: theme.tiny
                            enabled: page.controller && !page.controller.busy
                            onClicked: {
                                page.resetFields()
                                page.controller.selectChallenge(0)
                            }
                        }
                        HaiButton {
                            objectName: "challenge1"
                            Layout.fillWidth: true
                            text: "Missão 2"
                            kind: page.controller && page.controller.challengeIndex === 1 ? "primary" : "secondary"
                            textSize: theme.tiny
                            enabled: page.controller && !page.controller.busy
                            onClicked: {
                                page.resetFields()
                                page.controller.selectChallenge(1)
                            }
                        }
                        HaiButton {
                            objectName: "challenge2"
                            Layout.fillWidth: true
                            text: "Missão 3"
                            kind: page.controller && page.controller.challengeIndex === 2 ? "primary" : "secondary"
                            textSize: theme.tiny
                            enabled: page.controller && !page.controller.busy
                            onClicked: {
                                page.resetFields()
                                page.controller.selectChallenge(2)
                            }
                        }
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: promptColumn.implicitHeight + 16
                        visible: !page.keyboardOpen
                        color: theme.infoBg
                        radius: 10
                        border.width: 1
                        border.color: theme.divider

                        ColumnLayout {
                            id: promptColumn
                            anchors.fill: parent
                            anchors.margins: 8
                            spacing: 2

                            Label {
                                objectName: "challengeTitle"
                                Layout.fillWidth: true
                                text: page.controller ? page.controller.challengeTitle : ""
                                font.pixelSize: theme.small
                                font.bold: true
                                color: theme.infoFg
                                elide: Text.ElideRight
                            }
                            Label {
                                objectName: "challengePrompt"
                                Layout.fillWidth: true
                                text: page.controller ? page.controller.challengePrompt : ""
                                font.pixelSize: theme.small
                                color: theme.text
                                wrapMode: Text.Wrap
                            }
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        spacing: 10

                        ColumnLayout {
                            Layout.preferredWidth: 360
                            Layout.fillWidth: false
                            Layout.fillHeight: true
                            spacing: 6

                            Label {
                                text: "Ferramentas do aluno e do Agente"
                                font.pixelSize: theme.small
                                font.bold: true
                                color: theme.text
                                visible: !page.keyboardOpen
                            }

                            GridLayout {
                                Layout.fillWidth: true
                                columns: 2
                                visible: !page.keyboardOpen
                                columnSpacing: 6
                                rowSpacing: 6

                                HaiButton {
                                    objectName: "toolBuscarPistas"
                                    Layout.fillWidth: true
                                    text: "🔎 Pistas"
                                    kind: page.controller && page.controller.selectedTool === "buscar_pistas" ? "primary" : "secondary"
                                    textSize: theme.small
                                    enabled: page.controller && !page.controller.busy
                                    onClicked: page.controller.selectTool("buscar_pistas")
                                }
                                HaiButton {
                                    objectName: "toolConsultarMapa"
                                    Layout.fillWidth: true
                                    text: "🗺 Mapa"
                                    kind: page.controller && page.controller.selectedTool === "consultar_mapa" ? "primary" : "secondary"
                                    textSize: theme.small
                                    enabled: page.controller && !page.controller.busy
                                    onClicked: page.controller.selectTool("consultar_mapa")
                                }
                                HaiButton {
                                    objectName: "toolVerificarHorario"
                                    Layout.fillWidth: true
                                    text: "🕒 Horário"
                                    kind: page.controller && page.controller.selectedTool === "verificar_horario" ? "primary" : "secondary"
                                    textSize: theme.small
                                    enabled: page.controller && !page.controller.busy
                                    onClicked: page.controller.selectTool("verificar_horario")
                                }
                                HaiButton {
                                    objectName: "toolCalcular"
                                    Layout.fillWidth: true
                                    text: "🧮 Calcular"
                                    kind: page.controller && page.controller.selectedTool === "calcular" ? "primary" : "secondary"
                                    textSize: theme.small
                                    enabled: page.controller && !page.controller.busy
                                    onClicked: page.controller.selectTool("calcular")
                                }
                            }

                            TextField {
                                id: argument
                                objectName: "toolArgumentField"
                                Layout.fillWidth: true
                                Layout.preferredHeight: theme.touchMin
                                font.pixelSize: theme.body
                                inputMethodHints: Qt.ImhNoPredictiveText
                                placeholderText: page.controller ? page.controller.toolPlaceholder : ""
                                placeholderTextColor: theme.hint
                                color: theme.text
                                background: Rectangle {
                                    color: theme.card
                                    radius: 8
                                    border.width: argument.activeFocus ? 2 : 1
                                    border.color: argument.activeFocus ? theme.blue : theme.border
                                }
                                onAccepted: page.controller.callUserTool(text)
                            }

                            Flow {
                                Layout.fillWidth: true
                                spacing: 6
                                visible: !page.keyboardOpen
                                Repeater {
                                    model: page.controller ? page.controller.quickQueries : []
                                    delegate: HaiButton {
                                        objectName: "quickQuery" + index
                                        text: modelData
                                        kind: "secondary"
                                        textSize: theme.tiny
                                        topPadding: 2
                                        bottomPadding: 2
                                        enabled: page.controller && !page.controller.busy
                                        onClicked: argument.text = modelData
                                    }
                                }
                            }

                            HaiButton {
                                objectName: "callToolButton"
                                Layout.fillWidth: true
                                text: "Chamar ferramenta"
                                enabled: page.controller && !page.controller.busy
                                onClicked: {
                                    Qt.inputMethod.hide()
                                    page.controller.callUserTool(argument.text)
                                }
                            }

                            Label {
                                objectName: "status"
                                Layout.fillWidth: true
                                visible: text !== ""
                                text: page.controller ? page.controller.status : ""
                                font.pixelSize: theme.small
                                wrapMode: Text.Wrap
                                color: page.controller && page.controller.error ? theme.errorFg : theme.muted
                            }

                            Item {
                                Layout.fillHeight: true
                            }
                        }

                        Rectangle {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            color: theme.card
                            radius: 12
                            border.width: 1
                            border.color: theme.divider

                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: 10
                                spacing: 6

                                Label {
                                    text: "Seus passos"
                                    font.pixelSize: theme.small
                                    font.bold: true
                                    color: theme.text
                                }

                                Item {
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true

                                    ListView {
                                        objectName: "userSteps"
                                        anchors.fill: parent
                                        clip: true
                                        spacing: 4
                                        model: page.controller ? page.controller.userSteps : null
                                        onCountChanged: positionViewAtEnd()
                                        delegate: Label {
                                            required property string kind
                                            required property string line
                                            width: ListView.view.width
                                            text: line
                                            wrapMode: Text.Wrap
                                            font.pixelSize: theme.small
                                            color: kind === "result" ? theme.muted : theme.text
                                        }
                                    }

                                    Label {
                                        anchors.centerIn: parent
                                        visible: page.controller && page.controller.userSteps.count === 0
                                        text: "Chame uma ferramenta para começar."
                                        font.pixelSize: theme.small
                                        color: theme.hint
                                        horizontalAlignment: Text.AlignHCenter
                                    }
                                }

                                Label {
                                    text: "Sua resposta final"
                                    font.pixelSize: theme.small
                                    font.bold: true
                                    color: theme.text
                                }

                                TextField {
                                    id: finalAnswer
                                    objectName: "finalAnswerField"
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: theme.touchMin
                                    font.pixelSize: theme.small
                                    inputMethodHints: Qt.ImhNoPredictiveText
                                    placeholderText: "Escreva sua resposta final aqui…"
                                    placeholderTextColor: theme.hint
                                    color: theme.text
                                    background: Rectangle {
                                        color: theme.card
                                        radius: 8
                                        border.width: finalAnswer.activeFocus ? 2 : 1
                                        border.color: finalAnswer.activeFocus ? theme.blue : theme.border
                                    }
                                    onAccepted: page.controller.submitAnswer(text)
                                }

                                HaiButton {
                                    objectName: "submitButton"
                                    Layout.fillWidth: true
                                    text: page.controller && page.controller.busy ? "Comparando…" : "Enviar e comparar com o Agente"
                                    enabled: page.controller && !page.controller.busy
                                    onClicked: {
                                        Qt.inputMethod.hide()
                                        page.controller.submitAnswer(finalAnswer.text)
                                    }
                                }
                            }
                        }
                    }
                }
            }

            Item {
                ColumnLayout {
                    anchors.fill: parent
                    spacing: 8

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 10

                        Label {
                            objectName: "comparisonSummary"
                            Layout.fillWidth: true
                            text: page.controller ? page.controller.comparisonSummary : ""
                            font.pixelSize: theme.body
                            font.bold: true
                            color: theme.text
                            wrapMode: Text.Wrap
                        }
                        HaiButton {
                            objectName: "retryButton"
                            text: "Nova missão"
                            onClicked: {
                            page.resetFields()
                            page.controller.playAgain()
                        }
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        spacing: 10

                        Rectangle {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            color: theme.aiBubble
                            radius: 12
                            border.width: 1
                            border.color: theme.divider

                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: 10
                                spacing: 4

                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 6

                                    Label {
                                        Layout.fillWidth: true
                                        text: "🤖 Agente de IA"
                                        font.pixelSize: theme.body
                                        font.bold: true
                                        color: theme.text
                                    }
                                    Label {
                                        objectName: "agentBadge"
                                        text: page.controller && page.controller.agentCorrect ? "✓ Acertou" : "⚠ Errou"
                                        font.pixelSize: theme.small
                                        font.bold: true
                                        color: page.controller && page.controller.agentCorrect ? theme.green : theme.errorFg
                                    }
                                }

                                Label {
                                    text: "Chamadas: " + (page.controller ? page.controller.agentToolCount : 0)
                                    font.pixelSize: theme.small
                                    color: theme.muted
                                }

                                Item {
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true

                                    ListView {
                                        objectName: "agentSteps"
                                        anchors.fill: parent
                                        clip: true
                                        spacing: 4
                                        model: page.controller ? page.controller.agentSteps : null
                                        delegate: Label {
                                            required property string kind
                                            required property string line
                                            width: ListView.view.width
                                            text: line
                                            wrapMode: Text.Wrap
                                            font.pixelSize: theme.small
                                            color: kind === "result" ? theme.muted : theme.text
                                        }
                                    }

                                    Label {
                                        anchors.centerIn: parent
                                        visible: page.controller && page.controller.agentSteps.count === 0
                                        text: "O Agente não chamou nenhuma ferramenta."
                                        font.pixelSize: theme.small
                                        color: theme.hint
                                        horizontalAlignment: Text.AlignHCenter
                                    }
                                }

                                Label {
                                    text: "Resposta final"
                                    font.pixelSize: theme.small
                                    font.bold: true
                                    color: theme.text
                                }
                                Label {
                                    objectName: "agentAnswer"
                                    Layout.fillWidth: true
                                    text: page.controller ? page.controller.agentAnswer : ""
                                    font.pixelSize: theme.small
                                    color: theme.text
                                    wrapMode: Text.Wrap
                                    maximumLineCount: 4
                                    elide: Text.ElideRight
                                }
                            }
                        }

                        Rectangle {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            color: theme.userBubble
                            radius: 12
                            border.width: 1
                            border.color: theme.divider

                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: 10
                                spacing: 4

                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 6

                                    Label {
                                        Layout.fillWidth: true
                                        text: "🙋 Você"
                                        font.pixelSize: theme.body
                                        font.bold: true
                                        color: theme.text
                                    }
                                    Label {
                                        objectName: "userBadge"
                                        text: page.controller && page.controller.userCorrect ? "✓ Acertou" : "⚠ Errou"
                                        font.pixelSize: theme.small
                                        font.bold: true
                                        color: page.controller && page.controller.userCorrect ? theme.green : theme.errorFg
                                    }
                                }

                                Label {
                                    text: "Chamadas: " + (page.controller ? page.controller.userToolCount : 0)
                                    font.pixelSize: theme.small
                                    color: theme.muted
                                }

                                Item {
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true

                                    ListView {
                                        objectName: "userStepsCompare"
                                        anchors.fill: parent
                                        clip: true
                                        spacing: 4
                                        model: page.controller ? page.controller.userSteps : null
                                        onCountChanged: positionViewAtEnd()
                                        delegate: Label {
                                            required property string kind
                                            required property string line
                                            width: ListView.view.width
                                            text: line
                                            wrapMode: Text.Wrap
                                            font.pixelSize: theme.small
                                            color: kind === "result" ? theme.muted : theme.text
                                        }
                                    }

                                    Label {
                                        anchors.centerIn: parent
                                        visible: page.controller && page.controller.userSteps.count === 0
                                        text: "Você não chamou nenhuma ferramenta."
                                        font.pixelSize: theme.small
                                        color: theme.hint
                                        horizontalAlignment: Text.AlignHCenter
                                    }
                                }

                                Label {
                                    text: "Sua resposta final"
                                    font.pixelSize: theme.small
                                    font.bold: true
                                    color: theme.text
                                }
                                Label {
                                    objectName: "userAnswer"
                                    Layout.fillWidth: true
                                    text: page.controller ? page.controller.userAnswer : ""
                                    font.pixelSize: theme.small
                                    color: theme.text
                                    wrapMode: Text.Wrap
                                    maximumLineCount: 4
                                    elide: Text.ElideRight
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
