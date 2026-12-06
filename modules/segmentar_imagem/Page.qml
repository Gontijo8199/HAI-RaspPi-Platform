import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Hai

Item {
    id: page
    objectName: "segmenterPage"

    property var controller

    readonly property var modeIds: ["overlay", "mask", "original"]
    readonly property int modeIndex: page.controller
                                     ? Math.max(0, page.modeIds.indexOf(page.controller.viewMode))
                                     : 0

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
                radius: 8
                color: theme.card
                border.width: 1
                border.color: theme.divider
                clip: true

                Label {
                    anchors.centerIn: parent
                    width: parent.width - 60
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.Wrap
                    visible: !preview.visible && !(page.controller && page.controller.hasPhoto)
                    text: page.controller && page.controller.preparing
                          ? "Preparando a câmera…"
                          : "Aponte a câmera e toque em Tirar foto."
                    font.pixelSize: theme.body
                    color: theme.hint
                }

                Image {
                    id: preview
                    objectName: "preview"
                    anchors.fill: parent
                    anchors.margins: 10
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
                            page.controller.segmentAt(Math.max(0, Math.min(1, nx)),
                                                      Math.max(0, Math.min(1, ny)))
                        }
                    }
                }
            }

            ColumnLayout {
                Layout.preferredWidth: page.width * 0.30
                Layout.fillWidth: false
                Layout.fillHeight: true
                spacing: 10

                HaiButton {
                    objectName: page.controller && page.controller.hasPhoto
                                ? "newPhotoButton" : "captureButton"
                    Layout.fillWidth: true
                    text: page.controller && page.controller.busy ? "Segmentando…"
                        : page.controller && page.controller.preparing ? "Preparando…"
                        : page.controller && page.controller.hasPhoto
                          ? "Nova foto" : "Tirar foto"
                    enabled: page.controller && !page.controller.busy && !page.controller.preparing
                    onClicked: page.controller && page.controller.hasPhoto
                               ? page.controller.newPhoto() : page.controller.captureAndSegment()
                }

                HaiSegmented {
                    objectName: "viewModeSegmented"
                    Layout.fillWidth: true
                    visible: page.controller && page.controller.hasPhoto
                    enabled: page.controller && !page.controller.busy
                    options: ["Sobreposição", "Máscara", "Original"]
                    currentIndex: page.modeIndex
                    onSelected: function(index) {
                        page.controller.setViewMode(page.modeIds[index])
                    }
                }

                Label {
                    Layout.fillWidth: true
                    text: "Regiões"
                    font.pixelSize: theme.small
                    font.bold: true
                    color: theme.muted
                    visible: page.controller && page.controller.hasPhoto
                }

                ListView {
                    objectName: "regionList"
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    visible: page.controller && page.controller.hasPhoto
                    clip: true
                    spacing: 4
                    boundsBehavior: Flickable.StopAtBounds
                    model: page.controller ? page.controller.regions : null

                    delegate: Rectangle {
                        id: entry
                        required property int index
                        required property string label
                        required property string color
                        required property real area
                        objectName: "region" + index
                        width: ListView.view.width
                        height: 40
                        radius: 6
                        color: theme.blockBg

                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 10
                            anchors.rightMargin: 12
                            spacing: 10

                            Rectangle {
                                width: 10
                                height: 10
                                radius: 5
                                color: entry.color
                            }
                            Label {
                                Layout.fillWidth: true
                                text: entry.label
                                elide: Text.ElideRight
                                font.pixelSize: theme.body
                                color: theme.text
                            }
                            Label {
                                text: Math.round(entry.area) + "%"
                                font.pixelSize: theme.small
                                color: theme.muted
                            }
                        }
                    }
                }

                Label {
                    Layout.fillWidth: true
                    text: "Toque em um objeto para destacar só ele."
                    wrapMode: Text.Wrap
                    font.pixelSize: theme.small
                    color: theme.hint
                    visible: page.controller && page.controller.hasPhoto
                }

                Item {
                    Layout.fillHeight: true
                    visible: !(page.controller && page.controller.hasPhoto)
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
        }
    }
}
