// SPDX-License-Identifier: PolyForm-Strict-1.0.0
import QtQuick 2.15
import QtTest 1.2
import "../overlay/usr/share/calamares/branding/ciorba" as Installer

Item {
    width: 580
    height: 440
    QtObject { id: config; property string packageChoice: "" }
    Installer.Extras { id: page; anchors.fill: parent }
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
}
