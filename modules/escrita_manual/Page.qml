import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Hai

Item {
    id: page
    objectName: "handwritingPage"

    property var controller

    readonly property bool hasPrediction: page.controller && page.controller.predictedDigit !== "" && !page.controller.error
    readonly property string cardMessage: {
        if (!page.controller)
            return ""
        if (page.controller.error)
            return page.controller.status
        if (!page.controller.hasInk)
            return "Desenhe um número de 0 a 9"
        if (page.controller.predictedDigit === "")
            return page.controller.status !== "" ? page.controller.status : "Solte o dedo para reconhecer."
        return ""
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
                Layout.preferredWidth: 400
                Layout.minimumWidth: 220
                Layout.fillWidth: false
                Layout.fillHeight: true
                spacing: 10

                Item {
                    id: boardHolder
                    objectName: "boardHolder"
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Layout.minimumHeight: 200
                    Layout.preferredHeight: 400

                    Rectangle {
                        id: board
                        objectName: "board"
                        width: Math.min(400, boardHolder.width, boardHolder.height)
                        height: width
                        anchors.centerIn: parent
                        radius: 12
                        color: theme.card
                        border.width: 2
                        border.color: theme.border
                        clip: true

                        Canvas {
                            id: canvas
                            objectName: "drawCanvas"
                            anchors.fill: parent
                            anchors.margins: 2
                            property var pixels: page.controller ? page.controller.pixels : []
                            property bool gridOn: page.controller ? page.controller.showGrid : false
                            onPixelsChanged: requestPaint()
                            onGridOnChanged: requestPaint()
                            onWidthChanged: requestPaint()
                            onHeightChanged: requestPaint()
                            onPaint: {
                                var ctx = getContext("2d")
                                var size = 28
                                var cell = Math.min(width, height) / size
                                var ox = (width - cell * size) / 2
                                var oy = (height - cell * size) / 2
                                ctx.clearRect(0, 0, width, height)
                                ctx.fillStyle = theme.card
                                ctx.fillRect(0, 0, width, height)
                                ctx.fillStyle = theme.text
                                for (var i = 0; i < pixels.length; i++) {
                                    var value = pixels[i]
                                    if (value > 0.01) {
                                        ctx.globalAlpha = value
                                        ctx.fillRect(ox + (i % size) * cell, oy + Math.floor(i / size) * cell, cell + 0.5, cell + 0.5)
                                    }
                                }
                                ctx.globalAlpha = 1
                                if (gridOn) {
                                    ctx.strokeStyle = theme.border
                                    ctx.lineWidth = 1
                                    ctx.beginPath()
                                    for (var g = 0; g <= size; g++) {
                                        ctx.moveTo(ox + g * cell, oy)
                                        ctx.lineTo(ox + g * cell, oy + size * cell)
                                        ctx.moveTo(ox, oy + g * cell)
                                        ctx.lineTo(ox + size * cell, oy + g * cell)
                                    }
                                    ctx.stroke()
                                }
                            }
                        }

                        MouseArea {
                            id: drawArea
                            objectName: "drawArea"
                            anchors.fill: parent
                            anchors.margins: 2
                            property real lastX: 0
                            property real lastY: 0
                            function nx(value) { return Math.max(0, Math.min(1, value / width)) }
                            function ny(value) { return Math.max(0, Math.min(1, value / height)) }
                            onPressed: {
                                lastX = nx(mouseX)
                                lastY = ny(mouseY)
                                page.controller.drawStroke(lastX, lastY, lastX, lastY)
                            }
                            onPositionChanged: {
                                if (!pressed)
                                    return
                                var x = nx(mouseX)
                                var y = ny(mouseY)
                                page.controller.drawStroke(lastX, lastY, x, y)
                                lastX = x
                                lastY = y
                            }
                            onReleased: page.controller.finishStroke()
                        }
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10

                    HaiButton {
                        objectName: "clearButton"
                        Layout.fillWidth: true
                        text: "Limpar"
                        kind: "secondary"
                        enabled: page.controller && page.controller.hasInk
                        onClicked: page.controller.clear()
                    }
                    HaiButton {
                        objectName: "gridToggleButton"
                        Layout.fillWidth: true
                        text: "Ver grade 28×28"
                        kind: page.controller && page.controller.showGrid ? "success" : "secondary"
                        onClicked: page.controller.toggleGrid()
                    }
                }

                Label {
                    objectName: "status"
                    Layout.fillWidth: true
                    Layout.minimumHeight: 32
                    text: page.controller ? page.controller.status : ""
                    wrapMode: Text.Wrap
                    font.pixelSize: theme.small
                    color: page.controller && page.controller.error ? theme.errorFg : theme.muted
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 12

                Rectangle {
                    objectName: "predictionCard"
                    Layout.fillWidth: true
                    Layout.preferredHeight: 164
                    radius: 14
                    color: theme.card
                    border.width: 1
                    border.color: theme.divider

                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: 0

                        Label {
                            objectName: "predictedDigit"
                            Layout.fillWidth: true
                            horizontalAlignment: Text.AlignHCenter
                            text: page.controller ? page.controller.predictedDigit : ""
                            visible: page.hasPrediction
                            font.pixelSize: 72
                            font.bold: true
                            color: theme.green
                        }
                        Label {
                            objectName: "predictedConfidence"
                            Layout.fillWidth: true
                            horizontalAlignment: Text.AlignHCenter
                            text: page.hasPrediction ? Math.round(page.controller.predictedConfidence * 100) + "%" : ""
                            visible: page.hasPrediction
                            font.pixelSize: theme.body
                            color: theme.muted
                        }
                        Label {
                            objectName: "predictionHint"
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                            text: page.cardMessage
                            visible: page.cardMessage !== ""
                            wrapMode: Text.Wrap
                            font.pixelSize: theme.body
                            color: page.controller && page.controller.error ? theme.errorFg : theme.hint
                        }
                    }
                }

                Rectangle {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    radius: 14
                    color: theme.card
                    border.width: 1
                    border.color: theme.divider

                    ColumnLayout {
                        objectName: "probabilities"
                        anchors.fill: parent
                        anchors.margins: 14
                        spacing: 4

                        Repeater {
                            model: page.controller ? page.controller.probabilities : null
                            delegate: RowLayout {
                                required property string digit
                                required property real confidence
                                required property bool winner
                                Layout.fillWidth: true
                                spacing: 10

                                Label {
                                    objectName: "probabilityDigit" + digit
                                    Layout.preferredWidth: 24
                                    text: digit
                                    font.pixelSize: theme.body
                                    font.bold: true
                                    color: theme.text
                                }
                                Rectangle {
                                    objectName: "probabilityTrack" + digit
                                    Layout.fillWidth: true
                                    height: 18
                                    radius: 9
                                    color: theme.disabledBg

                                    Rectangle {
                                        objectName: "probabilityBar" + digit
                                        width: parent.width * Math.min(1, confidence)
                                        height: parent.height
                                        radius: 9
                                        color: winner ? theme.green : theme.blue
                                    }
                                }
                                Label {
                                    objectName: "probabilityPercent" + digit
                                    Layout.preferredWidth: 52
                                    horizontalAlignment: Text.AlignRight
                                    text: Math.round(confidence * 100) + "%"
                                    font.pixelSize: theme.small
                                    font.bold: winner
                                    color: winner ? theme.green : theme.muted
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
