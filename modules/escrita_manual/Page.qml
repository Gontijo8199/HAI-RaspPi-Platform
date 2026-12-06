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
        anchors.leftMargin: 16
        anchors.rightMargin: 16
        anchors.topMargin: 8
        anchors.bottomMargin: 8
        spacing: 8

        PageHeader {
            Layout.fillWidth: true
            title: page.controller ? page.controller.title : ""
            onBack: page.controller.back()
        }

        RowLayout {
            id: mainRow
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 12

            ColumnLayout {
                Layout.preferredWidth: Math.round(page.width * 0.56)
                Layout.fillWidth: false
                Layout.fillHeight: true
                spacing: 8

                Item {
                    id: boardHolder
                    objectName: "boardHolder"
                    Layout.fillWidth: true
                    Layout.fillHeight: true

                    Rectangle {
                        id: board
                        objectName: "board"
                        width: Math.min(boardHolder.width, boardHolder.height)
                        height: width
                        anchors.centerIn: parent
                        radius: 16
                        color: theme.card
                        border.width: 2
                        border.color: theme.border
                        clip: true

                        Canvas {
                            id: canvas
                            objectName: "drawCanvas"
                            anchors.fill: parent
                            anchors.margins: 2
                            property var strokes: []
                            property bool gridOn: page.controller ? page.controller.showGrid : false
                            property bool hasInk: page.controller ? page.controller.hasInk : false
                            readonly property int gridSize: 28
                            onGridOnChanged: requestPaint()
                            onWidthChanged: requestPaint()
                            onHeightChanged: requestPaint()
                            onHasInkChanged: {
                                if (!hasInk) {
                                    strokes = []
                                    requestPaint()
                                }
                            }
                            onPaint: {
                                var ctx = getContext("2d")
                                ctx.clearRect(0, 0, width, height)
                                ctx.fillStyle = theme.card
                                ctx.fillRect(0, 0, width, height)
                                if (gridOn)
                                    drawGrid(ctx)
                                else
                                    drawStrokes(ctx)
                            }
                            function drawStrokes(ctx) {
                                var brush = Math.min(width, height) * 0.1
                                ctx.strokeStyle = theme.text
                                ctx.lineWidth = brush
                                ctx.lineCap = "round"
                                ctx.lineJoin = "round"
                                ctx.beginPath()
                                for (var i = 0; i < strokes.length; i++) {
                                    var stroke = strokes[i]
                                    var x0 = stroke.x0 * width
                                    var y0 = stroke.y0 * height
                                    var x1 = stroke.x1 * width
                                    var y1 = stroke.y1 * height
                                    ctx.moveTo(x0, y0)
                                    ctx.lineTo(x0 === x1 && y0 === y1 ? x1 + 0.01 : x1, y1)
                                }
                                ctx.stroke()
                            }
                            function drawGrid(ctx) {
                                var pixels = page.controller ? page.controller.gridPixels : []
                                var cell = Math.min(width, height) / gridSize
                                var ox = (width - cell * gridSize) / 2
                                var oy = (height - cell * gridSize) / 2
                                ctx.fillStyle = theme.text
                                for (var i = 0; i < pixels.length; i++) {
                                    var value = pixels[i]
                                    if (value > 0.01) {
                                        ctx.globalAlpha = value
                                        ctx.fillRect(ox + (i % gridSize) * cell, oy + Math.floor(i / gridSize) * cell, cell + 0.5, cell + 0.5)
                                    }
                                }
                                ctx.globalAlpha = 1
                                ctx.strokeStyle = theme.border
                                ctx.lineWidth = 1
                                ctx.beginPath()
                                for (var g = 0; g <= gridSize; g++) {
                                    ctx.moveTo(ox + g * cell, oy)
                                    ctx.lineTo(ox + g * cell, oy + gridSize * cell)
                                    ctx.moveTo(ox, oy + g * cell)
                                    ctx.lineTo(ox + gridSize * cell, oy + g * cell)
                                }
                                ctx.stroke()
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
                            function addStroke(x0, y0, x1, y1) {
                                page.controller.drawStroke(x0, y0, x1, y1)
                                canvas.strokes.push({ x0: x0, y0: y0, x1: x1, y1: y1 })
                                canvas.requestPaint()
                            }
                            onPressed: {
                                lastX = nx(mouseX)
                                lastY = ny(mouseY)
                                addStroke(lastX, lastY, lastX, lastY)
                            }
                            onPositionChanged: {
                                if (!pressed)
                                    return
                                var x = nx(mouseX)
                                var y = ny(mouseY)
                                addStroke(lastX, lastY, x, y)
                                lastX = x
                                lastY = y
                            }
                            onReleased: page.controller.finishStroke()
                        }
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8

                    HaiButton {
                        objectName: "clearButton"
                        Layout.fillWidth: true
                        text: "Limpar"
                        textSize: theme.small
                        kind: "secondary"
                        enabled: page.controller && page.controller.hasInk
                        onClicked: page.controller.clear()
                    }
                    HaiButton {
                        objectName: "gridToggleButton"
                        Layout.fillWidth: true
                        text: "Ver grade 28×28"
                        textSize: theme.small
                        kind: page.controller && page.controller.showGrid ? "success" : "secondary"
                        onClicked: page.controller.toggleGrid()
                    }
                }

                Label {
                    objectName: "status"
                    Layout.fillWidth: true
                    Layout.minimumHeight: 20
                    text: page.controller ? page.controller.status : ""
                    wrapMode: Text.Wrap
                    font.pixelSize: theme.small
                    color: page.controller && page.controller.error ? theme.errorFg : theme.muted
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 10

                Rectangle {
                    objectName: "predictionCard"
                    Layout.fillWidth: true
                    Layout.preferredHeight: 118
                    radius: 14
                    color: theme.card
                    border.width: 1
                    border.color: theme.divider

                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 6
                        visible: page.hasPrediction

                        Label {
                            objectName: "predictedDigit"
                            Layout.alignment: Qt.AlignVCenter | Qt.AlignRight
                            Layout.fillWidth: true
                            horizontalAlignment: Text.AlignRight
                            text: page.controller ? page.controller.predictedDigit : ""
                            font.pixelSize: 78
                            font.bold: true
                            color: theme.green
                        }
                        Label {
                            text: "·"
                            font.pixelSize: 46
                            font.bold: true
                            color: theme.muted
                        }
                        Label {
                            objectName: "predictedConfidence"
                            Layout.alignment: Qt.AlignVCenter | Qt.AlignLeft
                            Layout.fillWidth: true
                            text: page.controller ? Math.round(page.controller.predictedConfidence * 100) + "%" : ""
                            font.pixelSize: theme.title
                            font.bold: true
                            color: theme.muted
                        }
                    }

                    Label {
                        objectName: "predictionHint"
                        anchors.fill: parent
                        anchors.margins: 14
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                        text: page.cardMessage
                        visible: !page.hasPrediction && page.cardMessage !== ""
                        wrapMode: Text.Wrap
                        font.pixelSize: theme.body
                        color: page.controller && page.controller.error ? theme.errorFg : theme.hint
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
                        anchors.margins: 12
                        spacing: 4

                        Repeater {
                            model: page.controller ? page.controller.probabilities : null
                            delegate: RowLayout {
                                required property string digit
                                required property real confidence
                                required property bool winner
                                Layout.fillWidth: true
                                spacing: 8

                                Label {
                                    objectName: "probabilityDigit" + digit
                                    Layout.preferredWidth: 22
                                    text: digit
                                    font.pixelSize: theme.small
                                    font.bold: true
                                    color: theme.text
                                }
                                Rectangle {
                                    objectName: "probabilityTrack" + digit
                                    Layout.fillWidth: true
                                    height: 16
                                    radius: 8
                                    color: theme.disabledBg

                                    Rectangle {
                                        objectName: "probabilityBar" + digit
                                        width: parent.width * Math.min(1, confidence)
                                        height: parent.height
                                        radius: 8
                                        color: winner ? theme.green : theme.blue
                                    }
                                }
                                Label {
                                    objectName: "probabilityPercent" + digit
                                    Layout.preferredWidth: 46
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
