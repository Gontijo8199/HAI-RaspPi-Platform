import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Hai

Item {
    id: page
    objectName: "trainerPage"

    property var controller

    ColumnLayout {
        anchors.fill: parent
        anchors.leftMargin: 20
        anchors.rightMargin: 20
        anchors.topMargin: 12
        anchors.bottomMargin: 12
        spacing: 10

        PageHeader {
            Layout.fillWidth: true
            title: page.controller ? page.controller.title : ""
            onBack: page.controller.back()
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 8

            ColumnLayout {
                Layout.preferredWidth: page.width * 0.34
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 8

                Label {
                    Layout.fillWidth: true
                    text: "Classes"
                    font.pixelSize: theme.small
                    font.bold: true
                    color: theme.muted
                }

                ListView {
                    id: classList
                    objectName: "classList"
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    spacing: 8
                    boundsBehavior: Flickable.StopAtBounds
                    model: page.controller ? page.controller.classes : null

                    delegate: Rectangle {
                        required property int index
                        required property string name
                        required property int photos
                        width: ListView.view.width
                        height: 72
                        radius: 8
                        color: theme.card
                        border.width: 1
                        border.color: theme.divider

                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 12
                            anchors.rightMargin: 10
                            spacing: 8

                            TextField {
                                objectName: "className" + index
                                Layout.fillWidth: true
                                text: name
                                font.pixelSize: theme.body
                                font.bold: true
                                color: theme.text
                                inputMethodHints: Qt.ImhNoPredictiveText
                                background: Rectangle {
                                    color: "transparent"
                                    radius: 6
                                    border.width: parent.activeFocus ? 1 : 0
                                    border.color: theme.blue
                                }
                                onEditingFinished: page.controller.rename(index, text)
                            }

                            Label {
                                text: photos === 1 ? "1 foto" : photos + " fotos"
                                font.pixelSize: theme.small
                                color: theme.hint
                            }

                            HaiButton {
                                objectName: "addPhoto" + index
                                text: "+ Foto"
                                textSize: theme.small
                                kind: "secondary"
                                enabled: page.controller && !page.controller.busy
                                Accessible.name: "Tirar foto para " + name
                                onClicked: page.controller.addPhoto(index)
                            }
                        }
                    }
                }

                HaiButton {
                    objectName: "newClassButton"
                    Layout.fillWidth: true
                    text: "+ Nova classe"
                    kind: "secondary"
                    onClicked: {
                        page.controller.newClass()
                        classList.positionViewAtEnd()
                    }
                }
            }

            Label {
                Layout.preferredWidth: 16
                horizontalAlignment: Text.AlignHCenter
                text: "→"
                font.pixelSize: theme.body
                color: theme.divider
            }

            ColumnLayout {
                Layout.preferredWidth: page.width * 0.22
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 8

                Rectangle {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    radius: 8
                    color: theme.card
                    border.width: 1
                    border.color: theme.divider

                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 14
                        spacing: 10

                        Item { Layout.fillHeight: true }

                        Label {
                            Layout.fillWidth: true
                            horizontalAlignment: Text.AlignHCenter
                            text: "Treinar modelo"
                            font.pixelSize: theme.body
                            font.bold: true
                            color: theme.text
                        }

                        Label {
                            Layout.fillWidth: true
                            horizontalAlignment: Text.AlignHCenter
                            text: "Use pelo menos 2 classes com fotos."
                            wrapMode: Text.Wrap
                            font.pixelSize: theme.small
                            color: theme.hint
                        }

                        HaiButton {
                            objectName: "trainButton"
                            Layout.fillWidth: true
                            text: page.controller && page.controller.busy
                                  ? "Treinando…"
                                  : page.controller && page.controller.trained
                                    ? "Treinar de novo" : "Treinar modelo"
                            kind: page.controller && page.controller.trained
                                  ? "secondary" : "primary"
                            enabled: page.controller && !page.controller.busy
                            onClicked: page.controller.train()
                        }

                        Item { Layout.fillHeight: true }
                    }
                }

                Label {
                    objectName: "status"
                    Layout.fillWidth: true
                    Layout.minimumHeight: 44
                    text: page.controller ? page.controller.status : ""
                    wrapMode: Text.Wrap
                    font.pixelSize: theme.small
                    color: page.controller && page.controller.error ? theme.errorFg : theme.muted
                }
            }

            Label {
                Layout.preferredWidth: 16
                horizontalAlignment: Text.AlignHCenter
                text: "→"
                font.pixelSize: theme.body
                color: theme.divider
            }

            Rectangle {
                Layout.preferredWidth: page.width * 0.36
                Layout.fillWidth: true
                Layout.fillHeight: true
                radius: 8
                color: theme.card
                border.width: 1
                border.color: theme.divider
                clip: true

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 12
                    spacing: 8

                    Label {
                        Layout.fillWidth: true
                        text: "Resultado"
                        font.pixelSize: theme.small
                        font.bold: true
                        color: theme.muted
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        radius: 6
                        color: theme.blockBg
                        clip: true

                        Label {
                            anchors.centerIn: parent
                            width: parent.width - 32
                            horizontalAlignment: Text.AlignHCenter
                            wrapMode: Text.Wrap
                            visible: !photo.visible
                            text: page.controller && page.controller.trained
                                  ? "Toque em Testar para ver o resultado."
                                  : "Tire fotos e treine o modelo."
                            font.pixelSize: theme.small
                            color: theme.hint
                        }

                        Image {
                            id: photo
                            objectName: "photo"
                            anchors.fill: parent
                            anchors.margins: 6
                            visible: source != ""
                            source: page.controller
                                    ? (page.controller.liveClassify
                                       ? page.controller.photo : page.controller.lastPhoto)
                                    : ""
                            fillMode: Image.PreserveAspectFit
                            sourceSize.width: 640
                            cache: false
                        }
                    }

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 6
                        visible: page.controller && page.controller.trained

                        Repeater {
                            model: page.controller ? page.controller.classes : null

                            delegate: RowLayout {
                                required property string name
                                required property real confidence
                                required property var winner
                                Layout.fillWidth: true
                                spacing: 8

                                Label {
                                    Layout.preferredWidth: 84
                                    text: name
                                    elide: Text.ElideRight
                                    font.pixelSize: theme.small
                                    color: theme.text
                                }

                                Rectangle {
                                    Layout.fillWidth: true
                                    height: 8
                                    radius: 4
                                    color: theme.blockBg

                                    Rectangle {
                                        width: parent.width * confidence
                                        height: parent.height
                                        radius: 4
                                        color: winner === true ? theme.blue : theme.divider
                                    }
                                }

                                Label {
                                    Layout.preferredWidth: 40
                                    horizontalAlignment: Text.AlignRight
                                    text: Math.round(confidence * 100) + "%"
                                    font.pixelSize: theme.small
                                    font.bold: winner === true
                                    color: winner === true ? theme.text : theme.muted
                                }
                            }
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8

                        HaiButton {
                            objectName: "testButton"
                            Layout.fillWidth: true
                            text: "Testar"
                            kind: "secondary"
                            enabled: page.controller && !page.controller.busy
                            onClicked: page.controller.test()
                        }

                        HaiButton {
                            objectName: "liveClassifyButton"
                            visible: page.controller && page.controller.trained
                            text: page.controller && page.controller.liveClassify
                                  ? "Parar ao vivo" : "Ao vivo"
                            kind: "secondary"
                            enabled: page.controller && page.controller.live
                            Accessible.name: page.controller && page.controller.liveClassify
                                            ? "Pausar classificação ao vivo"
                                            : "Classificar ao vivo"
                            onClicked: page.controller.toggleLiveClassify()
                        }
                    }
                }
            }
        }
    }
}
