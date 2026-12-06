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
            spacing: 6

            ColumnLayout {
                Layout.preferredWidth: page.width * 0.34
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 8

                Label {
                    Layout.fillWidth: true
                    text: "Classes"
                    font.pixelSize: theme.body
                    font.bold: true
                    color: theme.text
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
                        height: 74
                        radius: 14
                        color: theme.card
                        border.width: 1
                        border.color: theme.divider

                        RowLayout {
                            anchors.fill: parent
                            anchors.margins: 10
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
                                    radius: 8
                                    border.width: parent.activeFocus ? 2 : 0
                                    border.color: theme.blue
                                }
                                onEditingFinished: page.controller.rename(index, text)
                            }

                            Label {
                                text: photos === 1 ? "1 foto" : photos + " fotos"
                                font.pixelSize: theme.small
                                color: theme.muted
                            }

                            HaiButton {
                                objectName: "addPhoto" + index
                                text: "📷 +"
                                textSize: theme.body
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
                Layout.preferredWidth: 18
                horizontalAlignment: Text.AlignHCenter
                text: "→"
                font.pixelSize: theme.title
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
                    radius: 16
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
                            text: "🧠"
                            font.pixelSize: 46
                        }

                        Label {
                            Layout.fillWidth: true
                            horizontalAlignment: Text.AlignHCenter
                            text: "Treinar modelo"
                            font.pixelSize: theme.body
                            font.bold: true
                            color: theme.text
                            wrapMode: Text.Wrap
                        }

                        HaiButton {
                            objectName: "trainButton"
                            Layout.fillWidth: true
                            text: page.controller && page.controller.busy
                                  ? "Aguarde…" : "Treinar modelo"
                            kind: "success"
                            enabled: page.controller && !page.controller.busy
                            onClicked: page.controller.train()
                        }

                        Label {
                            Layout.fillWidth: true
                            horizontalAlignment: Text.AlignHCenter
                            text: page.controller && page.controller.trained
                                  ? "Modelo pronto!" : "Tire fotos em 2 classes e treine"
                            wrapMode: Text.Wrap
                            font.pixelSize: theme.small
                            color: theme.muted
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
                Layout.preferredWidth: 18
                horizontalAlignment: Text.AlignHCenter
                text: "→"
                font.pixelSize: theme.title
                color: theme.divider
            }

            Rectangle {
                Layout.preferredWidth: page.width * 0.36
                Layout.fillWidth: true
                Layout.fillHeight: true
                radius: 16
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
                        font.pixelSize: theme.body
                        font.bold: true
                        color: theme.text
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        radius: 12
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
                                    Layout.preferredWidth: 82
                                    text: name
                                    elide: Text.ElideRight
                                    font.pixelSize: theme.small
                                    color: theme.text
                                }

                                Rectangle {
                                    Layout.fillWidth: true
                                    height: 18
                                    radius: 9
                                    color: theme.disabledBg

                                    Rectangle {
                                        width: parent.width * confidence
                                        height: parent.height
                                        radius: 9
                                        color: winner === true ? theme.green : theme.blue
                                    }
                                }

                                Label {
                                    Layout.preferredWidth: 44
                                    horizontalAlignment: Text.AlignRight
                                    text: Math.round(confidence * 100) + "%"
                                    font.pixelSize: theme.small
                                    font.bold: true
                                    color: theme.text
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
                            text: "📷 Testar"
                            enabled: page.controller && !page.controller.busy
                            onClicked: page.controller.test()
                        }

                        HaiButton {
                            objectName: "liveClassifyButton"
                            visible: page.controller && page.controller.trained
                            text: page.controller && page.controller.liveClassify
                                  ? "⏸ Ao vivo" : "● Ao vivo"
                            kind: page.controller && page.controller.liveClassify
                                  ? "success" : "secondary"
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
