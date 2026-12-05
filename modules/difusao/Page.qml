import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Hai

Item {
    id: page
    objectName: "diffusionPage"

    property var controller

    ColumnLayout {
        anchors.fill: parent
        anchors.leftMargin: 16
        anchors.rightMargin: 16
        anchors.topMargin: 10
        anchors.bottomMargin: 10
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
                Layout.preferredWidth: 320
                Layout.fillHeight: true
                spacing: 8

                Label {
                    text: "Escolha uma cena pronta:"
                    font.pixelSize: theme.small
                    font.bold: true
                    color: theme.text
                }

                GridLayout {
                    Layout.fillWidth: true
                    columns: 2
                    columnSpacing: 8
                    rowSpacing: 8

                    Repeater {
                        model: page.controller ? page.controller.presets : []
                        delegate: HaiButton {
                            required property var modelData
                            objectName: "presetButton_" + modelData.id
                            Layout.fillWidth: true
                            Layout.preferredHeight: theme.touchMin + 8
                            text: modelData.title
                            textSize: theme.small
                            leftPadding: 8
                            rightPadding: 8
                            kind: page.controller && page.controller.activePrompt === modelData.prompt ? "primary" : "secondary"
                            onClicked: page.controller.selectPreset(modelData.id)
                        }
                    }
                }

                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: theme.touchMin
                    radius: 10
                    color: theme.infoBg
                    border.width: 1
                    border.color: theme.border

                    Label {
                        objectName: "sourceBadge"
                        anchors.centerIn: parent
                        width: parent.width - 16
                        text: page.controller ? page.controller.sourceBadge : ""
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.Wrap
                        font.pixelSize: theme.small
                        font.bold: true
                        color: theme.infoFg
                    }
                }

                Item { Layout.fillHeight: true }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8

                    HaiButton {
                        objectName: "prevButton"
                        Layout.fillWidth: true
                        Layout.preferredHeight: theme.touchMin
                        text: "◀ Anterior"
                        kind: "secondary"
                        textSize: theme.small
                        leftPadding: 4
                        rightPadding: 4
                        onClicked: page.controller.prevStep()
                    }
                    HaiButton {
                        objectName: "playButton"
                        Layout.fillWidth: true
                        Layout.preferredHeight: theme.touchMin
                        text: page.controller && page.controller.playing ? "⏸ Pausar" : "▶ Animar"
                        kind: page.controller && page.controller.playing ? "danger" : "success"
                        textSize: theme.small
                        leftPadding: 4
                        rightPadding: 4
                        onClicked: page.controller.togglePlay()
                    }
                    HaiButton {
                        objectName: "nextButton"
                        Layout.fillWidth: true
                        Layout.preferredHeight: theme.touchMin
                        text: "Próximo ▶"
                        kind: "secondary"
                        textSize: theme.small
                        leftPadding: 4
                        rightPadding: 4
                        onClicked: page.controller.nextStep()
                    }
                }

                GridLayout {
                    Layout.fillWidth: true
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
                            onClicked: page.controller.setStep(index)
                        }
                    }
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
                spacing: 8

                Label {
                    objectName: "activePrompt"
                    Layout.fillWidth: true
                    text: page.controller ? page.controller.activePrompt : ""
                    wrapMode: Text.Wrap
                    maximumLineCount: 2
                    elide: Text.ElideRight
                    font.pixelSize: theme.body
                    font.bold: true
                    color: theme.text
                }

                Rectangle {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    radius: 14
                    color: theme.card
                    border.width: 1
                    border.color: theme.divider
                    clip: true

                    Label {
                        anchors.centerIn: parent
                        visible: !sceneImage.visible
                        text: "A cena aparece aqui"
                        font.pixelSize: theme.body
                        color: theme.hint
                    }

                    Image {
                        id: sceneImage
                        objectName: "diffusionImage"
                        anchors.fill: parent
                        anchors.margins: 10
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
}
