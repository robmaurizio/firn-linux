/*
    Firn splash screen.

    Near-black, then the edelweiss fades in while drifting left and settles in
    the right third, with "Firn" (Jost) right behind it, all in place within
    0.75 s. No tagline: logins are fast and the splash rarely lasts a second. Plasma closes the
    splash as soon as the desktop is ready, revealing the wallpaper underneath.
    The Saal login sound is played separately by Plasma, near the end of startup.

    Sizes are designed at 720 px tall and scale with the screen.
*/
import QtQuick 2.15

Rectangle {
    id: root
    color: "#0b0f0d"

    // Set by ksplash as the session starts up; we start on our own clock instead.
    property int stage

    readonly property real u: height / 720          // design unit
    readonly property real markGap: 34 * u           // mark to text
    readonly property real slide: 28 * u             // how far the mark drifts left

    // Lay the words out by the edges of the letters themselves, not by font line
    // height, so the block sits where it looks like it sits.
    TextMetrics { id: firnInk; font: firn.font; text: firn.text }

    Item {
        id: lockup
        readonly property rect fb: firnInk.tightBoundingRect     // y is relative to the baseline
        readonly property real textBlock: fb.height
        readonly property real textLeft: mark.width + root.markGap
        width: textLeft + fb.width
        height: mark.height
        x: root.width * 0.72 - width / 2              // centred in the right third
        y: (root.height - height) / 2

        Image {
            id: mark
            source: "images/edelweiss.svg"
            height: lockup.textBlock * 1.65        // same size as with the old two-line lockup
            width: height
            sourceSize.height: height
            sourceSize.width: width
            smooth: true
            opacity: 0
            transform: Translate { id: markShift; x: root.slide }
        }

        Text {
            id: firn
            text: "Firn"
            color: "#eef2ec"
            font.family: "Jost"
            font.weight: Font.Normal
            font.pixelSize: 112 * root.u
            renderType: Text.QtRendering
            // glyphs start at textLeft, vertically centred on the flower
            x: lockup.textLeft - lockup.fb.x
            y: (lockup.height - lockup.textBlock) / 2 - (baselineOffset + lockup.fb.y)
            opacity: 0
        }
    }

    // Timeline (seconds from when the splash appears):
    //   0.00-0.45 mark fades in, drifting left until 0.60
    //   0.40-0.75 "Firn" fades in
    ParallelAnimation {
        id: intro
        running: true

        NumberAnimation { target: mark; property: "opacity"; to: 1; duration: 450; easing.type: Easing.OutQuad }
        NumberAnimation { target: markShift; property: "x"; to: 0; duration: 600; easing.type: Easing.OutCubic }
        SequentialAnimation {
            PauseAnimation { duration: 400 }
            NumberAnimation { target: firn; property: "opacity"; to: 1; duration: 350; easing.type: Easing.InOutQuad }
        }
    }
}
