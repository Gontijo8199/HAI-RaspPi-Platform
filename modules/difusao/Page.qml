import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Hai

Item {
    id: page
    objectName: "diffusionPage"

    property var controller

    readonly property var presetTitles: page.controller
        ? page.controller.presets.map(function(preset) { return preset.title })
        : []

    function presetIndex() {
        if (!page.controller)
            return 0
        var presets = page.controller.presets
        for (var i = 0; i < presets.length; i++)
            if (presets[i].prompt === page.controller.activePrompt)
                return i
        return 0
    }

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

        HaiSegmented {
            objectName: "presetSelector"
            Layout.fillWidth: true
            options: page.presetTitles
            currentIndex: page.presetIndex()
            onSelected: function(index) {
                if (!page.controller)
                    return
                var presets = page.controller.presets
                if (index >= 0 && index < presets.length)
                    page.controller.selectPreset(presets[index].id)
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 16

            ColumnLayout {
                Layout.preferredWidth: 260
                Layout.fillWidth: false
                Layout.fillHeight: true
                spacing: 8

                Label {
                    Layout.fillWidth: true
                    text: "Ruído restante"
                    font.pixelSize: theme.small
                    color: theme.muted
                }

                Label {
                    objectName: "noiseLabel"
                    text: page.controller ? page.controller.noisePct + "%" : ""
                    font.pixelSize: theme.title
                    font.bold: true
                    color: theme.text
                }

                Rectangle {
                    objectName: "noiseTrack"
                    Layout.fillWidth: true
                    height: 8
                    radius: 4
                    color: theme.disabledBg

                    Rectangle {
                        objectName: "noiseFill"
                        width: parent.width * (page.controller ? page.controller.noisePct / 100 : 0)
                        height: parent.height
                        radius: 4
                        color: theme.blue
                    }
                }

                Label {
                    objectName: "stepHint"
                    Layout.fillWidth: true
                    text: page.controller ? page.controller.stepHint : ""
                    wrapMode: Text.Wrap
                    font.pixelSize: theme.body
                    color: theme.text
                }

                Item { Layout.fillHeight: true }

                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: 32
                    radius: 6
                    color: theme.blockBg
                    border.width: 1
                    border.color: theme.divider

                    Label {
                        objectName: "sourceBadge"
                        anchors.centerIn: parent
                        width: parent.width - 16
                        text: page.controller ? page.controller.sourceBadge : ""
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.Wrap
                        font.pixelSize: theme.small
                        color: theme.muted
                    }
                }

                Label {
                    objectName: "status"
                    Layout.fillWidth: true
                    Layout.minimumHeight: 36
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
                    radius: 8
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

                    HaiButton {
                        objectName: "prevButton"
                        text: "Anterior"
                        kind: "secondary"
                        textSize: theme.small
                        onClicked: page.controller.prevStep()
                    }

                    HaiButton {
                        objectName: "playButton"
                        text: page.controller && page.controller.playing ? "Pausar" : "Reproduzir"
                        textSize: theme.small
                        onClicked: page.controller.togglePlay()
                    }

                    HaiButton {
                        objectName: "nextButton"
                        text: "Próximo"
                        kind: "secondary"
                        textSize: theme.small
                        onClicked: page.controller.nextStep()
                    }

                    Item { Layout.fillWidth: true }

                    Label {
                        objectName: "stepLabel"
                        text: page.controller
                            ? "Passo " + (page.controller.step + 1) + " de " + page.controller.totalSteps
                            : ""
                        font.pixelSize: theme.small
                        color: theme.muted
                    }
                }
            }
        }
    }
}
