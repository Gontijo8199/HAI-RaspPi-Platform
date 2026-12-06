import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Hai

Item {
    id: page
    objectName: "imageGenPage"

    property var controller
    readonly property bool recording: page.controller ? page.controller.recording : false

    function hideKeyboard() {
        prompt.focus = false
        page.forceActiveFocus()
        Qt.inputMethod.hide()
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.leftMargin: 16
        anchors.rightMargin: 16
        anchors.topMargin: 8
        anchors.bottomMargin: 8
        spacing: 8

        PageHeader {
            Layout.fillWidth: true
            title: page.controller ? page.controller.title : ""
            busy: page.controller ? page.controller.busy : false
            onBack: page.controller.back()

            HaiButton {
                objectName: "hideKeyboardButton"
                text: "Fechar teclado"
                kind: "ghost"
                textSize: theme.small
                visible: prompt.activeFocus || Qt.inputMethod.visible
                onClicked: page.hideKeyboard()
            }
        }

        Rectangle {
            id: imageFrame
            objectName: "imageFrame"
            Layout.fillWidth: true
            Layout.fillHeight: true
            radius: 8
            color: theme.card
            border.width: 1
            border.color: theme.divider
            clip: true

            HaiEmptyState {
                anchors.centerIn: parent
                width: Math.min(parent.width - 48, 380)
                visible: !result.visible
                glyph: page.controller && page.controller.busy ? "…" : "◇"
                title: page.controller && page.controller.busy ? "Gerando imagem…" : "Nenhuma imagem ainda"
                hint: page.controller && page.controller.busy
                    ? "Aguarde alguns segundos enquanto o modelo cria a cena."
                    : "Descreva o que deseja criar no campo abaixo e toque em Gerar."
            }

            Image {
                id: result
                objectName: "result"
                anchors.fill: parent
                anchors.margins: 8
                visible: source != ""
                source: page.controller ? page.controller.image : ""
                fillMode: Image.PreserveAspectFit
                sourceSize.width: 960
                asynchronous: true
            }

            MouseArea {
                anchors.fill: parent
                onClicked: page.hideKeyboard()
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 4

            RowLayout {
                Layout.fillWidth: true
                spacing: 10

                TextArea {
                    id: prompt
                    objectName: "promptField"
                    Layout.fillWidth: true
                    Layout.preferredHeight: 74
                    Layout.maximumHeight: 74
                    wrapMode: TextArea.Wrap
                    font.pixelSize: theme.body
                    color: theme.text
                    text: page.controller ? page.controller.promptText : ""
                    placeholderText: "Ex.: um gato astronauta andando de patinete na lua"
                    placeholderTextColor: theme.hint
                    leftPadding: 14
                    rightPadding: 54
                    topPadding: 10
                    bottomPadding: 10
                    onTextChanged: if (page.controller) page.controller.setPromptText(text)
                    background: Rectangle {
                        color: theme.card
                        radius: 6
                        border.width: 1
                        border.color: prompt.activeFocus ? theme.blue : theme.divider
                    }

                    Button {
                        objectName: "micButton"
                        anchors.right: parent.right
                        anchors.rightMargin: 6
                        anchors.verticalCenter: parent.verticalCenter
                        width: 46
                        height: 40
                        focusPolicy: Qt.NoFocus
                        enabled: page.controller ? page.controller.micEnabled : false
                        text: page.recording ? "■" : "Falar"
                        Accessible.name: page.controller ? page.controller.micLabel : "Ditado por voz"
                        onClicked: page.controller.toggleMic()

                        contentItem: Text {
                            text: parent.text
                            font.pixelSize: theme.small
                            color: !parent.enabled ? theme.hint
                                 : page.recording ? theme.red : theme.muted
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                        }

                        background: Rectangle {
                            radius: 6
                            color: page.recording ? theme.errorBg : "transparent"
                            border.width: page.recording ? 1 : 0
                            border.color: theme.red
                        }
                    }
                }

                HaiButton {
                    objectName: "generateButton"
                    Layout.preferredWidth: 120
                    Layout.alignment: Qt.AlignVCenter
                    text: page.controller && page.controller.busy ? "Gerando…" : "Gerar"
                    enabled: page.controller && !page.controller.busy
                    onClicked: {
                        page.hideKeyboard()
                        page.controller.generate(prompt.text)
                    }
                }
            }

            Label {
                objectName: "status"
                Layout.fillWidth: true
                Layout.minimumHeight: 20
                text: page.controller ? page.controller.status : ""
                wrapMode: Text.Wrap
                font.pixelSize: theme.small
                color: page.controller && page.controller.error ? theme.errorFg : theme.muted
            }
        }
    }

    StackView.onActivated: prompt.forceActiveFocus()
}
