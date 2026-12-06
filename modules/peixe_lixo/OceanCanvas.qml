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
        var unit = Math.min(width, height) / 215
        ctx.save()
        ctx.translate(width / 2, height / 2)
        ctx.scale(unit * (item.scale || 1), unit * (item.scale || 1))
        if (item.kind.toString().indexOf("fish") === 0)
            drawFish(ctx, item)
        else
            drawTrash(ctx, item)
        ctx.restore()
    }

    function enabledFlag(value, fallback) {
        return value === undefined ? fallback : !!value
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

    function drawFish(ctx, src) {
        var long = src.kind === "fish_long"
        var round = src.kind === "fish_round"
        var rx = long ? 74 : (round ? 58 : 66)
        var ry = long ? 30 : (round ? 44 : 38)
        var fin = enabledFlag(src.fin, true)
        var tail = enabledFlag(src.tail, true)
        var eye = enabledFlag(src.eye, true)
        var striped = !!src.stripes

        if (tail) {
            ctx.fillStyle = src.accent
            ctx.beginPath()
            ctx.moveTo(-rx + 8, 0)
            ctx.quadraticCurveTo(-rx - 30, -44, -rx - 40, -34)
            ctx.quadraticCurveTo(-rx - 54, 0, -rx - 40, 34)
            ctx.quadraticCurveTo(-rx - 30, 44, -rx + 8, 0)
            ctx.closePath()
            ctx.fill()
        }

        if (fin) {
            ctx.fillStyle = src.accent
            ctx.beginPath()
            ctx.moveTo(-rx * 0.35, -ry * 0.72)
            ctx.quadraticCurveTo(-rx * 0.05, -ry * 2.1, rx * 0.34, -ry * 0.8)
            ctx.closePath()
            ctx.fill()
            ctx.beginPath()
            ctx.moveTo(-rx * 0.2, ry * 0.76)
            ctx.quadraticCurveTo(0, ry * 1.75, rx * 0.32, ry * 0.7)
            ctx.closePath()
            ctx.fill()
        }

        fillEllipse(ctx, 0, 0, rx, ry, src.color)

        if (striped) {
            ctx.save()
            ellipsePath(ctx, 0, 0, rx, ry)
            ctx.clip()
            ctx.fillStyle = src.accent
            ctx.globalAlpha = 0.55
            for (let i = -2; i <= 2; i++) {
                let x = i * rx * 0.32
                ctx.beginPath()
                ctx.moveTo(x - 7, -ry)
                ctx.lineTo(x + 6, ry)
                ctx.lineTo(x + 18, ry)
                ctx.lineTo(x + 5, -ry)
                ctx.closePath()
                ctx.fill()
            }
            ctx.globalAlpha = 1
            ctx.restore()
        }

        if (eye) {
            var eyeSize = Math.max(7, ry * 0.2)
            fillEllipse(ctx, rx * 0.52, -ry * 0.22, eyeSize, eyeSize, "#ffffff")
            fillEllipse(ctx, rx * 0.56, -ry * 0.22, eyeSize * 0.45, eyeSize * 0.45, "#16222f")
        }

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
        else if (item.kind === "chinelo")
            drawFlipFlop(ctx, item)
        else if (item.kind === "box")
            drawBox(ctx, item)
        else if (item.kind === "straw")
            drawStraw(ctx, item)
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
        if (item.stripes) {
            ctx.globalAlpha = 0.55
            ctx.fillRect(-32, -48, 64, 12)
            ctx.fillRect(-32, 38, 64, 12)
            ctx.globalAlpha = 1
        }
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
        ctx.globalAlpha = 0.4
        ctx.strokeStyle = "#ffffff"
        ctx.lineWidth = 4
        ctx.beginPath()
        ctx.moveTo(-18, 20)
        ctx.quadraticCurveTo(0, 38, 20, 18)
        ctx.stroke()
        ctx.globalAlpha = 1
    }

    function drawFlipFlop(ctx, item) {
        ctx.save()
        ctx.rotate(-0.18)
        fillEllipse(ctx, 0, 6, 38, 76, item.color)
        ctx.strokeStyle = item.accent
        ctx.lineWidth = 11
        ctx.lineCap = "round"
        ctx.beginPath()
        ctx.moveTo(-20, -34)
        ctx.quadraticCurveTo(0, -2, 20, -34)
        ctx.stroke()
        ctx.beginPath()
        ctx.moveTo(0, -2)
        ctx.lineTo(0, 26)
        ctx.stroke()
        ctx.globalAlpha = 0.35
        ctx.strokeStyle = "#ffffff"
        ctx.lineWidth = 4
        ctx.beginPath()
        ctx.moveTo(-22, 46)
        ctx.quadraticCurveTo(0, 58, 22, 46)
        ctx.stroke()
        ctx.globalAlpha = 1
        ctx.restore()
    }

    function drawBox(ctx, item) {
        ctx.fillStyle = item.color
        ctx.fillRect(-54, -46, 108, 96)
        ctx.fillStyle = item.accent
        ctx.fillRect(-54, -46, 108, 18)
        ctx.fillRect(-8, -46, 16, 96)
        ctx.globalAlpha = 0.35
        ctx.fillStyle = "#ffffff"
        ctx.fillRect(-46, -20, 12, 62)
        ctx.globalAlpha = 1
        ctx.strokeStyle = item.accent
        ctx.lineWidth = 4
        ctx.beginPath()
        ctx.moveTo(-54, 50)
        ctx.lineTo(54, 50)
        ctx.stroke()
    }

    function drawStraw(ctx, item) {
        ctx.strokeStyle = item.color
        ctx.lineWidth = 20
        ctx.lineCap = "round"
        ctx.beginPath()
        ctx.moveTo(-44, 82)
        ctx.lineTo(-44, -18)
        ctx.quadraticCurveTo(-44, -62, 0, -62)
        ctx.lineTo(36, -62)
        ctx.stroke()
        if (item.stripes) {
            ctx.strokeStyle = item.accent
            ctx.lineWidth = 20
            ctx.setLineDash([9, 17])
            ctx.beginPath()
            ctx.moveTo(-44, 82)
            ctx.lineTo(-44, -18)
            ctx.quadraticCurveTo(-44, -62, 0, -62)
            ctx.lineTo(36, -62)
            ctx.stroke()
            ctx.setLineDash([])
        }
        ctx.strokeStyle = item.accent
        ctx.lineWidth = 6
        ctx.beginPath()
        ctx.moveTo(28, -72)
        ctx.lineTo(28, -52)
        ctx.stroke()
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
        fillEllipse(ctx, 0, 0, 34, 34, "#0f172a")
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
