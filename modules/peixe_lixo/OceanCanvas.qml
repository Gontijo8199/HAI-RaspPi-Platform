import QtQuick

Canvas {
    id: canvas

    property var item: ({})

    onItemChanged: requestPaint()
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()

    onPaint: {
        var ctx = getContext("2d")
        ctx.clearRect(0, 0, width, height)
        if (!item || !item.kind)
            return
        var unit = Math.min(width, height) / 240
        ctx.save()
        ctx.translate(width / 2, height / 2)
        ctx.scale(unit * (item.scale || 1), unit * (item.scale || 1))
        if (item.kind.toString().indexOf("fish") === 0)
            drawFish(ctx, item)
        else
            drawTrash(ctx, item)
        ctx.restore()
    }

    function ellipsePath(ctx, cx, cy, rx, ry) {
        ctx.save()
        ctx.translate(cx, cy)
        ctx.scale(rx, ry)
        ctx.beginPath()
        ctx.arc(0, 0, 1, 0, Math.PI * 2)
        ctx.restore()
    }

    function fillEllipse(ctx, cx, cy, rx, ry, color) {
        ellipsePath(ctx, cx, cy, rx, ry)
        ctx.fillStyle = color
        ctx.fill()
    }

    function roundRect(ctx, x, y, w, h, r, color) {
        ctx.beginPath()
        ctx.moveTo(x + r, y)
        ctx.lineTo(x + w - r, y)
        ctx.quadraticCurveTo(x + w, y, x + w, y + r)
        ctx.lineTo(x + w, y + h - r)
        ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h)
        ctx.lineTo(x + r, y + h)
        ctx.quadraticCurveTo(x, y + h, x, y + h - r)
        ctx.lineTo(x, y + r)
        ctx.quadraticCurveTo(x, y, x + r, y)
        ctx.closePath()
        ctx.fillStyle = color
        ctx.fill()
    }

    function drawFish(ctx, item) {
        var long = item.kind === "fish_long"
        var round = item.kind === "fish_round"
        var rx = long ? 72 : (round ? 58 : 64)
        var ry = long ? 30 : (round ? 42 : 36)

        ctx.fillStyle = item.accent
        ctx.beginPath()
        ctx.moveTo(-rx + 10, 0)
        ctx.quadraticCurveTo(-rx - 30, -42, -rx - 38, -32)
        ctx.quadraticCurveTo(-rx - 52, 0, -rx - 38, 32)
        ctx.quadraticCurveTo(-rx - 30, 42, -rx + 10, 0)
        ctx.closePath()
        ctx.fill()

        ctx.beginPath()
        ctx.moveTo(-rx * 0.35, -ry * 0.75)
        ctx.quadraticCurveTo(-rx * 0.1, -ry * 2.0, rx * 0.3, -ry * 0.85)
        ctx.closePath()
        ctx.fill()

        ctx.beginPath()
        ctx.moveTo(-rx * 0.15, ry * 0.8)
        ctx.quadraticCurveTo(0, ry * 1.7, rx * 0.35, ry * 0.75)
        ctx.closePath()
        ctx.fill()

        fillEllipse(ctx, 0, 0, rx, ry, item.color)

        ctx.save()
        ellipsePath(ctx, 0, 0, rx, ry)
        ctx.clip()
        ctx.fillStyle = item.accent
        ctx.globalAlpha = 0.5
        for (let i = -2; i <= 2; i++) {
            let x = i * rx * 0.32
            ctx.beginPath()
            ctx.moveTo(x - 7, -ry)
            ctx.lineTo(x + 5, ry)
            ctx.lineTo(x + 17, ry)
            ctx.lineTo(x + 5, -ry)
            ctx.closePath()
            ctx.fill()
        }
        ctx.globalAlpha = 1
        ctx.restore()

        var eye = Math.max(7, ry * 0.2)
        fillEllipse(ctx, rx * 0.52, -ry * 0.22, eye, eye, "#ffffff")
        fillEllipse(ctx, rx * 0.56, -ry * 0.22, eye * 0.45, eye * 0.45, "#16222f")

        ctx.strokeStyle = "#16222f"
        ctx.lineWidth = 3
        ctx.beginPath()
        ctx.arc(rx * 0.78, ry * 0.2, 7, 0.1, Math.PI * 0.7)
        ctx.stroke()
    }

    function drawTrash(ctx, item) {
        if (item.kind === "bottle")
            drawBottle(ctx, item)
        else if (item.kind === "can")
            drawCan(ctx, item)
        else if (item.kind === "bag")
            drawBag(ctx, item)
        else if (item.kind === "tire")
            drawTire(ctx, item)
        else if (item.kind === "cup")
            drawCup(ctx, item)
        else
            drawBoot(ctx, item)
    }

    function drawBottle(ctx, item) {
        roundRect(ctx, -34, -42, 68, 112, 14, item.color)
        ctx.fillStyle = item.color
        ctx.fillRect(-14, -82, 28, 42)
        ctx.fillStyle = item.accent
        ctx.fillRect(-18, -96, 36, 14)
        ctx.fillRect(-34, 18, 68, 30)
        ctx.globalAlpha = 0.35
        roundRect(ctx, -26, -32, 10, 90, 5, "#ffffff")
        ctx.globalAlpha = 1
    }

    function drawCan(ctx, item) {
        ctx.fillStyle = item.color
        ctx.fillRect(-32, -66, 64, 132)
        fillEllipse(ctx, 0, -66, 32, 12, item.accent)
        fillEllipse(ctx, 0, 66, 32, 12, item.accent)
        ctx.fillStyle = item.accent
        ctx.fillRect(-32, -8, 64, 24)
        ctx.fillStyle = "#ffffff"
        ctx.globalAlpha = 0.3
        ctx.fillRect(-22, -54, 9, 112)
        ctx.globalAlpha = 1
    }

    function drawBag(ctx, item) {
        ctx.fillStyle = item.color
        ctx.beginPath()
        ctx.moveTo(-52, -34)
        ctx.quadraticCurveTo(-70, 10, -58, 52)
        ctx.quadraticCurveTo(-30, 76, 0, 68)
        ctx.quadraticCurveTo(30, 76, 58, 52)
        ctx.quadraticCurveTo(70, 10, 52, -34)
        ctx.quadraticCurveTo(30, -52, 0, -52)
        ctx.quadraticCurveTo(-30, -52, -52, -34)
        ctx.closePath()
        ctx.fill()
        ctx.strokeStyle = item.accent
        ctx.lineWidth = 8
        ctx.beginPath()
        ctx.arc(-22, -52, 17, Math.PI, 0)
        ctx.stroke()
        ctx.beginPath()
        ctx.arc(22, -52, 17, Math.PI, 0)
        ctx.stroke()
        ctx.globalAlpha = 0.35
        ctx.strokeStyle = "#ffffff"
        ctx.lineWidth = 4
        ctx.beginPath()
        ctx.moveTo(-18, 20)
        ctx.quadraticCurveTo(0, 38, 20, 18)
        ctx.stroke()
        ctx.globalAlpha = 1
    }

    function drawTire(ctx, item) {
        ctx.strokeStyle = item.color
        ctx.lineWidth = 36
        ctx.beginPath()
        ctx.arc(0, 0, 55, 0, Math.PI * 2)
        ctx.stroke()
        ctx.fillStyle = item.accent
        for (let i = 0; i < 12; i++) {
            ctx.save()
            ctx.rotate(i * Math.PI / 6)
            ctx.fillRect(-6, -76, 12, 9)
            ctx.restore()
        }
    }

    function drawCup(ctx, item) {
        ctx.strokeStyle = item.accent
        ctx.lineWidth = 8
        ctx.beginPath()
        ctx.moveTo(12, -56)
        ctx.lineTo(28, -102)
        ctx.stroke()
        ctx.fillStyle = item.color
        ctx.beginPath()
        ctx.moveTo(-38, -44)
        ctx.lineTo(38, -44)
        ctx.lineTo(28, 72)
        ctx.lineTo(-28, 72)
        ctx.closePath()
        ctx.fill()
        ctx.fillStyle = item.accent
        ctx.fillRect(-44, -58, 88, 15)
        ctx.globalAlpha = 0.45
        ctx.fillStyle = "#ffffff"
        ctx.fillRect(-22, -34, 9, 92)
        ctx.globalAlpha = 1
    }

    function drawBoot(ctx, item) {
        ctx.fillStyle = item.color
        ctx.beginPath()
        ctx.moveTo(-36, -82)
        ctx.lineTo(22, -82)
        ctx.lineTo(22, 8)
        ctx.quadraticCurveTo(52, 10, 68, 26)
        ctx.quadraticCurveTo(88, 48, 58, 62)
        ctx.lineTo(-36, 62)
        ctx.closePath()
        ctx.fill()
        ctx.fillStyle = item.accent
        ctx.fillRect(-40, -88, 66, 14)
        roundRect(ctx, -42, 50, 122, 18, 9, item.accent)
    }
}
