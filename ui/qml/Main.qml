import QtQuick
import QtQuick.Controls
import Hai

ApplicationWindow {
    id: window

    title: "HAI - IA na Educação"
    width: app.windowWidth
    height: app.windowHeight
    minimumWidth: 640
    minimumHeight: 400
    visible: true
    visibility: app.fullscreen ? Window.FullScreen : Window.Windowed
    color: theme.bg
    font.pixelSize: theme.body

    onClosing: (close) => {
        close.accepted = false
        app.quit()
    }

    Shortcut {
        sequence: "F11"
        context: Qt.ApplicationShortcut
        onActivated: app.fullscreen = !app.fullscreen
    }

    Item {
        id: content
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        height: parent.height - (keyboard.item && keyboard.item.shown ? keyboard.item.height : 0)

        AppBar {
            id: appBar
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: parent.top
            z: 10
        }

        StackView {
            id: stack
            objectName: "stack"
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: appBar.bottom
            anchors.bottom: parent.bottom
            initialItem: MenuPage {}

            pushEnter: Transition {
                NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 150 }
                NumberAnimation { property: "x"; from: 24; to: 0; duration: 150; easing.type: Easing.OutCubic }
            }
            pushExit: Transition { NumberAnimation { property: "opacity"; from: 1; to: 0; duration: 150 } }
            popEnter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 150 } }
            popExit: Transition { NumberAnimation { property: "opacity"; from: 1; to: 0; duration: 120 } }
        }
    }

    Loader {
        id: keyboard
        objectName: "keyboardLoader"
        active: app.onScreenKeyboard
        source: "Keyboard.qml"
        width: parent.width
        y: parent.height - (item && item.shown ? item.height : 0)
        z: 100
    }

    Connections {
        target: app
        function onPagePushed(url, controller) {
            stack.push(url, { "controller": controller })
        }
        function onPagePopped() {
            Qt.inputMethod.hide()
            stack.pop(null)
        }
    }
}
