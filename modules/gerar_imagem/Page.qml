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
            onBack: page.controller.back()

            HaiButton {
                objectName: "hideKeyboardButton"
                text: "⌨️ Fechar teclado"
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
            radius: 18
            color: theme.card
            border.width: 1
            border.color: theme.divider
            clip: true

            Label {
                anchors.centerIn: parent
                visible: !result.visible
                text: page.controller && page.controller.busy ? "Desenhando…" : "A imagem gerada aparece aqui"
                font.pixelSize: theme.body
                color: theme.hint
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
                        radius: 12
                        border.width: prompt.activeFocus ? 2 : 1
                        border.color: prompt.activeFocus ? theme.blue : theme.border
                    }

                    Button {
                        objectName: "micButton"
                        anchors.right: parent.right
                        anchors.rightMargin: 4
                        anchors.verticalCenter: parent.verticalCenter
                        width: 46
                        height: 46
                        focusPolicy: Qt.NoFocus
                        enabled: page.controller ? page.controller.micEnabled : false
                        text: page.recording ? "■" : "🎤"
                        Accessible.name: page.controller ? page.controller.micLabel : "Ditado por voz"
                        onClicked: page.controller.toggleMic()

                        contentItem: Text {
                            text: parent.text
                            font.pixelSize: 22
                            color: page.recording ? "#ffffff" : theme.text
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                        }

                        background: Rectangle {
                            radius: width / 2
                            color: !parent.enabled ? theme.disabledBg
                                 : page.recording ? (parent.down ? theme.redDark : theme.red)
                                 : parent.down ? theme.pressed : theme.card
                            border.width: 1
                            border.color: page.recording ? theme.red : theme.border
                        }
                    }
                }

                HaiButton {
                    objectName: "generateButton"
                    Layout.preferredWidth: 190
                    Layout.alignment: Qt.AlignVCenter
                    text: page.controller && page.controller.busy ? "Gerando…" : "Gerar imagem"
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
