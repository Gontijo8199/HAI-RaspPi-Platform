import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Hai

Item {
    id: page
    objectName: "decisionTreePage"

    property var controller

    function percent(value) {
        return Math.round(value * 100) + "%"
    }

    function diagnosisColor() {
        if (!page.controller)
            return theme.text
        if (page.controller.diagnosisKind === "under")
            return theme.blue
        if (page.controller.diagnosisKind === "over")
            return theme.red
        return theme.green
    }

    function classColor(index) {
        return [theme.blue, theme.green, theme.red][index] || theme.muted
    }

    function treeX(x) {
        return 24 + x * (treeCanvas.width - 48)
    }

    function treeY(y) {
        return 22 + y * (treeCanvas.height - 44)
    }

    function slotWidth() {
        if (!page.controller)
            return 160
        var leaves = Math.max(1, page.controller.leafCount)
        if (leaves > 10)
            return 160
        return Math.min(160, Math.max(72, flick.width / leaves))
    }

    function layoutWidth() {
        if (!page.controller)
            return 0
        return Math.max(flick.width, page.controller.leafCount * page.slotWidth() + 48)
    }

    function nodeWidth() {
        return Math.min(124, page.slotWidth() * 0.88 - 10)
    }

    function centerOnRoot() {
        if (!page.controller || page.controller.nodes.length === 0)
            return
        var rootX = 24 + page.controller.nodes[0].x * (treeCanvas.width - 48)
        if (flick.contentWidth <= flick.width) {
            flick.contentX = 0
            return
        }
        flick.contentX = Math.max(0, Math.min(flick.contentWidth - flick.width, rootX - flick.width / 2))
    }

    function boxPath(ctx, x, y, w, h, r) {
        ctx.beginPath()
        ctx.moveTo(x - w / 2 + r, y - h / 2)
        ctx.arcTo(x + w / 2, y - h / 2, x + w / 2, y + h / 2, r)
        ctx.arcTo(x + w / 2, y + h / 2, x - w / 2, y + h / 2, r)
        ctx.arcTo(x - w / 2, y + h / 2, x - w / 2, y - h / 2, r)
        ctx.arcTo(x - w / 2, y - h / 2, x + w / 2, y - h / 2, r)
        ctx.closePath()
    }

    function paintEdges(ctx, path) {
        var edges = page.controller.edges
        var showLabels = page.controller.leafCount <= 12
        for (var i = 0; i < edges.length; i++) {
            var edge = edges[i]
            var lit = path.indexOf(edge.from) >= 0 && path.indexOf(edge.to) >= 0
            ctx.strokeStyle = lit ? theme.blue : theme.divider
            ctx.lineWidth = lit ? 4 : 2
            ctx.beginPath()
            ctx.moveTo(page.treeX(edge.x1), page.treeY(edge.y1))
            ctx.lineTo(page.treeX(edge.x2), page.treeY(edge.y2))
            ctx.stroke()
            if (showLabels) {
                ctx.fillStyle = lit ? theme.blueDark : theme.muted
                ctx.font = "11px sans-serif"
                ctx.textAlign = "center"
                ctx.textBaseline = "middle"
                var mx = (page.treeX(edge.x1) + page.treeX(edge.x2)) / 2
                var my = (page.treeY(edge.y1) + page.treeY(edge.y2)) / 2
                ctx.fillText(edge.label, mx + (edge.label === "Sim" ? -16 : 16), my)
            }
        }
    }

    function paintNodes(ctx, path) {
        var nodes = page.controller.nodes
        var minW = page.nodeWidth()
        var compact = minW < 90
        var leafHeight = compact ? 30 : 40
        var decisionHeight = compact ? 24 : 32
        var labelFont = "bold " + (compact ? 10 : 13) + "px sans-serif"
        var detailFont = (compact ? 9 : 11) + "px sans-serif"
        var ruleFont = "bold " + (compact ? 9 : 12) + "px sans-serif"
        for (var i = 0; i < nodes.length; i++) {
            var node = nodes[i]
            var x = page.treeX(node.x)
            var y = page.treeY(node.y)
            var lit = path.indexOf(node.id) >= 0
            var boxW
            ctx.textAlign = "center"
            ctx.textBaseline = "middle"
            if (node.kind === "leaf") {
                ctx.font = labelFont
                boxW = Math.max(minW, ctx.measureText(node.label).width + 18)
                ctx.font = detailFont
                boxW = Math.max(boxW, ctx.measureText(node.detail).width + 18)
                page.boxPath(ctx, x, y, boxW, leafHeight, 8)
                ctx.fillStyle = page.classColor(node.classIndex)
                ctx.fill()
                ctx.lineWidth = lit ? 4 : 1
                ctx.strokeStyle = lit ? theme.text : theme.border
                ctx.stroke()
                ctx.fillStyle = theme.card
                ctx.font = labelFont
                ctx.fillText(node.label, x, y - (compact ? 5 : 7))
                ctx.font = detailFont
                ctx.fillText(node.detail, x, y + (compact ? 7 : 11))
            } else {
                ctx.font = ruleFont
                boxW = Math.max(minW, ctx.measureText(node.label).width + 18)
                page.boxPath(ctx, x, y, boxW, decisionHeight, 7)
                ctx.fillStyle = theme.card
                ctx.fill()
                ctx.lineWidth = lit ? 3 : 2
                ctx.strokeStyle = lit ? theme.greenDark : theme.blue
                ctx.stroke()
                ctx.fillStyle = theme.text
                ctx.font = ruleFont
                ctx.fillText(node.label, x, y)
            }
        }
    }

    function paintTree() {
        var ctx = treeCanvas.getContext("2d")
        ctx.clearRect(0, 0, treeCanvas.width, treeCanvas.height)
        if (!page.controller)
            return
        var path = page.controller.highlightedPath
        page.paintEdges(ctx, path)
        page.paintNodes(ctx, path)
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
            spacing: 14

            ColumnLayout {
                Layout.preferredWidth: 350
                Layout.fillWidth: false
                Layout.fillHeight: true
                spacing: 10

                Rectangle {
                    Layout.fillWidth: true
                    radius: 12
                    color: theme.card
                    border.width: 1
                    border.color: theme.divider
                    implicitHeight: controls.implicitHeight + 20

                    ColumnLayout {
                        id: controls
                        anchors.left: parent.left
                        anchors.right: parent.right
                        anchors.verticalCenter: parent.verticalCenter
                        anchors.margins: 10
                        spacing: 8

                        Label {
                            text: "Dataset"
                            font.pixelSize: theme.tiny
                            color: theme.muted
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 8
                            HaiButton {
                                objectName: "datasetAnimais"
                                Layout.fillWidth: true
                                text: "Animais"
                                kind: page.controller && page.controller.datasetName === "animais" ? "primary" : "secondary"
                                onClicked: page.controller.setDataset("animais")
                            }
                            HaiButton {
                                objectName: "datasetFrutas"
                                Layout.fillWidth: true
                                text: "Frutas"
                                kind: page.controller && page.controller.datasetName === "frutas" ? "primary" : "secondary"
                                onClicked: page.controller.setDataset("frutas")
                            }
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 6
                            Label {
                                Layout.fillWidth: true
                                text: "Profundidade máxima"
                                font.pixelSize: theme.small
                                color: theme.text
                            }
                            HaiButton {
                                objectName: "depthMinus"
                                text: "−"
                                textSize: theme.title
                                kind: "secondary"
                                enabled: page.controller && page.controller.maxDepth > 1
                                Accessible.name: "Diminuir profundidade"
                                onClicked: page.controller.decreaseDepth()
                            }
                            Label {
                                objectName: "depthValue"
                                Layout.preferredWidth: 36
                                horizontalAlignment: Text.AlignHCenter
                                text: page.controller ? page.controller.maxDepth : ""
                                font.pixelSize: theme.button
                                font.bold: true
                                color: theme.text
                            }
                            HaiButton {
                                objectName: "depthPlus"
                                text: "+"
                                textSize: theme.title
                                kind: "secondary"
                                enabled: page.controller && page.controller.maxDepth < 8
                                Accessible.name: "Aumentar profundidade"
                                onClicked: page.controller.increaseDepth()
                            }
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 6
                            Label {
                                Layout.fillWidth: true
                                text: "Mínimo por folha"
                                font.pixelSize: theme.small
                                color: theme.text
                            }
                            HaiButton {
                                objectName: "minLeafMinus"
                                text: "−"
                                textSize: theme.title
                                kind: "secondary"
                                enabled: page.controller && page.controller.minSamplesLeaf > 1
                                Accessible.name: "Diminuir mínimo por folha"
                                onClicked: page.controller.decreaseMinLeaf()
                            }
                            Label {
                                objectName: "minLeafValue"
                                Layout.preferredWidth: 36
                                horizontalAlignment: Text.AlignHCenter
                                text: page.controller ? page.controller.minSamplesLeaf : ""
                                font.pixelSize: theme.button
                                font.bold: true
                                color: theme.text
                            }
                            HaiButton {
                                objectName: "minLeafPlus"
                                text: "+"
                                textSize: theme.title
                                kind: "secondary"
                                enabled: page.controller && page.controller.minSamplesLeaf < 12
                                Accessible.name: "Aumentar mínimo por folha"
                                onClicked: page.controller.increaseMinLeaf()
                            }
                        }
                    }
                }

                GridLayout {
                    Layout.fillWidth: true
                    columns: 2
                    columnSpacing: 8
                    rowSpacing: 8

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 62
                        radius: 10
                        color: theme.card
                        border.width: 1
                        border.color: theme.divider
                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 10
                            spacing: 0
                            Label {
                                text: "Acurácia treino"
                                font.pixelSize: theme.tiny
                                color: theme.muted
                            }
                            Label {
                                objectName: "trainAccuracy"
                                text: page.controller ? page.percent(page.controller.trainAccuracy) : ""
                                font.pixelSize: theme.title
                                font.bold: true
                                color: theme.text
                            }
                        }
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 62
                        radius: 10
                        color: theme.card
                        border.width: 1
                        border.color: theme.divider
                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 10
                            spacing: 0
                            Label {
                                text: "Acurácia teste"
                                font.pixelSize: theme.tiny
                                color: theme.muted
                            }
                            Label {
                                objectName: "testAccuracy"
                                text: page.controller ? page.percent(page.controller.testAccuracy) : ""
                                font.pixelSize: theme.title
                                font.bold: true
                                color: theme.text
                            }
                        }
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 62
                        radius: 10
                        color: theme.card
                        border.width: 1
                        border.color: theme.divider
                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 10
                            spacing: 0
                            Label {
                                text: "Folhas da árvore"
                                font.pixelSize: theme.tiny
                                color: theme.muted
                            }
                            Label {
                                objectName: "leafCount"
                                text: page.controller ? page.controller.leafCount : ""
                                font.pixelSize: theme.title
                                font.bold: true
                                color: theme.text
                            }
                        }
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 62
                        radius: 10
                        color: theme.card
                        border.width: 2
                        border.color: page.diagnosisColor()
                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 10
                            spacing: 0
                            Label {
                                text: "Diagnóstico"
                                font.pixelSize: theme.tiny
                                color: theme.muted
                            }
                            Label {
                                objectName: "diagnosis"
                                text: page.controller ? page.controller.diagnosis : ""
                                font.pixelSize: theme.small
                                font.bold: true
                                color: page.diagnosisColor()
                                elide: Text.ElideRight
                            }
                        }
                    }
                }

                Label {
                    objectName: "explanation"
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    verticalAlignment: Text.AlignTop
                    text: page.controller ? page.controller.explanation : ""
                    wrapMode: Text.Wrap
                    font.pixelSize: theme.small
                    color: theme.muted
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 10

                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 104
                    radius: 12
                    color: theme.card
                    border.width: 1
                    border.color: theme.divider

                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 12

                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2
                            Label {
                                text: "Testar um exemplo"
                                font.pixelSize: theme.small
                                font.bold: true
                                color: theme.muted
                            }
                            Label {
                                objectName: "sampleSummary"
                                Layout.fillWidth: true
                                text: page.controller ? page.controller.sampleSummary : ""
                                wrapMode: Text.Wrap
                                maximumLineCount: 2
                                elide: Text.ElideRight
                                font.pixelSize: theme.small
                                color: theme.text
                            }
                            Label {
                                objectName: "samplePrediction"
                                text: page.controller && page.controller.samplePrediction !== "" ? "→ " + page.controller.samplePrediction + " · Real: " + page.controller.sampleActual + (page.controller.sampleCorrect ? " ✓" : " ✕") : " "
                                font.pixelSize: theme.body
                                font.bold: true
                                color: page.controller && page.controller.sampleCorrect ? theme.green : theme.errorFg
                            }
                        }

                        HaiButton {
                            objectName: "randomSampleButton"
                            text: "Sortear exemplo"
                            kind: "success"
                            onClicked: page.controller.testRandomSample()
                        }
                    }
                }

                Rectangle {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    radius: 12
                    color: theme.card
                    border.width: 1
                    border.color: theme.divider

                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: 4

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 8
                            Label {
                                text: "Árvore aprendida"
                                font.pixelSize: theme.small
                                font.bold: true
                                color: theme.muted
                            }
                            Item {
                                Layout.fillWidth: true
                            }
                            Label {
                                objectName: "edgeLegend"
                                text: "← Sim | Não →"
                                visible: page.controller && page.controller.leafCount > 12
                                font.pixelSize: theme.tiny
                                color: theme.muted
                            }
                            Label {
                                text: "Arraste ↔ para ver tudo"
                                visible: flick.contentWidth > flick.width
                                font.pixelSize: theme.tiny
                                color: theme.hint
                            }
                        }

                        Flickable {
                            id: flick
                            objectName: "treeFlick"
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            clip: true
                            contentWidth: Math.max(width, treeCanvas.width)
                            contentHeight: height
                            boundsBehavior: Flickable.StopAtBounds
                            interactive: contentWidth > width

                            Canvas {
                                id: treeCanvas
                                objectName: "treeCanvas"
                                width: Math.max(flick.width, page.layoutWidth())
                                height: flick.height
                                onWidthChanged: {
                                    requestPaint()
                                    Qt.callLater(function() { page.centerOnRoot() })
                                }
                                onHeightChanged: requestPaint()
                                onPaint: page.paintTree()
                                Component.onCompleted: {
                                    requestPaint()
                                    Qt.callLater(function() { page.centerOnRoot() })
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    Connections {
        target: page.controller
        ignoreUnknownSignals: true
        function onChanged() {
            treeCanvas.requestPaint()
            Qt.callLater(function() { page.centerOnRoot() })
        }
    }
}
