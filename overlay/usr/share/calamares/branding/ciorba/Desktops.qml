// SPDX-License-Identifier: PolyForm-Strict-1.0.0
import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import "Desktops.js" as Desktops

ColumnLayout {
    id: page
    spacing: 8
    property string current: Desktops.current
    readonly property var choices: config.packageChoice ? config.packageChoice.split(",") : []
    readonly property var offered: Desktops.desktops.filter(function (d) { return d.id !== page.current })

    Label {
        Layout.fillWidth: true
        text: "Mai vrei un desktop în oală?"
        font.pixelSize: 22
        font.bold: true
    }
    Label {
        Layout.fillWidth: true
        wrapMode: Text.WordWrap
        text: "Poți instala și alt desktop. Îl alegi la autentificare. E nevoie de internet."
    }
    Label {
        Layout.fillWidth: true
        wrapMode: Text.WordWrap
        text: "Poți continua și fără să alegi nimic. Dacă descărcarea nu reușește, CiorbaOS se instalează oricum, cu desktopul de pe acest mediu de instalare."
    }
    ListView {
        id: list
        objectName: "desktops"
        Layout.fillWidth: true
        Layout.fillHeight: true
        clip: true
        model: page.offered
        spacing: 4
        delegate: CheckDelegate {
            width: list.width
            objectName: modelData.id
            text: modelData.name
            checked: page.choices.indexOf(modelData.id) !== -1
            onClicked: {
                var ids = page.choices.slice()
                var pos = ids.indexOf(modelData.id)
                if (pos < 0)
                    ids.push(modelData.id)
                else
                    ids.splice(pos, 1)
                config.packageChoice = ids.join(",")
            }
            background: Rectangle {
                radius: 8
                color: checked ? "#ffe0c4" : "#fff9ef"
                border.color: activeFocus || checked ? "#b8321e" : "#d9c7ab"
            }
            contentItem: Column {
                rightPadding: 44
                spacing: 3
                Text { text: modelData.name; color: "#2b1810"; font.bold: true }
                Text {
                    width: parent.width - 44
                    text: modelData.description
                    color: "#604335"
                    wrapMode: Text.WordWrap
                }
                Text {
                    objectName: modelData.id + "-warning"
                    width: parent.width - 44
                    visible: modelData.warning !== ""
                    text: modelData.warning
                    color: "#b8321e"
                    font.bold: true
                    wrapMode: Text.WordWrap
                }
            }
        }
    }
}
