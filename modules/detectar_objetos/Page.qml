import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Hai

Item {
    id: page
    objectName: "detectorPage"

    property var controller

    function thresholdKind(value) {
        return page.controller && Math.abs(page.controller.threshold - value) < 0.01
            ? "primary" : "secondary"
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
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 16

            ColumnLayout {
                Layout.preferredWidth: 340
                Layout.fillWidth: false
                Layout.fillHeight: true
                spacing: 10

                Label {
                    Layout.fillWidth: true
                    text: "Aponte a câmera para os objetos da sala."
                    wrapMode: Text.Wrap
                    font.pixelSize: theme.small
                    color: theme.muted
                }

                HaiButton {
                    objectName: "detectButton"
                    Layout.fillWidth: true
                    text: page.controller && page.controller.busy && !page.controller.realtime
                        ? "Detectando…" : "Detectar agora"
                    enabled: page.controller && !page.controller.busy
                    onClicked: page.controller.detectOnce()
                }

                HaiButton {
                    objectName: "realtimeButton"
                    Layout.fillWidth: true
                    text: page.controller && page.controller.realtime
                        ? "Tempo real: ligado" : "Tempo real: desligado"
                    kind: page.controller && page.controller.realtime ? "success" : "secondary"
                    onClicked: page.controller.toggleRealtime()
                }

                Label {
                    text: "Confiança mínima"
                    font.pixelSize: theme.small
                    font.bold: true
                    color: theme.text
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8
                    HaiButton {
                        objectName: "threshold30"
                        Layout.fillWidth: true
                        text: "30%"
                        kind: page.thresholdKind(0.3)
                        enabled: page.controller
                            && !(page.controller.busy && !page.controller.realtime)
                        onClicked: page.controller.setThreshold(0.3)
                    }
                    HaiButton {
                        objectName: "threshold50"
                        Layout.fillWidth: true
                        text: "50%"
                        kind: page.thresholdKind(0.5)
                        enabled: page.controller
                            && !(page.controller.busy && !page.controller.realtime)
                        onClicked: page.controller.setThreshold(0.5)
                    }
                    HaiButton {
                        objectName: "threshold70"
                        Layout.fillWidth: true
                        text: "70%"
                        kind: page.thresholdKind(0.7)
                        enabled: page.controller
                            && !(page.controller.busy && !page.controller.realtime)
                        onClicked: page.controller.setThreshold(0.7)
                    }
                }

                Label {
                    Layout.fillWidth: true
                    text: "Menor = encontra mais; maior = só mais certos"
                    wrapMode: Text.Wrap
                    font.pixelSize: theme.small
                    color: theme.muted
                }

                Label {
                    objectName: "totalCount"
                    Layout.fillWidth: true
                    text: page.controller
                        ? page.controller.totalCount + (page.controller.totalCount === 1
                            ? " objeto" : " objetos") : ""
                    font.pixelSize: theme.body
                    font.bold: true
                    color: theme.text
                }

                ListView {
                    objectName: "detectionsList"
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    spacing: 8
                    boundsBehavior: Flickable.StopAtBounds
                    model: page.controller ? page.controller.detections : null
                    ScrollIndicator.vertical: ScrollIndicator {}

                    delegate: Item {
                        id: entry
                        required property string label
                        required property int count
                        required property real confidence
                        required property string color
                        width: ListView.view.width
                        height: 52

                        Rectangle {
                            anchors.fill: parent
                            radius: 10
                            color: theme.card
                            border.width: 1
                            border.color: theme.divider
                        }

                        RowLayout {
                            anchors.fill: parent
                            anchors.margins: 8
                            spacing: 10
                            Rectangle {
                                width: 20
                                height: 20
                                radius: 4
                                color: entry.color
                            }
                            Label {
                                Layout.fillWidth: true
                                text: label + " × " + count
                                elide: Text.ElideRight
                                font.pixelSize: theme.small
                                color: theme.text
                            }
                            Label {
                                text: Math.round(confidence * 100) + "%"
                                font.pixelSize: theme.small
                                font.bold: true
                                color: theme.muted
                            }
                        }
                    }
                }

                Label {
                    objectName: "status"
                    Layout.fillWidth: true
                    Layout.minimumHeight: 44
                    text: page.controller ? page.controller.status : ""
                    wrapMode: Text.Wrap
                    maximumLineCount: 3
                    elide: Text.ElideRight
                    font.pixelSize: theme.small
                    color: page.controller && page.controller.error ? theme.errorFg : theme.muted
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                radius: 12
                color: theme.card
                clip: true

                Label {
                    anchors.centerIn: parent
                    visible: !photo.visible
                    width: parent.width - 40
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.Wrap
                    text: page.controller && page.controller.previewFailed
                        ? "Sem prévia ao vivo. Toque em Detectar agora." : "Ligando a câmera…"
                    font.pixelSize: theme.body
                    color: theme.hint
                }

                Image {
                    id: photo
                    objectName: "photo"
                    anchors.fill: parent
                    anchors.margins: 8
                    visible: source != ""
                    source: page.controller ? page.controller.photo : ""
                    fillMode: Image.PreserveAspectFit
                    sourceSize.width: 640
                    cache: false
                }
            }
        }
    }
}
