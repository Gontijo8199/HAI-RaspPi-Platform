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
        gradient: Gradient {
            GradientStop { position: 0.0; color: "#E0F2FE" }
            GradientStop { position: 1.0; color: "#BAE6FD" }
        }
    }

    Item {
        anchors.fill: parent

        Repeater {
            model: [
                { x: 0.06, y: 0.18, size: 16, alpha: 0.30 },
                { x: 0.12, y: 0.62, size: 10, alpha: 0.24 },
                { x: 0.22, y: 0.34, size: 22, alpha: 0.18 },
                { x: 0.34, y: 0.78, size: 13, alpha: 0.26 },
                { x: 0.46, y: 0.12, size: 9, alpha: 0.30 },
                { x: 0.58, y: 0.68, size: 18, alpha: 0.20 },
                { x: 0.70, y: 0.24, size: 12, alpha: 0.26 },
                { x: 0.82, y: 0.54, size: 24, alpha: 0.16 },
                { x: 0.91, y: 0.16, size: 11, alpha: 0.28 },
                { x: 0.94, y: 0.80, size: 15, alpha: 0.22 }
            ]

            Rectangle {
                x: parent.width * modelData.x
                y: parent.height * modelData.y
                width: modelData.size
                height: width
                radius: width / 2
                color: "#ffffff"
                opacity: modelData.alpha
            }
        }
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
                width: fishPill.implicitWidth + 20
                height: 38
                radius: 19
                color: theme.card
                border.width: 1
                border.color: theme.border

                Row {
                    id: fishPill
                    anchors.centerIn: parent
                    spacing: 6

                    Label {
                        text: "🐟"
                        font.pixelSize: theme.body
                    }
                    Label {
                        text: page.controller ? page.controller.fishCount : 0
                        font.pixelSize: theme.body
                        font.bold: true
                        color: theme.text
                    }
                }
            }

            Rectangle {
                width: trashPill.implicitWidth + 20
                height: 38
                radius: 19
                color: theme.card
                border.width: 1
                border.color: theme.border

                Row {
                    id: trashPill
                    anchors.centerIn: parent
                    spacing: 6

                    Label {
                        text: "🗑️"
                        font.pixelSize: theme.body
                    }
                    Label {
                        text: page.controller ? page.controller.trashCount : 0
                        font.pixelSize: theme.body
                        font.bold: true
                        color: theme.text
                    }
                }
            }

            HaiButton {
                objectName: "trainButton"
                height: 44
                text: "🤖 Treinar IA"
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

                Rectangle {
                    id: machine
                    anchors.horizontalCenter: parent.horizontalCenter
                    anchors.verticalCenter: parent.verticalCenter
                    width: Math.min(parent.width, 840)
                    height: parent.height
                    radius: 28
                    color: "#0E7490"
                    border.width: 4
                    border.color: "#155E75"

                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 16
                        spacing: 10

                        Label {
                            Layout.fillWidth: true
                            text: "Olhe bem o objeto e ensine a IA"
                            horizontalAlignment: Text.AlignHCenter
                            font.pixelSize: theme.small
                            font.bold: true
                            color: "#E0F2FE"
                            elide: Text.ElideRight
                        }

                        Rectangle {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            radius: 20
                            color: "#BAE6FD"
                            border.width: 3
                            border.color: "#67E8F9"

                            Rectangle {
                                anchors.fill: parent
                                anchors.margins: 4
                                radius: 16
                                color: "transparent"
                                border.width: 2
                                border.color: "#FFFFFF"
                                opacity: 0.45
                            }

                            OceanCanvas {
                                objectName: "oceanCanvas"
                                anchors.fill: parent
                                anchors.margins: 18
                                item: page.controller ? page.controller.currentItem : ({})
                            }

                            Label {
                                anchors.centerIn: parent
                                width: parent.width - 48
                                visible: page.controller && !page.controller.hasItem
                                text: "Você rotulou todas as figuras!\nToque em 🤖 Treinar IA."
                                horizontalAlignment: Text.AlignHCenter
                                wrapMode: Text.Wrap
                                font.pixelSize: theme.body
                                font.bold: true
                                color: theme.muted
                            }
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 8
                            visible: page.controller && page.controller.queue.length > 0

                            Label {
                                text: "Próximos"
                                font.pixelSize: theme.tiny
                                color: "#CFFAFE"
                            }

                            Repeater {
                                model: page.controller ? page.controller.queue : []

                                Rectangle {
                                    Layout.preferredWidth: 54
                                    Layout.preferredHeight: 54
                                    radius: 12
                                    color: "#E0F2FE"
                                    opacity: 0.85

                                    OceanCanvas {
                                        anchors.fill: parent
                                        anchors.margins: 4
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
                            spacing: 14

                            HaiButton {
                                objectName: "fishButton"
                                Layout.fillWidth: true
                                Layout.preferredHeight: 78
                                text: "🐟 É Peixe"
                                textSize: theme.title
                                kind: "success"
                                enabled: page.controller && page.controller.hasItem
                                onClicked: page.controller.labelFish()
                            }

                            HaiButton {
                                objectName: "trashButton"
                                Layout.fillWidth: true
                                Layout.preferredHeight: 78
                                text: "🗑️ É Lixo"
                                textSize: theme.title
                                kind: "danger"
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
                            color: "#CFFAFE"
                        }

                        Label {
                            objectName: "status"
                            Layout.fillWidth: true
                            text: page.controller ? page.controller.status : ""
                            visible: text !== ""
                            horizontalAlignment: Text.AlignHCenter
                            wrapMode: Text.Wrap
                            font.pixelSize: theme.small
                            color: page.controller && page.controller.error ? "#FECACA" : "#E0F2FE"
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

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 62
                        radius: 18
                        color: "#0E7490"

                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 18
                            anchors.rightMargin: 12
                            spacing: 12

                            Label {
                                text: "🤖"
                                font.pixelSize: 30
                            }

                            Label {
                                objectName: "accuracy"
                                text: page.controller ? page.controller.accuracyText : ""
                                font.pixelSize: 26
                                font.bold: true
                                color: "#FFFFFF"
                                elide: Text.ElideRight
                                Layout.fillWidth: true
                            }

                            Rectangle {
                                width: correctPill.implicitWidth + 18
                                height: 36
                                radius: 18
                                color: "#DCFCE7"

                                Row {
                                    id: correctPill
                                    anchors.centerIn: parent
                                    spacing: 5

                                    Label {
                                        text: "✓"
                                        font.pixelSize: theme.small
                                        font.bold: true
                                        color: theme.green
                                    }
                                    Label {
                                        text: page.controller ? page.controller.correctCount : 0
                                        font.pixelSize: theme.small
                                        font.bold: true
                                        color: theme.green
                                    }
                                }
                            }

                            Rectangle {
                                width: wrongPill.implicitWidth + 18
                                height: 36
                                radius: 18
                                color: "#FEE2E2"

                                Row {
                                    id: wrongPill
                                    anchors.centerIn: parent
                                    spacing: 5

                                    Label {
                                        text: "✕"
                                        font.pixelSize: theme.small
                                        font.bold: true
                                        color: theme.red
                                    }
                                    Label {
                                        text: page.controller ? page.controller.wrongCount : 0
                                        font.pixelSize: theme.small
                                        font.bold: true
                                        color: theme.red
                                    }
                                }
                            }

                            HaiButton {
                                objectName: "moreButton"
                                text: "Ensinar mais"
                                kind: "secondary"
                                textSize: theme.small
                                onClicked: page.controller.classifyMore()
                            }

                            HaiButton {
                                objectName: "resetButton"
                                text: "Recomeçar"
                                kind: "danger"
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
                        radius: 18
                        color: theme.card
                        border.width: 1
                        border.color: theme.border

                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 8
                            spacing: 6

                            Label {
                                text: "Itens novos do oceano: veja o que a IA respondeu"
                                font.pixelSize: theme.tiny
                                font.bold: true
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
                                    radius: 12
                                    color: cell.correct ? "#F0FDF4" : "#FEF2F2"
                                    border.width: 2
                                    border.color: cell.correct ? theme.green : theme.red

                                    RowLayout {
                                        anchors.fill: parent
                                        anchors.margins: 6
                                        spacing: 6

                                        OceanCanvas {
                                            Layout.preferredWidth: 62
                                            Layout.preferredHeight: 58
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
                                            spacing: 1

                                            Label {
                                                Layout.fillWidth: true
                                                text: cell.predicted + " · " + cell.confidenceText
                                                font.pixelSize: theme.small
                                                font.bold: true
                                                color: theme.text
                                                elide: Text.ElideRight
                                            }
                                            Label {
                                                Layout.fillWidth: true
                                                text: cell.badge
                                                font.pixelSize: theme.tiny
                                                font.bold: true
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
