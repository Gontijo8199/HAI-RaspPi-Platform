import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Hai

Item {
    id: page
    objectName: "vsAgentPage"

    property var controller
    readonly property bool keyboardOpen: Qt.inputMethod.visible

    function hideKeyboard() {
        Qt.inputMethod.hide()
        page.forceActiveFocus()
    }

    function resetFields() {
        argument.text = ""
        finalAnswer.text = ""
    }

    MouseArea {
        anchors.fill: parent
        onClicked: page.hideKeyboard()
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.leftMargin: 16
        anchors.rightMargin: 16
        anchors.topMargin: 8
        anchors.bottomMargin: 8
        spacing: 6

        PageHeader {
            Layout.fillWidth: true
            title: page.controller ? page.controller.title : ""
            onBack: page.controller.back()

            HaiButton {
                objectName: "keyboardHideButton"
                visible: page.keyboardOpen
                text: "⌨️"
                kind: "secondary"
                textSize: theme.small
                onClicked: page.hideKeyboard()
            }
        }

        StackLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            currentIndex: page.controller && page.controller.phase === "compare" ? 1 : 0

            Item {
                ColumnLayout {
                    anchors.fill: parent
                    spacing: 6

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8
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
                            textSize: theme.small
                            enabled: page.controller && !page.controller.busy
                            onClicked: {
                                page.hideKeyboard()
                                page.resetFields()
                                page.controller.selectChallenge(0)
                            }
                        }
                        HaiButton {
                            objectName: "challenge1"
                            Layout.fillWidth: true
                            text: "Missão 2"
                            kind: page.controller && page.controller.challengeIndex === 1 ? "primary" : "secondary"
                            textSize: theme.small
                            enabled: page.controller && !page.controller.busy
                            onClicked: {
                                page.hideKeyboard()
                                page.resetFields()
                                page.controller.selectChallenge(1)
                            }
                        }
                        HaiButton {
                            objectName: "challenge2"
                            Layout.fillWidth: true
                            text: "Missão 3"
                            kind: page.controller && page.controller.challengeIndex === 2 ? "primary" : "secondary"
                            textSize: theme.small
                            enabled: page.controller && !page.controller.busy
                            onClicked: {
                                page.hideKeyboard()
                                page.resetFields()
                                page.controller.selectChallenge(2)
                            }
                        }
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: mysteryColumn.implicitHeight + 18
                        visible: !page.keyboardOpen
                        radius: 14
                        color: theme.infoBg
                        border.width: 1
                        border.color: theme.border

                        ColumnLayout {
                            id: mysteryColumn
                            anchors.fill: parent
                            anchors.margins: 10
                            spacing: 2

                            Label {
                                objectName: "challengeTitle"
                                Layout.fillWidth: true
                                text: page.controller ? "🔍 " + page.controller.challengeTitle : ""
                                font.pixelSize: theme.body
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
                                maximumLineCount: 2
                                elide: Text.ElideRight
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
                            radius: 14
                            color: theme.card
                            border.width: 1
                            border.color: theme.border

                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: 10
                                spacing: 6

                                Label {
                                    Layout.fillWidth: true
                                    visible: !page.keyboardOpen
                                    text: "1. Investigue usando as ferramentas"
                                    font.pixelSize: theme.body
                                    font.bold: true
                                    color: theme.text
                                    wrapMode: Text.Wrap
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
                                        text: "🔍 Pistas"
                                        kind: page.controller && page.controller.selectedTool === "buscar_pistas" ? "primary" : "secondary"
                                        textSize: theme.small
                                        enabled: page.controller && !page.controller.busy
                                        onClicked: page.controller.selectTool("buscar_pistas")
                                    }
                                    HaiButton {
                                        objectName: "toolConsultarMapa"
                                        Layout.fillWidth: true
                                        text: "🗺️ Mapa"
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
                                            enabled: page.controller && !page.controller.busy
                                            onClicked: {
                                                page.hideKeyboard()
                                                argument.text = modelData
                                                page.controller.callUserTool(modelData)
                                            }
                                        }
                                    }
                                }

                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 6

                                    TextField {
                                        id: argument
                                        objectName: "toolArgumentField"
                                        Layout.fillWidth: true
                                        Layout.preferredHeight: 52
                                        font.pixelSize: theme.body
                                        inputMethodHints: Qt.ImhNoPredictiveText
                                        placeholderText: page.controller ? page.controller.toolPlaceholder : ""
                                        placeholderTextColor: theme.hint
                                        color: theme.text
                                        background: Rectangle {
                                            color: theme.card
                                            radius: 10
                                            border.width: argument.activeFocus ? 2 : 1
                                            border.color: argument.activeFocus ? theme.blue : theme.border
                                        }
                                        onAccepted: {
                                            page.hideKeyboard()
                                            page.controller.callUserTool(text)
                                        }
                                    }
                                    HaiButton {
                                        objectName: "callToolButton"
                                        text: "Usar"
                                        enabled: page.controller && !page.controller.busy
                                        onClicked: {
                                            page.hideKeyboard()
                                            page.controller.callUserTool(argument.text)
                                        }
                                    }
                                }

                                Label {
                                    objectName: "status"
                                    Layout.fillWidth: true
                                    text: page.controller ? page.controller.status : ""
                                    font.pixelSize: theme.small
                                    wrapMode: Text.Wrap
                                    color: page.controller && page.controller.error ? theme.errorFg : theme.muted
                                }
                            }
                        }

                        Rectangle {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            radius: 14
                            color: theme.card
                            border.width: 1
                            border.color: theme.border

                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: 10
                                spacing: 6

                                Label {
                                    Layout.fillWidth: true
                                    visible: !page.keyboardOpen
                                    text: "2. Suas pistas e resposta final"
                                    font.pixelSize: theme.body
                                    font.bold: true
                                    color: theme.text
                                    wrapMode: Text.Wrap
                                }

                                Label {
                                    text: "🔎 Descobertas"
                                    font.pixelSize: theme.small
                                    font.bold: true
                                    color: theme.muted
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
                                        text: "Toque em uma consulta rápida para começar."
                                        font.pixelSize: theme.small
                                        color: theme.hint
                                        horizontalAlignment: Text.AlignHCenter
                                        wrapMode: Text.Wrap
                                    }
                                }

                                TextField {
                                    id: finalAnswer
                                    objectName: "finalAnswerField"
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 52
                                    font.pixelSize: theme.body
                                    inputMethodHints: Qt.ImhNoPredictiveText
                                    placeholderText: "Escreva sua resposta final aqui…"
                                    placeholderTextColor: theme.hint
                                    color: theme.text
                                    background: Rectangle {
                                        color: theme.card
                                        radius: 10
                                        border.width: finalAnswer.activeFocus ? 2 : 1
                                        border.color: finalAnswer.activeFocus ? theme.blue : theme.border
                                    }
                                    onAccepted: {
                                        page.hideKeyboard()
                                        page.controller.submitAnswer(text)
                                    }
                                }

                                HaiButton {
                                    objectName: "submitButton"
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 56
                                    text: page.controller && page.controller.busy ? "Comparando…" : "⚔️ Comparar com a IA"
                                    kind: "success"
                                    enabled: page.controller && !page.controller.busy
                                    onClicked: {
                                        page.hideKeyboard()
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
                            font.pixelSize: theme.title
                            font.bold: true
                            color: theme.text
                            wrapMode: Text.Wrap
                        }
                        HaiButton {
                            objectName: "retryButton"
                            text: "↻ Nova missão"
                            onClicked: {
                                page.hideKeyboard()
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
                            color: theme.userBubble
                            radius: 14
                            border.width: 1
                            border.color: theme.border

                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: 12
                                spacing: 4

                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 6

                                    Label {
                                        Layout.fillWidth: true
                                        text: "🧑 Você"
                                        font.pixelSize: theme.body
                                        font.bold: true
                                        color: theme.text
                                    }
                                    Label {
                                        objectName: "userBadge"
                                        text: page.controller && page.controller.userCorrect ? "✓ Resolveu!" : "⚠ Errou"
                                        font.pixelSize: theme.small
                                        font.bold: true
                                        color: page.controller && page.controller.userCorrect ? theme.green : theme.errorFg
                                    }
                                }

                                Label {
                                    objectName: "userStepCount"
                                    text: "Passos usados: " + (page.controller ? page.controller.userToolCount : 0)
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
                                    font.pixelSize: theme.body
                                    color: theme.text
                                    wrapMode: Text.Wrap
                                    maximumLineCount: 3
                                    elide: Text.ElideRight
                                }
                            }
                        }

                        Rectangle {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            color: theme.aiBubble
                            radius: 14
                            border.width: 1
                            border.color: theme.border

                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: 12
                                spacing: 4

                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 6

                                    Label {
                                        Layout.fillWidth: true
                                        text: "🤖 Agente IA"
                                        font.pixelSize: theme.body
                                        font.bold: true
                                        color: theme.text
                                    }
                                    Label {
                                        objectName: "agentBadge"
                                        text: page.controller && page.controller.agentCorrect ? "✓ Resolveu!" : "⚠ Errou"
                                        font.pixelSize: theme.small
                                        font.bold: true
                                        color: page.controller && page.controller.agentCorrect ? theme.green : theme.errorFg
                                    }
                                }

                                Label {
                                    objectName: "agentStepCount"
                                    text: "Passos usados: " + (page.controller ? page.controller.agentToolCount : 0)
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
                                    font.pixelSize: theme.body
                                    color: theme.text
                                    wrapMode: Text.Wrap
                                    maximumLineCount: 3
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
