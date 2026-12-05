import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Hai

Item {
    id: page
    objectName: "diffusionPage"

    property var controller

    function dismissKeyboard() {
        Qt.inputMethod.hide()
        page.forceActiveFocus()
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.leftMargin: 16
        anchors.rightMargin: 16
        anchors.topMargin: 10
        anchors.bottomMargin: 10
        spacing: 8

        PageHeader {
            Layout.fillWidth: true
            title: page.controller ? page.controller.title : ""
            onBack: page.controller.back()
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 14

            ColumnLayout {
                Layout.preferredWidth: 302
                Layout.fillWidth: false
                Layout.fillHeight: true
                spacing: 6

                Label {
                    visible: !Qt.inputMethod.visible
                    text: "Escolha uma cena:"
                    font.pixelSize: theme.small
                    font.bold: true
                    color: theme.text
                }

                GridLayout {
                    Layout.fillWidth: true
                    visible: !Qt.inputMethod.visible
                    columns: 2
                    columnSpacing: 6
                    rowSpacing: 6

                    Repeater {
                        model: page.controller ? page.controller.presets : []
                        delegate: HaiButton {
                            required property var modelData
                            objectName: "preset_" + modelData.id
                            Layout.fillWidth: true
                            Layout.preferredHeight: theme.touchMin
                            text: modelData.title
                            textSize: theme.small
                            leftPadding: 6
                            rightPadding: 6
                            kind: page.controller && page.controller.activePrompt === modelData.prompt ? "primary" : "secondary"
                            enabled: page.controller && !page.controller.busy
                            onClicked: {
                                page.dismissKeyboard()
                                page.controller.selectPreset(modelData.id)
                            }
                        }
                    }
                }

                Label {
                    Layout.topMargin: 2
                    text: "Sua própria cena:"
                    font.pixelSize: theme.small
                    font.bold: true
                    color: theme.text
                }

                TextField {
                    id: promptField
                    objectName: "promptField"
                    Layout.fillWidth: true
                    Layout.preferredHeight: theme.touchMin
                    font.pixelSize: theme.body
                    maximumLength: 200
                    inputMethodHints: Qt.ImhNoPredictiveText
                    placeholderText: "Ex.: um dragão de bicicleta"
                    placeholderTextColor: theme.hint
                    color: theme.text
                    enabled: page.controller && page.controller.canGenerateCustom && !page.controller.busy
                    text: page.controller ? page.controller.promptText : ""
                    onTextEdited: {
                        if (page.controller)
                            page.controller.setPromptText(text)
                    }
                    background: Rectangle {
                        color: theme.card
                        radius: 10
                        border.width: promptField.activeFocus ? 2 : 1
                        border.color: promptField.activeFocus ? theme.blue : theme.border
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 6

                    HaiButton {
                        objectName: "micButton"
                        text: page.controller ? page.controller.micLabel : "🎤 Falar"
                        kind: page.controller ? page.controller.micKind : "secondary"
                        textSize: theme.small
                        leftPadding: 8
                        rightPadding: 8
                        enabled: page.controller && page.controller.micEnabled
                        onClicked: {
                            page.dismissKeyboard()
                            page.controller.toggleMic()
                        }
                    }
                    HaiButton {
                        objectName: "generateButton"
                        Layout.fillWidth: true
                        text: page.controller && page.controller.busy ? "Gerando…" : "Gerar cena"
                        textSize: theme.small
                        enabled: page.controller && page.controller.canGenerateCustom && !page.controller.busy
                        onClicked: {
                            page.dismissKeyboard()
                            page.controller.generateCustom(promptField.text)
                        }
                    }
                }

                Label {
                    objectName: "status"
                    Layout.fillWidth: true
                    Layout.minimumHeight: 30
                    text: page.controller ? page.controller.status : ""
                    wrapMode: Text.Wrap
                    font.pixelSize: theme.small
                    color: page.controller && page.controller.error ? theme.errorFg : theme.muted
                }

                Label {
                    Layout.fillWidth: true
                    visible: page.controller && !page.controller.canGenerateCustom
                    text: "Sem a chave da IA, use as quatro cenas prontas."
                    wrapMode: Text.Wrap
                    font.pixelSize: theme.tiny
                    color: theme.hint
                }

                Item { Layout.fillHeight: true }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 6

                    HaiButton {
                        objectName: "prevButton"
                        Layout.fillWidth: true
                        text: "◀ Anterior"
                        kind: "secondary"
                        textSize: theme.small
                        leftPadding: 4
                        rightPadding: 4
                        enabled: page.controller && !page.controller.busy
                        onClicked: page.controller.prevStep()
                    }
                    HaiButton {
                        objectName: "playButton"
                        Layout.fillWidth: true
                        text: page.controller && page.controller.playing ? "⏸ Pausar" : "▶ Animar"
                        kind: page.controller && page.controller.playing ? "danger" : "success"
                        textSize: theme.small
                        leftPadding: 4
                        rightPadding: 4
                        enabled: page.controller && !page.controller.busy
                        onClicked: page.controller.togglePlay()
                    }
                    HaiButton {
                        objectName: "nextButton"
                        Layout.fillWidth: true
                        text: "Próximo ▶"
                        kind: "secondary"
                        textSize: theme.small
                        leftPadding: 4
                        rightPadding: 4
                        enabled: page.controller && !page.controller.busy
                        onClicked: page.controller.nextStep()
                    }
                }

                GridLayout {
                    Layout.fillWidth: true
                    visible: !Qt.inputMethod.visible
                    columns: 6
                    columnSpacing: 2
                    rowSpacing: 2

                    Repeater {
                        model: page.controller ? page.controller.totalSteps : 0
                        delegate: HaiButton {
                            required property int index
                            objectName: "stepDot" + index
                            Layout.fillWidth: true
                            Layout.preferredHeight: theme.touchMin
                            text: index + 1
                            textSize: theme.small
                            leftPadding: 0
                            rightPadding: 0
                            kind: page.controller && page.controller.step === index ? "primary" : "secondary"
                            enabled: page.controller && !page.controller.busy
                            onClicked: page.controller.setStep(index)
                        }
                    }
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 6

                Label {
                    objectName: "activePrompt"
                    Layout.fillWidth: true
                    text: page.controller ? "Cena: " + page.controller.activePrompt : ""
                    wrapMode: Text.Wrap
                    maximumLineCount: 2
                    elide: Text.ElideRight
                    font.pixelSize: theme.small
                    color: theme.muted
                }

                Label {
                    objectName: "timelineHint"
                    Layout.fillWidth: true
                    text: "Passo a passo visual do cronograma de remoção de ruído (de ruído puro até a imagem final)."
                    wrapMode: Text.Wrap
                    font.pixelSize: theme.tiny
                    color: theme.hint
                }

                Rectangle {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    radius: 12
                    color: theme.card
                    border.width: 1
                    border.color: theme.divider
                    clip: true

                    Label {
                        anchors.centerIn: parent
                        visible: !sceneImage.visible
                        text: page.controller && page.controller.busy ? "Desenhando…" : "A cena aparece aqui"
                        font.pixelSize: theme.body
                        color: theme.hint
                    }

                    Image {
                        id: sceneImage
                        objectName: "diffusionImage"
                        anchors.fill: parent
                        anchors.margins: 8
                        visible: source != ""
                        source: page.controller ? page.controller.currentImage : ""
                        fillMode: Image.PreserveAspectFit
                        sourceSize.width: 640
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8

                    Label {
                        text: "Ruído restante:"
                        font.pixelSize: theme.body
                        color: theme.text
                    }
                    Label {
                        objectName: "noiseLabel"
                        text: page.controller ? page.controller.noisePct + "%" : ""
                        font.pixelSize: theme.body
                        font.bold: true
                        color: page.controller && page.controller.noisePct > 40 ? theme.red : theme.green
                    }
                    Item { Layout.fillWidth: true }
                    Label {
                        objectName: "stepLabel"
                        text: page.controller ? "Passo " + (page.controller.step + 1) + " de " + page.controller.totalSteps : ""
                        font.pixelSize: theme.small
                        color: theme.muted
                    }
                }

                Rectangle {
                    objectName: "noiseTrack"
                    Layout.fillWidth: true
                    height: 14
                    radius: 7
                    color: theme.disabledBg

                    Rectangle {
                        objectName: "noiseFill"
                        width: parent.width * (page.controller ? page.controller.noisePct / 100 : 0)
                        height: parent.height
                        radius: 7
                        color: page.controller && page.controller.noisePct > 40 ? theme.red : theme.green
                    }
                }

                Label {
                    objectName: "stepHint"
                    Layout.fillWidth: true
                    text: page.controller ? page.controller.stepHint : ""
                    wrapMode: Text.Wrap
                    font.pixelSize: theme.body
                    font.bold: true
                    color: theme.text
                }
            }
        }
    }

    Connections {
        target: page.controller
        function onPromptChanged() {
            if (promptField.text !== page.controller.promptText)
                promptField.text = page.controller.promptText
        }
    }
}
