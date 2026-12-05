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
        anchors.leftMargin: 16
        anchors.rightMargin: 16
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
            spacing: 12

            ColumnLayout {
                Layout.preferredWidth: 310
                Layout.maximumWidth: 310
                Layout.fillWidth: false
                Layout.fillHeight: true
                spacing: 2

                Label {
                    Layout.fillWidth: true
                    text: "Recompensas"
                    wrapMode: Text.Wrap
                    font.pixelSize: theme.small
                    font.bold: true
                    color: theme.text
                }

                HaiButton {
                    objectName: "rewardCoin"
                    Layout.fillWidth: true
                    text: (page.controller && page.controller.rewardCoin ? "✓ " : "  ") + "Pegar moeda  +10"
                    kind: page.controller && page.controller.rewardCoin ? "primary" : "secondary"
                    textSize: theme.small
                    onClicked: page.controller.toggleReward("coin")
                }
                HaiButton {
                    objectName: "rewardGhost"
                    Layout.fillWidth: true
                    text: (page.controller && page.controller.rewardGhost ? "✓ " : "  ") + "Evitar fantasma  -20"
                    kind: page.controller && page.controller.rewardGhost ? "primary" : "secondary"
                    textSize: theme.small
                    onClicked: page.controller.toggleReward("ghost")
                }
                HaiButton {
                    objectName: "rewardStep"
                    Layout.fillWidth: true
                    text: (page.controller && page.controller.rewardStep ? "✓ " : "  ") + "Custo do passo  -1"
                    kind: page.controller && page.controller.rewardStep ? "primary" : "secondary"
                    textSize: theme.small
                    onClicked: page.controller.toggleReward("step_cost")
                }
                HaiButton {
                    objectName: "rewardWander"
                    Layout.fillWidth: true
                    text: (page.controller && page.controller.rewardWander ? "✓ " : "  ") + "Passear  +4"
                    kind: page.controller && page.controller.rewardWander ? "primary" : "secondary"
                    textSize: theme.small
                    onClicked: page.controller.toggleReward("wander")
                }
                HaiButton {
                    objectName: "rewardWall"
                    Layout.fillWidth: true
                    text: (page.controller && page.controller.rewardWall ? "✓ " : "  ") + "Bater na parede  -5"
                    kind: page.controller && page.controller.rewardWall ? "primary" : "secondary"
                    textSize: theme.small
                    onClicked: page.controller.toggleReward("wall_penalty")
                }

                Label {
                    Layout.fillWidth: true
                    Layout.topMargin: 4
                    text: "Presets rápidos"
                    wrapMode: Text.Wrap
                    font.pixelSize: theme.small
                    font.bold: true
                    color: theme.text
                }

                HaiButton {
                    objectName: "presetIdeal"
                    Layout.fillWidth: true
                    text: "Objetivo ideal"
                    kind: "secondary"
                    textSize: theme.small
                    onClicked: page.controller.applyPreset("Objetivo ideal")
                }
                HaiButton {
                    objectName: "presetWander"
                    Layout.fillWidth: true
                    text: "Só passear (ruim)"
                    kind: "secondary"
                    textSize: theme.small
                    onClicked: page.controller.applyPreset("Só passear (ruim)")
                }
                HaiButton {
                    objectName: "presetNofear"
                    Layout.fillWidth: true
                    text: "Sem medo do fantasma"
                    kind: "secondary"
                    textSize: theme.small
                    onClicked: page.controller.applyPreset("Sem medo do fantasma")
                }

                Label {
                    Layout.fillWidth: true
                    Layout.topMargin: 4
                    text: "Exploração (ε)"
                    wrapMode: Text.Wrap
                    font.pixelSize: theme.small
                    font.bold: true
                    color: theme.text
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 4

                    HaiButton {
                        objectName: "epsilonLow"
                        Layout.fillWidth: true
                        text: "Baixa 10%"
                        kind: page.controller && page.controller.epsilon <= 0.1 ? "primary" : "secondary"
                        textSize: theme.tiny
                        leftPadding: 6
                        rightPadding: 6
                        onClicked: page.controller.setEpsilon(0.1)
                    }
                    HaiButton {
                        objectName: "epsilonMedium"
                        Layout.fillWidth: true
                        text: "Média 30%"
                        kind: page.controller && page.controller.epsilon > 0.1 && page.controller.epsilon <= 0.3 ? "primary" : "secondary"
                        textSize: theme.tiny
                        leftPadding: 6
                        rightPadding: 6
                        onClicked: page.controller.setEpsilon(0.3)
                    }
                    HaiButton {
                        objectName: "epsilonHigh"
                        Layout.fillWidth: true
                        text: "Alta 70%"
                        kind: page.controller && page.controller.epsilon > 0.3 ? "primary" : "secondary"
                        textSize: theme.tiny
                        leftPadding: 6
                        rightPadding: 6
                        onClicked: page.controller.setEpsilon(0.7)
                    }
                }

                Item { Layout.fillHeight: true }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                color: theme.card
                radius: 12
                border.width: 1
                border.color: theme.border

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 10
                    spacing: 4

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 6

                        Rectangle {
                            width: 12
                            height: 12
                            radius: 6
                            color: "#facc15"
                        }
                        Label {
                            text: "Pac-Man"
                            font.pixelSize: theme.small
                            color: theme.text
                        }
                        Label {
                            text: "·"
                            font.pixelSize: theme.small
                            color: theme.muted
                        }
                        Rectangle {
                            width: 12
                            height: 12
                            radius: 6
                            color: "#f59e0b"
                        }
                        Label {
                            text: "Moeda"
                            font.pixelSize: theme.small
                            color: theme.text
                        }
                        Label {
                            text: "·"
                            font.pixelSize: theme.small
                            color: theme.muted
                        }
                        Rectangle {
                            width: 12
                            height: 12
                            radius: 6
                            color: theme.red
                        }
                        Label {
                            text: "Fantasma"
                            font.pixelSize: theme.small
                            color: theme.text
                        }
                        Item { Layout.fillWidth: true }
                    }

                    Item {
                        Layout.fillWidth: true
                        Layout.fillHeight: true

                        Canvas {
                            id: maze
                            objectName: "mazeCanvas"
                            anchors.centerIn: parent
                            width: Math.max(0, Math.min(parent.width, parent.height))
                            height: width
                            property var grid: page.controller ? page.controller.gridData : null
                            property bool arrowsOn: page.controller ? page.controller.showArrows : false
                            onGridChanged: requestPaint()
                            onArrowsOnChanged: requestPaint()
                            onWidthChanged: requestPaint()

                            onPaint: {
                                var ctx = getContext("2d")
                                ctx.clearRect(0, 0, width, height)
                                if (width <= 0)
                                    return
                                var info = grid
                                if (!info || !info.size)
                                    return
                                var n = info.size
                                var cell = width / n
                                var i, j
                                for (i = 0; i < n; i++) {
                                    for (j = 0; j < n; j++) {
                                        var x = j * cell
                                        var y = i * cell
                                        if (info.walls[i][j]) {
                                            ctx.fillStyle = theme.muted
                                            ctx.fillRect(x + 1, y + 1, cell - 2, cell - 2)
                                        } else {
                                            ctx.fillStyle = theme.card
                                            ctx.fillRect(x, y, cell, cell)
                                            ctx.strokeStyle = theme.divider
                                            ctx.lineWidth = 1
                                            ctx.strokeRect(x + 0.5, y + 0.5, cell - 1, cell - 1)
                                        }
                                    }
                                }
                                var trail = info.trail || []
                                ctx.fillStyle = theme.blue
                                ctx.globalAlpha = 0.16
                                for (i = 0; i < trail.length; i++) {
                                    ctx.beginPath()
                                    ctx.arc((trail[i][1] + 0.5) * cell, (trail[i][0] + 0.5) * cell, cell * 0.26, 0, Math.PI * 2)
                                    ctx.fill()
                                }
                                ctx.globalAlpha = 1
                                if (arrowsOn) {
                                    ctx.fillStyle = theme.blue
                                    ctx.textAlign = "center"
                                    ctx.textBaseline = "middle"
                                    ctx.font = "bold " + Math.max(8, Math.round(cell * 0.34)) + "px sans-serif"
                                    for (i = 0; i < n; i++) {
                                        for (j = 0; j < n; j++) {
                                            var arrow = info.arrows[i][j]
                                            if (arrow)
                                                ctx.fillText(arrow, (j + 0.5) * cell, (i + 0.52) * cell)
                                        }
                                    }
                                }
                                var coinX = (info.coin[1] + 0.5) * cell
                                var coinY = (info.coin[0] + 0.5) * cell
                                ctx.fillStyle = "#f59e0b"
                                ctx.beginPath()
                                ctx.arc(coinX, coinY, cell * 0.19, 0, Math.PI * 2)
                                ctx.fill()
                                ctx.fillStyle = "#fde68a"
                                ctx.beginPath()
                                ctx.arc(coinX - cell * 0.06, coinY - cell * 0.06, cell * 0.07, 0, Math.PI * 2)
                                ctx.fill()
                                var ghostX = (info.ghost[1] + 0.5) * cell
                                var ghostY = (info.ghost[0] + 0.5) * cell
                                ctx.fillStyle = theme.red
                                ctx.beginPath()
                                ctx.arc(ghostX, ghostY, cell * 0.28, Math.PI, 0)
                                ctx.lineTo(ghostX + cell * 0.28, ghostY + cell * 0.24)
                                ctx.lineTo(ghostX - cell * 0.28, ghostY + cell * 0.24)
                                ctx.closePath()
                                ctx.fill()
                                ctx.fillStyle = "#ffffff"
                                ctx.beginPath()
                                ctx.arc(ghostX - cell * 0.1, ghostY - cell * 0.02, cell * 0.07, 0, Math.PI * 2)
                                ctx.arc(ghostX + cell * 0.1, ghostY - cell * 0.02, cell * 0.07, 0, Math.PI * 2)
                                ctx.fill()
                                var agentX = (info.agent[1] + 0.5) * cell
                                var agentY = (info.agent[0] + 0.5) * cell
                                ctx.fillStyle = "#facc15"
                                ctx.beginPath()
                                ctx.moveTo(agentX, agentY)
                                ctx.arc(agentX, agentY, cell * 0.3, Math.PI * 0.22, Math.PI * 1.78)
                                ctx.closePath()
                                ctx.fill()
                            }
                        }
                    }

                    Label {
                        objectName: "arrowsHint"
                        Layout.fillWidth: true
                        visible: page.controller && page.controller.showArrows
                        text: "Setas = direção preferida pela IA"
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.Wrap
                        font.pixelSize: theme.small
                        color: theme.muted
                    }
                }
            }

            ColumnLayout {
                Layout.preferredWidth: 250
                Layout.maximumWidth: 250
                Layout.fillWidth: false
                Layout.fillHeight: true
                spacing: 6

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 6
                    HaiButton {
                        objectName: "train50Button"
                        Layout.fillWidth: true
                        text: "+50 episódios"
                        textSize: theme.tiny
                        leftPadding: 6
                        rightPadding: 6
                        onClicked: page.controller.trainEpisodes(50)
                    }
                    HaiButton {
                        objectName: "train300Button"
                        Layout.fillWidth: true
                        text: "+300 episódios"
                        kind: "secondary"
                        textSize: theme.tiny
                        leftPadding: 6
                        rightPadding: 6
                        onClicked: page.controller.trainEpisodes(300)
                    }
                }

                HaiButton {
                    objectName: "playButton"
                    Layout.fillWidth: true
                    text: page.controller && page.controller.playing ? "⏸ Pausar" : "▶ Assistir"
                    kind: page.controller && page.controller.playing ? "danger" : "success"
                    onClicked: page.controller.togglePlay()
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 6
                    HaiButton {
                        objectName: "stepButton"
                        Layout.fillWidth: true
                        text: "Passo"
                        kind: "secondary"
                        onClicked: page.controller.stepOnce()
                    }
                    HaiButton {
                        objectName: "resetButton"
                        Layout.fillWidth: true
                        text: "Reiniciar"
                        kind: "secondary"
                        onClicked: page.controller.reset()
                    }
                }

                HaiButton {
                    objectName: "arrowsButton"
                    Layout.fillWidth: true
                    text: page.controller && page.controller.showArrows ? "✓ Mostrar setas" : "Mostrar setas"
                    kind: page.controller && page.controller.showArrows ? "primary" : "secondary"
                    onClicked: page.controller.toggleArrows()
                }

                Rectangle {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    color: theme.infoBg
                    radius: 12
                    border.width: 1
                    border.color: theme.border

                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 6

                        Label {
                            objectName: "episodesLabel"
                            Layout.fillWidth: true
                            text: "Episódios: " + (page.controller ? page.controller.episodes : 0)
                            font.pixelSize: theme.body
                            color: theme.text
                        }
                        Label {
                            objectName: "avgRewardLabel"
                            Layout.fillWidth: true
                            text: "Média (20 ep.): " + (page.controller ? Number(page.controller.avgReward).toFixed(1).replace(".", ",") : "0,0")
                            wrapMode: Text.Wrap
                            font.pixelSize: theme.body
                            color: theme.text
                        }
                        Label {
                            objectName: "winRateLabel"
                            Layout.fillWidth: true
                            text: "Sucesso: " + (page.controller ? Math.round(page.controller.winRate) : 0) + "%"
                            font.pixelSize: theme.body
                            color: theme.text
                        }
                        Label {
                            objectName: "insightLabel"
                            Layout.fillWidth: true
                            text: page.controller ? page.controller.insight : ""
                            wrapMode: Text.Wrap
                            font.pixelSize: theme.small
                            color: theme.infoFg
                        }
                        Item { Layout.fillHeight: true }
                    }
                }
            }
        }
    }
}
