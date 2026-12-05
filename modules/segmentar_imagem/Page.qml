import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Hai

Item {
    id: page
    objectName: "segmenterPage"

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

            ColumnLayout {
                Layout.preferredWidth: 340
                Layout.fillWidth: false
                Layout.fillHeight: true
                spacing: 10

                HaiButton {
                    objectName: "captureButton"
                    Layout.fillWidth: true
                    text: page.controller && page.controller.busy ? "Segmentando…"
                        : page.controller && page.controller.preparing ? "Preparando câmera…"
                        : "Tirar foto e segmentar"
                    enabled: page.controller && !page.controller.busy && !page.controller.hasPhoto && !page.controller.preparing
                    onClicked: page.controller.captureAndSegment()
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8

                    HaiButton {
                        objectName: "overlayModeButton"
                        Layout.fillWidth: true
                        text: "Sobreposta"
                        textSize: theme.small
                        kind: page.controller && page.controller.viewMode === "overlay" ? "primary" : "secondary"
                        enabled: page.controller && page.controller.hasPhoto && !page.controller.busy
                        onClicked: page.controller.setViewMode("overlay")
                    }
                    HaiButton {
                        objectName: "maskModeButton"
                        Layout.fillWidth: true
                        text: "Máscara"
                        textSize: theme.small
                        kind: page.controller && page.controller.viewMode === "mask" ? "primary" : "secondary"
                        enabled: page.controller && page.controller.hasPhoto && !page.controller.busy
                        onClicked: page.controller.setViewMode("mask")
                    }
                    HaiButton {
                        objectName: "originalModeButton"
                        Layout.fillWidth: true
                        text: "Original"
                        textSize: theme.small
                        kind: page.controller && page.controller.viewMode === "original" ? "primary" : "secondary"
                        enabled: page.controller && page.controller.hasPhoto && !page.controller.busy
                        onClicked: page.controller.setViewMode("original")
                    }
                }

                HaiButton {
                    objectName: "newPhotoButton"
                    Layout.fillWidth: true
                    text: "Nova foto"
                    kind: "secondary"
                    enabled: page.controller && page.controller.hasPhoto && !page.controller.busy
                    onClicked: page.controller.newPhoto()
                }

                Label {
                    text: "Regiões encontradas"
                    font.pixelSize: theme.small
                    font.bold: true
                    color: theme.text
                    visible: page.controller && page.controller.hasPhoto
                }

                ListView {
                    objectName: "regionList"
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    spacing: 6
                    boundsBehavior: Flickable.StopAtBounds
                    model: page.controller ? page.controller.regions : null

                    delegate: Item {
                        id: entry
                        required property int index
                        required property string label
                        required property string color
                        required property real area
                        objectName: "region" + index
                        width: ListView.view.width
                        height: 40

                        Rectangle {
                            anchors.fill: parent
                            radius: 10
                            color: theme.card
                            border.width: 1
                            border.color: theme.divider
                        }

                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 10
                            anchors.rightMargin: 10
                            spacing: 8

                            Rectangle {
                                width: 16
                                height: 16
                                radius: 8
                                color: entry.color
                            }
                            Label {
                                Layout.fillWidth: true
                                text: entry.label
                                elide: Text.ElideRight
                                font.pixelSize: theme.small
                                color: theme.text
                            }
                            Label {
                                text: Math.round(entry.area) + "%"
                                font.pixelSize: theme.small
                                font.bold: true
                                color: theme.muted
                            }
                        }
                    }
                }

                Label {
                    Layout.fillWidth: true
                    text: page.controller && page.controller.hasPhoto ? "" : "As regiões aparecem depois da foto."
                    wrapMode: Text.Wrap
                    font.pixelSize: theme.small
                    color: theme.hint
                    visible: text != ""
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

            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                radius: 12
                color: theme.card
                clip: true

                Label {
                    anchors.centerIn: parent
                    width: parent.width - 40
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.Wrap
                    visible: !preview.visible
                    text: page.controller && page.controller.hasPhoto ? "" : "Ligando a câmera…"
                    font.pixelSize: theme.body
                    color: theme.hint
                }

                Image {
                    id: preview
                    objectName: "preview"
                    anchors.fill: parent
                    anchors.margins: 8
                    visible: source != ""
                    source: page.controller ? page.controller.photo : ""
                    fillMode: Image.PreserveAspectFit
                    sourceSize.width: 640
                    cache: false

                    MouseArea {
                        objectName: "photoTap"
                        anchors.fill: parent
                        enabled: page.controller && page.controller.hasPhoto && !page.controller.busy
                        onClicked: function(mouse) {
                            var offsetX = (preview.width - preview.paintedWidth) / 2
                            var offsetY = (preview.height - preview.paintedHeight) / 2
                            if (mouse.x < offsetX || mouse.y < offsetY)
                                return
                            if (mouse.x > offsetX + preview.paintedWidth)
                                return
                            if (mouse.y > offsetY + preview.paintedHeight)
                                return
                            var nx = (mouse.x - offsetX) / preview.paintedWidth
                            var ny = (mouse.y - offsetY) / preview.paintedHeight
                            page.controller.segmentAt(Math.max(0, Math.min(1, nx)), Math.max(0, Math.min(1, ny)))
                        }
                    }
                }
            }
        }
    }
}
