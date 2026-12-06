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

    function classEmoji(name) {
        var emojis = {
            "Cachorro": "🐶",
            "Gato": "🐱",
            "Elefante": "🐘",
            "Maçã": "🍎",
            "Banana": "🍌",
            "Melancia": "🍉"
        }
        return emojis[name] || ""
    }

    function sampleSummary() {
        if (!page.controller)
            return ""
        return page.controller.sampleSummary.replace(/\./g, ",")
    }

    function samplePredictionText() {
        if (!page.controller || page.controller.samplePrediction === "")
            return ""
        var name = page.controller.samplePrediction
        var emoji = page.classEmoji(name)
        var suffix = page.controller.sampleCorrect ? " (acertou!)" : " (errou)"
        return "→ " + (emoji !== "" ? emoji + " " : "") + name + suffix
    }

    function sampleColor() {
        if (!page.controller)
            return theme.muted
        return page.controller.sampleCorrect ? theme.green : theme.red
    }

    function treeX(x) {
        return 28 + x * (treeCanvas.width - 56)
    }

    function treeY(y) {
        return 24 + y * (treeCanvas.height - 56)
    }

    function slotWidth() {
        if (!page.controller)
            return 160
        var leaves = Math.max(1, page.controller.leafCount)
        if (leaves > 10)
            return 160
        return Math.min(160, Math.max(84, flick.width / leaves))
    }

    function layoutWidth() {
        if (!page.controller)
            return 0
        return Math.max(flick.width, page.controller.leafCount * page.slotWidth())
    }

    function nodeWidth() {
        return Math.min(132, page.slotWidth() * 0.88 - 10)
    }

    function centerOnRoot() {
        if (!page.controller || page.controller.nodes.length === 0)
            return
        var rootX = 28 + page.controller.nodes[0].x * (treeCanvas.width - 56)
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

    function ellipsize(ctx, text, maxWidth) {
        if (ctx.measureText(text).width <= maxWidth)
            return text
        var out = text
        while (out.length > 1 && ctx.measureText(out + "…").width > maxWidth)
            out = out.slice(0, -1)
        return out + "…"
    }

    function fitFont(ctx, text, maxWidth, maxSize, minSize) {
        var size = maxSize
        while (size > minSize) {
            ctx.font = "bold " + size + "px sans-serif"
            if (ctx.measureText(text).width <= maxWidth)
                return size
            size -= 1
        }
        ctx.font = "bold " + minSize + "px sans-serif"
        return minSize
    }

    function paintEdges(ctx, path) {
        var edges = page.controller.edges
        var showLabels = page.controller.leafCount <= 12
        for (var i = 0; i < edges.length; i++) {
            var edge = edges[i]
            var lit = path.indexOf(edge.from) >= 0 && path.indexOf(edge.to) >= 0
            ctx.strokeStyle = lit ? theme.blue : theme.divider
            ctx.lineWidth = lit ? 5 : 2
            ctx.beginPath()
            ctx.moveTo(page.treeX(edge.x1), page.treeY(edge.y1))
            ctx.lineTo(page.treeX(edge.x2), page.treeY(edge.y2))
            ctx.stroke()
            if (showLabels) {
                var mx = (page.treeX(edge.x1) + page.treeX(edge.x2)) / 2
                var my = (page.treeY(edge.y1) + page.treeY(edge.y2)) / 2
                var shift = edge.label === "Sim" ? -24 : 24
                ctx.font = "bold 12px sans-serif"
                ctx.textAlign = "center"
                ctx.textBaseline = "middle"
                var pillWidth = ctx.measureText(edge.label).width + 16
                page.boxPath(ctx, mx + shift, my, pillWidth, 22, 8)
                ctx.fillStyle = theme.card
                ctx.fill()
                ctx.strokeStyle = lit ? theme.blue : theme.border
                ctx.lineWidth = lit ? 2 : 1
                ctx.stroke()
                ctx.fillStyle = edge.label === "Sim" ? theme.greenDark : theme.redDark
                ctx.fillText(edge.label, mx + shift, my)
            }
        }
    }

    function paintNodes(ctx, path) {
        var nodes = page.controller.nodes
        var slot = page.slotWidth()
        var maxBox = slot - 8
        var minW = Math.min(page.nodeWidth(), maxBox)
        var compact = minW < 90
        ctx.textAlign = "center"
        ctx.textBaseline = "middle"
        for (var i = 0; i < nodes.length; i++) {
            var node = nodes[i]
            var x = page.treeX(node.x)
            var y = page.treeY(node.y)
            var lit = path.indexOf(node.id) >= 0
            if (node.kind === "leaf") {
                var labelSize = compact ? 11 : 15
                var detailSize = compact ? 9 : 11
                var boxH = compact ? 34 : 44
                ctx.font = "bold " + labelSize + "px sans-serif"
                var label = page.ellipsize(ctx, node.label, maxBox - 18)
                var labelW = ctx.measureText(label).width
                ctx.font = detailSize + "px sans-serif"
                var detail = page.ellipsize(ctx, node.detail, maxBox - 18)
                var detailW = ctx.measureText(detail).width
                var boxW = Math.min(maxBox, Math.max(minW, Math.max(labelW, detailW) + 18))
                page.boxPath(ctx, x, y, boxW, boxH, 10)
                ctx.fillStyle = lit ? page.classColor(node.classIndex) : theme.card
                ctx.fill()
                ctx.lineWidth = lit ? 4 : 2
                ctx.strokeStyle = page.classColor(node.classIndex)
                ctx.stroke()
                ctx.fillStyle = lit ? "#ffffff" : page.classColor(node.classIndex)
                ctx.font = "bold " + labelSize + "px sans-serif"
                ctx.fillText(label, x, y - (compact ? 6 : 8))
                ctx.fillStyle = lit ? "#ffffff" : theme.muted
                ctx.font = detailSize + "px sans-serif"
                ctx.fillText(detail, x, y + (compact ? 8 : 11))
            } else {
                var ruleSize = page.fitFont(ctx, node.label, maxBox - 18, compact ? 11 : 14, 9)
                var rule = page.ellipsize(ctx, node.label, maxBox - 18)
                ctx.font = "bold " + ruleSize + "px sans-serif"
                var ruleW = ctx.measureText(rule).width
                var ruleBoxW = Math.min(maxBox, Math.max(minW, ruleW + 18))
                var ruleH = compact ? 28 : 38
                page.boxPath(ctx, x, y, ruleBoxW, ruleH, 9)
                ctx.fillStyle = lit ? theme.infoBg : theme.card
                ctx.fill()
                ctx.lineWidth = lit ? 3 : 2
                ctx.strokeStyle = lit ? theme.blue : theme.border
                ctx.stroke()
                ctx.fillStyle = theme.text
                ctx.fillText(rule, x, y)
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
        anchors.leftMargin: 16
        anchors.rightMargin: 16
        anchors.topMargin: 8
        anchors.bottomMargin: 8
        spacing: 6

        PageHeader {
            Layout.fillWidth: true
            title: page.controller ? page.controller.title : ""
            onBack: page.controller.back()
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 56
            radius: 12
            color: theme.card
            border.width: 1
            border.color: theme.divider

            RowLayout {
                anchors.fill: parent
                anchors.margins: 6
                spacing: 8

                Label {
                    text: "Tema:"
                    font.pixelSize: theme.small
                    font.bold: true
                    color: theme.muted
                }
                HaiButton {
                    objectName: "datasetAnimais"
                    text: "🐾 Animais"
                    textSize: theme.small
                    kind: page.controller && page.controller.datasetName === "animais" ? "primary" : "secondary"
                    onClicked: page.controller.setDataset("animais")
                }
                HaiButton {
                    objectName: "datasetFrutas"
                    text: "🍎 Frutas"
                    textSize: theme.small
                    kind: page.controller && page.controller.datasetName === "frutas" ? "primary" : "secondary"
                    onClicked: page.controller.setDataset("frutas")
                }

                Rectangle {
                    Layout.preferredWidth: 1
                    Layout.preferredHeight: 30
                    color: theme.divider
                }

                Label {
                    text: "Perguntas:"
                    font.pixelSize: theme.small
                    font.bold: true
                    color: theme.muted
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
                    Layout.preferredWidth: 30
                    horizontalAlignment: Text.AlignHCenter
                    text: page.controller ? page.controller.maxDepth : ""
                    font.pixelSize: theme.body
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

                Item {
                    Layout.fillWidth: true
                }

                Rectangle {
                    objectName: "accuracyBadge"
                    implicitWidth: badgeRow.implicitWidth + 24
                    implicitHeight: 40
                    radius: 20
                    color: theme.card
                    border.width: 2
                    border.color: page.diagnosisColor()

                    RowLayout {
                        id: badgeRow
                        anchors.centerIn: parent
                        spacing: 6

                        Label {
                            objectName: "testAccuracy"
                            text: "Acerto: " + (page.controller ? page.percent(page.controller.testAccuracy) : "")
                            font.pixelSize: theme.small
                            font.bold: true
                            color: page.diagnosisColor()
                        }
                        Label {
                            text: "·"
                            font.pixelSize: theme.small
                            font.bold: true
                            color: theme.muted
                        }
                        Label {
                            objectName: "diagnosis"
                            text: page.controller ? page.controller.diagnosis : ""
                            font.pixelSize: theme.small
                            font.bold: true
                            color: page.diagnosisColor()
                        }
                    }
                }

                HaiButton {
                    objectName: "randomSampleButton"
                    text: "🎲 Testar exemplo"
                    textSize: theme.small
                    kind: "success"
                    onClicked: page.controller.testRandomSample()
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
                anchors.fill: parent
                anchors.margins: 8
                spacing: 6

                Rectangle {
                    objectName: "sampleBar"
                    Layout.fillWidth: true
                    Layout.preferredHeight: 44
                    radius: 10
                    visible: page.controller && page.controller.samplePrediction !== ""
                    color: theme.infoBg
                    border.width: 2
                    border.color: page.sampleColor()

                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: 8

                        Label {
                            objectName: "sampleSummary"
                            Layout.fillWidth: true
                            text: "Exemplo: " + page.sampleSummary()
                            elide: Text.ElideRight
                            font.pixelSize: theme.small
                            color: theme.text
                        }
                        Label {
                            objectName: "samplePrediction"
                            text: page.samplePredictionText()
                            font.pixelSize: theme.body
                            font.bold: true
                            color: page.sampleColor()
                        }
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    Layout.preferredHeight: visible ? 18 : 0
                    visible: page.controller && page.controller.leafCount > 12
                             || flick.contentWidth > flick.width

                    Label {
                        objectName: "edgeLegend"
                        visible: page.controller && page.controller.leafCount > 12
                        text: "Sim ↙ · Não ↘"
                        font.pixelSize: theme.tiny
                        color: theme.muted
                    }
                    Item {
                        Layout.fillWidth: true
                    }
                    Label {
                        visible: flick.contentWidth > flick.width
                        text: "Arraste ↔ para ver tudo"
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

    Connections {
        target: page.controller
        ignoreUnknownSignals: true
        function onChanged() {
            treeCanvas.requestPaint()
            Qt.callLater(function() { page.centerOnRoot() })
        }
    }
}
