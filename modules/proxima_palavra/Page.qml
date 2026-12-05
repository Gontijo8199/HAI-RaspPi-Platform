import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Hai

Item {
    id: page
    objectName: "nextWordPage"

    property var controller

    function probabilitiesVisible() {
        return page.controller && (page.controller.mode === "explore" || page.controller.revealed)
    }

    function isPreset(value) {
        return page.controller && Math.abs(page.controller.temperature - value) < 0.05
    }

    function feedbackColor() {
        if (!page.controller)
            return theme.muted
        if (page.controller.feedbackKind === "success")
            return theme.green
        if (page.controller.feedbackKind === "error")
            return theme.red
        return theme.muted
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.leftMargin: 20
        anchors.rightMargin: 20
        anchors.topMargin: 10
        anchors.bottomMargin: 10
        spacing: 6

        PageHeader {
            Layout.fillWidth: true
            title: page.controller ? page.controller.title : ""
            onBack: page.controller.back()
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 8

            Label {
                text: "Modo:"
                font.pixelSize: theme.small
                color: theme.muted
            }
            HaiButton {
                objectName: "modeQuizButton"
                text: "🎮 Jogo"
                textSize: theme.small
                kind: page.controller && page.controller.mode === "quiz" ? "primary" : "secondary"
                onClicked: page.controller.setMode("quiz")
            }
            HaiButton {
                objectName: "modeExploreButton"
                text: "🔎 Explorar"
                textSize: theme.small
                kind: page.controller && page.controller.mode === "explore" ? "primary" : "secondary"
                onClicked: page.controller.setMode("explore")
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

        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            visible: page.controller && page.controller.mode === "explore"

            Label {
                text: "Temperatura:"
                font.pixelSize: theme.small
                color: theme.muted
            }
            HaiButton {
                objectName: "tempConservador"
                text: "0.3 Conservador"
                textSize: theme.small
                kind: page.isPreset(0.3) ? "primary" : "secondary"
                onClicked: page.controller.setTemperature(0.3)
            }
            HaiButton {
                objectName: "tempNormal"
                text: "1.0 Normal"
                textSize: theme.small
                kind: page.isPreset(1.0) ? "primary" : "secondary"
                onClicked: page.controller.setTemperature(1.0)
            }
            HaiButton {
                objectName: "tempCriativo"
                text: "1.8 Criativo"
                textSize: theme.small
                kind: page.isPreset(1.8) ? "primary" : "secondary"
                onClicked: page.controller.setTemperature(1.8)
            }
            Label {
                Layout.fillWidth: true
                text: "Temperatura baixa = mais previsível · alta = mais variada"
                elide: Text.ElideRight
                font.pixelSize: theme.small
                color: theme.muted
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            visible: !Qt.inputMethod.visible

            Repeater {
                model: page.controller ? page.controller.presets : []
                delegate: HaiButton {
                    required property int index
                    required property string modelData
                    objectName: "preset" + index
                    Layout.fillWidth: true
                    text: modelData
                    textSize: theme.small
                    kind: "secondary"
                    onClicked: {
                        Qt.inputMethod.hide()
                        page.forceActiveFocus()
                        page.controller.pickPreset(modelData)
                    }
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 8

            TextArea {
                id: prompt
                objectName: "promptField"
                Layout.fillWidth: true
                Layout.preferredHeight: 64
                text: page.controller ? page.controller.text : ""
                wrapMode: TextArea.Wrap
                font.pixelSize: theme.body
                color: theme.text
                placeholderText: "Escreva ou fale o começo da frase…"
                placeholderTextColor: theme.hint
                background: Rectangle {
                    color: theme.card
                    radius: 10
                    border.width: prompt.activeFocus ? 2 : 1
                    border.color: prompt.activeFocus ? theme.blue : theme.border
                }
                onTextChanged: {
                    if (page.controller && text !== page.controller.text)
                        page.controller.setText(text)
                }
            }
            HaiButton {
                objectName: "micButton"
                text: page.controller ? page.controller.micLabel : ""
                kind: page.controller ? page.controller.micKind : "secondary"
                enabled: page.controller ? page.controller.micEnabled : false
                onClicked: page.controller.toggleMic()
            }
            HaiButton {
                objectName: "predictButton"
                Layout.preferredWidth: 240
                text: page.controller && page.controller.busy ? "Pensando…" : "Prever próxima"
                enabled: page.controller && !page.controller.busy
                onClicked: {
                    Qt.inputMethod.hide()
                    page.forceActiveFocus()
                    page.controller.predict()
                }
            }
        }

        Label {
            objectName: "feedback"
            Layout.fillWidth: true
            Layout.minimumHeight: 24
            text: page.controller ? page.controller.feedback : ""
            wrapMode: Text.Wrap
            font.pixelSize: theme.small
            font.bold: true
            color: page.feedbackColor()
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.preferredHeight: 150
            Layout.minimumHeight: 80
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
                    radius: 14
                    color: theme.card
                    border.width: isTop || isChosen ? 3 : 1
                    border.color: isTop ? theme.green : isChosen ? theme.red : theme.border

                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: 8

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
                            height: 14
                            radius: 7
                            color: theme.disabledBg
                            visible: page.probabilitiesVisible()

                            Rectangle {
                                width: parent.width * Math.min(1, card.prob)
                                height: parent.height
                                radius: 7
                                color: card.isTop ? theme.green : card.isChosen ? theme.red : theme.blue
                            }
                        }
                        Label {
                            Layout.fillWidth: true
                            horizontalAlignment: Text.AlignHCenter
                            text: card.probText
                            visible: page.probabilitiesVisible()
                            font.pixelSize: theme.small
                            font.bold: card.isTop
                            color: card.isTop ? theme.green : theme.muted
                        }
                    }

                    MouseArea {
                        anchors.fill: parent
                        onClicked: page.controller.chooseOption(card.index)
                    }
                }
            }

            Label {
                Layout.fillWidth: true
                Layout.fillHeight: true
                visible: page.controller && page.controller.options.count === 0
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                text: "As próximas palavras aparecem aqui"
                font.pixelSize: theme.body
                color: theme.hint
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 8

            HaiButton {
                objectName: "continueButton"
                text: "Adicionar e continuar"
                kind: "success"
                visible: page.controller && page.controller.mode === "quiz" && page.controller.revealed
                onClicked: page.controller.continueNext()
            }
            HaiButton {
                objectName: "resetButton"
                text: "Começar de novo"
                kind: "secondary"
                onClicked: page.controller.reset()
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
}
