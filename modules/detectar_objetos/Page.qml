import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Hai

Item {
    id: page
    objectName: "detectorPage"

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
            spacing: 16

            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                radius: 16
                color: theme.card
                border.width: 1
                border.color: theme.divider
                clip: true

                Label {
                    anchors.centerIn: parent
                    visible: !photo.visible
                    width: parent.width - 60
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.Wrap
                    text: page.controller && page.controller.previewFailed
                          ? "Sem prévia ao vivo. Toque em Detectar objetos."
                          : "Ligando a câmera…"
                    font.pixelSize: theme.body
                    color: theme.hint
                }

                Image {
                    id: photo
                    objectName: "photo"
                    anchors.fill: parent
                    anchors.margins: 10
                    visible: source != ""
                    source: page.controller ? page.controller.photo : ""
                    fillMode: Image.PreserveAspectFit
                    sourceSize.width: 640
                    cache: false
                }
            }

            ColumnLayout {
                Layout.preferredWidth: page.width * 0.30
                Layout.fillWidth: false
                Layout.fillHeight: true
                spacing: 10

                HaiButton {
                    objectName: "detectButton"
                    Layout.fillWidth: true
                    text: page.controller && page.controller.busy && !page.controller.realtime
                          ? "Detectando…" : "📷 Detectar objetos"
                    enabled: page.controller && !page.controller.busy
                    onClicked: page.controller.detectOnce()
                }

                HaiButton {
                    objectName: "realtimeButton"
                    Layout.fillWidth: true
                    text: page.controller && page.controller.realtime
                          ? "⏹ Parar" : "▶ Modo ao vivo"
                    kind: page.controller && page.controller.realtime ? "success" : "secondary"
                    onClicked: page.controller.toggleRealtime()
                }

                Rectangle {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    radius: 16
                    color: theme.blockBg
                    border.width: 1
                    border.color: theme.divider

                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 8

                        Label {
                            Layout.fillWidth: true
                            text: "Objetos encontrados"
                            font.pixelSize: theme.small
                            font.bold: true
                            color: theme.text
                        }

                        Label {
                            objectName: "totalCount"
                            Layout.fillWidth: true
                            text: page.controller
                                ? page.controller.totalCount + (page.controller.totalCount === 1
                                    ? " objeto" : " objetos") : ""
                            font.pixelSize: theme.title
                            font.bold: true
                            color: theme.text
                        }

                        ListView {
                            objectName: "detectionsList"
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            clip: true
                            spacing: 6
                            boundsBehavior: Flickable.StopAtBounds
                            model: page.controller ? page.controller.detections : null

                            delegate: Item {
                                id: entry
                                required property string label
                                required property int count
                                required property real confidence
                                required property string color
                                width: ListView.view.width
                                height: 44

                                Rectangle {
                                    anchors.fill: parent
                                    radius: 10
                                    color: theme.card
                                }

                                RowLayout {
                                    anchors.fill: parent
                                    anchors.leftMargin: 10
                                    anchors.rightMargin: 10
                                    spacing: 10

                                    Rectangle {
                                        width: 18
                                        height: 18
                                        radius: 4
                                        color: entry.color
                                    }

                                    Label {
                                        Layout.fillWidth: true
                                        text: count > 1 ? label + " × " + count : label
                                        elide: Text.ElideRight
                                        font.pixelSize: theme.body
                                        color: theme.text
                                    }

                                    Label {
                                        text: Math.round(confidence * 100) + "%"
                                        font.pixelSize: theme.body
                                        font.bold: true
                                        color: theme.muted
                                    }
                                }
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
        }
    }
}
