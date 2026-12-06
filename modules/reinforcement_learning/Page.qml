import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Hai

Item {
    id: page
    objectName: "reinforcementLearningPage"

    property var controller

    ColumnLayout {
        anchors.fill: parent
        anchors.leftMargin: 14
        anchors.rightMargin: 14
        anchors.topMargin: 10
        anchors.bottomMargin: 10
        spacing: 8

        PageHeader {
            Layout.fillWidth: true
            title: page.controller ? page.controller.title : ""
            onBack: page.controller.back()
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 10

            ColumnLayout {
                Layout.preferredWidth: 222
                Layout.maximumWidth: 222
                Layout.fillWidth: false
                Layout.fillHeight: true
                spacing: 5

                Label {
                    Layout.fillWidth: true
                    text: "Recompensas"
                    font.pixelSize: theme.small
                    font.bold: true
                    color: theme.text
                }

                HaiButton {
                    objectName: "presetIdeal"
                    Layout.fillWidth: true
                    Layout.preferredHeight: 44
                    text: "Ideal"
                    textSize: theme.small
                    kind: "primary"
                    onClicked: page.controller.applyPreset("Objetivo ideal")
                }
                HaiButton {
                    objectName: "presetWander"
                    Layout.fillWidth: true
                    Layout.preferredHeight: 44
                    text: "Só passear"
                    textSize: theme.small
                    kind: "secondary"
                    onClicked: page.controller.applyPreset("Só passear (ruim)")
                }
                HaiButton {
                    objectName: "presetNofear"
                    Layout.fillWidth: true
                    Layout.preferredHeight: 44
                    text: "Sem medo"
                    textSize: theme.small
                    kind: "secondary"
                    onClicked: page.controller.applyPreset("Sem medo do fantasma")
                }

                Label {
                    Layout.fillWidth: true
                    Layout.topMargin: 4
                    text: "Ligar e desligar"
                    font.pixelSize: theme.small
                    font.bold: true
                    color: theme.text
                }

                HaiButton {
                    objectName: "rewardCoin"
                    Layout.fillWidth: true
                    Layout.preferredHeight: 36
                    text: (page.controller && page.controller.rewardCoin ? "[x] " : "[ ] ") + "Moeda +10"
                    kind: page.controller && page.controller.rewardCoin ? "primary" : "secondary"
                    textSize: theme.tiny
                    onClicked: page.controller.toggleReward("coin")
                }
                HaiButton {
                    objectName: "rewardGhost"
                    Layout.fillWidth: true
                    Layout.preferredHeight: 36
                    text: (page.controller && page.controller.rewardGhost ? "[x] " : "[ ] ") + "Fantasma -30"
                    kind: page.controller && page.controller.rewardGhost ? "primary" : "secondary"
                    textSize: theme.tiny
                    onClicked: page.controller.toggleReward("ghost")
                }
                HaiButton {
                    objectName: "rewardStep"
                    Layout.fillWidth: true
                    Layout.preferredHeight: 36
                    text: (page.controller && page.controller.rewardStep ? "[x] " : "[ ] ") + "Passo -1"
                    kind: page.controller && page.controller.rewardStep ? "primary" : "secondary"
                    textSize: theme.tiny
                    onClicked: page.controller.toggleReward("step_cost")
                }
                HaiButton {
                    objectName: "rewardWander"
                    Layout.fillWidth: true
                    Layout.preferredHeight: 36
                    text: (page.controller && page.controller.rewardWander ? "[x] " : "[ ] ") + "Passear +4"
                    kind: page.controller && page.controller.rewardWander ? "primary" : "secondary"
                    textSize: theme.tiny
                    onClicked: page.controller.toggleReward("wander")
                }
                HaiButton {
                    objectName: "rewardWall"
                    Layout.fillWidth: true
                    Layout.preferredHeight: 36
                    text: (page.controller && page.controller.rewardWall ? "[x] " : "[ ] ") + "Parede -5"
                    kind: page.controller && page.controller.rewardWall ? "primary" : "secondary"
                    textSize: theme.tiny
                    onClicked: page.controller.toggleReward("wall_penalty")
                }

                Item {
                    Layout.fillHeight: true
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                radius: 20
                color: "#0F172A"
                border.width: 3
                border.color: "#1E293B"

                Canvas {
                    id: maze
                    objectName: "mazeCanvas"
                    anchors.fill: parent
                    anchors.margins: 12
                    property var grid: page.controller ? page.controller.gridData : null
                    property bool arrowsOn: page.controller ? page.controller.showArrows : false
                    onGridChanged: requestPaint()
                    onArrowsOnChanged: requestPaint()
                    onWidthChanged: requestPaint()
                    onHeightChanged: requestPaint()

                    readonly property int rows: grid && grid.rows ? grid.rows : 7
                    readonly property int cols: grid && grid.cols ? grid.cols : 9
                    readonly property real cellSize: Math.min(width / cols, height / rows)
                    readonly property real boardW: cellSize * cols
                    readonly property real boardH: cellSize * rows
                    readonly property real offsetX: (width - boardW) / 2
                    readonly property real offsetY: (height - boardH) / 2

                    function drawGhost(ctx, cx, cy, radius, color) {
                        ctx.fillStyle = color
                        ctx.beginPath()
                        ctx.arc(cx, cy - radius * 0.15, radius, Math.PI, 0)
                        ctx.lineTo(cx + radius, cy + radius * 0.78)
                        ctx.quadraticCurveTo(cx + radius * 0.62, cy + radius * 1.05, cx + radius * 0.32, cy + radius * 0.78)
                        ctx.quadraticCurveTo(cx, cy + radius * 1.1, cx - radius * 0.32, cy + radius * 0.78)
                        ctx.quadraticCurveTo(cx - radius * 0.62, cy + radius * 1.05, cx - radius, cy + radius * 0.78)
                        ctx.closePath()
                        ctx.fill()
                        ctx.fillStyle = "#FFFFFF"
                        ctx.beginPath()
                        ctx.arc(cx - radius * 0.36, cy - radius * 0.15, radius * 0.24, 0, Math.PI * 2)
                        ctx.arc(cx + radius * 0.36, cy - radius * 0.15, radius * 0.24, 0, Math.PI * 2)
                        ctx.fill()
                        ctx.fillStyle = "#16222F"
                        ctx.beginPath()
                        ctx.arc(cx - radius * 0.36, cy - radius * 0.12, radius * 0.11, 0, Math.PI * 2)
                        ctx.arc(cx + radius * 0.36, cy - radius * 0.12, radius * 0.11, 0, Math.PI * 2)
                        ctx.fill()
                    }

                    onPaint: {
                        var ctx = getContext("2d")
                        ctx.clearRect(0, 0, width, height)
                        if (!grid || !grid.rows || cellSize <= 0)
                            return
                        var cell = cellSize
                        var ox = offsetX
                        var oy = offsetY
                        var i = 0
                        var j = 0
                        for (i = 0; i < rows; i++) {
                            for (j = 0; j < cols; j++) {
                                var x = ox + j * cell
                                var y = oy + i * cell
                                if (grid.walls[i][j]) {
                                    ctx.fillStyle = "#334155"
                                    ctx.fillRect(x + 1, y + 1, cell - 2, cell - 2)
                                    ctx.fillStyle = "#475569"
                                    ctx.fillRect(x + 3, y + 3, cell - 6, Math.max(2, cell * 0.09))
                                } else {
                                    ctx.fillStyle = "#111C33"
                                    ctx.fillRect(x + 1, y + 1, cell - 2, cell - 2)
                                    ctx.strokeStyle = "#1E293B"
                                    ctx.lineWidth = 1
                                    ctx.strokeRect(x + 0.5, y + 0.5, cell - 1, cell - 1)
                                }
                            }
                        }

                        var trail = grid.trail || []
                        ctx.fillStyle = "#FACC15"
                        ctx.globalAlpha = 0.18
                        for (i = 0; i < trail.length; i++) {
                            ctx.beginPath()
                            ctx.arc(ox + (trail[i][1] + 0.5) * cell, oy + (trail[i][0] + 0.5) * cell, cell * 0.22, 0, Math.PI * 2)
                            ctx.fill()
                        }
                        ctx.globalAlpha = 1

                        if (arrowsOn) {
                            ctx.fillStyle = "#93C5FD"
                            ctx.textAlign = "center"
                            ctx.textBaseline = "middle"
                            ctx.font = "bold " + Math.round(cell * 0.36) + "px sans-serif"
                            for (i = 0; i < rows; i++) {
                                for (j = 0; j < cols; j++) {
                                    var arrow = grid.arrows[i][j]
                                    if (arrow)
                                        ctx.fillText(arrow, ox + (j + 0.5) * cell, oy + (i + 0.54) * cell)
                                }
                            }
                        }

                        var coins = grid.coins || []
                        for (i = 0; i < coins.length; i++) {
                            var coinX = ox + (coins[i][1] + 0.5) * cell
                            var coinY = oy + (coins[i][0] + 0.5) * cell
                            ctx.fillStyle = "rgba(245, 158, 11, 0.35)"
                            ctx.beginPath()
                            ctx.arc(coinX, coinY, cell * 0.28, 0, Math.PI * 2)
                            ctx.fill()
                            ctx.fillStyle = "#F59E0B"
                            ctx.beginPath()
                            ctx.arc(coinX, coinY, cell * 0.18, 0, Math.PI * 2)
                            ctx.fill()
                            ctx.fillStyle = "#FEF3C7"
                            ctx.beginPath()
                            ctx.arc(coinX - cell * 0.05, coinY - cell * 0.05, cell * 0.06, 0, Math.PI * 2)
                            ctx.fill()
                        }

                        var ghosts = grid.ghosts || []
                        var ghostKinds = grid.ghostKinds || []
                        for (i = 0; i < ghosts.length; i++) {
                            drawGhost(
                                ctx,
                                ox + (ghosts[i][1] + 0.5) * cell,
                                oy + (ghosts[i][0] + 0.5) * cell,
                                cell * 0.3,
                                ghostKinds[i] === "purple" ? "#C084FC" : "#F87171"
                            )
                        }

                        var agent = grid.agent
                        var agentX = ox + (agent[1] + 0.5) * cell
                        var agentY = oy + (agent[0] + 0.5) * cell
                        var dirX = 1
                        var dirY = 0
                        if (trail.length > 1) {
                            var previous = trail[trail.length - 2]
                            dirX = agent[1] - previous[1]
                            dirY = agent[0] - previous[0]
                        }
                        ctx.save()
                        ctx.translate(agentX, agentY)
                        ctx.rotate(Math.atan2(dirY, dirX))
                        ctx.fillStyle = "#FACC15"
                        ctx.beginPath()
                        ctx.moveTo(0, 0)
                        ctx.arc(0, 0, cell * 0.33, Math.PI * 0.22, Math.PI * 1.78)
                        ctx.closePath()
                        ctx.fill()
                        ctx.restore()

                        if (grid.done) {
                            if (grid.event === "ghost")
                                ctx.fillStyle = "rgba(220, 38, 38, 0.28)"
                            else if (grid.event === "win")
                                ctx.fillStyle = "rgba(34, 197, 94, 0.25)"
                            else
                                ctx.fillStyle = "rgba(148, 163, 184, 0.22)"
                            ctx.fillRect(0, 0, width, height)
                        }
                    }
                }

                Rectangle {
                    anchors.centerIn: parent
                    width: Math.min(parent.width - 40, eventLabel.implicitWidth + 36)
                    height: 56
                    radius: 28
                    visible: page.controller && page.controller.gridData && page.controller.gridData.done && page.controller.gridData.message !== ""
                    color: page.controller && page.controller.gridData.event === "ghost" ? "#7F1D1D"
                         : page.controller && page.controller.gridData.event === "win" ? "#14532D"
                         : "#334155"
                    border.width: 2
                    border.color: "#FFFFFF"

                    Label {
                        id: eventLabel
                        anchors.centerIn: parent
                        text: page.controller && page.controller.gridData ? page.controller.gridData.message : ""
                        font.pixelSize: theme.body
                        font.bold: true
                        color: "#FFFFFF"
                        elide: Text.ElideRight
                    }
                }
            }

            ColumnLayout {
                Layout.preferredWidth: 214
                Layout.maximumWidth: 214
                Layout.fillWidth: false
                Layout.fillHeight: true
                spacing: 6

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 6

                    HaiButton {
                        objectName: "difficultyNormal"
                        Layout.fillWidth: true
                        Layout.preferredHeight: 38
                        text: "Normal"
                        textSize: theme.small
                        kind: page.controller && page.controller.difficulty === "normal" ? "primary" : "secondary"
                        onClicked: page.controller.setDifficulty("normal")
                    }
                    HaiButton {
                        objectName: "difficultyHard"
                        Layout.fillWidth: true
                        Layout.preferredHeight: 38
                        text: "Difícil"
                        textSize: theme.small
                        kind: page.controller && page.controller.difficulty === "hard" ? "primary" : "secondary"
                        onClicked: page.controller.setDifficulty("hard")
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 6

                    HaiButton {
                        objectName: "train50Button"
                        Layout.fillWidth: true
                        Layout.preferredHeight: 44
                        text: "+50 ep"
                        textSize: theme.small
                        onClicked: page.controller.trainEpisodes(50)
                    }
                    HaiButton {
                        objectName: "train200Button"
                        Layout.fillWidth: true
                        Layout.preferredHeight: 44
                        text: page.controller && page.controller.difficulty === "hard" ? "+500 ep" : "+200 ep"
                        kind: "secondary"
                        textSize: theme.small
                        onClicked: page.controller.trainEpisodes(page.controller && page.controller.difficulty === "hard" ? 500 : 200)
                    }
                }

                HaiButton {
                    objectName: "playButton"
                    Layout.fillWidth: true
                    Layout.preferredHeight: 48
                    text: page.controller && page.controller.playing ? "Pausar" : "Assistir"
                    kind: page.controller && page.controller.playing ? "danger" : "success"
                    onClicked: page.controller.togglePlay()
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 6

                    HaiButton {
                        objectName: "stepButton"
                        Layout.fillWidth: true
                        Layout.preferredHeight: 42
                        text: "Passo"
                        kind: "secondary"
                        textSize: theme.small
                        onClicked: page.controller.stepOnce()
                    }
                    HaiButton {
                        objectName: "resetButton"
                        Layout.fillWidth: true
                        Layout.preferredHeight: 42
                        text: "Reiniciar"
                        kind: "secondary"
                        textSize: theme.small
                        onClicked: page.controller.reset()
                    }
                }

                HaiButton {
                    objectName: "arrowsButton"
                    Layout.fillWidth: true
                    Layout.preferredHeight: 40
                    text: (page.controller && page.controller.showArrows ? "[x] " : "[ ] ") + "Setas"
                    kind: page.controller && page.controller.showArrows ? "primary" : "secondary"
                    textSize: theme.small
                    onClicked: page.controller.toggleArrows()
                }

                Rectangle {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    radius: 16
                    color: "#F8FAFC"
                    border.width: 1
                    border.color: theme.border

                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 4

                        Label {
                            Layout.fillWidth: true
                            text: "Progresso"
                            font.pixelSize: theme.small
                            font.bold: true
                            color: theme.text
                        }

                        RowLayout {
                            Layout.fillWidth: true

                            Label {
                                objectName: "episodesLabel"
                                Layout.fillWidth: true
                                text: "Episódios"
                                font.pixelSize: theme.tiny
                                color: theme.muted
                            }
                            Label {
                                text: page.controller ? page.controller.episodes : 0
                                font.pixelSize: theme.body
                                font.bold: true
                                color: theme.text
                            }
                        }

                        RowLayout {
                            Layout.fillWidth: true

                            Label {
                                objectName: "winRateLabel"
                                Layout.fillWidth: true
                                text: "Taxa de vitória"
                                font.pixelSize: theme.tiny
                                color: theme.muted
                            }
                            Label {
                                text: (page.controller ? Math.round(page.controller.winRate) : 0) + "%"
                                font.pixelSize: theme.title
                                font.bold: true
                                color: page.controller && page.controller.winRate >= 75 ? theme.green
                                     : page.controller && page.controller.winRate >= 40 ? "#B45309"
                                     : theme.red
                            }
                        }

                        Rectangle {
                            Layout.fillWidth: true
                            Layout.preferredHeight: 10
                            radius: 5
                            color: "#E2E8F0"

                            Rectangle {
                                width: parent.width * Math.max(0, Math.min(1, (page.controller ? page.controller.winRate : 0) / 100))
                                height: parent.height
                                radius: 5
                                color: page.controller && page.controller.winRate >= 75 ? theme.green
                                     : page.controller && page.controller.winRate >= 40 ? "#F59E0B"
                                     : theme.red
                            }
                        }

                        Label {
                            Layout.fillWidth: true
                            text: "Fantasmas pegos: " + (page.controller ? page.controller.ghostDeaths : 0)
                            font.pixelSize: theme.tiny
                            color: theme.muted
                        }

                        Label {
                            objectName: "insightLabel"
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            text: page.controller ? page.controller.insight : ""
                            wrapMode: Text.Wrap
                            verticalAlignment: Text.AlignTop
                            font.pixelSize: theme.small
                            color: theme.infoFg
                        }
                    }
                }
            }
        }
    }
}
