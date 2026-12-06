import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Hai

Item {
    id: page
    objectName: "nextWordPage"

    property var controller
    readonly property bool keyboardOpen: Qt.inputMethod.visible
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
                text: "⌨️"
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
                text: page.controller && page.controller.busy ? "Pensando…" : "✨ Prever próxima"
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

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 2

            Label {
                objectName: "instruction"
                Layout.fillWidth: true
                visible: !page.keyboardOpen
                text: "Qual palavra você acha que vem agora? Toque em uma para continuar a frase!"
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
            Layout.fillHeight: true
            Layout.minimumHeight: 110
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
                    objectName: "option" + index
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Layout.minimumWidth: 80
                    radius: 16
                    color: card.isTop ? theme.infoBg : card.isChosen ? theme.errorBg : theme.card
                    border.width: card.isTop || card.isChosen ? 4 : 2
                    border.color: card.isTop ? theme.green : card.isChosen ? theme.red
                                  : page.wordColor(card.index)
                    opacity: page.controller && page.controller.busy ? 0.6 : 1

                    ColumnLayout {
                        anchors.centerIn: parent
                        width: parent.width - 24
                        spacing: 10

                        Label {
                            Layout.fillWidth: true
                            horizontalAlignment: Text.AlignHCenter
                            text: card.token
                            font.pixelSize: theme.title
                            font.bold: true
                            color: theme.text
                            elide: Text.ElideRight
                        }
                        Rectangle {
                            Layout.fillWidth: true
                            implicitHeight: 16
                            radius: 8
                            color: theme.disabledBg

                            Rectangle {
                                width: parent.width * Math.min(1, card.prob)
                                height: parent.height
                                radius: 8
                                color: card.isTop ? theme.green : page.wordColor(card.index)
                            }
                        }
                        Label {
                            Layout.fillWidth: true
                            horizontalAlignment: Text.AlignHCenter
                            text: card.probText
                            font.pixelSize: theme.small
                            font.bold: card.isTop
                            color: card.isTop ? theme.green : theme.muted
                        }
                    }

                    MouseArea {
                        anchors.fill: parent
                        enabled: page.controller && !page.controller.busy
                        onClicked: page.controller.playWord(card.index)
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
            Label {
                objectName: "scoreText"
                visible: page.controller && page.controller.rounds > 0
                text: page.controller ? page.controller.scoreText : ""
                font.pixelSize: theme.small
                font.bold: true
                color: theme.text
            }
        }
    }
}
