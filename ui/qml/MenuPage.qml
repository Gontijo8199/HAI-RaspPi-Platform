import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Hai

Item {
    id: page
    objectName: "menuPage"

    property string selectedCategory: "Tudo"

    readonly property var availableCategories: {
        var order = ["Visão", "Linguagem", "ML", "Agentes"]
        var present = {}
        for (var i = 0; i < app.modules.length; i++) {
            var cat = app.modules[i].category || ""
            if (cat && cat !== "Outros") present[cat] = true
        }
        var result = []
        for (var j = 0; j < order.length; j++) {
            if (present[order[j]]) result.push(order[j])
        }
        return result.length > 1 ? ["Tudo"].concat(result) : []
    }

    readonly property var visibleModules: {
        if (selectedCategory === "Tudo" || availableCategories.length === 0) return app.modules
        var out = []
        for (var i = 0; i < app.modules.length; i++) {
            if (app.modules[i].category === selectedCategory) out.push(app.modules[i])
        }
        return out
    }

    readonly property int count: visibleModules.length
    readonly property bool hero: app.modules.length === 1
    readonly property int columns: Math.max(1, Math.min(3, count))

    ColumnLayout {
        anchors.fill: parent
        anchors.leftMargin: 28
        anchors.rightMargin: 28
        anchors.topMargin: 18
        anchors.bottomMargin: 16
        spacing: 14

        RowLayout {
            Layout.fillWidth: true
            spacing: 12

            ColumnLayout {
                spacing: 2

                Label {
                    text: "Laboratórios"
                    font.pixelSize: theme.title
                    font.weight: Font.DemiBold
                    color: theme.text
                }

                Label {
                    visible: app.modules.length > 0
                    text: page.count === 1
                        ? "1 atividade disponível"
                        : page.count + " atividades interativas"
                    font.pixelSize: theme.small
                    color: theme.muted
                }
            }

            Item { Layout.fillWidth: true }

            Row {
                visible: page.availableCategories.length > 0
                spacing: 6

                Repeater {
                    model: page.availableCategories

                    AbstractButton {
                        id: chip
                        required property string modelData
                        readonly property bool active: page.selectedCategory === modelData
                        text: modelData
                        implicitHeight: 34
                        implicitWidth: chipLabel.implicitWidth + 24
                        focusPolicy: Qt.TabFocus
                        onClicked: page.selectedCategory = modelData

                        background: Rectangle {
                            radius: 17
                            color: chip.active ? theme.blue : (chip.down ? theme.pressed : theme.card)
                            border.width: chip.visualFocus ? 2 : 1
                            border.color: chip.visualFocus ? theme.focusRing : (chip.active ? theme.blue : theme.divider)
                        }

                        contentItem: Label {
                            id: chipLabel
                            text: chip.text
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                            font.pixelSize: theme.small
                            font.weight: chip.active ? Font.DemiBold : Font.Medium
                            color: chip.active ? "#ffffff" : theme.text
                        }
                    }
                }
            }
        }

        Flickable {
            id: scroller
            objectName: "menuScroll"
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            contentWidth: width
            contentHeight: Math.max(height, grid.implicitHeight + 16)
            boundsBehavior: Flickable.StopAtBounds
            interactive: contentHeight > height
            ScrollIndicator.vertical: ScrollIndicator {}

            Grid {
                id: grid
                anchors.horizontalCenter: parent.horizontalCenter
                y: page.hero ? Math.max(0, (scroller.height - implicitHeight) / 2) : 6
                columns: page.columns
                spacing: 16

                Repeater {
                    model: page.visibleModules
                    ModuleCard {
                        objectName: "card_" + modelData.id
                        module: modelData
                        hero: page.hero
                        onClicked: app.open(modelData.id)
                    }
                }
            }
        }

        Label {
            objectName: "menuMessage"
            Layout.fillWidth: true
            visible: app.menuMessage !== ""
            text: "⚠ " + app.menuMessage
            wrapMode: Text.Wrap
            font.pixelSize: theme.body
            color: theme.errorFg
            padding: 12
            leftPadding: 16
            background: Rectangle { color: theme.errorBg; radius: 10 }
        }
    }
}
