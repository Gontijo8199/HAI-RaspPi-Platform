import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Hai

Item {
    id: page
    objectName: "fishTrashPage"

    property var controller

    Rectangle {
        anchors.fill: parent
        color: theme.bg
    }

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

            Rectangle {
                width: fishPill.implicitWidth + 24
                height: 40
                radius: 6
                color: theme.card
                border.width: 1
                border.color: theme.divider

                RowLayout {
                    id: fishPill
                    anchors.centerIn: parent
                    spacing: 6

                    Label {
                        text: "Peixes"
                        font.pixelSize: theme.tiny
                        color: theme.muted
                    }
                    Label {
                        text: page.controller ? page.controller.fishCount : 0
                        font.pixelSize: theme.body
                        font.weight: Font.DemiBold
                        color: theme.text
                    }
                }
            }

            Rectangle {
                width: trashPill.implicitWidth + 24
                height: 40
                radius: 6
                color: theme.card
                border.width: 1
                border.color: theme.divider

                RowLayout {
                    id: trashPill
                    anchors.centerIn: parent
                    spacing: 6

                    Label {
                        text: "Lixos"
                        font.pixelSize: theme.tiny
                        color: theme.muted
                    }
                    Label {
                        text: page.controller ? page.controller.trashCount : 0
                        font.pixelSize: theme.body
                        font.weight: Font.DemiBold
                        color: theme.text
                    }
                }
            }

            HaiButton {
                objectName: "trainButton"
                height: 40
                text: "Treinar modelo"
                kind: "primary"
                textSize: theme.small
                enabled: page.controller && page.controller.canTrain && page.controller.phase === "label"
                visible: !page.controller || page.controller.phase === "label"
                onClicked: page.controller.train()
            }
        }

        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true

            Item {
                id: labelPage
                anchors.fill: parent
                visible: !page.controller || page.controller.phase !== "results"

                ColumnLayout {
                    width: Math.min(parent.width, 860)
                    height: parent.height
                    anchors.horizontalCenter: parent.horizontalCenter
                    spacing: 10

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        radius: 8
                        border.width: 1
                        border.color: theme.blue

                        gradient: Gradient {
                            GradientStop { position: 0.0; color: "#0f172a" }
                            GradientStop { position: 1.0; color: "#1e3a5f" }
                        }

                        OceanCanvas {
                            objectName: "oceanCanvas"
                            anchors.fill: parent
                            anchors.margins: 16
                            item: page.controller ? page.controller.currentItem : ({})
                        }

                        Label {
                            anchors.centerIn: parent
                            width: parent.width - 48
                            visible: page.controller && !page.controller.hasItem
                            text: "Todos os rótulos definidos.\nToque em Treinar modelo."
                            horizontalAlignment: Text.AlignHCenter
                            wrapMode: Text.Wrap
                            font.pixelSize: theme.body
                            color: theme.divider
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        visible: page.controller && page.controller.queue.length > 0

                        Label {
                            text: "Próximos"
                            font.pixelSize: theme.tiny
                            color: theme.muted
                        }

                        Repeater {
                            model: page.controller ? page.controller.queue : []

                            Rectangle {
                                Layout.preferredWidth: 48
                                Layout.preferredHeight: 48
                                radius: 6
                                color: theme.aiBubble
                                border.width: 1
                                border.color: theme.divider

                                OceanCanvas {
                                    anchors.fill: parent
                                    anchors.margins: 3
                                    item: modelData
                                }
                            }
                        }

                        Item {
                            Layout.fillWidth: true
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 12

                        HaiButton {
                            objectName: "fishButton"
                            Layout.fillWidth: true
                            Layout.preferredHeight: 60
                            text: "É Peixe"
                            textSize: theme.title
                            kind: "secondary"
                            enabled: page.controller && page.controller.hasItem
                            onClicked: page.controller.labelFish()
                        }

                        HaiButton {
                            objectName: "trashButton"
                            Layout.fillWidth: true
                            Layout.preferredHeight: 60
                            text: "É Lixo"
                            textSize: theme.title
                            kind: "secondary"
                            enabled: page.controller && page.controller.hasItem
                            onClicked: page.controller.labelTrash()
                        }
                    }

                    Label {
                        objectName: "trainHint"
                        Layout.fillWidth: true
                        text: page.controller ? page.controller.trainHint : ""
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.Wrap
                        font.pixelSize: theme.tiny
                        color: theme.muted
                    }

                    Label {
                        objectName: "status"
                        Layout.fillWidth: true
                        text: page.controller ? page.controller.status : ""
                        visible: text !== ""
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.Wrap
                        font.pixelSize: theme.small
                        color: page.controller && page.controller.error ? theme.errorFg : theme.muted
                    }
                }
            }

            Item {
                id: resultsPage
                anchors.fill: parent
                visible: page.controller && page.controller.phase === "results"

                ColumnLayout {
                    anchors.fill: parent
                    spacing: 10

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 60
                        radius: 8
                        color: theme.card
                        border.width: 1
                        border.color: theme.divider

                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 16
                            anchors.rightMargin: 10
                            spacing: 10

                            Label {
                                text: "Acerto"
                                font.pixelSize: theme.small
                                color: theme.muted
                            }

                            Label {
                                objectName: "accuracy"
                                text: page.controller ? page.controller.accuracyText : ""
                                font.pixelSize: 22
                                font.weight: Font.DemiBold
                                color: theme.text
                                elide: Text.ElideRight
                                Layout.fillWidth: true
                            }

                            Rectangle {
                                width: correctPill.implicitWidth + 20
                                height: 32
                                radius: 6
                                color: theme.aiBubble

                                Label {
                                    id: correctPill
                                    anchors.centerIn: parent
                                    text: "Acertos " + (page.controller ? page.controller.correctCount : 0)
                                    font.pixelSize: theme.small
                                    font.weight: Font.DemiBold
                                    color: theme.green
                                }
                            }

                            Rectangle {
                                width: wrongPill.implicitWidth + 20
                                height: 32
                                radius: 6
                                color: theme.aiBubble

                                Label {
                                    id: wrongPill
                                    anchors.centerIn: parent
                                    text: "Erros " + (page.controller ? page.controller.wrongCount : 0)
                                    font.pixelSize: theme.small
                                    font.weight: Font.DemiBold
                                    color: theme.red
                                }
                            }

                            HaiButton {
                                objectName: "moreButton"
                                text: "Testar de novo"
                                kind: "secondary"
                                textSize: theme.small
                                onClicked: page.controller.classifyMore()
                            }

                            HaiButton {
                                objectName: "resetButton"
                                text: "Recomeçar"
                                kind: "secondary"
                                textSize: theme.small
                                onClicked: resetDialog.open()
                            }
                        }
                    }

                    Label {
                        objectName: "insight"
                        Layout.fillWidth: true
                        text: page.controller ? page.controller.insightText : ""
                        wrapMode: Text.Wrap
                        font.pixelSize: theme.small
                        color: theme.text
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        radius: 8
                        color: theme.card
                        border.width: 1
                        border.color: theme.divider

                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 10
                            spacing: 6

                            Label {
                                text: "Itens novos: veja o que o modelo respondeu"
                                font.pixelSize: theme.tiny
                                color: theme.muted
                            }

                            GridView {
                                id: resultGrid
                                objectName: "resultGrid"
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                cellWidth: width / 4
                                cellHeight: height / 4
                                boundsBehavior: Flickable.StopAtBounds
                                model: page.controller ? page.controller.results : null

                                delegate: Rectangle {
                                    id: cell
                                    required property int index
                                    required property string kind
                                    required property string bodyColor
                                    required property string accentColor
                                    required property real itemScale
                                    required property bool fin
                                    required property bool tail
                                    required property bool eye
                                    required property bool stripes
                                    required property string predicted
                                    required property string confidenceText
                                    required property bool correct
                                    required property string badge

                                    objectName: "resultCard" + index
                                    width: resultGrid.cellWidth - 8
                                    height: resultGrid.cellHeight - 8
                                    x: 4
                                    y: 4
                                    radius: 8
                                    color: theme.card
                                    border.width: 1
                                    border.color: cell.correct ? theme.green : theme.red

                                    RowLayout {
                                        anchors.fill: parent
                                        anchors.margins: 6
                                        spacing: 6

                                        OceanCanvas {
                                            Layout.preferredWidth: 58
                                            Layout.preferredHeight: 54
                                            item: ({
                                                kind: cell.kind,
                                                color: cell.bodyColor,
                                                accent: cell.accentColor,
                                                scale: cell.itemScale,
                                                fin: cell.fin,
                                                tail: cell.tail,
                                                eye: cell.eye,
                                                stripes: cell.stripes
                                            })
                                        }

                                        ColumnLayout {
                                            Layout.fillWidth: true
                                            Layout.fillHeight: true
                                            spacing: 2

                                            Label {
                                                Layout.fillWidth: true
                                                text: cell.predicted + " · " + cell.confidenceText
                                                font.pixelSize: theme.small
                                                font.weight: Font.DemiBold
                                                color: theme.text
                                                elide: Text.ElideRight
                                            }
                                            Label {
                                                Layout.fillWidth: true
                                                text: cell.badge
                                                font.pixelSize: theme.tiny
                                                color: cell.correct ? theme.green : theme.red
                                                elide: Text.ElideRight
                                            }
                                            Item {
                                                Layout.fillHeight: true
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    ConfirmDialog {
        id: resetDialog
        objectName: "resetDialog"
        title: "Recomeçar?"
        message: "Todos os exemplos e os resultados serão apagados para você testar outra estratégia."
        confirmLabel: "Recomeçar"
        cancelLabel: "Cancelar"
        onConfirmed: page.controller.reset()
    }
}
