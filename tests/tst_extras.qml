// SPDX-License-Identifier: PolyForm-Strict-1.0.0
import QtQuick 2.15
import QtTest 1.2
import "../overlay/usr/share/calamares/branding/ciorba" as Installer

Item {
    width: 580
    height: 440
    QtObject { id: config; property string packageChoice: "" }
    Installer.Extras { id: page; anchors.fill: parent }
    Installer.Desktops { id: desktops; anchors.fill: parent; visible: false }
    TestCase {
        name: "Extras"
        when: windowShown
        function test_independent_selection() {
            var list = findChild(page, "extras")
            compare(list.count, 14)
            var one = findChild(page, "vlc")
            var two = findChild(page, "obs")
            mouseClick(one)
            mouseClick(two)
            compare(config.packageChoice, "vlc,obs")
            verify(one.checked && two.checked)
            mouseClick(one)
            compare(config.packageChoice, "obs")
            list.positionViewAtEnd()
            wait(100)
            mouseClick(findChild(page, "drivers"))
            compare(config.packageChoice, "obs,drivers")
            list.positionViewAtBeginning()
            wait(100)
            verify(findChild(page, "obs").checked)
            config.packageChoice = ""
            verify(!findChild(page, "obs").checked)
        }
    }
    TestCase {
        name: "Desktops"
        when: windowShown
        function init() {
            config.packageChoice = ""
            page.visible = false
            desktops.visible = true
        }
        function cleanup() {
            desktops.visible = false
            page.visible = true
            config.packageChoice = ""
        }
        function test_offers_only_the_other_desktop_data() {
            return [
                {tag: "bors", other: "polonic", warns: false},
                {tag: "polonic", other: "bors", warns: true}
            ]
        }
        function test_offers_only_the_other_desktop(data) {
            desktops.current = data.tag
            compare(findChild(desktops, "desktops").count, 1)
            tryVerify(function () { return findChild(desktops, data.other) !== null })
            var item = findChild(desktops, data.other)
            verify(!item.checked)
            compare(findChild(desktops, data.other + "-warning").visible, data.warns)
            mouseClick(item)
            compare(config.packageChoice, data.other)
            verify(item.checked)
            mouseClick(item)
            compare(config.packageChoice, "")
        }
    }
}
