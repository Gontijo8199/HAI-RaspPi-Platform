import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Hai

Item {
    id: page
    objectName: "vsAgentPage"

    property var controller
    readonly property bool keyboardOpen: Qt.inputMethod.visible
    readonly property var missionOptions: [
        { label: "Missão 1", name: "challenge0" },
        { label: "Missão 2", name: "challenge1" },
        { label: "Missão 3", name: "challenge2" }
    ]
    readonly property var toolOptions: [
        { label: "Pistas", name: "toolBuscarPistas", key: "buscar_pistas" },
        { label: "Mapa", name: "toolConsultarMapa", key: "consultar_mapa" },
        { label: "Horário", name: "toolVerificarHorario", key: "verificar_horario" },
        { label: "Calcular", name: "toolCalcular", key: "calcular" }
    ]
    readonly property var toolKeys: [
        "buscar_pistas",
        "consultar_mapa",
        "verificar_horario",
        "calcular"
    ]

    function hideKeyboard() {
        Qt.inputMethod.hide()
        page.forceActiveFocus()
    }

    function resetFields() {
        argument.text = ""
        finalAnswer.text = ""
    }

    function toolIndex() {
        if (!page.controller)
            return 0
        var index = page.toolKeys.indexOf(page.controller.selectedTool)
        return index >= 0 ? index : 0
    }

    function cleanLine(value) {
        return (value || "")
            .replace(/\uD83C\uDF89/g, "")
            .replace(/\uD83D\uDD27\s*/g, "")
            .replace(/\s{2,}/g, " ")
            .trim()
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
            busy: page.controller ? page.controller.busy : false
            onBack: page.controller.back()

            HaiButton {
                objectName: "keyboardHideButton"
                visible: page.keyboardOpen
                text: "Fechar teclado"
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

                        HaiSegmented {
                            Layout.preferredWidth: 360
                            Layout.preferredHeight: 54
                            options: page.missionOptions
                            currentIndex: page.controller ? page.controller.challengeIndex : 0
                            enabled: page.controller && !page.controller.busy
                            onSelected: function(index) {
                                if (!page.controller)
                                    return
                                page.hideKeyboard()
                                page.resetFields()
                                page.controller.selectChallenge(index)
                            }
                        }

                        Item { Layout.fillWidth: true }
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: mysteryColumn.implicitHeight + 18
                        visible: !page.keyboardOpen
                        radius: 8
                        color: theme.card
                        border.width: 1
                        border.color: theme.divider

                        ColumnLayout {
                            id: mysteryColumn
                            anchors.fill: parent
                            anchors.margins: 10
                            spacing: 2

                            Label {
                                objectName: "challengeTitle"
                                Layout.fillWidth: true
                                text: page.controller ? page.controller.challengeTitle : ""
                                font.pixelSize: theme.body
                                font.bold: true
                                color: theme.text
                                elide: Text.ElideRight
                            }
                            Label {
                                objectName: "challengePrompt"
                                Layout.fillWidth: true
                                text: page.controller ? page.controller.challengePrompt : ""
                                font.pixelSize: theme.small
                                color: theme.muted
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
                            radius: 8
                            color: theme.card
                            border.width: 1
                            border.color: theme.divider

                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: 10
                                spacing: 8

                                Label {
                                    Layout.fillWidth: true
                                    visible: !page.keyboardOpen
                                    text: "1. Consultar ferramentas"
                                    font.pixelSize: theme.body
                                    font.bold: true
                                    color: theme.text
                                    wrapMode: Text.Wrap
                                }

                                HaiSegmented {
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 54
                                    visible: !page.keyboardOpen
                                    options: page.toolOptions
                                    currentIndex: page.toolIndex()
                                    enabled: page.controller && !page.controller.busy
                                    onSelected: function(index) {
                                        if (page.controller)
                                            page.controller.selectTool(page.toolKeys[index])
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
                                            radius: 6
                                            border.width: 1
                                            border.color: argument.activeFocus ? theme.blue : theme.divider
                                        }
                                        onAccepted: {
                                            page.hideKeyboard()
                                            page.controller.callUserTool(text)
                                        }
                                    }
                                    HaiButton {
                                        objectName: "callToolButton"
                                        text: "Usar"
                                        kind: "secondary"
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
                            radius: 8
                            color: theme.card
                            border.width: 1
                            border.color: theme.divider

                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: 10
                                spacing: 8

                                Label {
                                    Layout.fillWidth: true
                                    visible: !page.keyboardOpen
                                    text: "2. Registro e resposta final"
                                    font.pixelSize: theme.body
                                    font.bold: true
                                    color: theme.text
                                    wrapMode: Text.Wrap
                                }

                                Label {
                                    text: "Descobertas"
                                    font.pixelSize: theme.small
                                    font.weight: Font.DemiBold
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
                                            text: page.cleanLine(line)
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
                                        radius: 6
                                        border.width: 1
                                        border.color: finalAnswer.activeFocus ? theme.blue : theme.divider
                                    }
                                    onAccepted: {
                                        page.hideKeyboard()
                                        page.controller.submitAnswer(text)
                                    }
                                }

                                HaiButton {
                                    objectName: "submitButton"
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 52
                                    text: page.controller && page.controller.busy ? "Comparando…" : "Comparar com o agente"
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
                    spacing: 10

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 10

                        Label {
                            objectName: "comparisonSummary"
                            Layout.fillWidth: true
                            text: page.controller ? page.cleanLine(page.controller.comparisonSummary) : ""
                            font.pixelSize: theme.title
                            font.bold: true
                            color: theme.text
                            wrapMode: Text.Wrap
                        }
                        HaiButton {
                            objectName: "retryButton"
                            text: "Nova missão"
                            kind: "secondary"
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
                            radius: 8
                            border.width: 1
                            border.color: theme.divider

                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: 12
                                spacing: 4

                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 6

                                    Label {
                                        Layout.fillWidth: true
                                        text: "Você"
                                        font.pixelSize: theme.body
                                        font.bold: true
                                        color: theme.text
                                    }
                                    Label {
                                        objectName: "userBadge"
                                        text: page.controller && page.controller.userCorrect ? "Resolveu" : "Errou"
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
                                            text: page.cleanLine(line)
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
                                    font.weight: Font.DemiBold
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
                            radius: 8
                            border.width: 1
                            border.color: theme.divider

                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: 12
                                spacing: 4

                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 6

                                    Label {
                                        Layout.fillWidth: true
                                        text: "Agente IA"
                                        font.pixelSize: theme.body
                                        font.bold: true
                                        color: theme.text
                                    }
                                    Label {
                                        objectName: "agentBadge"
                                        text: page.controller && page.controller.agentCorrect ? "Resolveu" : "Errou"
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
                                            text: page.cleanLine(line)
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
                                    font.weight: Font.DemiBold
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
