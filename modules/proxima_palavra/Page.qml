import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Hai

Item {
    id: page
    objectName: "nextWordPage"

    property var controller
    readonly property bool keyboardOpen: Qt.inputMethod.visible
    readonly property bool isQuiz: page.controller && page.controller.mode === "quiz"
    readonly property bool showProbabilities: page.controller
                                               && (page.controller.mode === "explore"
                                                   || page.controller.revealed)
    readonly property var suggestions: [
        "Era uma vez um robô que",
        "O céu fica azul porque",
        "Um bom amigo sempre"
    ]
    readonly property var cardColors: [
        theme.blue,
        theme.green,
        theme.infoFg,
        theme.blueDark,
        theme.greenDark
    ]

    function isPreset(value) {
        return page.controller && Math.abs(page.controller.temperature - value) < 0.05
    }

    function wordColor(index) {
        if (!(index >= 0))
            return theme.blue
        return page.cardColors[index % page.cardColors.length]
    }

    function feedbackColor() {
        if (!page.controller)
            return theme.muted
        if (page.controller.feedbackKind === "success")
            return theme.green
        if (page.controller.feedbackKind === "error")
            return theme.red
        if (page.controller.feedbackKind === "info")
            return theme.blue
        return theme.muted
    }

    function hideKeyboard() {
        Qt.inputMethod.hide()
        page.forceActiveFocus()
    }

    MouseArea {
        anchors.fill: parent
        onClicked: page.hideKeyboard()
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.leftMargin: 20
        anchors.rightMargin: 20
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
                text: "Fechar teclado"
                kind: "secondary"
                textSize: theme.small
                onClicked: page.hideKeyboard()
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: sentenceColumn.implicitHeight + 20
            visible: !page.keyboardOpen
            radius: 16
            color: theme.card
            border.width: 1
            border.color: theme.divider

            ColumnLayout {
                id: sentenceColumn
                anchors.fill: parent
                anchors.margins: 10
                spacing: 6

                Label {
                    text: "Sua frase"
                    font.pixelSize: theme.small
                    font.bold: true
                    color: theme.muted
                }
                Label {
                    objectName: "sentenceText"
                    Layout.fillWidth: true
                    text: page.controller && page.controller.text !== ""
                          ? page.controller.text
                          : "Escolha um começo ou escreva a sua frase."
                    wrapMode: Text.Wrap
                    maximumLineCount: 2
                    elide: Text.ElideRight
                    font.pixelSize: theme.title
                    font.bold: true
                    color: page.controller && page.controller.text !== "" ? theme.text : theme.hint
                }
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8
                    visible: !page.controller || page.controller.text === ""

                    Repeater {
                        model: page.suggestions
                        delegate: HaiButton {
                            required property int index
                            required property string modelData
                            objectName: "preset" + index
                            Layout.fillWidth: true
                            text: modelData
                            textSize: theme.small
                            kind: "secondary"
                            onClicked: {
                                page.hideKeyboard()
                                page.controller.pickPreset(modelData)
                            }
                        }
                    }
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 8

            Item {
                Layout.fillWidth: true
                Layout.preferredHeight: 56

                TextField {
                    id: prompt
                    objectName: "promptField"
                    anchors.fill: parent
                    rightPadding: mic.width + 18
                    text: page.controller ? page.controller.text : ""
                    font.pixelSize: theme.body
                    color: theme.text
                    placeholderText: "Escreva ou fale o começo da frase…"
                    placeholderTextColor: theme.hint
                    inputMethodHints: Qt.ImhNoPredictiveText
                    background: Rectangle {
                        color: theme.card
                        radius: 12
                        border.width: prompt.activeFocus ? 2 : 1
                        border.color: prompt.activeFocus ? theme.blue : theme.border
                    }
                    onTextChanged: {
                        if (page.controller && text !== page.controller.text)
                            page.controller.setText(text)
                    }
                    onAccepted: {
                        page.hideKeyboard()
                        page.controller.predict()
                    }
                }

                HaiButton {
                    id: mic
                    objectName: "micButton"
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    anchors.rightMargin: 6
                    text: page.controller ? page.controller.micLabel : ""
                    textSize: theme.small
                    kind: page.controller ? page.controller.micKind : "secondary"
                    enabled: page.controller ? page.controller.micEnabled : false
                    onClicked: page.controller.toggleMic()
                }
            }

            HaiButton {
                objectName: "predictButton"
                text: page.controller && page.controller.busy ? "Pensando…" : "Prever próxima"
                enabled: page.controller && !page.controller.busy
                onClicked: {
                    page.hideKeyboard()
                    page.controller.predict()
                }
            }

            HaiButton {
                objectName: "resetButton"
                text: "↺ Limpar"
                kind: "secondary"
                onClicked: {
                    page.hideKeyboard()
                    page.controller.reset()
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            visible: !page.keyboardOpen

            HaiButton {
                objectName: "modeGuess"
                text: "Adivinhar"
                textSize: theme.small
                kind: page.isQuiz ? "primary" : "secondary"
                onClicked: {
                    page.hideKeyboard()
                    page.controller.setMode("quiz")
                }
            }
            HaiButton {
                objectName: "modeExplore"
                text: "Explorar"
                textSize: theme.small
                kind: page.controller && page.controller.mode === "explore"
                      ? "primary" : "secondary"
                onClicked: {
                    page.hideKeyboard()
                    page.controller.setMode("explore")
                }
            }
            Item { Layout.fillWidth: true }
            Label {
                objectName: "scoreText"
                visible: page.isQuiz
                text: page.controller ? page.controller.scoreText : ""
                font.pixelSize: theme.small
                font.bold: true
                color: theme.text
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 2
            visible: !page.keyboardOpen

            Label {
                objectName: "instruction"
                Layout.fillWidth: true
                text: page.isQuiz
                      ? "Toque na palavra que você acha que a IA vai escolher."
                      : "Toque numa palavra para continuar a frase."
                wrapMode: Text.Wrap
                font.pixelSize: theme.small
                font.bold: true
                color: theme.text
            }
            Label {
                objectName: "feedback"
                Layout.fillWidth: true
                Layout.minimumHeight: 20
                visible: text !== ""
                text: page.controller ? page.controller.feedback : ""
                wrapMode: Text.Wrap
                font.pixelSize: theme.small
                font.bold: true
                color: page.feedbackColor()
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.preferredHeight: 76
            visible: !page.keyboardOpen
            spacing: 10

            Repeater {
                model: page.controller ? page.controller.options : null
                delegate: Rectangle {
                    id: card
                    required property int index
                    required property string token
                    required property real prob
                    required property string probText
                    required property bool isTop
                    required property bool isChosen
                    readonly property bool topVisible: page.showProbabilities && card.isTop
                    readonly property bool wrongChosen: page.showProbabilities && card.isChosen
                                                       && !card.isTop
                    objectName: "option" + index
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Layout.minimumWidth: 120
                    radius: 14
                    color: card.topVisible ? theme.infoBg
                           : card.wrongChosen ? theme.errorBg : theme.card
                    border.width: card.topVisible || card.wrongChosen ? 3 : 2
                    border.color: card.topVisible ? theme.green
                                  : card.wrongChosen ? theme.red
                                  : page.wordColor(card.index)
                    opacity: page.controller && page.controller.busy ? 0.6 : 1

                    ColumnLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 10
                        anchors.rightMargin: 10
                        anchors.topMargin: 8
                        anchors.bottomMargin: 6
                        spacing: 3

                        Label {
                            Layout.fillWidth: true
                            horizontalAlignment: Text.AlignHCenter
                            text: card.token
                            font.pixelSize: 20
                            font.bold: true
                            color: card.topVisible ? theme.green
                                   : card.wrongChosen ? theme.red : theme.text
                            elide: Text.ElideRight
                        }
                        Rectangle {
                            Layout.fillWidth: true
                            implicitHeight: 8
                            radius: 4
                            color: theme.disabledBg
                            opacity: page.showProbabilities ? 1 : 0

                            Rectangle {
                                width: parent.width * Math.min(1, card.prob)
                                height: parent.height
                                radius: 4
                                color: card.topVisible ? theme.green
                                       : card.wrongChosen ? theme.red
                                       : page.wordColor(card.index)
                            }
                        }
                        Label {
                            Layout.fillWidth: true
                            horizontalAlignment: Text.AlignHCenter
                            text: card.probText
                            font.pixelSize: theme.small
                            font.bold: card.topVisible
                            color: card.topVisible ? theme.green
                                   : card.wrongChosen ? theme.red : theme.muted
                            opacity: page.showProbabilities ? 1 : 0
                        }
                    }

                    MouseArea {
                        anchors.fill: parent
                        enabled: page.controller && !page.controller.busy
                                 && !(page.isQuiz && page.controller.revealed)
                        onClicked: page.controller.chooseOption(card.index)
                    }
                }
            }

            Label {
                Layout.fillWidth: true
                Layout.fillHeight: true
                visible: !page.controller || page.controller.options.count === 0
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                text: page.controller && page.controller.busy ? "Pensando na próxima palavra…"
                                                                : "As palavras candidatas aparecem aqui."
                font.pixelSize: theme.body
                color: theme.hint
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            visible: !page.keyboardOpen

            HaiButton {
                objectName: "nextWordButton"
                visible: page.isQuiz && page.controller.revealed
                text: "Próxima palavra →"
                kind: "success"
                textSize: theme.small
                onClicked: {
                    page.hideKeyboard()
                    page.controller.continueNext()
                }
            }
            Label {
                objectName: "status"
                Layout.fillWidth: true
                visible: page.controller && (page.controller.error || page.controller.busy
                                             || page.controller.options.count === 0)
                text: page.controller ? page.controller.status : ""
                wrapMode: Text.Wrap
                font.pixelSize: theme.small
                color: page.controller && page.controller.error ? theme.errorFg : theme.muted
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            visible: !page.keyboardOpen

            Label {
                text: "Criatividade:"
                font.pixelSize: theme.small
                font.bold: true
                color: theme.muted
            }
            HaiButton {
                objectName: "creativityCalma"
                text: "Calma"
                textSize: theme.small
                kind: page.isPreset(0.3) ? "primary" : "secondary"
                onClicked: page.controller.setTemperature(0.3)
            }
            HaiButton {
                objectName: "creativityNormal"
                text: "Normal"
                textSize: theme.small
                kind: page.isPreset(1.0) ? "primary" : "secondary"
                onClicked: page.controller.setTemperature(1.0)
            }
            HaiButton {
                objectName: "creativityCriativa"
                text: "Criativa"
                textSize: theme.small
                kind: page.isPreset(1.6) ? "primary" : "secondary"
                onClicked: page.controller.setTemperature(1.6)
            }
            Item { Layout.fillWidth: true }
        }
    }
}
