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
                radius: 8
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
                          ? "Sem prévia ao vivo. Toque em Detectar."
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
                          ? "Detectando…" : "Detectar"
                    enabled: page.controller && !page.controller.busy
                    onClicked: page.controller.detectOnce()
                }

                AbstractButton {
                    objectName: "realtimeButton"
                    Layout.fillWidth: true
                    implicitHeight: theme.touchMin
                    leftPadding: 12
                    rightPadding: 10
                    focusPolicy: Qt.TabFocus
                    Accessible.name: "Detecção ao vivo"
                    Accessible.role: Accessible.CheckBox
                    Accessible.checked: page.controller && page.controller.realtime
                    onClicked: page.controller.toggleRealtime()

                    background: Rectangle {
                        radius: 6
                        color: "transparent"
                        border.width: 1
                        border.color: theme.divider
                    }

                    contentItem: RowLayout {
                        spacing: 8

                        Label {
                            Layout.fillWidth: true
                            text: "Ao vivo"
                            font.pixelSize: theme.small
                            color: theme.text
                        }

                        Rectangle {
                            width: 34
                            height: 18
                            radius: 9
                            color: page.controller && page.controller.realtime
                                   ? theme.blue : theme.disabledBg

                            Rectangle {
                                width: 14
                                height: 14
                                radius: 7
                                y: 2
                                x: page.controller && page.controller.realtime
                                   ? parent.width - width - 2 : 2
                                color: theme.card
                            }
                        }
                    }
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
                        anchors.margins: 12
                        spacing: 4

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 8

                            Label {
                                Layout.fillWidth: true
                                text: "Objetos encontrados"
                                font.pixelSize: theme.small
                                font.bold: true
                                color: theme.muted
                            }

                            Label {
                                objectName: "totalCount"
                                text: page.controller
                                    ? page.controller.totalCount + (page.controller.totalCount === 1
                                        ? " objeto" : " objetos") : ""
                                font.pixelSize: theme.small
                                color: theme.hint
                            }
                        }

                        Rectangle {
                            Layout.fillWidth: true
                            height: 1
                            color: theme.divider
                        }

                        ListView {
                            objectName: "detectionsList"
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            clip: true
                            spacing: 0
                            boundsBehavior: Flickable.StopAtBounds
                            model: page.controller ? page.controller.detections : null

                            delegate: Item {
                                id: entry
                                required property string label
                                required property int count
                                required property real confidence
                                required property string color
                                width: ListView.view.width
                                height: 40

                                RowLayout {
                                    anchors.fill: parent
                                    anchors.leftMargin: 2
                                    anchors.rightMargin: 2
                                    spacing: 10

                                    Rectangle {
                                        width: 8
                                        height: 8
                                        radius: 2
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
                                        Layout.preferredWidth: 44
                                        horizontalAlignment: Text.AlignRight
                                        text: Math.round(confidence * 100) + "%"
                                        font.pixelSize: theme.small
                                        color: theme.muted
                                    }
                                }

                                Rectangle {
                                    anchors.left: parent.left
                                    anchors.right: parent.right
                                    anchors.bottom: parent.bottom
                                    height: 1
                                    color: theme.divider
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
