// CiorbaOS installer slideshow (Calamares slideshow API 2).
// Each slide is a full-bleed picture with a caption bar. Captions are Romanian and
// nothing here jokes about the installation itself.
import QtQuick 2.0;
import calamares.slideshow 1.0;
import "Desktops.js" as Desktops

Presentation {
    id: presentation

    Timer {
        interval: 7000
        running: presentation.activatedInCalamares
        repeat: true
        onTriggered: presentation.goToNextSlide()
    }

    readonly property var edition: Desktops.desktops.filter(function (d) { return d.id === Desktops.current })[0]

    function caption(title, text) {
        return "<b>" + title + "</b><br/>" + text
    }

    // the slideshow widget is white behind the slides, which only cover its middle
    Rectangle { anchors.fill: parent; color: "#FFF4DE" }

    Slide {
        Image { anchors.fill: parent; source: "slide1.png"; fillMode: Image.PreserveAspectCrop }
        Rectangle {
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
            height: 96; color: "#CC2B1810"
            Text {
                anchors { fill: parent; margins: 18 }
                color: "#FFF4DE"; font.pixelSize: 17; wrapMode: Text.WordWrap
                verticalAlignment: Text.AlignVCenter
                text: caption(presentation.edition.name, presentation.edition.intro)
            }
        }
    }
    Slide {
        Image { anchors.fill: parent; source: "slide2.png"; fillMode: Image.PreserveAspectCrop }
        Rectangle {
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
            height: 96; color: "#CC2B1810"
            Text {
                anchors { fill: parent; margins: 18 }
                color: "#FFF4DE"; font.pixelSize: 17; wrapMode: Text.WordWrap
                verticalAlignment: Text.AlignVCenter
                text: caption("Ciorba Store", "Aplicații din Ubuntu și Flathub într-un singur loc. Fără snap-uri, cu extra smântână.")
            }
        }
    }
    Slide {
        Image { anchors.fill: parent; source: "slide3.png"; fillMode: Image.PreserveAspectCrop }
        Rectangle {
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
            height: 96; color: "#CC2B1810"
            Text {
                anchors { fill: parent; margins: 18 }
                color: "#FFF4DE"; font.pixelSize: 17; wrapMode: Text.WordWrap
                verticalAlignment: Text.AlignVCenter
                text: caption("Aproape gata", "Se copiază fișierele și se configurează sistemul. Poate dura câteva minute.")
            }
        }
    }

    function onActivate() { presentation.currentSlide = 0 }
    function onLeave() { }
}
