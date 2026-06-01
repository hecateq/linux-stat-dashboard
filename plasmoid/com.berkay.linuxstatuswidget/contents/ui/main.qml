import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls

import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid

PlasmoidItem {
    id: root

    property string endpoint: "http://127.0.0.1:3580/api/metrics"
    property var metrics: ({})
    property string errorMessage: ""
    property bool loading: true
    property bool fanActionBusy: false
    property string fanActionMessage: ""
    property bool widgetConfigBusy: false
    property int manualFanSpeedPreview: 60
    property bool fanSliderPressed: false

    readonly property color surfaceBase: Qt.rgba(0.06, 0.08, 0.12, 0.94)
    readonly property color surfaceRaised: Qt.rgba(0.085, 0.105, 0.15, 0.94)
    readonly property color surfaceHover: Qt.rgba(0.1, 0.12, 0.17, 0.94)
    readonly property color borderSoft: Qt.alpha(Kirigami.Theme.textColor, 0.08)
    readonly property color textStrong: Qt.alpha(Kirigami.Theme.textColor, 0.92)
    readonly property color textSoft: Qt.alpha(Kirigami.Theme.textColor, 0.82)
    readonly property color textMuted: Qt.alpha(Kirigami.Theme.textColor, 0.7)
    readonly property color accentColor: Kirigami.Theme.highlightColor
    readonly property color successColor: "#2ecc71"
    readonly property color warningColor: "#f39c12"
    readonly property color criticalColor: "#e74c3c"

    Plasmoid.title: "Linux Status Widget"
    Plasmoid.backgroundHints: PlasmaCore.Types.DefaultBackground | PlasmaCore.Types.ConfigurableBackground
    preferredRepresentation: fullRepresentation

    function requestMetrics() {
        const xhr = new XMLHttpRequest();
        xhr.open("GET", root.endpoint);
        xhr.timeout = 3000;
        xhr.onreadystatechange = function() {
            if (xhr.readyState !== XMLHttpRequest.DONE) {
                return;
            }

            root.loading = false;

            if (xhr.status >= 200 && xhr.status < 300) {
                try {
                    root.metrics = JSON.parse(xhr.responseText);
                    root.errorMessage = "";
                    root.syncFanPreview(false)
                } catch (error) {
                    root.errorMessage = "Dashboard JSON parse failed";
                }
            } else {
                root.errorMessage = "Dashboard API is offline";
            }
        }
        xhr.ontimeout = function() {
            root.loading = false;
            root.errorMessage = "Dashboard API timed out";
        }
        xhr.onerror = function() {
            root.loading = false;
            root.errorMessage = "Dashboard API connection failed";
        }
        xhr.send();
    }

    function temperatures() {
        return root.metrics.temperatures || [];
    }

    function fanControl() {
        return root.metrics.fanControl || {
            available: false,
            supported: false,
            reason: "GPU fan control is unavailable.",
            fanIds: [],
            targets: [],
            summaryTarget: null,
            manualEnabled: false,
            writeAllowed: false,
            readOnly: true,
            readOnlyReason: "GPU fan control is unavailable.",
            mode: "unavailable",
            profile: "balanced",
            profileLabel: "Balanced",
            availableProfiles: [],
            manualSpeed: 60,
            curveService: { active: false },
            safeRange: { min: 35, max: 90 },
            advancedRange: { min: 25, max: 100 },
            speedRange: { min: 35, max: 90 },
        };
    }

    function syncFanPreview(force) {
        const control = root.fanControl();
        const nextValue = control.summaryTarget !== null ? control.summaryTarget : (control.manualSpeed || control.speedRange.min);
        if (force || !root.fanSliderPressed) {
            root.manualFanSpeedPreview = nextValue;
        }
    }

    function disks() {
        return root.metrics.disks || [];
    }

    function notes() {
        return root.metrics.notes || [];
    }

    function alerts() {
        return root.metrics.alerts || [];
    }

    function topProcesses() {
        return root.metrics.topProcesses || [];
    }

    function firstTemperature(category, labelContains) {
        const items = temperatures();
        const token = labelContains ? labelContains.toLowerCase() : "";

        for (let index = 0; index < items.length; index += 1) {
            const item = items[index];
            if (item.category !== category) {
                continue;
            }

            if (token && item.label.toLowerCase().indexOf(token) === -1) {
                continue;
            }

            return item.value;
        }

        return Number.NaN;
    }

    function bestCpuTemp() {
        const fallbacks = ["tctl", "tdie", "package id 0", "core 0", "core", "cpu"];
        for (let index = 0; index < fallbacks.length; index += 1) {
            const temp = firstTemperature("CPU", fallbacks[index]);
            if (!isNaN(temp)) {
                return temp;
            }
        }
        const items = temperatures();
        for (let index = 0; index < items.length; index += 1) {
            if (items[index].category === "CPU") {
                return items[index].value;
            }
        }
        return Number.NaN;
    }

    function rootDisk() {
        const items = disks();
        for (let index = 0; index < items.length; index += 1) {
            if (items[index].mountpoint === "/") {
                return items[index];
            }
        }
        return null;
    }

    function primaryGpu() {
        const gpus = root.metrics.gpus || [];
        return gpus.length > 0 ? gpus[0] : null;
    }

    function ramPercent() {
        return root.metrics.memory && root.metrics.memory.ram ? root.metrics.memory.ram.percent : 0;
    }

    function swapPercent() {
        return root.metrics.memory && root.metrics.memory.swap ? root.metrics.memory.swap.percent : 0;
    }

    function uptimeText() {
        return root.metrics.overview ? root.metrics.overview.uptimeHuman : "--";
    }

    function hostnameText() {
        return root.metrics.meta ? root.metrics.meta.hostname : "local";
    }

    function updatedText() {
        if (!root.metrics.meta || !root.metrics.meta.timestamp) {
            return root.loading ? "Refreshing…" : "Waiting for refresh";
        }
        return `Updated ${new Date(root.metrics.meta.timestamp * 1000).toLocaleTimeString(Qt.locale(), Locale.ShortFormat)}`;
    }

    function loadText() {
        if (!root.metrics.overview || !root.metrics.overview.loadAverage) {
            return "--";
        }
        return root.metrics.overview.loadAverage.join(" / ");
    }

    function formatBytes(bytes) {
        if (!bytes && bytes !== 0) {
            return "--";
        }

        const units = ["B", "KB", "MB", "GB", "TB", "PB"];
        let amount = Number(bytes);
        let index = 0;

        while (amount >= 1024 && index < units.length - 1) {
            amount /= 1024;
            index += 1;
        }

        return `${amount.toFixed(1)} ${units[index]}`;
    }

    function statusColorForTemp(tempValue) {
        if (isNaN(tempValue)) {
            return root.accentColor;
        }
        if (tempValue >= 80) {
            return root.criticalColor;
        }
        if (tempValue >= 60) {
            return root.warningColor;
        }
        return root.successColor;
    }

    function statusColorForPercent(percentValue, warningThreshold, criticalThreshold) {
        if (percentValue >= criticalThreshold) {
            return root.criticalColor;
        }
        if (percentValue >= warningThreshold) {
            return root.warningColor;
        }
        return root.successColor;
    }

    function fanModeText() {
        const control = root.fanControl();
        if (!control.available) {
            return "Unavailable";
        }
        if (!control.writeAllowed) {
            return "Read only";
        }
        if (control.mode === "curve") {
            return "Curve";
        }
        if (control.mode === "manual") {
            return control.summaryTarget !== null ? `Manual • ${control.summaryTarget}%` : "Manual";
        }
        return "Auto";
    }

    function currentProfileLabel() {
        const control = root.fanControl();
        return control.profileLabel || "Custom";
    }

    function widgetConfig() {
        return root.metrics.config && root.metrics.config.widget
            ? root.metrics.config.widget
            : { expanded: false, layout: "normal", cards: ["summary", "cpu", "memory", "gpu", "disk", "fan_control", "status"] };
    }

    function widgetExpanded() {
        return Boolean(root.widgetConfig().expanded);
    }

    function isCardVisible(cardId) {
        const cfg = root.widgetConfig();
        const cards = cfg.cards;
        if (!cards || cards.length === 0) {
            return true;
        }
        return cards.indexOf(cardId) !== -1;
    }

    function isVerticalLayout() {
        return root.widgetConfig().layout === "vertical";
    }

    function hasVisibleMetricCards() {
        return root.isCardVisible("cpu")
            || root.isCardVisible("memory")
            || root.isCardVisible("gpu")
            || root.isCardVisible("disk");
    }

    function fanStatusSubtitle() {
        const control = root.fanControl();
        if (!control.available) {
            return control.reason || "NVIDIA fan control is unavailable in this session.";
        }
        if (!control.writeAllowed) {
            return control.readOnlyReason.length > 0
                ? control.readOnlyReason
                : "Telemetry works, but changing fan speed is blocked for this session.";
        }
        if (root.fanActionBusy) {
            return "Applying fan change…";
        }
        if (root.fanActionMessage.length > 0) {
            return root.fanActionMessage;
        }
        if (control.targets.length > 0) {
            const prefix = control.mode === "manual" ? `${root.currentProfileLabel()} • ` : "";
            return prefix + control.targets.map((item) => `Fan ${item.id}: ${item.targetSpeed}%`).join(" • ");
        }
        return "Ready";
    }

    function mergeFanControlState(nextFanControl) {
        const nextMetrics = Object.assign({}, root.metrics);
        nextMetrics.fanControl = nextFanControl;
        root.metrics = nextMetrics;
    }

    function mergeConfigState(nextConfig) {
        const nextMetrics = Object.assign({}, root.metrics);
        nextMetrics.config = Object.assign({}, nextMetrics.config || {}, nextConfig || {});
        root.metrics = nextMetrics;
    }

    function setWidgetExpanded(expanded) {
        if (root.widgetConfigBusy || root.widgetExpanded() === expanded) {
            return;
        }

        root.widgetConfigBusy = true;

        const xhr = new XMLHttpRequest();
        xhr.open("POST", "http://127.0.0.1:3580/api/config");
        xhr.setRequestHeader("Content-Type", "application/json");
        xhr.timeout = 4000;
        xhr.onreadystatechange = function() {
            if (xhr.readyState !== XMLHttpRequest.DONE) {
                return;
            }

            root.widgetConfigBusy = false;

            if (xhr.status >= 200 && xhr.status < 300) {
                try {
                    const response = JSON.parse(xhr.responseText);
                    if (response.config) {
                        root.mergeConfigState(response.config);
                    } else {
                        root.mergeConfigState({
                            widget: Object.assign({}, root.widgetConfig(), { expanded: expanded }),
                        });
                    }
                    root.requestMetrics();
                } catch (error) {
                    root.mergeConfigState({
                        widget: Object.assign({}, root.widgetConfig(), { expanded: expanded }),
                    });
                    root.requestMetrics();
                }
            }
        }
        xhr.ontimeout = function() {
            root.widgetConfigBusy = false;
        }
        xhr.onerror = function() {
            root.widgetConfigBusy = false;
        }
        xhr.send(JSON.stringify({ widget: { expanded: expanded } }));
    }

    function applyFanAction(action, speed, profileName) {
        const control = root.fanControl();
        if (root.fanActionBusy || !control.available || !control.writeAllowed) {
            return;
        }

        root.fanActionBusy = true;
        root.fanActionMessage = "";

        const xhr = new XMLHttpRequest();
        xhr.open("POST", "http://127.0.0.1:3580/api/fan-control");
        xhr.setRequestHeader("Content-Type", "application/json");
        xhr.timeout = 4000;
        xhr.onreadystatechange = function() {
            if (xhr.readyState !== XMLHttpRequest.DONE) {
                return;
            }

            root.fanActionBusy = false;

            if (xhr.status >= 200 && xhr.status < 300) {
                try {
                    const response = JSON.parse(xhr.responseText);
                    if (response.fanControl) {
                        root.mergeFanControlState(response.fanControl);
                        root.syncFanPreview(true);
                    }
                    root.fanActionMessage = response.message || "Fan action applied.";
                    root.requestMetrics();
                } catch (error) {
                    root.fanActionMessage = "Fan response parse failed";
                }
            } else {
                try {
                    const response = JSON.parse(xhr.responseText);
                    if (response.fanControl) {
                        root.mergeFanControlState(response.fanControl);
                        root.syncFanPreview(true);
                    }
                    root.fanActionMessage = response.message || "Fan action failed.";
                } catch (error) {
                    root.fanActionMessage = "Fan action failed.";
                }
            }
        }
        xhr.ontimeout = function() {
            root.fanActionBusy = false;
            root.fanActionMessage = "Fan action timed out";
        }
        xhr.onerror = function() {
            root.fanActionBusy = false;
            root.fanActionMessage = "Fan action request failed";
        }

        const payload = { action: action };
        if (speed !== undefined && speed !== null) {
            payload.speed = speed;
        }
        if (profileName !== undefined && profileName !== null) {
            payload.profile = profileName;
        }
        xhr.send(JSON.stringify(payload));
    }

    function overallLevel() {
        if (root.errorMessage.length > 0) {
            return "offline";
        }

        if (root.metrics.health && root.metrics.health.status) {
            const status = root.metrics.health.status;
            if (status === "critical") {
                return "critical";
            }
            if (status === "warning") {
                return "watch";
            }
            if (status === "good" || status === "excellent") {
                return "healthy";
            }
        }

        const cpuTemp = root.bestCpuTemp();
        const gpu = root.primaryGpu();
        const disk = root.rootDisk();
        const ram = root.ramPercent();

        const hottest = Math.max(
            isNaN(cpuTemp) ? 0 : cpuTemp,
            gpu ? gpu.temperature : 0,
            disk ? 0 : 0,
        );

        if ((disk && disk.percent >= 90) || ram >= 85 || hottest >= 80) {
            return "critical";
        }
        if ((disk && disk.percent >= 80) || ram >= 70 || hottest >= 60) {
            return "watch";
        }
        return "healthy";
    }

    function overallStatusText() {
        switch (root.overallLevel()) {
        case "offline":
            return "Offline";
        case "critical":
            return "Needs attention";
        case "watch":
            return "Watch closely";
        default:
            return "Healthy";
        }
    }

    function overallAccent() {
        switch (root.overallLevel()) {
        case "offline":
        case "critical":
            return root.criticalColor;
        case "watch":
            return root.warningColor;
        default:
            return root.accentColor;
        }
    }

    function heroSummary() {
        const cpuTemp = root.bestCpuTemp();
        const disk = root.rootDisk();
        const summary = [];

        if (!isNaN(cpuTemp)) {
            summary.push(`CPU ${cpuTemp.toFixed(1)}°C`);
        }
        summary.push(`RAM ${root.ramPercent().toFixed(1)}%`);
        if (disk) {
            summary.push(`Disk ${disk.percent}%`);
        }
        return summary.join(" • ");
    }

    function topProcessText() {
        const items = root.topProcesses();
        if (items.length === 0) {
            return "No process data";
        }
        const item = items[0];
        return `${item.command} • ${item.percent.toFixed(1)}% RAM • PID ${item.pid}`;
    }

    Timer {
        interval: 5000
        repeat: true
        running: true
        triggeredOnStart: true
        onTriggered: root.requestMetrics()
    }

    component StatusBadge: Rectangle {
        property string text: ""
        property color accent: root.accentColor

        radius: 999
        color: Qt.alpha(accent, 0.1)
        border.color: Qt.alpha(accent, 0.24)
        implicitHeight: 32
        implicitWidth: row.implicitWidth + (Kirigami.Units.largeSpacing * 2)

        Behavior on color {
            ColorAnimation { duration: 220 }
        }

        Behavior on border.color {
            ColorAnimation { duration: 220 }
        }

        RowLayout {
            id: row
            anchors.centerIn: parent
            spacing: 6

            Rectangle {
                width: 8
                height: 8
                radius: 4
                color: parent.parent.accent
            }

            Controls.Label {
                text: parent.parent.text
                font.bold: true
                font.pointSize: 10
                color: root.textStrong
            }
        }
    }

    component InlineChip: Rectangle {
        property string text: ""
        property color accent: root.accentColor

        radius: Kirigami.Units.largeSpacing
        color: Qt.alpha(Qt.lighter(accent, 1.08), 0.08)
        border.color: Qt.alpha(accent, 0.14)
        implicitHeight: 28
        implicitWidth: chipLabel.implicitWidth + (Kirigami.Units.largeSpacing * 2)

        Controls.Label {
            id: chipLabel
            anchors.centerIn: parent
            text: parent.text
            color: root.textSoft
            font.pointSize: 9
        }
    }

    component ActionChipButton: Rectangle {
        property string text: ""
        property bool selected: false
        property bool actionEnabled: true
        property color accent: root.accentColor
        signal clicked

        radius: Kirigami.Units.largeSpacing
        implicitHeight: 30
        implicitWidth: buttonLabel.implicitWidth + (Kirigami.Units.largeSpacing * 2)
        color: selected ? Qt.alpha(accent, 0.16) : Qt.alpha(root.textStrong, 0.04)
        border.color: selected ? Qt.alpha(accent, 0.32) : Qt.alpha(root.textStrong, 0.08)
        opacity: actionEnabled ? 1 : 0.48

        Behavior on color {
            ColorAnimation { duration: 140 }
        }

        Controls.Label {
            id: buttonLabel
            anchors.centerIn: parent
            text: parent.text
            color: root.textStrong
            font.pointSize: 9
            font.bold: parent.selected
        }

        MouseArea {
            anchors.fill: parent
            enabled: parent.actionEnabled
            cursorShape: parent.actionEnabled ? Qt.PointingHandCursor : Qt.ArrowCursor
            onClicked: parent.clicked()
        }
    }

    component MetricTile: Rectangle {
        property string title: ""
        property string value: "--"
        property string subtitle: ""
        property real progress: 0
        property color accent: root.accentColor

        radius: 12
        color: root.surfaceRaised
        border.color: Qt.alpha(accent, 0.14)
        implicitHeight: 92

        Behavior on border.color {
            ColorAnimation { duration: 180 }
        }

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: Kirigami.Units.largeSpacing
            spacing: 8

            Controls.Label {
                text: parent.parent.title
                color: root.textMuted
                font.pointSize: 10
                Layout.fillWidth: true
            }

            Controls.Label {
                text: parent.parent.value
                color: root.textStrong
                font.pointSize: 16
                font.bold: true
                Layout.fillWidth: true
            }

            Controls.Label {
                text: parent.parent.subtitle
                color: root.textSoft
                font.pointSize: 8
                wrapMode: Text.WordWrap
                Layout.fillWidth: true
                maximumLineCount: 2
                elide: Text.ElideRight
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 4
                radius: 2
                color: Qt.alpha(root.textStrong, 0.1)

                Rectangle {
                    width: Math.max(8, parent.width * Math.min(Math.max(parent.parent.parent.parent.progress, 0), 1))
                    height: parent.height
                    radius: parent.radius
                    color: parent.parent.parent.parent.accent

                    Behavior on width {
                        NumberAnimation { duration: 260; easing.type: Easing.OutCubic }
                    }
                    Behavior on color {
                        ColorAnimation { duration: 220 }
                    }
                }
            }
        }
    }

    component DashboardView: Item {
        property bool compactMode: false
        property int outerMargin: compactMode ? 12 : 14
        property bool detailsExpanded: root.widgetExpanded()
        property bool showMetricGrid: detailsExpanded && root.hasVisibleMetricCards()
        property bool showFanCard: root.fanControl().available && root.isCardVisible("fan_control")
        property bool showFanDetails: showFanCard && detailsExpanded
        property bool showManualFanSlider: showFanDetails && root.fanControl().mode === "manual"

        implicitWidth: compactMode ? 292 : 388
        implicitHeight: contentColumn.implicitHeight + (outerMargin * 2)

        Rectangle {
            anchors.fill: parent
            radius: 14
            color: root.surfaceBase
            border.color: root.borderSoft

            Rectangle {
                width: parent.width * 0.68
                height: parent.height * 0.72
                radius: width / 2
                anchors.right: parent.right
                anchors.rightMargin: -width * 0.25
                anchors.top: parent.top
                anchors.topMargin: -height * 0.4
                color: Qt.alpha(root.overallAccent(), compactMode ? 0.04 : 0.06)
            }

            Rectangle {
                width: parent.width * 0.42
                height: parent.height * 0.3
                radius: 999
                anchors.left: parent.left
                anchors.leftMargin: -width * 0.12
                anchors.bottom: parent.bottom
                anchors.bottomMargin: -height * 0.2
                color: Qt.alpha(root.accentColor, 0.025)
            }
        }

        ColumnLayout {
            id: contentColumn

            anchors.top: parent.top
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.margins: outerMargin
            spacing: compactMode ? 8 : 10

            RowLayout {
                Layout.fillWidth: true
                spacing: 10

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 1

                    Controls.Label {
                        text: root.hostnameText()
                        color: root.textStrong
                        font.pointSize: compactMode ? 10 : 12
                        font.bold: true
                    }

                    Controls.Label {
                        text: root.updatedText()
                        color: root.textMuted
                        font.pointSize: 9
                    }
                }

                RowLayout {
                    spacing: 8

                    ActionChipButton {
                        text: root.widgetConfigBusy
                            ? "Saving…"
                            : (root.widgetExpanded() ? "Compact" : "Details")
                        selected: root.widgetExpanded()
                        actionEnabled: !root.widgetConfigBusy
                        accent: root.overallAccent()
                        onClicked: root.setWidgetExpanded(!root.widgetExpanded())
                    }

                    StatusBadge {
                        text: root.loading ? "Refreshing" : root.overallStatusText()
                        accent: root.loading ? root.accentColor : root.overallAccent()
                    }
                }
            }

            Rectangle {
                visible: root.isCardVisible("summary")
                Layout.fillWidth: true
                Layout.preferredHeight: compactMode ? 88 : 114
                radius: 14
                color: Qt.alpha(root.surfaceHover, 0.92)
                border.color: Qt.alpha(root.overallAccent(), 0.16)

                Behavior on border.color {
                    ColorAnimation { duration: 200 }
                }

                Rectangle {
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.top: parent.top
                    height: 2
                    radius: 14
                    color: Qt.alpha(root.overallAccent(), 0.9)
                }

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: compactMode ? 10 : 12
                    spacing: 6

                    Controls.Label {
                        text: root.errorMessage.length > 0 ? root.errorMessage : "System health"
                        color: root.textMuted
                        font.pointSize: 8
                    }

                    Controls.Label {
                        text: root.loading ? "Loading metrics" : root.overallStatusText()
                        color: root.textStrong
                        font.pointSize: compactMode ? 17 : 20
                        font.bold: true
                    }

                    Controls.Label {
                        text: root.heroSummary()
                        color: root.textSoft
                        font.pointSize: 8
                        wrapMode: Text.WordWrap
                        Layout.fillWidth: true
                    }

                    Flow {
                        Layout.fillWidth: true
                        spacing: 8

                        InlineChip {
                            text: `Load • ${root.loadText()}`
                            accent: root.accentColor
                        }

                    InlineChip {
                        text: `Swap • ${root.swapPercent().toFixed(1)}%`
                        accent: root.statusColorForPercent(root.swapPercent(), 20, 50)
                    }

                        InlineChip {
                            visible: !compactMode
                            text: `Uptime • ${root.uptimeText()}`
                            accent: root.accentColor
                        }

                    }
                }
            }

            GridLayout {
                visible: showMetricGrid
                Layout.fillWidth: true
                columns: root.isVerticalLayout() ? 1 : 2
                columnSpacing: compactMode ? 8 : 10
                rowSpacing: compactMode ? 8 : 10

                MetricTile {
                    visible: root.isCardVisible("cpu")
                    Layout.fillWidth: true
                    title: "CPU"
                    value: isNaN(root.bestCpuTemp()) ? "--" : `${root.bestCpuTemp().toFixed(1)}°C`
                    subtitle: `Peak compute temperature • ${root.metrics.overview ? root.metrics.overview.cpuCount : 0} cores`
                    progress: isNaN(root.bestCpuTemp()) ? 0 : root.bestCpuTemp() / 100
                    accent: root.statusColorForTemp(root.bestCpuTemp())
                }

                MetricTile {
                    visible: root.isCardVisible("memory")
                    Layout.fillWidth: true
                    title: "Memory"
                    value: `${root.ramPercent().toFixed(1)}%`
                    subtitle: root.metrics.memory && root.metrics.memory.ram ? `${root.formatBytes(root.metrics.memory.ram.used)} used • ${root.formatBytes(root.metrics.memory.ram.available)} free` : "Memory metrics unavailable"
                    progress: root.ramPercent() / 100
                    accent: root.statusColorForPercent(root.ramPercent(), 70, 85)
                }

                MetricTile {
                    visible: root.isCardVisible("gpu")
                    Layout.fillWidth: true
                    title: "GPU"
                    value: root.primaryGpu() ? `${root.primaryGpu().temperature}°C` : "--"
                    subtitle: root.primaryGpu() ? `${root.primaryGpu().utilization}% util • ${root.primaryGpu().memoryUsedMiB}/${root.primaryGpu().memoryTotalMiB} MiB` : "No GPU telemetry"
                    progress: root.primaryGpu() ? root.primaryGpu().temperature / 100 : 0
                    accent: root.primaryGpu() ? root.statusColorForTemp(root.primaryGpu().temperature) : root.accentColor
                }

                MetricTile {
                    visible: root.isCardVisible("disk")
                    Layout.fillWidth: true
                    title: "Root disk"
                    value: root.rootDisk() ? `${root.rootDisk().percent}%` : "--"
                    subtitle: root.rootDisk() ? `${root.formatBytes(root.rootDisk().available)} free on ${root.rootDisk().mountpoint}` : "Disk metric unavailable"
                    progress: root.rootDisk() ? root.rootDisk().percent / 100 : 0
                    accent: root.rootDisk() ? root.statusColorForPercent(root.rootDisk().percent, 80, 90) : root.accentColor
                }
            }

            Rectangle {
                visible: showFanCard
                Layout.fillWidth: true
                Layout.preferredHeight: fanControlContent.implicitHeight + ((compactMode ? 8 : 10) * 2)
                radius: 12
                color: Qt.alpha(root.textStrong, 0.035)
                border.color: root.borderSoft

                ColumnLayout {
                    id: fanControlContent

                    anchors.top: parent.top
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.margins: compactMode ? 8 : 10
                    spacing: 6

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8

                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 1

                            Controls.Label {
                                text: "GPU fan control"
                                color: root.textSoft
                                font.pointSize: 9
                                font.bold: true
                            }

                            Controls.Label {
                                text: root.fanStatusSubtitle()
                                color: root.textMuted
                                font.pointSize: 8
                                wrapMode: Text.WordWrap
                                Layout.fillWidth: true
                                maximumLineCount: showFanDetails ? 3 : 2
                                elide: Text.ElideRight
                            }
                        }

                        StatusBadge {
                            text: root.fanModeText()
                            accent: root.fanControl().mode === "manual"
                                ? root.warningColor
                                : (root.fanControl().writeAllowed ? root.successColor : root.textMuted)
                        }
                    }

                    Flow {
                        visible: showFanDetails
                        Layout.fillWidth: true
                        spacing: 8

                        ActionChipButton {
                            text: "Curve"
                            selected: root.fanControl().mode === "curve"
                            actionEnabled: root.fanControl().writeAllowed && !root.fanActionBusy
                            accent: root.successColor
                            onClicked: root.applyFanAction("curve")
                        }

                        ActionChipButton {
                            text: "Silent"
                            selected: root.fanControl().mode === "manual" && root.fanControl().profile === "silent"
                            actionEnabled: root.fanControl().writeAllowed && !root.fanActionBusy
                            accent: root.accentColor
                            onClicked: root.applyFanAction("profile", null, "silent")
                        }

                        ActionChipButton {
                            text: "Balanced"
                            selected: root.fanControl().mode === "manual" && root.fanControl().profile === "balanced"
                            actionEnabled: root.fanControl().writeAllowed && !root.fanActionBusy
                            accent: root.warningColor
                            onClicked: root.applyFanAction("profile", null, "balanced")
                        }

                        ActionChipButton {
                            text: compactMode ? "Perf" : "Performance"
                            selected: root.fanControl().mode === "manual" && root.fanControl().profile === "performance"
                            actionEnabled: root.fanControl().writeAllowed && !root.fanActionBusy
                            accent: root.warningColor
                            onClicked: root.applyFanAction("profile", null, "performance")
                        }

                        ActionChipButton {
                            text: "Extreme"
                            selected: root.fanControl().mode === "manual" && root.fanControl().profile === "extreme"
                            actionEnabled: root.fanControl().writeAllowed && !root.fanActionBusy
                            accent: root.criticalColor
                            onClicked: root.applyFanAction("profile", null, "extreme")
                        }
                    }

                    RowLayout {
                        visible: showManualFanSlider
                        Layout.fillWidth: true
                        spacing: 8

                        Controls.Label {
                            text: root.fanControl().mode === "manual"
                                ? `${root.currentProfileLabel()} ${root.manualFanSpeedPreview}%`
                                : `Manual ${root.manualFanSpeedPreview}%`
                            color: root.textSoft
                            font.pointSize: 8
                            Layout.preferredWidth: 98
                        }

                        Controls.Slider {
                            id: fanSpeedSlider

                            Layout.fillWidth: true
                            from: root.fanControl().speedRange.min
                            to: root.fanControl().speedRange.max
                            stepSize: 1
                            snapMode: Controls.Slider.SnapOnRelease
                            live: true
                            enabled: root.fanControl().writeAllowed && !root.fanActionBusy
                            value: root.manualFanSpeedPreview

                            onMoved: {
                                root.manualFanSpeedPreview = Math.round(value)
                            }

                            onPressedChanged: {
                                root.fanSliderPressed = pressed
                                if (!pressed) {
                                    const nextValue = Math.round(value)
                                    root.manualFanSpeedPreview = nextValue
                                    if (nextValue !== root.fanControl().summaryTarget) {
                                        root.applyFanAction("manual", nextValue)
                                    }
                                }
                            }
                        }
                    }
                }
            }

            Rectangle {
                visible: root.isCardVisible("status")
                Layout.fillWidth: true
                Layout.preferredHeight: compactMode ? 38 : 42
                radius: 12
                color: Qt.alpha(root.textStrong, 0.04)
                border.color: root.borderSoft
                clip: true

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: compactMode ? 8 : 9
                    spacing: 0

                    Controls.Label {
                        text: root.fanActionMessage.length > 0 ? `Fan • ${root.fanActionMessage}` : (root.alerts().length > 0 ? `Status • ${root.alerts()[0]}` : "Status • No alerts")
                        color: root.textSoft
                        font.pointSize: 8
                        wrapMode: Text.WordWrap
                        Layout.fillWidth: true
                    }

                    Controls.Label {
                        visible: false
                        text: root.errorMessage.length > 0 ? root.errorMessage : (root.notes().length > 0 ? root.notes()[0] : root.topProcessText())
                        color: root.textMuted
                        font.pointSize: 9
                        wrapMode: Text.WordWrap
                        Layout.fillWidth: true
                    }
                }
            }
        }
    }

    compactRepresentation: DashboardView {
        compactMode: true
    }

    fullRepresentation: DashboardView {
        compactMode: false
    }
}
