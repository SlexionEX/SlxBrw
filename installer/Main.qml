import QtQuick
import QtQuick.Window
import QtQuick.Effects
import QtQuick.Dialogs

Window {
    id: root
    width: 1060
    height: 700
    minimumWidth: 1000
    minimumHeight: 680
    visible: true
    title: qsTr("Slexion Browser 安装程序")
    flags: Qt.Window | Qt.FramelessWindowHint
    // Translucent surface: the visible shape is whatever QML paints, so the
    // rounded corners are GPU-rasterised geometry instead of a 1-bit window
    // region, which is what caused the stair-stepped edges before.
    color: "transparent"

    readonly property int cornerRadius: 10

    readonly property color cyan: "#22e6ff"
    readonly property color deepCyan: "#0b8fb0"
    readonly property color magenta: "#ff2d7a"
    readonly property color ink: "#dbf7ff"
    readonly property color dim: "#61879a"
    readonly property color panelBorder: Qt.rgba(34/255, 230/255, 255/255, 0.24)

    // ---------------------------------------------------------------- backdrop
    Rectangle {
        anchors.fill: parent
        radius: root.cornerRadius
        antialiasing: true
        gradient: Gradient {
            GradientStop { position: 0.0; color: "#04070d" }
            GradientStop { position: 0.55; color: "#061019" }
            GradientStop { position: 1.0; color: "#040a10" }
        }
    }

    Canvas {
        id: grid
        // Inset by the corner radius: this canvas paints full-bleed perspective
        // lines and its corner pixels would land outside the rounded shape,
        // poking through the transparent corner as thin slivers.
        anchors.fill: parent
        anchors.margins: root.cornerRadius
        onPaint: {
            var ctx = getContext("2d");
            ctx.reset();
            var w = width;
            var h = height;
            var horizon = h * 0.24;
            var vanishX = w * 0.5;

            ctx.lineWidth = 1;
            ctx.strokeStyle = "rgba(34, 230, 255, 0.10)";
            for (var i = -12; i <= 12; i++) {
                ctx.beginPath();
                ctx.moveTo(vanishX, horizon);
                ctx.lineTo(vanishX + i * (w / 9.0), h);
                ctx.stroke();
            }
            for (var k = 1; k <= 15; k++) {
                var t = k / 15.0;
                var y = horizon + (h - horizon) * Math.pow(t, 2.3);
                ctx.strokeStyle = "rgba(34, 230, 255, " + (0.04 + 0.09 * t).toFixed(3) + ")";
                ctx.beginPath();
                ctx.moveTo(0, y);
                ctx.lineTo(w, y);
                ctx.stroke();
            }
        }
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
    }

    Rectangle {
        width: parent.width
        height: 220
        y: parent.height * 0.24 - height * 0.75
        gradient: Gradient {
            GradientStop { position: 0.0; color: "transparent" }
            GradientStop { position: 0.55; color: Qt.rgba(12/255, 96/255, 128/255, 0.10) }
            GradientStop { position: 0.82; color: Qt.rgba(34/255, 230/255, 255/255, 0.16) }
            GradientStop { position: 1.0; color: "transparent" }
        }
    }

    // ---- scanline (a single travelling line; more than one reads as noise)
    Item {
        id: scanline
        // Kept inside the rounded shape so the beam does not paint across the
        // transparent corner triangles while it sweeps past them.
        x: root.cornerRadius
        width: root.width - root.cornerRadius * 2
        height: 150
        y: -200

        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0.00; color: "transparent" }
                GradientStop { position: 0.62; color: Qt.rgba(34/255, 230/255, 255/255, 0.03) }
                GradientStop { position: 0.92; color: Qt.rgba(64/255, 240/255, 255/255, 0.10) }
                GradientStop { position: 1.00; color: Qt.rgba(180/255, 250/255, 255/255, 0.24) }
            }
        }
        Rectangle {
            width: parent.width
            height: 1
            anchors.bottom: parent.bottom
            color: Qt.rgba(190/255, 252/255, 255/255, 0.55)
        }
        Rectangle {
            width: parent.width
            height: 10
            anchors.bottom: parent.bottom
            gradient: Gradient {
                GradientStop { position: 0.0; color: Qt.rgba(34/255, 230/255, 255/255, 0.12) }
                GradientStop { position: 1.0; color: "transparent" }
            }
        }

        SequentialAnimation on y {
            loops: Animation.Infinite
            running: true
            PauseAnimation { duration: 1200 }
            NumberAnimation {
                from: -200
                to: root.height + 200
                duration: 4200
                easing.type: Easing.Linear
            }
        }
    }

    Rectangle {
        anchors.fill: parent
        radius: root.cornerRadius
        antialiasing: true
        color: "#8ff6ff"
        opacity: 0.0
        SequentialAnimation on opacity {
            loops: Animation.Infinite
            NumberAnimation { to: 0.015; duration: 90 }
            NumberAnimation { to: 0.0; duration: 140 }
            PauseAnimation { duration: 1800 }
            NumberAnimation { to: 0.010; duration: 70 }
            NumberAnimation { to: 0.0; duration: 220 }
            PauseAnimation { duration: 3200 }
        }
    }

    Rectangle {
        anchors.fill: parent
        radius: root.cornerRadius
        antialiasing: true
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0.0; color: Qt.rgba(0, 0, 0, 0.55) }
            GradientStop { position: 0.18; color: "transparent" }
            GradientStop { position: 0.82; color: "transparent" }
            GradientStop { position: 1.0; color: Qt.rgba(0, 0, 0, 0.55) }
        }
    }

    Rectangle {
        anchors.fill: parent
        color: "transparent"
        radius: 10
        antialiasing: true
        border.width: 1
        border.color: Qt.rgba(34/255, 230/255, 255/255, 0.35)
    }

    // ------------------------------------------------------------------ header
    Item {
        id: header
        width: parent.width
        height: 86

        Rectangle {
            anchors.fill: parent
            // Only the top corners meet the window edge; rounding the bottom
            // ones would notch the seam where the header band ends.
            topLeftRadius: root.cornerRadius
            topRightRadius: root.cornerRadius
            antialiasing: true
            gradient: Gradient {
                GradientStop { position: 0.0; color: Qt.rgba(8/255, 24/255, 36/255, 0.92) }
                GradientStop { position: 1.0; color: Qt.rgba(4/255, 12/255, 20/255, 0.55) }
            }
        }
        Rectangle {
            anchors.bottom: parent.bottom
            width: parent.width
            height: 1
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0.0; color: "transparent" }
                GradientStop { position: 0.35; color: Qt.rgba(34/255, 230/255, 255/255, 0.75) }
                GradientStop { position: 0.65; color: Qt.rgba(255/255, 45/255, 122/255, 0.55) }
                GradientStop { position: 1.0; color: "transparent" }
            }
        }

        MouseArea {
            anchors.fill: parent
            anchors.rightMargin: 120
            onPressed: root.startSystemMove()
        }

        Image {
            x: 26
            y: 22
            width: 42
            height: 42
            // Loaded at 128 px and scaled down by the GPU: crisp at any DPI.
            // Reading "app.ico" here gave Qt a 16x16 source that was then
            // stretched to 63 device pixels, hence the blur.
            source: "logo.png"
            sourceSize.width: 128
            sourceSize.height: 128
            fillMode: Image.PreserveAspectFit
            smooth: true
        }

        Item {
            x: 82
            y: 14
            width: brandSource.width
            height: 56

            Text {
                id: brandSource
                text: "SLEXION"
                visible: false
                font.family: "Segoe UI"
                font.pixelSize: 30
                font.bold: true
                font.letterSpacing: 7
                color: root.cyan
            }
            MultiEffect {
                source: brandSource
                anchors.fill: brandSource
                blurEnabled: true
                blur: 0.9
                blurMax: 48
                saturation: 0.5
                opacity: 0.95
            }
            Text {
                anchors.fill: brandSource
                text: brandSource.text
                font: brandSource.font
                color: "#eaffff"
            }
            Text {
                y: 38
                text: qsTr("BROWSER  INSTALLER   //   离线安装包")
                color: root.deepCyan
                font.family: "Consolas"
                font.pixelSize: 12
                font.letterSpacing: 2
            }
        }

        Text {
            anchors.right: closeArea.left
            anchors.rightMargin: 18
            anchors.verticalCenter: parent.verticalCenter
            text: "v159.0.8141.0   ·   win64"
            color: root.dim
            font.family: "Consolas"
            font.pixelSize: 12
        }

        Rectangle {
            id: closeArea
            width: 46
            height: 86
            anchors.right: parent.right
            color: closeMouse.containsMouse
                   ? Qt.rgba(255/255, 45/255, 122/255, 0.22) : "transparent"
            Behavior on color { ColorAnimation { duration: 120 } }

            Text {
                anchors.centerIn: parent
                text: "\u2715"
                color: closeMouse.containsMouse ? root.magenta : root.dim
                font.pixelSize: 17
            }
            MouseArea {
                id: closeMouse
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: installer.Quit()
            }
        }
    }

    // ------------------------------------------------------------------- body
    Item {
        id: body
        y: header.height
        width: parent.width
        height: parent.height - header.height

        // ---- install location
        Item {
            id: pathBlock
            x: 56
            y: 26
            width: parent.width - 112
            height: 70

            Text {
                text: qsTr("安装位置")
                color: root.cyan
                font.family: "Consolas"
                font.pixelSize: 12
                font.letterSpacing: 3
            }

            Rectangle {
                x: 0
                y: 22
                width: pathBlock.width - browseButton.width - 12
                height: 42
                radius: 10
                antialiasing: true
                color: Qt.rgba(6/255, 20/255, 30/255, 0.92)
                border.width: 1
                border.color: pathInput.activeFocus ? root.cyan : root.panelBorder
                Behavior on border.color { ColorAnimation { duration: 140 } }

                TextInput {
                    id: pathInput
                    anchors.fill: parent
                    anchors.leftMargin: 14
                    anchors.rightMargin: 14
                    verticalAlignment: TextInput.AlignVCenter
                    text: installer.targetDir
                    color: root.ink
                    font.family: "Consolas"
                    font.pixelSize: 14
                    selectionColor: root.cyan
                    selectedTextColor: "#031018"
                    readOnly: installer.installing
                    clip: true
                    onEditingFinished: installer.targetDir = text
                }
            }

            Rectangle {
                id: browseButton
                x: pathBlock.width - width
                y: 22
                width: 96
                height: 42
                radius: 10
                antialiasing: true
                color: browseMouse.containsMouse
                       ? Qt.rgba(34/255, 230/255, 255/255, 0.16)
                       : Qt.rgba(6/255, 20/255, 30/255, 0.85)
                border.width: 1
                border.color: Qt.rgba(34/255, 230/255, 255/255, 0.45)
                Behavior on color { ColorAnimation { duration: 120 } }

                Text {
                    anchors.centerIn: parent
                    text: qsTr("浏览…")
                    color: root.ink
                    font.pixelSize: 13
                }
                MouseArea {
                    id: browseMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    enabled: !installer.installing
                    cursorShape: Qt.PointingHandCursor
                    onClicked: folderDialog.open()
                }
            }
        }

        // ---- left column: progress + log
        Item {
            id: leftColumn
            x: 56
            width: body.width - 112 - specCard.width - 22
            // Anchors instead of `height: actions.top - y - 16`: referencing a
            // sibling's anchor line from a height binding evaluates before that
            // sibling's anchors exist, yielding 0 forever.
            anchors.top: pathBlock.bottom
            anchors.topMargin: 14
            anchors.bottom: actions.top
            anchors.bottomMargin: 16


            Row {
                id: statusRow
                spacing: 10
                height: 20

                Rectangle {
                    width: 10
                    height: 10
                    radius: 5
                    antialiasing: true
                    anchors.verticalCenter: parent.verticalCenter
                    color: installer.finished ? "#5dffb0"
                         : installer.errorText.length > 0 ? root.magenta
                         : installer.installing ? root.cyan : root.deepCyan
                    SequentialAnimation on opacity {
                        running: installer.installing
                        loops: Animation.Infinite
                        NumberAnimation { to: 0.25; duration: 520 }
                        NumberAnimation { to: 1.0; duration: 520 }
                    }
                }
                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    text: installer.errorText.length > 0 ? installer.errorText
                                                         : installer.statusText
                    color: installer.errorText.length > 0 ? root.magenta : root.ink
                    font.family: "Consolas"
                    font.pixelSize: 15
                }
            }

            // track
            Rectangle {
                id: track
                y: statusRow.y + statusRow.height + 12
                width: parent.width
                height: 16
                radius: 4
                antialiasing: true
                clip: true
                color: Qt.rgba(8/255, 24/255, 36/255, 0.95)
                border.width: 1
                border.color: Qt.rgba(34/255, 230/255, 255/255, 0.42)

                // Segment ticks keep the bar readable at 0 %.
                Row {
                    anchors.fill: parent
                    Repeater {
                        model: 40
                        Rectangle {
                            width: track.width / 40
                            height: track.height
                            color: index / 40.0 * 100.0 > installer.progress
                                   ? Qt.rgba(34/255, 230/255, 255/255, 0.10)
                                   : "transparent"
                        }
                    }
                }

                Rectangle {
                    id: fill
                    width: Math.max(0, track.width * installer.progress / 100.0)
                    height: parent.height
                    radius: 4
                    antialiasing: true
                    gradient: Gradient {
                        orientation: Gradient.Horizontal
                        GradientStop { position: 0.0; color: "#0a6f88" }
                        GradientStop { position: 0.75; color: root.cyan }
                        GradientStop { position: 1.0; color: "#b9fbff" }
                    }
                    Behavior on width { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }

                    Rectangle {
                        width: fill.width
                        height: parent.height
                        visible: installer.installing
                        gradient: Gradient {
                            orientation: Gradient.Horizontal
                            GradientStop { position: 0.00; color: "transparent" }
                            GradientStop { position: 0.50; color: Qt.rgba(255/255, 255/255, 255/255, 0.55) }
                            GradientStop { position: 1.00; color: "transparent" }
                        }
                        NumberAnimation on x {
                            running: installer.installing
                            loops: Animation.Infinite
                            from: -fill.width
                            to: fill.width * 2
                            duration: 1400
                        }
                    }
                }
            }

            Text {
                id: percentText
                anchors.right: parent.right
                y: track.y + track.height + 6
                text: installer.progress.toFixed(1) + " %"
                color: root.cyan
                font.family: "Consolas"
                font.pixelSize: 20
                font.bold: true
            }
            Text {
                y: track.y + track.height + 12
                width: parent.width - percentText.width - 16
                text: installer.detailText
                color: root.dim
                font.family: "Consolas"
                font.pixelSize: 12
                elide: Text.ElideMiddle
            }

            // log
            Rectangle {
                id: logBox
                y: percentText.y + percentText.height + 8
                width: parent.width
                height: leftColumn.height - y
                radius: 10
                antialiasing: true
                color: Qt.rgba(4/255, 14/255, 22/255, 0.93)
                border.width: 1
                border.color: root.panelBorder

                Text {
                    x: 16
                    y: 10
                    text: qsTr("[ 日志 ]")
                    color: root.deepCyan
                    font.family: "Consolas"
                    font.pixelSize: 11
                    font.letterSpacing: 1
                }

                // A clipped, bottom-aligned Text instead of a Flickable: the log
                // only ever grows, so keeping the tail visible is all that is
                // needed and it avoids binding contentHeight to a wrapping Text.
                Item {
                    id: logArea
                    x: 16
                    y: 30
                    width: parent.width - 32
                    height: parent.height - 42
                    clip: true

                    Text {
                        id: logText
                        width: logArea.width
                        // Top-aligned while it fits, then stick to the tail once
                        // it overflows - terminal behaviour without a Flickable.
                        y: Math.min(0, logArea.height - height)
                        text: installer.logText
                        color: "#7fd8e8"
                        font.family: "Consolas"
                        font.pixelSize: 12
                        lineHeight: 1.25
                        wrapMode: Text.WrapAtWordBoundaryOrAnywhere
                    }
                }
            }
        }

        // ---- right column: spec sheet
        Rectangle {
            id: specCard
            x: body.width - 56 - width
            width: 292
            radius: 10
            antialiasing: true
            anchors.top: leftColumn.top
            anchors.bottom: leftColumn.bottom

            color: Qt.rgba(6/255, 18/255, 28/255, 0.90)
            border.width: 1
            border.color: root.panelBorder

            Text {
                x: 16
                y: 14
                text: qsTr("[ 部署信息 ]")
                color: root.cyan
                font.family: "Consolas"
                font.pixelSize: 11
                font.letterSpacing: 2
            }

            Column {
                x: 16
                y: 38
                width: parent.width - 32
                spacing: 8

                SpecRow { label: qsTr("版本"); value: "159.0.8141.0" }
                SpecRow { label: qsTr("架构"); value: "x64" }
                SpecRow { label: qsTr("文件"); value: qsTr("28 个") }
                SpecRow { label: qsTr("体积"); value: "175 MiB" }
                SpecRow { label: qsTr("通道"); value: qsTr("离线内嵌") }
                SpecRow { label: qsTr("同步"); value: "Slexion Account" }
            }

            Rectangle {
                x: 16
                y: 38 + 6 * 25 + 4
                width: parent.width - 32
                height: 1
                color: root.panelBorder
            }

            Text {
                x: 16
                y: 38 + 6 * 25 + 16
                text: qsTr("[ 说明 ]")
                color: root.cyan
                font.family: "Consolas"
                font.pixelSize: 11
                font.letterSpacing: 2
            }
            Text {
                x: 16
                y: 38 + 6 * 25 + 38
                width: parent.width - 32
                text: qsTr("安装后可直接运行，无需联网，也不下载任何额外组件。桌面与开始菜单会创建快捷方式。")
                color: root.dim
                font.pixelSize: 12
                lineHeight: 1.35
                wrapMode: Text.WrapAtWordBoundaryOrAnywhere
            }
        }

        // ---- actions
        Row {
            id: actions
            anchors.right: parent.right
            anchors.rightMargin: 56
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 24
            spacing: 14

            NeonButton {
                text: qsTr("开始安装")
                visible: !installer.installing && !installer.finished
                onClicked: installer.Start()
            }
            NeonButton {
                text: qsTr("取消")
                accent: root.magenta
                visible: installer.installing
                onClicked: installer.Cancel()
            }
            NeonButton {
                text: qsTr("启动 Slexion Browser")
                visible: installer.finished
                onClicked: {
                    installer.LaunchBrowser();
                    installer.Quit();
                }
            }
            NeonButton {
                text: qsTr("退出")
                ghost: true
                onClicked: installer.Quit()
            }
        }

        Text {
            anchors.left: parent.left
            anchors.leftMargin: 56
            anchors.bottom: actions.bottom
            anchors.bottomMargin: 14
            text: installer.installing ? qsTr("安装过程中请勿关闭窗口")
                                       : qsTr("内置运行时 · 无需联网")
            color: root.dim
            font.family: "Consolas"
            font.pixelSize: 11
        }
    }

    FolderDialog {
        id: folderDialog
        title: qsTr("选择安装目录")
        currentFolder: "file:///" + installer.targetDir.replace(/\\/g, "/")
        onAccepted: {
            var p = selectedFolder.toString();
            p = decodeURIComponent(p.replace("file:///", ""));
            installer.targetDir = p.replace(/\//g, "\\");
        }
    }

    // ------------------------------------------------------------- components
    component SpecRow: Item {
        property string label: ""
        property string value: ""
        width: parent ? parent.width : 200
        height: 17

        Text {
            text: parent.label
            color: root.dim
            font.family: "Consolas"
            font.pixelSize: 12
        }
        Text {
            anchors.right: parent.right
            text: parent.value
            color: root.ink
            font.family: "Consolas"
            font.pixelSize: 12
            font.bold: true
        }
    }

    component NeonButton: Rectangle {
        id: button
        property string text: ""
        property color accent: root.cyan
        property bool ghost: false
        signal clicked()

        width: Math.max(128, label.implicitWidth + 44)
        height: 46
        radius: 10
        antialiasing: true
        color: ghost ? "transparent"
                     : hover.containsMouse ? Qt.rgba(accent.r, accent.g, accent.b, 0.22)
                                           : Qt.rgba(accent.r, accent.g, accent.b, 0.10)
        border.width: 1
        border.color: Qt.rgba(accent.r, accent.g, accent.b,
                              hover.containsMouse ? 0.95 : 0.55)
        Behavior on color { ColorAnimation { duration: 120 } }
        Behavior on border.color { ColorAnimation { duration: 120 } }

        Text {
            id: label
            anchors.centerIn: parent
            text: button.text
            color: hover.containsMouse ? "#ffffff" : root.ink
            font.pixelSize: 14
            font.bold: true
            font.letterSpacing: 1
        }

        MouseArea {
            id: hover
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: button.clicked()
        }
    }
}
