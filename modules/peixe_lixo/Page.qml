import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Hai

Item {
    id: page
    objectName: "fishTrashPage"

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

        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true

            Item {
                id: labelPage
                anchors.fill: parent
                visible: !page.controller || page.controller.phase !== "results"

                RowLayout {
                    anchors.fill: parent
                    spacing: 16

                    ColumnLayout {
                        Layout.preferredWidth: 330
                        Layout.fillWidth: false
                        Layout.fillHeight: true
                        spacing: 12

                        Label {
                            objectName: "counter"
                            Layout.fillWidth: true
                            text: page.controller ? page.controller.counterText : ""
                            font.pixelSize: theme.body
                            font.bold: true
                            color: theme.text
                            wrapMode: Text.Wrap
                        }
                        Label {
                            Layout.fillWidth: true
                            text: "Olhe a figura e ensine a IA: é peixe ou lixo?"
                            font.pixelSize: theme.small
                            color: theme.muted
                            wrapMode: Text.Wrap
                        }
                        HaiButton {
                            objectName: "fishButton"
                            Layout.fillWidth: true
                            Layout.preferredHeight: 70
                            text: "Peixe"
                            textSize: theme.title
                            kind: "success"
                            enabled: page.controller && page.controller.hasItem
                            onClicked: page.controller.labelFish()
                        }
                        HaiButton {
                            objectName: "trashButton"
                            Layout.fillWidth: true
                            Layout.preferredHeight: 70
                            text: "Lixo"
                            textSize: theme.title
                            kind: "danger"
                            enabled: page.controller && page.controller.hasItem
                            onClicked: page.controller.labelTrash()
                        }
                        Label {
                            objectName: "trainHint"
                            Layout.fillWidth: true
                            text: page.controller ? page.controller.trainHint : ""
                            font.pixelSize: theme.small
                            color: theme.muted
                            wrapMode: Text.Wrap
                        }
                        HaiButton {
                            objectName: "trainButton"
                            Layout.fillWidth: true
                            Layout.preferredHeight: 60
                            text: "Treinar IA"
                            textSize: theme.title
                            enabled: page.controller && page.controller.canTrain
                            onClicked: page.controller.train()
                        }
                        Label {
                            objectName: "status"
                            Layout.fillWidth: true
                            text: page.controller ? page.controller.status : ""
                            visible: text !== ""
                            font.pixelSize: theme.small
                            color: page.controller && page.controller.error ? theme.errorFg : theme.muted
                            wrapMode: Text.Wrap
                        }
                        Item {
                            Layout.fillHeight: true
                        }
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        radius: 18
                        color: theme.infoBg
                        border.width: 1
                        border.color: theme.divider

                        OceanCanvas {
                            objectName: "oceanCanvas"
                            anchors.fill: parent
                            anchors.margins: 14
                            item: page.controller ? page.controller.currentItem : ({})
                        }
                        Label {
                            anchors.centerIn: parent
                            visible: page.controller && !page.controller.hasItem
                            text: "Você rotulou todas as figuras!\nToque em Treinar IA."
                            horizontalAlignment: Text.AlignHCenter
                            font.pixelSize: theme.body
                            font.bold: true
                            color: theme.muted
                        }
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

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 12

                        Label {
                            objectName: "accuracy"
                            text: page.controller ? page.controller.accuracyText : ""
                            font.pixelSize: 30
                            font.bold: true
                            color: theme.text
                        }
                        Item {
                            Layout.fillWidth: true
                        }
                        HaiButton {
                            objectName: "moreButton"
                            text: "Classificar mais"
                            kind: "secondary"
                            onClicked: page.controller.classifyMore()
                        }
                        HaiButton {
                            objectName: "resetButton"
                            text: "Recomeçar"
                            kind: "danger"
                            onClicked: resetDialog.open()
                        }
                    }

                    Label {
                        objectName: "insight"
                        Layout.fillWidth: true
                        text: page.controller ? page.controller.insightText : ""
                        font.pixelSize: theme.body
                        color: theme.muted
                        wrapMode: Text.Wrap
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        radius: 14
                        color: theme.card
                        border.width: 1
                        border.color: theme.divider

                        GridView {
                            id: resultGrid
                            objectName: "resultGrid"
                            anchors.fill: parent
                            anchors.margins: 8
                            cellWidth: width / 6
                            cellHeight: height / 2
                            boundsBehavior: Flickable.StopAtBounds
                            model: page.controller ? page.controller.results : null

                            delegate: Rectangle {
                                id: cell
                                required property int index
                                required property string kind
                                required property string bodyColor
                                required property string accentColor
                                required property real itemScale
                                required property string predicted
                                required property string confidenceText
                                required property bool correct
                                required property string badge

                                objectName: "resultCard" + index
                                width: resultGrid.cellWidth - 8
                                height: resultGrid.cellHeight - 8
                                x: 4
                                y: 4
                                radius: 12
                                color: theme.blockBg
                                border.width: 2
                                border.color: cell.correct ? theme.green : theme.errorFg

                                ColumnLayout {
                                    anchors.fill: parent
                                    anchors.margins: 6
                                    spacing: 0

                                    OceanCanvas {
                                        Layout.fillWidth: true
                                        Layout.fillHeight: true
                                        item: ({
                                            kind: cell.kind,
                                            color: cell.bodyColor,
                                            accent: cell.accentColor,
                                            scale: cell.itemScale
                                        })
                                    }
                                    Label {
                                        Layout.fillWidth: true
                                        text: cell.predicted + " · " + cell.confidenceText
                                        font.pixelSize: theme.small
                                        font.bold: true
                                        horizontalAlignment: Text.AlignHCenter
                                        color: theme.text
                                        elide: Text.ElideRight
                                    }
                                    Label {
                                        Layout.fillWidth: true
                                        text: cell.badge
                                        font.pixelSize: theme.small
                                        horizontalAlignment: Text.AlignHCenter
                                        color: cell.correct ? theme.green : theme.errorFg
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
