const hostnameEl = document.getElementById("hostname");
const liveRegionEl = document.getElementById("live-region");
const refreshRateEl = document.getElementById("refresh-rate");
const healthStateEl = document.getElementById("health-state");
const healthScoreEl = document.getElementById("health-score");
const healthScoreDetailEl = document.getElementById("health-score-detail");
const uptimeEl = document.getElementById("uptime");
const loadAverageEl = document.getElementById("load-average");
const cpuUsageSummaryEl = document.getElementById("cpu-usage-summary");
const cpuFrequencySummaryEl = document.getElementById("cpu-frequency-summary");
const ramUsageEl = document.getElementById("ram-usage");
const ramAvailableEl = document.getElementById("ram-available");
const swapUsageEl = document.getElementById("swap-usage");
const swapDetailEl = document.getElementById("swap-detail");
const gpuTempEl = document.getElementById("gpu-temp");
const gpuDetailEl = document.getElementById("gpu-detail");
const networkUsageSummaryEl = document.getElementById("network-usage-summary");
const networkDetailEl = document.getElementById("network-detail");
const hostOverviewRiskEl = document.getElementById("host-overview-risk");
const hostOverviewSummaryEl = document.getElementById("host-overview-summary");
const alertsEl = document.getElementById("alerts");
const notesEl = document.getElementById("notes");
const lastUpdatedEl = document.getElementById("last-updated");
const temperatureRowsEl = document.getElementById("temperature-rows");
const processRowsEl = document.getElementById("process-rows");
const processDetailStatusEl = document.getElementById("process-detail-status");
const processDetailMetaEl = document.getElementById("process-detail-meta");
const processDetailCommandEl = document.getElementById("process-detail-command");
const processDetailPathsEl = document.getElementById("process-detail-paths");
const processSafeActionButtonEl = document.getElementById("process-safe-action-btn");
const fanRowsEl = document.getElementById("fan-rows");
const networkRowsEl = document.getElementById("network-rows");
const diskIoRowsEl = document.getElementById("disk-io-rows");
const developerStatusSummaryEl = document.getElementById("developer-status-summary");
const developerPortRowsEl = document.getElementById("developer-port-rows");
const developerServiceRowsEl = document.getElementById("developer-service-rows");
const developerContainerRowsEl = document.getElementById("developer-container-rows");
const diskCardsEl = document.getElementById("disk-cards");
const gpuCardsEl = document.getElementById("gpu-cards");
const heartbeatSummaryEl = document.getElementById("heartbeat-summary");
const heartbeatRowsEl = document.getElementById("heartbeat-rows");
const swapProcessRowsEl = document.getElementById("swap-process-rows");
const gpuProcessRowsEl = document.getElementById("gpu-process-rows");
const cpuTotalProgressEl = document.getElementById("cpu-total-progress");
const cpuTotalProgressTrackEl = document.getElementById("cpu-total-progress-track");
const cpuTotalTextEl = document.getElementById("cpu-total-text");
const cpuCoreGridEl = document.getElementById("cpu-core-grid");
const cpuThermalSummaryEl = document.getElementById("cpu-thermal-summary");
const cpuPackageTempEl = document.getElementById("cpu-package-temp");
const cpuThermalCoreGridEl = document.getElementById("cpu-thermal-core-grid");
const historyStatusEl = document.getElementById("history-status");
const historyCardsEl = document.getElementById("history-cards");
const fanHistoryEventsEl = document.getElementById("fan-history-events");
const auditLogEl = document.getElementById("audit-log");
const pingSummaryEl = document.getElementById("ping-summary");
const pingCacheMetaEl = document.getElementById("ping-cache-meta");
const pingRowsEl = document.getElementById("ping-rows");

const powerSummaryMetaEl = document.getElementById("power-summary-meta");
const powerSourceRowsEl = document.getElementById("power-source-rows");
const cpuPolicyMetaEl = document.getElementById("cpu-policy-meta");
const automationSummaryEl = document.getElementById("automation-summary");
const automationRuleMetaEl = document.getElementById("automation-rule-meta");

const fanStatusEl = document.getElementById("fan-status");
const fanModeEl = document.getElementById("fan-mode");
const fanProfileEl = document.getElementById("fan-profile");
const fanSpeedRangeEl = document.getElementById("fan-speed-range");
const fanSpeedSliderEl = document.getElementById("fan-speed-slider");
const fanSpeedValueEl = document.getElementById("fan-speed-value");
const fanCurveButtonEl = document.getElementById("fan-curve-btn");
const fanActionButtons = Array.from(document.querySelectorAll("[data-fan-action]"));
const fanGuidanceEl = document.getElementById("fan-guidance");

const saveSettingsButtonEl = document.getElementById("save-settings-btn");
const refreshSecondsEl = document.getElementById("refresh-seconds");
const gpuTempWarningEl = document.getElementById("gpu-temp-warning");
const gpuTempCriticalEl = document.getElementById("gpu-temp-critical");
const cpuTempWarningEl = document.getElementById("cpu-temp-warning");
const memoryWarningEl = document.getElementById("memory-warning");
const diskWarningEl = document.getElementById("disk-warning");
const advancedFanRangeEl = document.getElementById("advanced-fan-range");
const automationFanCurveSelfHealEl = document.getElementById("automation-fan-curve-self-heal");
const automationCooldownSecondsEl = document.getElementById("automation-cooldown-seconds");
const settingsSaveStatusEl = document.getElementById("settings-save-status");

const dashboardCardTogglesEl = document.getElementById("dashboard-card-toggles");
const widgetCardTogglesEl = document.getElementById("widget-card-toggles");
const dashboardGridEls = Array.from(document.querySelectorAll(".dashboard-grid"));
const summaryCardsEl = document.getElementById("summary-cards");
const collapsiblePanels = Array.from(document.querySelectorAll("[data-collapsible]"));
const pageViewEls = Array.from(document.querySelectorAll("[data-page-view]"));
const pageLinkEls = Array.from(document.querySelectorAll("[data-page-link]"));
const pageShellEl = document.querySelector(".page-shell");
const operationsHeadingEl = document.getElementById("operations-heading");
const operationsDetailEl = document.getElementById("operations-detail");
const manualRefreshButtonEl = document.getElementById("manual-refresh-btn");
const refreshCountdownEl = document.getElementById("refresh-countdown");
const activeWorkspaceChipEl = document.getElementById("active-workspace-chip");
const operationsRibbonEl = document.querySelector(".operations-ribbon");
const globalFeedbackEl = document.getElementById("global-feedback");

const COLLAPSIBLE_STORAGE_KEY = "linux-status-dashboard.collapsible-panels.v1";
const PAGE_VIEW_STORAGE_KEY = "linux-status-dashboard.page-view.v1";

const diagnosticsTimestampEl = document.getElementById("diagnostics-timestamp");
const diagnosticsHealthEl = document.getElementById("diagnostics-health");
const diagnosticsHealthMetaEl = document.getElementById("diagnostics-health-meta");
const diagnosticsCommandRowsEl = document.getElementById("diagnostics-command-rows");
const diagnosticsConfigMetaEl = document.getElementById("diagnostics-config-meta");
const diagnosticsFanMetaEl = document.getElementById("diagnostics-fan-meta");
const diagnosticsRuntimeAlertsEl = document.getElementById("diagnostics-runtime-alerts");
const diagnosticsAlertHistoryEl = document.getElementById("diagnostics-alert-history");
const diagnosticsAuditEntriesEl = document.getElementById("diagnostics-audit-entries");
const diagnosticsServiceLogsEl = document.getElementById("diagnostics-service-logs");

const hostOverviewStatusEl = document.getElementById("host-overview-status");
const hostIdentityMetaEl = document.getElementById("host-identity-meta");
const hostFirewallMetaEl = document.getElementById("host-firewall-meta");
const hostListenerRowsEl = document.getElementById("host-listener-rows");
const hostConnectionRowsEl = document.getElementById("host-connection-rows");
const hostOverviewNotesEl = document.getElementById("host-overview-notes");

const actionPriorityTitleEl = document.getElementById("action-priority-title");
const actionPriorityCopyEl = document.getElementById("action-priority-copy");
const actionPriorityButtonEl = document.getElementById("action-priority-button");
const actionThermalTitleEl = document.getElementById("action-thermal-title");
const actionThermalCopyEl = document.getElementById("action-thermal-copy");
const actionThermalButtonEl = document.getElementById("action-thermal-button");
const actionStorageTitleEl = document.getElementById("action-storage-title");
const actionStorageCopyEl = document.getElementById("action-storage-copy");
const actionStorageButtonEl = document.getElementById("action-storage-button");
const actionDeveloperTitleEl = document.getElementById("action-developer-title");
const actionDeveloperCopyEl = document.getElementById("action-developer-copy");
const actionDeveloperButtonEl = document.getElementById("action-developer-button");
const actionNetworkTitleEl = document.getElementById("action-network-title");
const actionNetworkCopyEl = document.getElementById("action-network-copy");
const actionNetworkButtonEl = document.getElementById("action-network-button");

const dashboardState = {
  refreshMs: 5000,
  refreshTimeout: null,
  refreshCountdownTimer: null,
  refreshPromise: null,
  refreshInFlight: false,
  queuedRefresh: false,
  feedbackTimer: null,
  activePage: null,
  fanActionBusy: false,
  settingsBusy: false,
  selectedProcessPid: null,
  processActionBusy: false,
  lastMetrics: null,
  lastHostOverview: null,
  consecutiveFailures: 0,
  lastSuccessfulRefreshAt: 0,
  nextRefreshAt: 0,
  refreshAbortController: null,
  initialLoadComplete: false,
};

function announce(message) {
  if (!liveRegionEl || !message) {
    return;
  }

  liveRegionEl.textContent = "";
  window.setTimeout(() => {
    liveRegionEl.textContent = message;
  }, 20);
}

function createAbortError(message) {
  const error = new Error(message);
  error.name = "AbortError";
  return error;
}

function isAbortError(error) {
  return error?.name === "AbortError";
}

function getPageLabel(pageId) {
  const matchingButton = pageLinkEls.find((button) => button.dataset.pageTarget === pageId);
  return matchingButton?.textContent?.trim() || "Overview";
}

function updateActiveWorkspaceChip(pageId = dashboardState.activePage) {
  if (!activeWorkspaceChipEl) {
    return;
  }

  activeWorkspaceChipEl.textContent = `Workspace: ${getPageLabel(pageId)}`;
}

function setOperationsState(state, heading, detail) {
  operationsRibbonEl?.setAttribute("data-sync-state", state);
  pageShellEl?.setAttribute("data-sync-state", state);

  if (heading && operationsHeadingEl) {
    operationsHeadingEl.textContent = heading;
  }

  if (detail && operationsDetailEl) {
    operationsDetailEl.textContent = detail;
  }
}

function setShellLoadingState(isLoading) {
  pageShellEl?.classList.toggle("is-loading", isLoading);
}

function setManualRefreshBusy(isBusy) {
  if (!manualRefreshButtonEl) {
    return;
  }

  manualRefreshButtonEl.disabled = isBusy;
  manualRefreshButtonEl.textContent = isBusy ? "Refreshing…" : "Refresh now";
  manualRefreshButtonEl.setAttribute("aria-busy", String(isBusy));
}

function clearGlobalFeedback() {
  if (dashboardState.feedbackTimer) {
    window.clearTimeout(dashboardState.feedbackTimer);
    dashboardState.feedbackTimer = null;
  }

  if (!globalFeedbackEl) {
    return;
  }

  globalFeedbackEl.hidden = true;
  globalFeedbackEl.textContent = "";
  delete globalFeedbackEl.dataset.tone;
}

function showGlobalFeedback(message, tone = "info", options = {}) {
  const { persist = false } = options;
  if (!globalFeedbackEl || !message) {
    return;
  }

  clearGlobalFeedback();
  globalFeedbackEl.hidden = false;
  globalFeedbackEl.dataset.tone = tone;
  globalFeedbackEl.textContent = message;

  if (!persist) {
    dashboardState.feedbackTimer = window.setTimeout(() => {
      clearGlobalFeedback();
    }, 5000);
  }
}

function updateRefreshCountdown() {
  if (!refreshCountdownEl) {
    return;
  }

  if (dashboardState.refreshInFlight) {
    refreshCountdownEl.textContent = "Refresh in progress";
    return;
  }

  if (!dashboardState.nextRefreshAt) {
    refreshCountdownEl.textContent = dashboardState.lastSuccessfulRefreshAt
      ? "Next refresh: waiting…"
      : "Next refresh: pending";
    return;
  }

  const remainingMs = dashboardState.nextRefreshAt - Date.now();
  if (remainingMs <= 0) {
    refreshCountdownEl.textContent = "Next refresh: due";
    return;
  }

  refreshCountdownEl.textContent = `Next refresh: ${Math.ceil(remainingMs / 1000)}s`;
}

function startRefreshCountdownTimer() {
  if (dashboardState.refreshCountdownTimer) {
    return;
  }

  dashboardState.refreshCountdownTimer = window.setInterval(updateRefreshCountdown, 1000);
}

function readCollapsedPanels() {
  try {
    const raw = window.localStorage.getItem(COLLAPSIBLE_STORAGE_KEY);
    return raw ? JSON.parse(raw) : {};
  } catch {
    return {};
  }
}

function writeCollapsedPanels(state) {
  try {
    window.localStorage.setItem(COLLAPSIBLE_STORAGE_KEY, JSON.stringify(state));
  } catch {
    // Ignore storage failures gracefully.
  }
}

function readPreferredPage() {
  const fallback = pageViewEls[0]?.dataset.pageView || "overview";
  try {
    return window.localStorage.getItem(PAGE_VIEW_STORAGE_KEY) || fallback;
  } catch {
    return fallback;
  }
}

function writePreferredPage(pageId) {
  try {
    window.localStorage.setItem(PAGE_VIEW_STORAGE_KEY, pageId);
  } catch {
    // Ignore storage failures gracefully.
  }
}

function setActivePage(pageId, options = {}) {
  const { persist = true, scroll = true } = options;
  if (!pageViewEls.length) {
    return;
  }

  const nextPage = pageViewEls.find((page) => page.dataset.pageView === pageId) || pageViewEls[0];
  if (!nextPage) {
    return;
  }

  const nextPageId = nextPage.dataset.pageView;
  const pageChanged = dashboardState.activePage !== nextPageId;
  dashboardState.activePage = nextPageId;

  pageViewEls.forEach((page) => {
    const isActive = page === nextPage;
    page.hidden = !isActive;
    page.classList.toggle("is-active", isActive);
  });

  if (pageChanged) {
    nextPage.classList.remove("is-transitioning");
    window.requestAnimationFrame(() => {
      nextPage.classList.add("is-transitioning");
      nextPage.addEventListener(
        "animationend",
        () => {
          nextPage.classList.remove("is-transitioning");
        },
        { once: true },
      );
    });
  }

  pageLinkEls.forEach((button) => {
    const isActive = button.dataset.pageTarget === nextPageId;
    button.classList.toggle("is-active", isActive);
    button.setAttribute("aria-pressed", String(isActive));
    if (isActive) {
      button.setAttribute("aria-current", "page");
    } else {
      button.removeAttribute("aria-current");
    }
  });

  if (persist) {
    writePreferredPage(nextPageId);
  }

  updateActiveWorkspaceChip(nextPageId);

  if (pageChanged && scroll) {
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
}

function getPageIdForTarget(target) {
  return target?.closest("[data-page-view]")?.dataset.pageView || null;
}

function setCollapsibleState(panel, collapsed, options = {}) {
  const { persist = true } = options;
  const id = panel.dataset.collapsible;
  const button = panel.querySelector(".collapsible-toggle");
  const content = panel.querySelector(".collapsible-content");
  if (!id || !button || !content) {
    return;
  }

  button.setAttribute("aria-expanded", String(!collapsed));
  button.textContent = collapsed ? button.dataset.labelShow || "Show details" : button.dataset.labelHide || "Hide details";
  content.hidden = collapsed;
  panel.classList.toggle("is-collapsed", collapsed);

  if (persist) {
    const savedState = readCollapsedPanels();
    savedState[id] = collapsed;
    writeCollapsedPanels(savedState);
  }
}

function initializeCollapsibles() {
  const savedState = readCollapsedPanels();

  for (const panel of collapsiblePanels) {
    const button = panel.querySelector(".collapsible-toggle");
    const content = panel.querySelector(".collapsible-content");
    const id = panel.dataset.collapsible;
    if (!button || !content || !id) {
      continue;
    }

    const labelText = button.textContent.trim();
    const showLabel = labelText.startsWith("Hide") ? labelText.replace(/^Hide/i, "Show") : labelText;
    const hideLabel = showLabel.startsWith("Show") ? showLabel.replace(/^Show/i, "Hide") : `Hide ${showLabel.toLowerCase()}`;
    button.dataset.labelShow = showLabel;
    button.dataset.labelHide = hideLabel;

    const collapsed = Object.prototype.hasOwnProperty.call(savedState, id)
      ? Boolean(savedState[id])
      : panel.dataset.defaultCollapsed === "true";

    setCollapsibleState(panel, collapsed, { persist: false });
    button.addEventListener("click", () => {
      const nextCollapsed = button.getAttribute("aria-expanded") === "true";
      setCollapsibleState(panel, nextCollapsed);
    });
  }
}

function revealAndScrollToTarget({ panelId = null, selector = null } = {}) {
  const target = panelId
    ? document.querySelector(`[data-panel="${panelId}"]`)
    : (selector ? document.querySelector(selector) : null);

  if (!target) {
    return;
  }

  const pageId = getPageIdForTarget(target);
  if (pageId) {
    setActivePage(pageId, { scroll: false });
  }

  // Reveal panel if hidden by dashboard card visibility settings.
  if (target.classList.contains("panel-hidden") || target.classList.contains("cards-grid-hidden")) {
    target.classList.remove("panel-hidden", "cards-grid-hidden");
    // Also check the corresponding toggle checkbox to persist visibility.
    const checkbox = dashboardCardTogglesEl?.querySelector(`input[data-card="${panelId}"]`);
    if (checkbox && !checkbox.checked) {
      checkbox.checked = true;
    }
  }

  const collapsiblePanel = target.matches("[data-collapsible]") ? target : target.closest("[data-collapsible]");
  if (collapsiblePanel) {
    setCollapsibleState(collapsiblePanel, false);
  }

  window.requestAnimationFrame(() => {
    target.scrollIntoView({ behavior: "smooth", block: "start" });
  });
}

function configureActionButton(button, label, target) {
  button.textContent = label;
  button.dataset.panelId = target.panelId || "";
  button.dataset.selector = target.selector || "";
}

function actionButtonHandler(event) {
  const button = event.currentTarget;
  revealAndScrollToTarget({
    panelId: button.dataset.panelId || null,
    selector: button.dataset.selector || null,
  });
}

function formatProfileLabel(profile, fallback = "Custom") {
  if (!profile) {
    return fallback;
  }

  const normalized = String(profile).trim().toLowerCase();
  const labels = {
    curve: "Curve",
    silent: "Silent",
    balanced: "Balanced",
    performance: "Performance",
    extreme: "Extreme",
    custom: "Custom",
  };

  return labels[normalized] || `${normalized.charAt(0).toUpperCase()}${normalized.slice(1)}`;
}

function formatBytes(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return "-";
  }

  const units = ["B", "KB", "MB", "GB", "TB", "PB"];
  let amount = Number(value);
  let unitIndex = 0;
  while (amount >= 1024 && unitIndex < units.length - 1) {
    amount /= 1024;
    unitIndex += 1;
  }
  return `${amount.toFixed(1)} ${units[unitIndex]}`;
}

function formatRate(value) {
  return `${formatBytes(value)}/s`;
}

function formatPercent(value) {
  return `${Number(value).toFixed(1)}%`;
}

function formatTimestamp(epochSeconds) {
  if (!epochSeconds) {
    return "-";
  }
  const date = new Date(epochSeconds * 1000);
  return date.toLocaleString();
}

function formatAge(seconds) {
  const totalSeconds = Math.max(0, Math.round(Number(seconds) || 0));
  if (totalSeconds < 60) {
    return `${totalSeconds}s ago`;
  }

  const minutes = Math.floor(totalSeconds / 60);
  const remainder = totalSeconds % 60;
  if (minutes < 60) {
    return `${minutes}m ${remainder}s ago`;
  }

  const hours = Math.floor(minutes / 60);
  return `${hours}h ${minutes % 60}m ago`;
}

function formatTemperature(value) {
  return value != null && Number.isFinite(Number(value)) ? `${Number(value).toFixed(1)}°C` : "unavailable";
}

function formatCount(value, singular, plural = `${singular}s`) {
  const count = Number(value) || 0;
  return `${count} ${count === 1 ? singular : plural}`;
}

function normalizeRiskText(value) {
  return String(value || "unknown")
    .replace(/[_-]+/g, " ")
    .replace(/\b\w/g, (char) => char.toUpperCase());
}

function renderActionOverview(metrics = dashboardState.lastMetrics, hostOverview = dashboardState.lastHostOverview) {
  if (!metrics) {
    return;
  }

  const alerts = Array.isArray(metrics.alerts) ? metrics.alerts.filter((alert) => !alert.startsWith("No immediate")) : [];
  const fanControl = metrics.fanControl || {};
  const disks = Array.isArray(metrics.disks) ? [...metrics.disks].sort((left, right) => (right.percent || 0) - (left.percent || 0)) : [];
  const hottestDisk = disks[0] || null;
  const developer = metrics.developer || {};
  const watchedPortSummary = developer.watchedPorts?.summary || {};
  const serviceSummary = developer.services?.summary || {};
  const hostOverall = hostOverview?.overall || {};
  const exposureCounts = hostOverview?.networkExposure?.counts || {};
  const networkVisible = exposureCounts.networkVisible || 0;
  const primaryGpu = Array.isArray(metrics.gpus) ? metrics.gpus[0] : null;
  const cpuPackageTemp = metrics.cpu?.thermal?.package?.value ?? metrics.cpu?.thermal?.maxCelsius ?? null;
  const thermalSummaryBits = [
    `CPU ${formatTemperature(cpuPackageTemp)}`,
    `GPU ${formatTemperature(primaryGpu?.temperature)}`,
  ];

  const attentionCandidates = [];
  if (alerts.length) {
    attentionCandidates.push({
      score: 4,
      title: `${formatCount(alerts.length, "active alert")} need review`,
      copy: alerts[0],
      buttonLabel: "Open alerts",
      target: { panelId: "alerts" },
    });
  }
  if (fanControl.available && fanControl.readOnly) {
    attentionCandidates.push({
      score: 3,
      title: "Fan writes are blocked",
      copy: fanControl.readOnlyReason || "Telemetry is live, but manual fan changes are currently unavailable.",
      buttonLabel: "Open fan controls",
      target: { selector: ".fan-control-panel" },
    });
  }
  if (hottestDisk && hottestDisk.percent >= 85) {
    attentionCandidates.push({
      score: 3,
      title: `${hottestDisk.mountpoint} is under storage pressure`,
      copy: `${formatPercent(hottestDisk.percent)} used • ${formatBytes(hottestDisk.available)} free on the most constrained visible mount.`,
      buttonLabel: "Open disks",
      target: { panelId: "disks" },
    });
  }
  if ((watchedPortSummary.closed || 0) > 0 || ((serviceSummary.count || 0) > 0 && (serviceSummary.active || 0) < (serviceSummary.count || 0))) {
    attentionCandidates.push({
      score: 2,
      title: "Local runtime needs a quick check",
      copy: `${watchedPortSummary.open || 0}/${watchedPortSummary.count || 0} watched ports open • ${serviceSummary.active || 0}/${serviceSummary.count || 0} services active.`,
      buttonLabel: "Open developer status",
      target: { panelId: "developer" },
    });
  }
  if (hostOverview && (networkVisible > 0 || hostOverall.risk === "review" || hostOverall.risk === "unknown")) {
    attentionCandidates.push({
      score: 2,
      title: networkVisible > 0 ? `${formatCount(networkVisible, "network-visible listener")} exposed` : "Host exposure should be reviewed",
      copy: hostOverall.summary || hostOverview.networkExposure?.summary || "Host overview collected a network exposure snapshot worth checking.",
      buttonLabel: "Open host overview",
      target: { panelId: "host_overview" },
    });
  }

  const topAttention = attentionCandidates.sort((left, right) => right.score - left.score)[0] || {
    title: "No immediate issue is standing out",
    copy: metrics.health?.summary || "System health looks stable across the currently visible local telemetry.",
    buttonLabel: "Open alerts",
    target: { panelId: "alerts" },
  };

  actionPriorityTitleEl.textContent = topAttention.title;
  actionPriorityCopyEl.textContent = topAttention.copy;
  configureActionButton(actionPriorityButtonEl, topAttention.buttonLabel, topAttention.target);

  const fanWriteState = !fanControl.available
    ? "Fan control unavailable"
    : fanControl.readOnly
      ? "Read only"
      : `${formatProfileLabel(fanControl.profileLabel || fanControl.profile, fanControl.mode || "Custom")} ready`;
  const fanTargetText = fanControl.summaryTarget != null ? `target ${fanControl.summaryTarget}%` : `mode ${fanControl.mode || "unknown"}`;
  actionThermalTitleEl.textContent = `${fanWriteState} • ${fanTargetText}`;
  actionThermalCopyEl.textContent = `${thermalSummaryBits.join(" • ")} • ${fanControl.readOnlyReason || fanStatusEl.textContent || "Review fan guidance and live fan telemetry."}`;
  configureActionButton(actionThermalButtonEl, "Open fan controls", { selector: ".fan-control-panel" });

  const storageTitle = hottestDisk
    ? `${hottestDisk.mountpoint} at ${formatPercent(hottestDisk.percent)}`
    : "No mounted disk snapshot yet";
  const busiestDiskIo = Array.isArray(metrics.diskIo)
    ? [...metrics.diskIo].sort((left, right) => (right.busyPercent || 0) - (left.busyPercent || 0))[0]
    : null;
  const storageCopy = hottestDisk
    ? `${formatBytes(hottestDisk.available)} free • ${busiestDiskIo ? `${busiestDiskIo.name} busy ${formatPercent(busiestDiskIo.busyPercent)}` : "Disk I/O sample pending."}`
    : "Disk usage and activity will appear once the backend returns a mounted disk snapshot.";
  actionStorageTitleEl.textContent = storageTitle;
  actionStorageCopyEl.textContent = storageCopy;
  configureActionButton(actionStorageButtonEl, hottestDisk && hottestDisk.percent >= 85 ? "Open disks now" : "Open disks", { panelId: "disks" });

  const closedPorts = watchedPortSummary.closed || Math.max((watchedPortSummary.count || 0) - (watchedPortSummary.open || 0), 0);
  const inactiveServices = Math.max((serviceSummary.count || 0) - (serviceSummary.active || 0), 0);
  actionDeveloperTitleEl.textContent = `${formatCount(closedPorts, "closed port")} • ${formatCount(inactiveServices, "inactive service")}`;
  actionDeveloperCopyEl.textContent = `${watchedPortSummary.open || 0}/${watchedPortSummary.count || 0} watched ports open • ${serviceSummary.active || 0}/${serviceSummary.count || 0} services active across the current local runtime snapshot.`;
  configureActionButton(actionDeveloperButtonEl, "Open developer status", { panelId: "developer" });

  const busiestInterface = Array.isArray(metrics.network)
    ? [...metrics.network].sort((left, right) => ((right.rxBytesPerSecond || 0) + (right.txBytesPerSecond || 0)) - ((left.rxBytesPerSecond || 0) + (left.txBytesPerSecond || 0)))[0]
    : null;
  const hostMeta = hostOverview?.meta || {};
  const isCached = hostMeta.cached;
  const cacheAge = hostMeta.cacheAgeSeconds;
  const staleAfter = hostMeta.staleAfterSeconds;
  const cacheContext = isCached && cacheAge != null
    ? staleAfter != null && cacheAge >= staleAfter
      ? ` • ${cacheAge}s old (stale)`
      : ` • ${cacheAge}s old`
    : "";
  actionNetworkTitleEl.textContent = hostOverview
    ? `${normalizeRiskText(hostOverall.risk)} • ${formatCount(networkVisible, "network-visible listener")}`
    : "Waiting for host overview snapshot";
  actionNetworkCopyEl.textContent = hostOverview
    ? `${hostOverall.summary || hostOverview.networkExposure?.summary || "Exposure snapshot ready."}${cacheContext}${busiestInterface ? ` • Busiest interface ${busiestInterface.name}` : ""}`
    : `${networkDetailEl.textContent || "Network activity is available, but host exposure is still loading."}`;
  configureActionButton(actionNetworkButtonEl, hostOverview ? "Open host overview" : "Open network I/O", hostOverview ? { panelId: "host_overview" } : { panelId: "network" });
}

function createListItem(text, className = "") {
  const li = document.createElement("li");
  li.textContent = text;
  if (className) {
    li.className = className;
  }
  return li;
}

function setRows(target, rows) {
  target.replaceChildren(...rows);
}

function createCellRow(cells) {
  const tr = document.createElement("tr");
  for (const cell of cells) {
    const td = document.createElement("td");
    if (cell instanceof Node) {
      td.appendChild(cell);
    } else {
      td.textContent = cell;
    }
    tr.appendChild(td);
  }
  return tr;
}

function createBadge(text, tone = "neutral") {
  const badge = document.createElement("span");
  badge.className = `status-badge ${tone}`;
  badge.textContent = text;
  return badge;
}

function formatDiskHealthSuffix(health) {
  if (!health) {
    return "";
  }

  if (health.available) {
    const status = health.health || "unknown";
    if (status === "healthy") {
      return " • SMART healthy";
    }
    if (status === "failed") {
      return " • SMART failed";
    }
    return " • SMART available";
  }

  if (health.reason) {
    return ` • SMART unavailable (${health.reason})`;
  }

  return " • SMART unavailable";
}

function createEmptyState(message) {
  const div = document.createElement("div");
  div.className = "empty-state";
  div.textContent = message;
  return div;
}

function createInspectButton(pid) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "secondary-button table-action-button";
  button.textContent = dashboardState.selectedProcessPid === pid ? "Selected" : "Inspect";
  button.disabled = dashboardState.selectedProcessPid === pid;
  button.addEventListener("click", () => {
    loadProcessDetail(pid);
  });
  return button;
}

function createServiceActionButtons(service, onAction) {
  const safeAction = service.safeAction || {};
  if (!safeAction.allowed || !safeAction.actions || safeAction.actions.length === 0) {
    const span = document.createElement("span");
    span.textContent = "-";
    span.className = "muted-text";
    return span;
  }

  const container = document.createElement("div");
  container.className = "action-buttons-inline";

  safeAction.actions.forEach((action) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "secondary-button table-action-button small-button";
    button.textContent = action.charAt(0).toUpperCase() + action.slice(1);
    button.dataset.serviceId = safeAction.serviceId;
    button.dataset.action = action;
    button.addEventListener("click", () => {
      onAction(safeAction.serviceId, action);
    });
    container.appendChild(button);
  });

  return container;
}

/** U1 — Health score faktör breakdown listesini render et */
const healthFactorsEl = document.getElementById("health-factors");
const healthFactorsToggleEl = document.getElementById("health-factors-toggle");

if (healthFactorsToggleEl) {
  healthFactorsToggleEl.addEventListener("click", () => {
    const expanded = healthFactorsToggleEl.getAttribute("aria-expanded") === "true";
    healthFactorsToggleEl.setAttribute("aria-expanded", String(!expanded));
    healthFactorsToggleEl.textContent = expanded ? "Show breakdown" : "Hide breakdown";
    if (healthFactorsEl) healthFactorsEl.hidden = expanded;
  });
}

function renderHealthFactors(factors) {
  if (!healthFactorsEl) return;
  if (!Array.isArray(factors) || factors.length === 0) {
    healthFactorsEl.replaceChildren();
    return;
  }
  const statusTone = { ok: "ok", warning: "warn", critical: "danger", unknown: "muted" };
  const items = factors.map((f) => {
    const row = document.createElement("div");
    row.className = "health-factor-row";
    const badge = createBadge(f.status || "?", statusTone[f.status] || "muted");
    const label = document.createElement("span");
    label.className = "health-factor-label";
    label.textContent = f.label || f.key;
    const detail = document.createElement("span");
    detail.className = "health-factor-detail";
    detail.textContent = f.detail || "";
    row.append(badge, label, detail);
    return row;
  });
  healthFactorsEl.replaceChildren(...items);
}


function renderProgressCard({ title, subtitle, meta, percent, warn = false }) {
  const card = document.createElement("article");
  card.className = "disk-card";
  const safePercent = Math.min(Math.max(Number(percent) || 0, 0), 100);


  const heading = document.createElement("h3");
  heading.className = "resource-name";
  heading.textContent = title;

  const subtitleEl = document.createElement("p");
  subtitleEl.className = "resource-meta";
  subtitleEl.textContent = subtitle;

  const metaEl = document.createElement("p");
  metaEl.className = "resource-meta";
  metaEl.textContent = meta;

  const track = document.createElement("div");
  track.className = "progress-track";
  track.setAttribute("role", "progressbar");
  track.setAttribute("aria-label", title);
  track.setAttribute("aria-valuemin", "0");
  track.setAttribute("aria-valuemax", "100");
  track.setAttribute("aria-valuenow", safePercent.toFixed(1));
  track.setAttribute("aria-valuetext", `${safePercent.toFixed(1)} percent`);

  const fill = document.createElement("div");
  fill.className = `progress-fill${warn ? " warn" : ""}`;
  fill.style.width = `${safePercent}%`;
  fill.setAttribute("aria-hidden", "true");
  track.appendChild(fill);

  card.append(heading, subtitleEl, metaEl, track);
  return card;
}

function createCoreTile(index, percent) {
  const tile = document.createElement("div");
  tile.className = "core-tile";

  const label = document.createElement("span");
  label.textContent = `Core ${index}`;

  const value = document.createElement("strong");
  value.textContent = formatPercent(percent);

  tile.append(label, value);
  return tile;
}

function createThermalTile(label, value, subtitle = "") {
  const tile = document.createElement("div");
  tile.className = "core-tile thermal-tile";

  const text = document.createElement("div");
  const name = document.createElement("span");
  name.textContent = label;
  text.appendChild(name);

  if (subtitle) {
    const meta = document.createElement("div");
    meta.className = "resource-meta";
    meta.textContent = subtitle;
    text.appendChild(meta);
  }

  const strong = document.createElement("strong");
  strong.textContent = `${Number(value).toFixed(1)}°C`;
  tile.append(text, strong);
  return tile;
}

function createAuditEntry(entry) {
  const li = document.createElement("li");
  li.className = "audit-entry";

  const header = document.createElement("div");
  header.className = "audit-entry-header";

  const label = document.createElement("strong");
  label.textContent = `${entry.actor} • ${entry.action}`;

  const time = document.createElement("span");
  time.textContent = entry.time || formatTimestamp(entry.ts);

  const message = document.createElement("p");
  message.className = "resource-meta";
  message.textContent = entry.message || "No detail available.";

  header.append(label, time);
  li.append(header, message);
  return li;
}

function createSparklinePath(values, width = 180, height = 44) {
  const numericValues = values.filter((value) => Number.isFinite(Number(value))).map(Number);
  if (numericValues.length === 0) {
    return "";
  }

  if (numericValues.length === 1) {
    const midY = height / 2;
    return `M 0 ${midY} L ${width} ${midY}`;
  }

  const minValue = Math.min(...numericValues);
  const maxValue = Math.max(...numericValues);
  const range = Math.max(maxValue - minValue, 1);

  return numericValues
    .map((value, index) => {
      const x = (index / (numericValues.length - 1)) * width;
      const y = height - (((value - minValue) / range) * height);
      return `${index === 0 ? "M" : "L"} ${x.toFixed(1)} ${y.toFixed(1)}`;
    })
    .join(" ");
}

function createHistoryCard({ title, value, subtitle, values }) {
  const card = document.createElement("article");
  card.className = "history-card";

  const heading = document.createElement("h3");
  heading.className = "resource-name";
  heading.textContent = title;

  const valueEl = document.createElement("strong");
  valueEl.className = "history-value";
  valueEl.textContent = value;

  const subtitleEl = document.createElement("p");
  subtitleEl.className = "resource-meta";
  subtitleEl.textContent = subtitle;

  const sparkline = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  sparkline.setAttribute("viewBox", "0 0 180 44");
  sparkline.setAttribute("class", "history-sparkline");

  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  path.setAttribute("d", createSparklinePath(values));
  sparkline.appendChild(path);

  card.append(heading, valueEl, subtitleEl, sparkline);
  return card;
}

function renderHistory(history) {
  const samples = history.samples || [];
  historyStatusEl.textContent = samples.length
    ? `Last ${Math.round((history.retentionSeconds || 0) / 60)} minutes • ${history.sampleCount} samples`
    : "Waiting for history...";

  const latest = samples.at(-1);
  if (!latest) {
    historyCardsEl.replaceChildren(createEmptyState("History samples will appear after a few refreshes."));
  } else {
    const cards = [
      createHistoryCard({
        title: "CPU trend",
        value: formatPercent(latest.cpuTotalPercent ?? 0),
        subtitle: "Total CPU activity over the short history window",
        values: samples.map((sample) => sample.cpuTotalPercent ?? 0),
      }),
      createHistoryCard({
        title: "GPU temp trend",
        value: latest.gpuTemp !== null && latest.gpuTemp !== undefined ? `${latest.gpuTemp}°C` : "N/A",
        subtitle: "Primary GPU temperature trend",
        values: samples.map((sample) => sample.gpuTemp ?? 0),
      }),
      createHistoryCard({
        title: "Network trend",
        value: `${formatRate(latest.networkRxBytesPerSecond ?? 0)} ↓`,
        subtitle: `${formatRate(latest.networkTxBytesPerSecond ?? 0)} ↑ across all interfaces`,
        values: samples.map((sample) => (sample.networkRxBytesPerSecond ?? 0) + (sample.networkTxBytesPerSecond ?? 0)),
      }),
      createHistoryCard({
        title: "Disk I/O trend",
        value: `${formatRate(latest.diskReadBytesPerSecond ?? 0)} read`,
        subtitle: `${formatRate(latest.diskWriteBytesPerSecond ?? 0)} write across visible disks`,
        values: samples.map((sample) => (sample.diskReadBytesPerSecond ?? 0) + (sample.diskWriteBytesPerSecond ?? 0)),
      }),
      createHistoryCard({
        title: "Fan RPM trend",
        value: `${latest.fanMaxRpm ?? 0} RPM`,
        subtitle: `Mode ${formatProfileLabel(latest.fanProfile, latest.fanMode || "Custom")} • target ${latest.fanTargetPercent ?? 0}%`,
        values: samples.map((sample) => sample.fanMaxRpm ?? 0),
      }),
      createHistoryCard({
        title: "Memory pressure",
        value: formatPercent(latest.memoryPercent ?? 0),
        subtitle: "RAM usage trend over the short history window",
        values: samples.map((sample) => sample.memoryPercent ?? 0),
      }),
    ];

    historyCardsEl.replaceChildren(...cards);
  }

  fanHistoryEventsEl.replaceChildren(
    ...(history.fanEvents?.length
      ? history.fanEvents.map(createAuditEntry)
      : [createListItem("No fan control events recorded yet.", "ok")]),
  );
}

function renderHistoryFallback(message) {
  historyStatusEl.textContent = "History unavailable";
  historyCardsEl.replaceChildren(createEmptyState(message));
  fanHistoryEventsEl.replaceChildren(createListItem("History endpoint is unavailable.", ""));
}

function setRefreshInterval(refreshSeconds) {
  dashboardState.refreshMs = Math.max(1000, Number(refreshSeconds || 5) * 1000);
}

function getRetryDelayMs() {
  const baseDelay = Math.max(5000, dashboardState.refreshMs || 5000);
  const multiplier = Math.min(2 ** Math.max(dashboardState.consecutiveFailures - 1, 0), 6);
  return Math.min(baseDelay * multiplier, 30000);
}

function scheduleRefresh(delayMs = dashboardState.refreshMs) {
  if (dashboardState.refreshTimeout) {
    window.clearTimeout(dashboardState.refreshTimeout);
  }

  const safeDelay = Math.max(0, Number(delayMs) || dashboardState.refreshMs || 5000);
  dashboardState.nextRefreshAt = Date.now() + safeDelay;
  updateRefreshCountdown();
  dashboardState.refreshTimeout = window.setTimeout(() => {
    dashboardState.refreshTimeout = null;
    void loadMetrics();
  }, safeDelay);
}

async function requestJSON(url, options = {}) {
  const {
    method = "GET",
    payload = null,
    timeoutMs = 12000,
    signal = null,
  } = options;

  const controller = new AbortController();
  let timedOut = false;
  const abortFromParent = () => {
    controller.abort();
  };

  if (signal) {
    if (signal.aborted) {
      controller.abort();
    } else {
      signal.addEventListener("abort", abortFromParent, { once: true });
    }
  }

  const timeoutId = window.setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, timeoutMs);

  try {
    const response = await fetch(url, {
      method,
      headers: payload ? { "Content-Type": "application/json" } : undefined,
      body: payload ? JSON.stringify(payload) : undefined,
      cache: "no-store",
      signal: controller.signal,
    });

    const rawText = await response.text();
    let data = {};
    if (rawText) {
      try {
        data = JSON.parse(rawText);
      } catch {
        if (!response.ok) {
          throw new Error(`HTTP ${response.status}`);
        }
        throw new Error(`Invalid JSON returned from ${url}`);
      }
    }

    if (!response.ok) {
      throw new Error(data?.message || `HTTP ${response.status}`);
    }

    return data;
  } catch (error) {
    if (controller.signal.aborted) {
      throw createAbortError(timedOut ? `Request timed out after ${Math.ceil(timeoutMs / 1000)}s.` : "Request was cancelled.");
    }
    throw error;
  } finally {
    window.clearTimeout(timeoutId);
    signal?.removeEventListener?.("abort", abortFromParent);
  }
}

async function postJSON(url, payload, options = {}) {
  return requestJSON(url, {
    method: "POST",
    payload,
    timeoutMs: 10000,
    signal: options.signal || null,
  });
}

function renderSettings(config, meta) {
  if (!config) {
    return;
  }

  refreshSecondsEl.value = Math.round(config.app.refreshIntervalMs / 1000);
  gpuTempWarningEl.value = config.alerts.gpuTempWarning;
  gpuTempCriticalEl.value = config.alerts.gpuTempCritical;
  cpuTempWarningEl.value = config.alerts.cpuTempWarning;
  memoryWarningEl.value = config.alerts.memoryWarning;
  diskWarningEl.value = config.alerts.diskWarning;
  advancedFanRangeEl.checked = Boolean(config.fan.allowAdvancedRange);
  automationFanCurveSelfHealEl.checked = Boolean(config.automation?.fanCurveSelfHeal?.enabled);
  automationCooldownSecondsEl.value = Number(config.automation?.fanCurveSelfHeal?.cooldownSeconds || 900);
  settingsSaveStatusEl.textContent = `Config path: ${meta.configPath}`;

  renderDashboardSettings(config.dashboard);
  renderWidgetSettings(config.widget);
}

function renderDashboardSettings(dashboardConfig) {
  if (!dashboardConfig) {
    return;
  }

  const layout = dashboardConfig.layout || "normal";
  const layoutRadios = document.querySelectorAll('input[name="dashboard-layout"]');
  layoutRadios.forEach((radio) => {
    radio.checked = radio.value === layout;
  });

  const visibleCards = new Set(dashboardConfig.cards || []);
  const checkboxes = dashboardCardTogglesEl.querySelectorAll('input[type="checkbox"][data-card]');
  checkboxes.forEach((cb) => {
    cb.checked = visibleCards.has(cb.dataset.card);
  });

  applyWidgetLayout(layout);
  applyCardVisibility(visibleCards);
}

function renderWidgetSettings(widgetConfig) {
  if (!widgetConfig) {
    return;
  }

  const layout = widgetConfig.layout || "normal";
  const layoutRadios = document.querySelectorAll('input[name="widget-layout"]');
  layoutRadios.forEach((radio) => {
    radio.checked = radio.value === layout;
  });

  const visibleCards = new Set(widgetConfig.cards || []);
  const checkboxes = widgetCardTogglesEl.querySelectorAll('input[type="checkbox"][data-card]');
  checkboxes.forEach((cb) => {
    cb.checked = visibleCards.has(cb.dataset.card);
  });
}

function applyWidgetLayout(layout) {
  for (const grid of dashboardGridEls) {
    grid.classList.toggle("layout-vertical", layout === "vertical");
  }
}

function applyCardVisibility(visibleCards) {
  const allPanels = document.querySelectorAll("[data-panel]");
  allPanels.forEach((panel) => {
    const panelId = panel.dataset.panel;
    const isHidden = !visibleCards.has(panelId);
    panel.classList.toggle("panel-hidden", isHidden);
  });

  if (summaryCardsEl) {
    summaryCardsEl.classList.toggle("cards-grid-hidden", !visibleCards.has("summary"));
  }
}

function getDashboardConfigFromUI() {
  const layoutRadio = document.querySelector('input[name="dashboard-layout"]:checked');
  const layout = layoutRadio ? layoutRadio.value : "normal";

  const checkboxes = dashboardCardTogglesEl.querySelectorAll('input[type="checkbox"][data-card]');
  const cards = [];
  checkboxes.forEach((cb) => {
    if (cb.checked) {
      cards.push(cb.dataset.card);
    }
  });

  return { layout, cards };
}

function getWidgetConfigFromUI() {
  const layoutRadio = document.querySelector('input[name="widget-layout"]:checked');
  const layout = layoutRadio ? layoutRadio.value : "normal";

  const checkboxes = widgetCardTogglesEl.querySelectorAll('input[type="checkbox"][data-card]');
  const cards = [];
  checkboxes.forEach((cb) => {
    if (cb.checked) {
      cards.push(cb.dataset.card);
    }
  });

  return { layout, cards };
}

function renderFanControl(fanControl) {
  if (!fanControl) {
    return;
  }

  fanModeEl.textContent = fanControl.available ? (fanControl.readOnly ? "Read only" : fanControl.mode) : "Unavailable";
  fanProfileEl.textContent = `Profile: ${fanControl.profileLabel || formatProfileLabel(fanControl.profile)}`;
  fanSpeedRangeEl.textContent = `Range: ${fanControl.speedRange.min}–${fanControl.speedRange.max}%`;

  if (!fanControl.available) {
    fanStatusEl.textContent = fanControl.reason || "GPU fan control is unavailable.";
  } else if (fanControl.readOnly) {
    fanStatusEl.textContent = fanControl.readOnlyReason || "Telemetry works, but fan writes are currently blocked.";
  } else if (fanControl.targets?.length) {
    fanStatusEl.textContent = fanControl.targets.map((item) => `Fan ${item.id}: ${item.targetSpeed}%`).join(" • ");
  } else {
    fanStatusEl.textContent = "Fan control is ready.";
  }

  fanSpeedSliderEl.min = String(fanControl.speedRange.min);
  fanSpeedSliderEl.max = String(fanControl.speedRange.max);
  const targetValue = fanControl.summaryTarget ?? fanControl.manualSpeed ?? fanControl.speedRange.min;
  if (document.activeElement !== fanSpeedSliderEl) {
    fanSpeedSliderEl.value = String(targetValue);
  }
  fanSpeedSliderEl.disabled = !fanControl.available || fanControl.readOnly || dashboardState.fanActionBusy;
  fanSpeedValueEl.textContent = `${fanSpeedSliderEl.value}%`;

  for (const button of fanActionButtons) {
    const buttonProfile = button.dataset.fanProfile || null;
    const selected = button.dataset.fanAction === "curve"
      ? fanControl.mode === "curve"
      : fanControl.mode === "manual" && buttonProfile === fanControl.profile;
    button.classList.toggle("selected", selected);
    button.disabled = !fanControl.available || fanControl.readOnly || dashboardState.fanActionBusy;
  }

  fanCurveButtonEl.disabled = !fanControl.available || fanControl.readOnly || dashboardState.fanActionBusy;

  if (fanControl.readOnly && fanControl.readOnlyReason) {
    fanGuidanceEl.hidden = false;
    fanGuidanceEl.innerHTML = buildFanWriteGuidance(fanControl.readOnlyReason);
  } else {
    fanGuidanceEl.hidden = true;
    fanGuidanceEl.innerHTML = "";
  }
}

function renderDeveloperStatus(developer) {
  const watchedPorts = developer?.watchedPorts?.watched || [];
  const portSummary = developer?.watchedPorts?.summary || {};
  const services = developer?.services?.services || [];
  const serviceSummary = developer?.services?.summary || {};
  const containers = developer?.services?.containers || [];
  developerStatusSummaryEl.textContent = `${portSummary.open || 0}/${portSummary.count || watchedPorts.length} watched ports open • ${serviceSummary.active || 0}/${serviceSummary.count || services.length} services active • ${containers.length} containers running`;

  const portRows = watchedPorts.map((entry) =>
    createCellRow([
      entry.label,
      entry.target,
      createBadge(entry.open ? "Open" : "Closed", entry.open ? "ok" : "muted"),
      entry.latencyMs !== null && entry.latencyMs !== undefined ? `${entry.detail} • ${entry.latencyMs} ms` : (entry.detail || "-"),
    ]),
  );
  setRows(developerPortRowsEl, portRows.length ? portRows : [createCellRow(["-", "-", createBadge("Empty", "muted"), "No watched ports configured."])]);

  const serviceRows = services.map((service) => {
    const tone = service.status === "active" || service.status === "listening"
      ? "ok"
      : service.status === "unknown"
        ? "muted"
        : "warn";
    const actionButtons = createServiceActionButtons(service, applyServiceAction);
    return createCellRow([
      service.label,
      createBadge(service.status, tone),
      service.unit === "-" ? service.scope : `${service.scope} • ${service.unit}`,
      service.detail || "-",
      actionButtons,
    ]);
  });
  setRows(developerServiceRowsEl, serviceRows.length ? serviceRows : [createCellRow(["-", createBadge("Empty", "muted"), "-", "No services configured.", "-"])]);

  const containerRows = containers.map((c) => {
    return createCellRow([
      c.name,
      createBadge(c.status, "ok"),
      `${c.cpu}%`,
      c.memory,
      `${c.memPercent}%`
    ]);
  });
  setRows(developerContainerRowsEl, containerRows.length ? containerRows : [createCellRow(["-", createBadge("Empty", "muted"), "-", "-", "-"])]);
}

function renderHeartbeats(heartbeats) {
  const entries = heartbeats?.entries || [];
  const summary = heartbeats?.summary || {};
  heartbeatSummaryEl.textContent = entries.length
    ? `${summary.fresh || 0} fresh • ${summary.stale || 0} stale • ${summary.error || 0} error • ${summary.warn || 0} warn`
    : "No local heartbeats received yet.";

  const rows = entries.map((entry) => {
    let tone = "ok";
    if (entry.stale) {
      tone = "warn";
    } else if (entry.status === "error") {
      tone = "danger";
    } else if (entry.status === "warn") {
      tone = "warn";
    } else if (entry.status === "idle") {
      tone = "muted";
    }

    return createCellRow([
      entry.source,
      createBadge(entry.stale ? `${entry.status} / stale` : entry.status, tone),
      `${formatTimestamp(entry.lastSeenTs)} • ${formatAge(entry.ageSeconds)}`,
      `${entry.ttlSeconds}s`,
      entry.message || "-",
    ]);
  });

  setRows(heartbeatRowsEl, rows.length ? rows : [createCellRow(["-", createBadge("Waiting", "muted"), "-", "-", "POST /api/v1/heartbeat to populate this table."])]);
}

function renderPingMonitor(ping) {
  const summary = ping?.summary || {};
  const targets = ping?.targets || [];

  if (!ping?.available) {
    pingSummaryEl.textContent = "ping command is unavailable on this host.";
  } else {
    pingSummaryEl.textContent = `${summary.reachable || 0}/${summary.count || targets.length} targets reachable • ${summary.unreachable || 0} unreachable`;
  }

  const checkedAt = ping?.checkedAt ? formatTimestamp(ping.checkedAt) : "-";
  const age = ping?.cacheAgeSeconds != null ? `${ping.cacheAgeSeconds}s old` : "-";
  const ttl = ping?.cacheTtlSeconds != null ? `${ping.cacheTtlSeconds}s ttl` : "-";
  pingCacheMetaEl.textContent = `Cache: ${age} • ${ttl} • ${checkedAt}`;

  const rows = targets.map((target) => {
    let tone = "muted";
    if (target.status === "reachable") {
      tone = "ok";
    } else if (target.status === "unreachable") {
      tone = "warn";
    }

    const detail = target.latencyMs != null
      ? `${target.detail} • ${target.latencyMs} ms`
      : (target.detail || "-");

    return createCellRow([
      target.label,
      target.host,
      createBadge(target.status || "unknown", tone),
      detail,
    ]);
  });

  setRows(pingRowsEl, rows.length ? rows : [createCellRow(["-", "-", createBadge("Empty", "muted"), "No ping targets configured."])]);
}

function createDiagItem(label, value) {
  const div = document.createElement("div");
  div.className = "diag-item";
  const labelSpan = document.createElement("span");
  labelSpan.className = "diag-label";
  labelSpan.textContent = label;
  const valueSpan = document.createElement("span");
  valueSpan.className = "diag-value";
  if (value instanceof Node) {
    valueSpan.appendChild(value);
  } else {
    valueSpan.textContent = value;
  }
  div.append(labelSpan, valueSpan);
  return div;
}

function renderProcessDetailState(message, tone = "muted") {
  processDetailStatusEl.textContent = message;
  processDetailStatusEl.className = `panel-copy process-detail-status ${tone}`;
}

function renderProcessDetail(process) {
  if (!process) {
    processSafeActionButtonEl.disabled = true;
    processSafeActionButtonEl.dataset.pid = "";
    processDetailMetaEl.replaceChildren(createDiagItem("Status", createBadge("Idle", "muted")));
    processDetailCommandEl.textContent = "No process selected.";
    processDetailPathsEl.textContent = "No process selected.";
    renderProcessDetailState("Select a PID from the table to inspect ownership, command line and safe-action eligibility.");
    return;
  }

  const safety = process.safety || {};
  const safeAction = process.safeAction || {};
  const tone = safety.allowed ? "ok" : "warn";
  const stateValue = String(process.state || "unknown").split(" ")[0];
  const ownerMeta = process.ownerUid != null ? `${process.owner} (${process.ownerUid})` : (process.owner || "unknown");

  processDetailMetaEl.replaceChildren(
    createDiagItem("PID", String(process.pid)),
    createDiagItem("Parent PID", process.parentPid != null ? String(process.parentPid) : "-"),
    createDiagItem("State", createBadge(stateValue, tone)),
    createDiagItem("Owner", ownerMeta),
    createDiagItem("Nice", process.nice != null ? String(process.nice) : "Unavailable"),
    createDiagItem("Threads", String(process.threads ?? 0)),
    createDiagItem("RAM / Swap", `${formatBytes(process.rss || 0)} / ${formatBytes(process.swap || 0)}`),
    createDiagItem("Virtual mem", process.virtualMemory ? formatBytes(process.virtualMemory) : "-"),
    createDiagItem("VRAM", process.gpuMemoryMiB ? `${process.gpuMemoryMiB} MiB${process.gpuName ? ` • ${process.gpuName}` : ""}` : "-"),
    createDiagItem("Safe action", createBadge(safeAction.allowed ? "Allowed" : "Blocked", safeAction.allowed ? "ok" : "warn")),
  );


  processDetailCommandEl.textContent = process.commandLine || process.command || "-";
  processDetailPathsEl.textContent = `cwd: ${process.cwd || "unavailable"}\nexe: ${process.exe || "unavailable"}`;
  renderProcessDetailState(safeAction.summary || safety.summary || "Process detail loaded.", tone);

  processSafeActionButtonEl.dataset.pid = String(process.pid);
  processSafeActionButtonEl.disabled = !safeAction.allowed || dashboardState.processActionBusy;
}

async function loadProcessDetail(pid, options = {}) {
  const { silent = false } = options;
  const previousStatus = processDetailStatusEl.textContent;
  const previousStatusClass = processDetailStatusEl.className;
  dashboardState.selectedProcessPid = pid;
  if (!silent) {
    renderProcessDetailState(`Inspecting PID ${pid}…`);
  }

  try {
    const data = await requestJSON(`/api/process-detail?pid=${encodeURIComponent(pid)}`, { timeoutMs: 10000 });
    renderProcessDetail(data.process);
    if (silent) {
      processDetailStatusEl.textContent = previousStatus;
      processDetailStatusEl.className = previousStatusClass;
    }
  } catch (error) {
    processSafeActionButtonEl.disabled = true;
    processSafeActionButtonEl.dataset.pid = "";
    processDetailMetaEl.replaceChildren(createDiagItem("Status", createBadge("Unavailable", "warn")));
    processDetailCommandEl.textContent = "Process detail could not be loaded.";
    processDetailPathsEl.textContent = "The selected PID may have exited or denied inspection.";
    renderProcessDetailState(error.message, "warn");
  }
}

async function applyProcessPriorityAction(pid) {
  dashboardState.processActionBusy = true;
  processSafeActionButtonEl.disabled = true;
  renderProcessDetailState(`Lowering priority for PID ${pid}…`);

  try {
    const response = await postJSON("/api/process-action", {
      action: "lower_priority",
      pid,
      increaseBy: 5,
    });
    dashboardState.processActionBusy = false;
    renderProcessDetail(response.process);
    renderProcessDetailState(response.message || "Safe priority change applied.", "ok");
    announce(response.message || `Priority lowered for PID ${pid}.`);
    showGlobalFeedback(response.message || `Priority lowered for PID ${pid}.`, "success");
    await loadMetrics();
  } catch (error) {
    dashboardState.processActionBusy = false;
    renderProcessDetailState(error.message, "warn");
    announce(error.message);
    showGlobalFeedback(error.message, "error");
    if (dashboardState.selectedProcessPid) {
      await loadProcessDetail(dashboardState.selectedProcessPid, { silent: true });
    }
  } finally {
    dashboardState.processActionBusy = false;
  }
}

async function applyServiceAction(serviceId, action) {
  const button = document.querySelector(`button[data-service-id="${serviceId}"][data-action="${action}"]`);
  if (!button) {
    announce(`Unable to find the ${action} control for ${serviceId}.`);
    return;
  }
  const originalText = button.textContent;
  button.disabled = true;
  button.textContent = "...";
  announce(`${action}ing service ${serviceId}…`);

  try {
    const response = await postJSON("/api/service-action", {
      serviceId,
      action,
    });
    button.disabled = false;
    button.textContent = originalText;
    announce(response.message || `Service ${serviceId} ${action}ed.`);
    showGlobalFeedback(response.message || `Service ${serviceId} ${action}ed.`, "success");
    await loadMetrics();
  } catch (error) {
    button.disabled = false;
    button.textContent = originalText;
    announce(error.message);
    showGlobalFeedback(error.message, "error");
  }
}

function renderDiagnostics(data) {
  if (!data) {
    renderDoctorPanel(null);
    renderCapabilityMatrix(null);
    return;
  }

  renderDoctorPanel(data);
  renderCapabilityMatrix(data.capabilities);

  diagnosticsTimestampEl.textContent = data.timestamp ? `Snapshot at ${formatTimestamp(data.timestamp)}` : "Diagnostics snapshot";

  const health = data.health || {};
  const healthTone = health.status === "ok" ? "ok" : "warn";
  diagnosticsHealthEl.textContent = health.status || "unknown";
  diagnosticsHealthEl.parentElement.className = `chip ${healthTone}`;

  const portProbe = health.portProbe || {};
  const healthMetaChildren = [
    createDiagItem("Host", health.host || "-"),
    createDiagItem("Port", String(health.port ?? "-")),
    createDiagItem("Loopback only", health.loopbackOnly ? "Yes" : "No"),
    createDiagItem("Port probe", createBadge(portProbe.status || "unknown", portProbe.open ? "ok" : "muted")),
    portProbe.latencyMs != null ? createDiagItem("Port latency", `${portProbe.latencyMs} ms`) : null,
    health.listener ? createDiagItem("Listener", health.listener) : null,
  ].filter(Boolean);
  diagnosticsHealthMetaEl.replaceChildren(...healthMetaChildren);

  const commands = data.commands || {};
  const commandEntries = [
    commands.nvidiaSmi,
    commands.nvidiaSettings,
    commands.sensors,
    commands.claude,
    commands.git,
    commands.npm,
    commands.node,
    commands.python3
  ].filter(Boolean);
  const commandRows = commandEntries.map((cmd) =>
    createCellRow([
      cmd.command,
      createBadge(cmd.available ? "Available" : "Missing", cmd.available ? "ok" : "muted"),
      cmd.path || "-",
    ]),
  );
  setRows(diagnosticsCommandRowsEl, commandRows.length ? commandRows : [createCellRow(["-", createBadge("Empty", "muted"), "-"])]);

  const config = data.config || {};
  const configStatusBadge = config.exists
    ? (config.validJson ? (config.sanitized ? createBadge("Valid", "ok") : createBadge("Valid (unsanitized)", "warn")) : createBadge("Invalid JSON", "danger"))
    : createBadge("Missing", "muted");
  const configMetaChildren = [
    createDiagItem("Status", configStatusBadge),
    createDiagItem("Path", config.path || "-"),
    config.error ? createDiagItem("Error", config.error) : null,
  ].filter(Boolean);
  diagnosticsConfigMetaEl.replaceChildren(...configMetaChildren);

  const fanControl = data.fanControl || {};
  const fanStatusBadge = fanControl.available
    ? (fanControl.writeAllowed ? createBadge("Writable", "ok") : createBadge("Read only", "warn"))
    : createBadge("Unavailable", "muted");
  const fanMetaChildren = [
    createDiagItem("Status", fanStatusBadge),
    createDiagItem("Mode", fanControl.mode || "-"),
    fanControl.fanIds?.length ? createDiagItem("Fan IDs", fanControl.fanIds.join(", ")) : null,
  ];
  if (fanControl.curveService?.exists) {
    const curveBadge = createBadge(fanControl.curveService.active ? "Active" : fanControl.curveService.subState, fanControl.curveService.active ? "ok" : "muted");
    fanMetaChildren.push(createDiagItem("Curve service", curveBadge));
  }
  if (!fanControl.writeAllowed && fanControl.readOnlyReason) {
    const guidance = document.createElement("div");
    guidance.className = "diag-guidance";
    guidance.innerHTML = buildFanWriteGuidance(fanControl.readOnlyReason);
    fanMetaChildren.push(guidance);
  }
  diagnosticsFanMetaEl.replaceChildren(...fanMetaChildren.filter(Boolean));

  const runtimeAlerts = data.recentState?.runtimeAlerts || [];
  const activeAlerts = runtimeAlerts.filter((a) => a.severity !== "normal");
  if (activeAlerts.length) {
    diagnosticsRuntimeAlertsEl.replaceChildren(
      ...activeAlerts.map((alert) => {
        const tone = alert.severity === "critical" ? "" : alert.severity === "warning" ? "" : "ok";
        return createListItem(`${alert.source}: ${alert.message}`, tone);
      }),
    );
  } else {
    const recoveryAlerts = runtimeAlerts.filter((a) => a.severity === "normal");
    diagnosticsRuntimeAlertsEl.replaceChildren(
      ...(recoveryAlerts.length
        ? recoveryAlerts.map((a) => createListItem(`${a.source}: ${a.message}`, "ok"))
        : [createListItem("No active runtime alerts.", "ok")]),
    );
  }

  const alertHistory = data.recentState?.alertHistory || [];
  diagnosticsAlertHistoryEl.replaceChildren(
    ...(alertHistory.length
      ? alertHistory.map((entry) => {
          const tone = entry.severity === "critical" ? "" : entry.severity === "normal" ? "ok" : "";
          return createListItem(`${entry.source}: ${entry.previous} → ${entry.severity} — ${entry.message}`, tone);
        })
      : [createListItem("No alert transitions recorded.", "ok")]),
  );

  const auditEntries = data.recentState?.auditLog || [];
  diagnosticsAuditEntriesEl.replaceChildren(
    ...(auditEntries.length ? auditEntries.map(createAuditEntry) : [createListItem("No audit entries.", "ok")]),
  );

  const serviceLogs = data.serviceLogs || [];
  if (serviceLogs.length) {
    diagnosticsServiceLogsEl.replaceChildren(
      ...serviceLogs.map((log) => {
        const block = document.createElement("div");
        block.className = "service-log-block";
        const heading = document.createElement("h4");
        heading.textContent = `${log.label} (${log.unit})`;
        if (log.available && log.lines?.length) {
          const lines = document.createElement("pre");
          lines.className = "log-lines";
          lines.textContent = log.lines.join("\n");
          block.append(heading, lines);
        } else {
          const error = document.createElement("p");
          error.className = "log-error";
          error.textContent = log.error || "Logs unavailable.";
          block.append(heading, error);
        }
        return block;
      }),
    );
  } else {
    diagnosticsServiceLogsEl.replaceChildren(createEmptyState("No service log excerpts available."));
  }
}

function automationTone(status) {
  if (status === "healthy" || status === "triggered") {
    return "ok";
  }
  if (status === "watching" || status === "cooldown") {
    return "warn";
  }
  if (status === "error") {
    return "danger";
  }
  return "muted";
}

const phase2AlertsSummaryEl = document.getElementById("phase2-alerts-summary");
const phase2AlertsListEl = document.getElementById("phase2-alerts-list");
const doctorPanelSummaryEl = document.getElementById("doctor-panel-summary");
const doctorCommandRowsEl = document.getElementById("doctor-command-rows");
const doctorPermissionsMetaEl = document.getElementById("doctor-permissions-meta");
const doctorIssuesListEl = document.getElementById("doctor-issues-list");
const capabilityMatrixSummaryEl = document.getElementById("capability-matrix-summary");
const capabilityMatrixRowsEl = document.getElementById("capability-matrix-rows");
const exposureRiskSummaryEl = document.getElementById("exposure-risk-summary");
const exposureRiskRowsEl = document.getElementById("exposure-risk-rows");
const auditLogStatusSummaryEl = document.getElementById("audit-log-status-summary");
const auditLogStatusMetaEl = document.getElementById("audit-log-status-meta");

const alertHistorySummaryEl = document.getElementById("alert-history-summary");
const alertHistoryMetaEl = document.getElementById("alert-history-meta");
const alertHistoryListEl = document.getElementById("alert-history-list");
const eventsSummaryEl = document.getElementById("events-summary");
const eventsListEl = document.getElementById("events-list");
const historyStorageSummaryEl = document.getElementById("history-storage-summary");
const historyStorageMetaEl = document.getElementById("history-storage-meta");
const auditRotationSummaryEl = document.getElementById("audit-rotation-summary");
const auditRotationMetaEl = document.getElementById("audit-rotation-meta");

function renderPhase2Alerts(alerts) {
  if (!phase2AlertsSummaryEl || !phase2AlertsListEl) return;
  const activeAlerts = Array.isArray(alerts) ? alerts : [];
  if (activeAlerts.length === 0) {
    phase2AlertsSummaryEl.textContent = "No active phase 2 alerts.";
    phase2AlertsListEl.replaceChildren(createListItem("All metrics are within normal bounds.", "ok"));
    return;
  }
  const criticalCount = activeAlerts.filter((a) => a.severity === "critical").length;
  const warningCount = activeAlerts.filter((a) => a.severity === "warning").length;
  phase2AlertsSummaryEl.textContent = `${activeAlerts.length} alert(s) — ${criticalCount} critical, ${warningCount} warning`;
  const items = activeAlerts.map((alert) => {
    const tone = alert.severity === "critical" ? "" : alert.severity === "warning" ? "" : "ok";
    const severityLabel = alert.severity ? `[${alert.severity.toUpperCase()}] ` : "";
    const categoryLabel = alert.category ? `${alert.category}: ` : "";
    const valueInfo = alert.value != null && alert.threshold != null ? ` (${alert.value}${alert.unit || ""} / threshold ${alert.threshold}${alert.unit || ""})` : "";
    return createListItem(`${severityLabel}${categoryLabel}${alert.title}${valueInfo} — ${alert.message}`, tone);
  });
  phase2AlertsListEl.replaceChildren(...items);
}

function renderDoctorPanel(diagnostics) {
  if (!doctorPanelSummaryEl) return;
  const doctor = diagnostics?.doctor || {};
  const commands = doctor.commands || {};
  const permissions = doctor.permissions || {};
  const issues = doctor.issues || [];

  const cmdNames = ["nvidia_smi", "nvidia_settings", "sensors", "smartctl", "systemctl", "docker", "ss", "kpackagetool6"];
  const cmdLabels = {"nvidia_smi": "nvidia-smi", "nvidia_settings": "nvidia-settings", "sensors": "sensors", "smartctl": "smartctl", "systemctl": "systemctl", "docker": "docker", "ss": "ss", "kpackagetool6": "kpackagetool6"};
  const cmdRows = cmdNames.map((key) => {
    const cmd = commands[key] || {};
    return createCellRow([cmdLabels[key] || key, createBadge(cmd.available ? "Available" : "Missing", cmd.available ? "ok" : "muted"), cmd.path || "-"]);
  });
  if (doctorCommandRowsEl) setRows(doctorCommandRowsEl, cmdRows);

  if (doctorPermissionsMetaEl) {
    const permChildren = [];
    permChildren.push(createDiagItem("Fan write", permissions.fanWritePermission?.allowed ? "Allowed" : (permissions.fanWritePermission?.reason || "Blocked")));
    permChildren.push(createDiagItem("Session env", permissions.sessionEnvironment?.available ? permissions.sessionEnvironment.sessionType : "Unavailable"));
    permChildren.push(createDiagItem("Service boundary", permissions.serviceActionBoundary?.boundary || "unknown"));
    permChildren.push(createDiagItem("Port binding", permissions.portBindingConflict?.status || "unknown"));
    permChildren.push(createDiagItem("Config writable", permissions.configPathWritable ? "Yes" : "No"));
    permChildren.push(createDiagItem("Data writable", permissions.dataPathWritable ? "Yes" : "No"));
    doctorPermissionsMetaEl.replaceChildren(...permChildren);
  }

  if (doctorIssuesListEl) {
    const issueItems = issues.length > 0 ? issues.map((issue) => {
      const tone = issue.severity === "critical" ? "" : issue.severity === "warning" ? "" : "ok";
      const sev = issue.severity ? `[${issue.severity.toUpperCase()}] ` : "";
      return createListItem(`${sev}${issue.title} — ${issue.message}`, tone);
    }) : [createListItem("No doctor issues detected.", "ok")];
    doctorIssuesListEl.replaceChildren(...issueItems);
    const issueCountText = issues.length > 0 ? `${issues.length} issue(s) detected` : "All checks passed";
    doctorPanelSummaryEl.textContent = `Doctor: ${issueCountText}`;
  }
}

function renderCapabilityMatrix(capabilities) {
  if (!capabilityMatrixSummaryEl || !capabilityMatrixRowsEl) return;
  const caps = capabilities || {};
  const keys = Object.keys(caps);
  if (keys.length === 0) {
    capabilityMatrixSummaryEl.textContent = "Capability matrix unavailable.";
    setRows(capabilityMatrixRowsEl, [createCellRow(["-", createBadge("Unavailable", "muted"), "No capability data"])]);
    return;
  }
  const availableCount = keys.filter((k) => caps[k]?.available).length;
  capabilityMatrixSummaryEl.textContent = `${availableCount}/${keys.length} capabilities available`;
  const rows = keys.map((key) => {
    const cap = caps[key] || {};
    const label = key.replace(/([A-Z])/g, " $1").replace(/^./, (s) => s.toUpperCase()).trim();
    return createCellRow([label, createBadge(cap.status || "unknown", cap.available ? "ok" : "muted"), cap.reason || "-"]);
  });
  setRows(capabilityMatrixRowsEl, rows);
}

function renderExposureRisk(riskLabels) {
  if (!exposureRiskSummaryEl || !exposureRiskRowsEl) return;
  const labels = Array.isArray(riskLabels) ? riskLabels : [];
  if (labels.length === 0) {
    exposureRiskSummaryEl.textContent = "No exposure risk data.";
    setRows(exposureRiskRowsEl, [createCellRow(["-", "No listening sockets detected", "-", "-", "-"])]);
    return;
  }
  const highCount = labels.filter((l) => l.risk === "high").length;
  const mediumCount = labels.filter((l) => l.risk === "medium").length;
  exposureRiskSummaryEl.textContent = `${labels.length} label(s) — ${highCount} high, ${mediumCount} medium`;
  const rows = labels.map((label) => {
    const tone = label.risk === "high" ? "danger" : label.risk === "medium" ? "warn" : "ok";
    return createCellRow([createBadge(label.risk || "unknown", tone), label.reason || "-", label.port != null ? String(label.port) : "-", label.address || "-", label.service || "-"]);
  });
  setRows(exposureRiskRowsEl, rows);
}

function renderAuditLogStatus(metadata) {
  if (!auditLogStatusSummaryEl || !auditLogStatusMetaEl) return;
  const meta = metadata || {};
  if (!meta.exists) {
    auditLogStatusSummaryEl.textContent = "Audit log does not exist yet.";
    auditLogStatusMetaEl.replaceChildren(createDiagItem("Status", createBadge("No log file", "muted")));
    return;
  }
  const sizeMB = (meta.totalApproxBytes / 1024 / 1024).toFixed(2);
  auditLogStatusSummaryEl.textContent = `${meta.entries} entries, ${sizeMB} MB — ${meta.rotationRecommended ? "Rotation recommended" : "Healthy"}`;
  auditLogStatusMetaEl.replaceChildren(
    createDiagItem("Entries", String(meta.entries)),
    createDiagItem("Approx size", `${sizeMB} MB`),
    createDiagItem("Rotation needed", meta.rotationRecommended ? "Yes" : "No"),
    createDiagItem("Oldest entry", meta.oldestEntryAt ? formatTimestamp(meta.oldestEntryAt) : "N/A"),
    createDiagItem("Newest entry", meta.newestEntryAt ? formatTimestamp(meta.newestEntryAt) : "N/A"),
  );
}

function renderAlertHistory(alertHistory) {
  if (!alertHistorySummaryEl || !alertHistoryMetaEl || !alertHistoryListEl) return;
  const data = alertHistory || {};
  const summary = data.summary || {};
  const retention = data.retention || {};
  const items = data.items || [];

  if (items.length === 0) {
    alertHistorySummaryEl.textContent = "No alerts recorded yet.";
    alertHistoryMetaEl.replaceChildren(createDiagItem("Status", createBadge("Empty", "muted")));
    alertHistoryListEl.replaceChildren(createListItem("Alert history will populate automatically as conditions are detected.", "ok"));
    return;
  }

  const total = summary.total || 0;
  const active = summary.active || 0;
  const resolved = summary.resolved || 0;
  alertHistorySummaryEl.textContent = `${total} total — ${active} active, ${resolved} resolved (max ${retention.maxRecords || 500} records)`;
  alertHistoryMetaEl.replaceChildren(
    createDiagItem("Total", String(total)),
    createDiagItem("Active", String(active)),
    createDiagItem("Resolved", String(resolved)),
    createDiagItem("Max records", String(retention.maxRecords || 500)),
  );

  const listItems = items.map((item) => {
    const tone = item.severity === "critical" ? "" : item.severity === "warning" ? "" : "ok";
    const statusTag = item.status === "active" ? "[ACTIVE] " : "[RESOLVED] ";
    const severityTag = item.severity ? `[${item.severity.toUpperCase()}] ` : "";
    const valueInfo = item.lastValue != null ? ` (value: ${item.lastValue}${item.unit || ""})` : "";
    const occInfo = item.occurrences > 1 ? ` • ${item.occurrences} occurrences` : "";
    const suggestionInfo = item.suggestion ? ` — ${item.suggestion}` : "";
    return createListItem(`${statusTag}${severityTag}${item.title}${valueInfo}${occInfo}${suggestionInfo}`, tone);
  });
  alertHistoryListEl.replaceChildren(...listItems);
}

function renderEvents(eventsData) {
  if (!eventsSummaryEl || !eventsListEl) return;
  const data = eventsData || {};
  const summary = data.summary || {};
  const items = data.items || [];

  if (items.length === 0) {
    eventsSummaryEl.textContent = "No events recorded yet.";
    eventsListEl.replaceChildren(createListItem("Events will populate as alerts, audit actions, and diagnostics are collected.", "ok"));
    return;
  }

  const severity = summary.severity || {};
  eventsSummaryEl.textContent = `${summary.total || 0} events — ${severity.critical || 0} critical, ${severity.warning || 0} warning, ${severity.info || 0} info`;

  const listItems = items.map((event) => {
    let tone = "ok";
    if (event.severity === "critical") tone = "";
    else if (event.severity === "warning") tone = "";
    else tone = "ok";
    const typeTag = event.type ? `[${event.type.toUpperCase()}] ` : "";
    const timeStr = event.timestamp ? formatTimestamp(event.timestamp) : "";
    return createListItem(`${typeTag}${event.title} — ${event.message}${timeStr ? ` (${timeStr})` : ""}`, tone);
  });
  eventsListEl.replaceChildren(...listItems);
}

function renderHistoryStorageStatus(historyData) {
  if (!historyStorageSummaryEl || !historyStorageMetaEl) return;
  const metadata = historyData?.metadata || {};
  const storagePath = metadata.storagePath || "unknown";
  const entryCount = metadata.entryCount || 0;
  const maxEntries = metadata.maxEntries || 0;
  const oldest = metadata.oldestEntryAt ? formatTimestamp(metadata.oldestEntryAt) : "N/A";
  const newest = metadata.newestEntryAt ? formatTimestamp(metadata.newestEntryAt) : "N/A";
  const retentionPolicy = metadata.retentionPolicy || "unknown";
  const sizeWarning = metadata.sizeWarning;

  historyStorageSummaryEl.textContent = `${entryCount}/${maxEntries} entries — ${sizeWarning || "Healthy"}`;
  historyStorageMetaEl.replaceChildren(
    createDiagItem("Storage path", storagePath),
    createDiagItem("Entries", `${entryCount} / ${maxEntries}`),
    createDiagItem("Retention", retentionPolicy),
    createDiagItem("Oldest entry", oldest),
    createDiagItem("Newest entry", newest),
    sizeWarning ? createDiagItem("Size warning", sizeWarning) : null,
  );
}

function renderAuditRotationStatus(auditLogData) {
  if (!auditRotationSummaryEl || !auditRotationMetaEl) return;
  const meta = auditLogData?.auditLogMetadata || auditLogData?.metadata || {};
  if (!meta.exists) {
    auditRotationSummaryEl.textContent = "Audit log does not exist yet.";
    auditRotationMetaEl.replaceChildren(createDiagItem("Status", createBadge("No log file", "muted")));
    return;
  }
  const sizeMB = (meta.totalApproxBytes / 1024 / 1024).toFixed(2);
  const rotationReason = meta.rotationReason;
  const maxBytes = meta.maxRecommendedBytes ? `${(meta.maxRecommendedBytes / 1024 / 1024).toFixed(0)} MB` : "10 MB";
  const archives = meta.archiveCandidates || [];
  const archiveCount = archives.length;

  auditRotationSummaryEl.textContent = `${meta.entries} entries, ${sizeMB} MB — ${rotationReason ? "Rotation needed" : "OK"}`;
  const metaChildren = [
    createDiagItem("Entries", String(meta.entries || 0)),
    createDiagItem("Size", `${sizeMB} MB`),
    createDiagItem("Max recommended", maxBytes),
    createDiagItem("Rotation reason", rotationReason || "None — within limits"),
    createDiagItem("Archives", String(archiveCount)),
  ];
  auditRotationMetaEl.replaceChildren(...metaChildren);
}

function renderAutomation(automation) {
  if (!automationSummaryEl || !automationRuleMetaEl) {
    return;
  }

  const rule = automation?.rules?.[0];
  automationSummaryEl.textContent = automation?.summary || "No automation rules are currently active.";
  if (!rule) {
    automationRuleMetaEl.replaceChildren(
      createDiagItem("Status", createBadge("unavailable", "muted")),
      createDiagItem("Rule", "No automation rules loaded."),
    );
    return;
  }

  const cooldownText = rule.cooldownRemainingSeconds > 0
    ? `${rule.cooldownRemainingSeconds}s remaining`
    : `${rule.cooldownSeconds}s configured`;
  const triggerText = `${rule.consecutiveHits}/${rule.triggerSamples} unhealthy samples`;
  const gateText = `GPU ≥ ${rule.gpuWarningThreshold}°C`;
  const lastActionText = rule.lastTriggeredTs ? formatTimestamp(rule.lastTriggeredTs) : "Not triggered yet";

  automationRuleMetaEl.replaceChildren(
    createDiagItem("Rule", rule.label || "Fan-curve self-heal"),
    createDiagItem("Status", createBadge(rule.status || "unknown", automationTone(rule.status))),
    createDiagItem("Trigger", triggerText),
    createDiagItem("Cooldown", cooldownText),
    createDiagItem("Gate", gateText),
    createDiagItem("Last action", lastActionText),
    createDiagItem("Last message", rule.lastMessage || "-"),
  );
}

function toneForSnapshotState(state) {
  if (state === "ok") {
    return "ok";
  }
  if (state === "partial" || state === "warning") {
    return "warn";
  }
  if (state === "error") {
    return "danger";
  }
  return "muted";
}

function renderHostOverview(data) {
  if (!data) {
    return;
  }

  dashboardState.lastHostOverview = data;

  const overall = data.overall || {};
  const identity = data.identity || {};
  const networkExposure = data.networkExposure || {};
  const firewall = data.firewall || {};
  const counts = networkExposure.counts || {};
  const networkVisible = counts.networkVisible || 0;
  const riskLabel = overall.risk === "local_only"
    ? "Local only"
    : networkVisible > 0
      ? `${networkVisible} visible`
      : overall.risk === "unknown"
        ? "Unknown"
        : "Review";

  hostOverviewRiskEl.textContent = riskLabel;
  hostOverviewSummaryEl.textContent = overall.summary || identity.summary || "Host overview ready.";
  hostOverviewStatusEl.textContent = `${identity.summary || "Identity unavailable."} • ${networkExposure.summary || "Exposure unavailable."}`;

  const addresses = (identity.addresses || []).map((entry) => `${entry.value} (${entry.scope})`).join(", ") || "No non-loopback address detected";
  hostIdentityMetaEl.replaceChildren(
    createDiagItem("Status", createBadge(identity.state || "unknown", toneForSnapshotState(identity.state))),
    createDiagItem("Hostname", identity.hostname || "-"),
    createDiagItem("FQDN", identity.fqdn || "-"),
    createDiagItem("OS", identity.os?.prettyName || "Unknown Linux"),
    createDiagItem("Kernel", identity.kernel?.release ? `${identity.kernel.release} • ${identity.kernel.arch || "unknown"}` : "unknown"),
    createDiagItem("Session", identity.sessionType || "unknown"),
    createDiagItem("Uptime", identity.uptimeHuman || "-"),
    createDiagItem("Addresses", addresses),
  );

  hostFirewallMetaEl.replaceChildren(
    createDiagItem("Status", createBadge(firewall.state || "unknown", toneForSnapshotState(firewall.state))),
    createDiagItem("Backend", firewall.backend || "unknown"),
    createDiagItem("Summary", firewall.summary || "Firewall summary unavailable."),
    createDiagItem("Incoming", firewall.defaultIncoming || "unknown"),
    createDiagItem("Outgoing", firewall.defaultOutgoing || "unknown"),
  );

  const listenerRows = (networkExposure.listeners || []).map((listener) => {
    const exposureTone = listener.exposure === "network-visible"
      ? "warn"
      : listener.exposure === "local-only"
        ? "ok"
        : "muted";
    const processLabel = listener.pid ? `${listener.process} (${listener.pid})` : (listener.process || "-");
    return createCellRow([
      String(listener.proto || "-").toUpperCase(),
      listener.bind || "-",
      createBadge(listener.exposure || "unknown", exposureTone),
      processLabel,
    ]);
  });
  setRows(
    hostListenerRowsEl,
    listenerRows.length ? listenerRows : [createCellRow(["-", "No listener snapshot", createBadge("idle", "muted"), "-"])],
  );

  const connectionRows = (networkExposure.connections || []).map((connection) => {
    const tone = connection.state === "established" ? "ok" : "muted";
    const processLabel = connection.pid ? `${connection.process} (${connection.pid})` : (connection.process || "-");
    return createCellRow([
      processLabel,
      connection.local || "-",
      connection.remote || "-",
      createBadge(connection.state || "unknown", tone),
    ]);
  });
  setRows(
    hostConnectionRowsEl,
    connectionRows.length ? connectionRows : [createCellRow(["-", "No active connections", "-", createBadge("idle", "muted")])],
  );

  const notes = data.notes || [];
  hostOverviewNotesEl.replaceChildren(
    ...(notes.length ? notes.map((note) => createListItem(note)) : [createListItem("Host overview collectors look healthy.", "ok")]),
  );

  renderExposureRisk(networkExposure.riskLabels);
  renderActionOverview();
}

function renderHostOverviewFallback(message) {
  dashboardState.lastHostOverview = null;
  hostOverviewRiskEl.textContent = "Unavailable";
  hostOverviewSummaryEl.textContent = message;
  hostOverviewStatusEl.textContent = message;
  hostIdentityMetaEl.replaceChildren(createDiagItem("Status", createBadge("unavailable", "warn")));
  hostFirewallMetaEl.replaceChildren(createDiagItem("Status", createBadge("unavailable", "warn")));
  setRows(hostListenerRowsEl, [createCellRow(["-", "Host overview unavailable", createBadge("error", "warn"), "-"])]);
  setRows(hostConnectionRowsEl, [createCellRow(["-", "Host overview unavailable", "-", createBadge("error", "warn")])]);
  hostOverviewNotesEl.replaceChildren(createListItem(message));
  renderActionOverview();
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

function buildFanWriteGuidance(reason) {
  return `<strong>Fan writes are blocked.</strong> ${escapeHtml(reason)}<br><br>To enable manual fan control, ensure <code>sudo -n nvidia-settings</code> works without a password prompt and that the dashboard service can see the current graphical session (<code>XAUTHORITY</code>, <code>DISPLAY</code>, <code>WAYLAND_DISPLAY</code>, <code>XDG_RUNTIME_DIR</code>, and the session bus). Restart the user service after login so the backend can re-check the active session files, or re-run <code>./install-widget.sh</code> if you want to refresh the full install flow.`;
}

async function loadDiagnostics(options = {}) {
  try {
    const data = await requestJSON("/api/diagnostics", {
      timeoutMs: 8000,
      signal: options.signal || null,
    });
    renderDiagnostics(data);
    return { ok: true };
  } catch (error) {
    if (isAbortError(error)) {
      throw error;
    }

    diagnosticsTimestampEl.textContent = `Diagnostics unavailable: ${error.message}`;
    return { ok: false, error };
  }
}

async function loadHostOverview(options = {}) {
  try {
    const data = await requestJSON("/api/host-overview", {
      timeoutMs: 10000,
      signal: options.signal || null,
    });
    renderHostOverview(data);
    return { ok: true };
  } catch (error) {
    if (isAbortError(error)) {
      throw error;
    }

    renderHostOverviewFallback(`Host overview is unavailable: ${error.message}`);
    return { ok: false, error };
  }
}

function renderMetrics(data) {
  dashboardState.lastMetrics = data;
  hostnameEl.textContent = data.meta.hostname;
  refreshRateEl.textContent = `${data.meta.refreshSeconds}s`;
  healthStateEl.textContent = data.health?.status || "Online";
  if (healthStateEl.parentElement) {
    const chip = healthStateEl.parentElement;
    chip.classList.toggle("success", data.health?.status === "excellent" || data.health?.status === "good");
    chip.classList.toggle("warning", data.health?.status === "warning");
    chip.classList.toggle("danger", data.health?.status === "critical");
  }
  healthScoreEl.textContent = data.health?.score != null ? `${data.health.score}/100` : "-";
  healthScoreDetailEl.textContent = data.health?.summary || "System metrics are within normal local bounds.";
  renderHealthFactors(data.health?.factors);

  uptimeEl.textContent = data.overview.uptimeHuman;
  loadAverageEl.textContent = `Load: ${data.overview.loadAverage.join(" / ")} • ${data.overview.cpuCount} cores`;

  const cpu = data.cpu;
  cpuUsageSummaryEl.textContent = formatPercent(cpu.totalPercent);
  const packageTemp = cpu.thermal?.package?.value;
  const governor = cpu.governor;
  const freqRange = cpu.frequencyRange;
  let freqInfo = "";
  if (cpu.frequencyMHz) {
    freqInfo = `${cpu.frequencyMHz.toFixed(0)} MHz`;
    if (freqRange?.minMHz && freqRange?.maxMHz) {
      freqInfo += ` (${freqRange.minMHz.toFixed(0)}-${freqRange.maxMHz.toFixed(0)})`;
    }
  }
  if (governor) {
    freqInfo += ` • ${governor}`;
  }
  cpuFrequencySummaryEl.textContent = freqInfo
    ? `Frequency: ${freqInfo}${packageTemp != null ? ` • Package ${Number(packageTemp).toFixed(1)}°C` : ""}`
    : (packageTemp != null ? `Package ${Number(packageTemp).toFixed(1)}°C` : "Frequency: unavailable");
  const safeCpuPercent = Math.min(Math.max(cpu.totalPercent, 0), 100);
  cpuTotalProgressEl.style.width = `${safeCpuPercent}%`;
  if (cpuTotalProgressTrackEl) {
    cpuTotalProgressTrackEl.setAttribute("aria-valuenow", safeCpuPercent.toFixed(1));
    cpuTotalProgressTrackEl.setAttribute("aria-valuetext", `${formatPercent(cpu.totalPercent)} total CPU usage`);
  }
  cpuTotalTextEl.textContent = `Total activity ${formatPercent(cpu.totalPercent)} across ${cpu.perCorePercent.length} cores.`;
  cpuCoreGridEl.replaceChildren(...cpu.perCorePercent.map((value, index) => createCoreTile(index, value)));

  if (cpu.thermal?.available) {
    const sensorCount = cpu.thermal.sensors?.length || 0;
    const maxTemp = cpu.thermal.maxCelsius != null ? `${Number(cpu.thermal.maxCelsius).toFixed(1)}°C max` : "-";
    const avgCore = cpu.thermal.averageCoreCelsius != null ? `${Number(cpu.thermal.averageCoreCelsius).toFixed(1)}°C core avg` : "Per-core sensors unavailable";
    cpuThermalSummaryEl.textContent = `${maxTemp} • ${avgCore} • ${sensorCount} CPU sensors`;
    cpuPackageTempEl.textContent = cpu.thermal.package
      ? `${cpu.thermal.package.label}: ${Number(cpu.thermal.package.value).toFixed(1)}°C`
      : "Package: unavailable";

    if (cpu.thermal.cores?.length) {
      cpuThermalCoreGridEl.replaceChildren(
        ...cpu.thermal.cores.map((core) => createThermalTile(`Core ${core.core}`, core.value, core.chip)),
      );
    } else if (cpu.thermal.package?.value != null || cpu.thermal.maxCelsius != null) {
      cpuThermalCoreGridEl.replaceChildren(
        createThermalTile("CPU package", cpu.thermal.package?.value ?? cpu.thermal.maxCelsius, cpu.thermal.package?.chip || "Sensor"),
      );
    } else {
      cpuThermalCoreGridEl.replaceChildren(createEmptyState("CPU thermal sensors are present but package/core detail was not identified."));
    }
  } else {
    cpuThermalSummaryEl.textContent = "CPU thermal detail is unavailable.";
    cpuPackageTempEl.textContent = "Package: unavailable";
    cpuThermalCoreGridEl.replaceChildren(createEmptyState("No CPU thermal sensors were detected."));
  }

  const ram = data.memory.ram;
  ramUsageEl.textContent = formatPercent(ram.percent);
  ramAvailableEl.textContent = `Used ${formatBytes(ram.used)} • Available ${formatBytes(ram.available)}`;

  const swap = data.memory.swap;
  swapUsageEl.textContent = swap.total ? formatPercent(swap.percent) : "Disabled";
  swapDetailEl.textContent = swap.total ? `${formatBytes(swap.used)} / ${formatBytes(swap.total)}` : "No swap pressure";

  const primaryGpu = data.gpus[0];
  if (primaryGpu) {
    gpuTempEl.textContent = `${primaryGpu.temperature}°C`;
    gpuDetailEl.textContent = `${primaryGpu.name} • ${primaryGpu.utilization}% util • ${primaryGpu.memoryUsedMiB}/${primaryGpu.memoryTotalMiB} MiB`;
  } else {
    gpuTempEl.textContent = "N/A";
    gpuDetailEl.textContent = "No NVIDIA GPU telemetry detected";
  }

  const busiestInterface = [...data.network].sort(
    (left, right) => (right.rxBytesPerSecond + right.txBytesPerSecond) - (left.rxBytesPerSecond + left.txBytesPerSecond),
  )[0];
  if (busiestInterface) {
    networkUsageSummaryEl.textContent = `${formatRate(busiestInterface.rxBytesPerSecond)} ↓`;
    networkDetailEl.textContent = `${busiestInterface.name} • ${formatRate(busiestInterface.txBytesPerSecond)} ↑`;
  } else {
    networkUsageSummaryEl.textContent = "Idle";
    networkDetailEl.textContent = "No active interface sample yet.";
  }

  alertsEl.replaceChildren(
    ...data.alerts.map((alert) => createListItem(alert, alert.startsWith("No immediate") ? "ok" : "")),
  );

  if (data.notes.length > 0) {
    notesEl.replaceChildren(...data.notes.map((note) => createListItem(note)));
  } else {
    notesEl.replaceChildren(createListItem("Live sensor collection looks healthy."));
  }

  lastUpdatedEl.textContent = `Last updated: ${formatTimestamp(data.meta.timestamp)}`;

  const temperatureRows = data.temperatures.map((sensor) =>
    createCellRow([
      sensor.category,
      sensor.label,
      sensor.chip,
      `${sensor.value.toFixed(1)}°C`,
    ]),
  );
  setRows(temperatureRowsEl, temperatureRows.length ? temperatureRows : [createCellRow(["-", "No sensors", "-", "-"])]);

  const networkRows = data.network.map((entry) =>
    createCellRow([
      entry.name,
      entry.type,
      formatRate(entry.rxBytesPerSecond),
      formatRate(entry.txBytesPerSecond),
    ]),
  );
  setRows(networkRowsEl, networkRows.length ? networkRows : [createCellRow(["-", "No data", "-", "-"])]);
  renderPingMonitor(data.ping);

  const diskIoRows = data.diskIo.map((entry) =>
    createCellRow([
      entry.name,
      entry.model || "-",
      formatRate(entry.readBytesPerSecond),
      formatRate(entry.writeBytesPerSecond),
      formatPercent(entry.busyPercent),
    ]),
  );
  setRows(diskIoRowsEl, diskIoRows.length ? diskIoRows : [createCellRow(["-", "No sample", "-", "-", "-"])]);

  const processRows = data.topProcesses.map((process) =>
    createCellRow([
      String(process.pid),
      process.command,
      formatPercent(process.cpuPercent || 0),
      formatBytes(process.rss),
      formatBytes(process.swap || 0),
      process.gpuMemoryMiB ? `${process.gpuMemoryMiB} MiB` : "-",
      formatPercent(process.percent),
      createInspectButton(process.pid),
    ]),
  );
  setRows(processRowsEl, processRows.length ? processRows : [createCellRow(["-", "No data", "-", "-", "-", "-", "-", "-"])]);

  const swapProcessRows = data.processSwap.map((process) =>
    createCellRow([
      String(process.pid),
      process.command,
      formatBytes(process.swap),
      formatBytes(process.rss),
    ]),
  );
  setRows(swapProcessRowsEl, swapProcessRows.length ? swapProcessRows : [createCellRow(["-", "No swapped processes", "-", "-"])]);

  const fanRows = data.fans.map((fan) => createCellRow([fan.label, fan.chip, `${fan.rpm} RPM`]));
  setRows(fanRowsEl, fanRows.length ? fanRows : [createCellRow(["-", "No fan telemetry", "-"])]);

  diskCardsEl.replaceChildren(
    ...(data.disks.length
      ? data.disks.map((disk) => {
          const health = disk.health || {};
          const healthSuffix = formatDiskHealthSuffix(health);
          return renderProgressCard({
            title: disk.mountpoint,
            subtitle: `${disk.model || disk.filesystem} • ${disk.fstype || "unknown fs"}${healthSuffix}`,
            meta: `${formatBytes(disk.used)} used • ${formatBytes(disk.available)} free • ${formatBytes(disk.size)} total`,
            percent: disk.percent,
            warn: disk.percent >= 85,
          });
        })
      : [createEmptyState("No disk metrics available.")]),
  );

  const power = data.power || {};
  if (power.available) {
    powerSummaryMetaEl.textContent = power.summary || "Power available";
    powerSummaryMetaEl.className = "diag-value";
    const sourceRows = (power.sources || []).map((source) => {
      const capacity = source.capacity != null ? `${source.capacity}%` : "-";
      const power = source.powerUw != null ? `${(source.powerUw / 1000000).toFixed(2)} W` : "-";
      return createCellRow([source.name, source.status, capacity, power]);
    });
    setRows(powerSourceRowsEl, sourceRows.length ? sourceRows : [createCellRow(["-", "No power sources", "-", "-"])]);
  } else {
    powerSummaryMetaEl.textContent = power.summary || "Power information unavailable";
    powerSummaryMetaEl.className = "diag-value muted";
    setRows(powerSourceRowsEl, [createCellRow(["-", "No power sources detected", "-", "-"])]);
  }

  const cpuPolicy = data.cpu || {};
  const cpuGovernor = cpuPolicy.governor;
  const cpuAvailableGovernors = cpuPolicy.availableGovernors || [];
  const cpuFreqRange = cpuPolicy.frequencyRange || {};
  cpuPolicyMetaEl.replaceChildren();
  if (cpuGovernor) {
    const governorLabel = document.createElement("span");
    governorLabel.className = "diag-label";
    governorLabel.textContent = "Governor:";
    const governorValue = document.createElement("span");
    governorValue.className = "diag-value";
    governorValue.textContent = cpuGovernor;
    cpuPolicyMetaEl.append(governorLabel, governorValue);
    if (cpuAvailableGovernors.length > 0) {
      cpuPolicyMetaEl.append(document.createElement("br"));
      const availableLabel = document.createElement("span");
      availableLabel.className = "diag-label";
      availableLabel.textContent = "Available:";
      const availableValue = document.createElement("span");
      availableValue.className = "diag-value muted";
      availableValue.textContent = cpuAvailableGovernors.join(", ");
      cpuPolicyMetaEl.append(availableLabel, availableValue);
    }
    if (cpuFreqRange.minMHz && cpuFreqRange.maxMHz) {
      cpuPolicyMetaEl.append(document.createElement("br"));
      const freqLabel = document.createElement("span");
      freqLabel.className = "diag-label";
      freqLabel.textContent = "Frequency range:";
      const freqValue = document.createElement("span");
      freqValue.className = "diag-value";
      freqValue.textContent = `${cpuFreqRange.minMHz.toFixed(0)}-${cpuFreqRange.maxMHz.toFixed(0)} MHz`;
      cpuPolicyMetaEl.append(freqLabel, freqValue);
    }
  } else {
    const unavailableValue = document.createElement("span");
    unavailableValue.className = "diag-value muted";
    unavailableValue.textContent = "CPU policy information unavailable";
    cpuPolicyMetaEl.append(unavailableValue);
  }

  gpuCardsEl.replaceChildren(
    ...(data.gpus.length
      ? data.gpus.map((gpu) =>
          renderProgressCard({
            title: gpu.name,
            subtitle: `${gpu.temperature}°C • ${gpu.utilization}% utilization`,
            meta: `${gpu.memoryUsedMiB}/${gpu.memoryTotalMiB} MiB VRAM used`,
            percent: gpu.memoryTotalMiB ? (gpu.memoryUsedMiB / gpu.memoryTotalMiB) * 100 : 0,
            warn: gpu.temperature >= 80,
          }),
        )
      : [createEmptyState("No GPU metrics available.")]),
  );

  const gpuProcessRows = data.gpuProcesses.map((process) =>
    createCellRow([
      process.gpuName || `GPU ${process.gpuIndex ?? "?"}`,
      String(process.pid),
      process.processName,
      `${process.usedMemoryMiB} MiB`,
    ]),
  );
  setRows(gpuProcessRowsEl, gpuProcessRows.length ? gpuProcessRows : [createCellRow(["-", "-", "No per-process VRAM data", "-"])]);

  auditLogEl.replaceChildren(
    ...(data.auditLog.length ? data.auditLog.map(createAuditEntry) : [createListItem("No audit events recorded yet.", "ok")]),
  );

  renderFanControl(data.fanControl);
  renderDeveloperStatus(data.developer);
  renderHeartbeats(data.developer?.heartbeats);
  renderAutomation(data.automation);
  renderPhase2Alerts(data.phase2Alerts);
  renderSettings(data.config, data.meta);
  renderActionOverview(data, dashboardState.lastHostOverview);
  setRefreshInterval(data.meta.refreshSeconds);
}

async function applyFanAction(payload) {
  dashboardState.fanActionBusy = true;
  fanStatusEl.textContent = "Applying fan change…";
  announce("Applying fan change.");

  try {
    const response = await postJSON("/api/fan-control", payload);
    dashboardState.fanActionBusy = false;
    renderFanControl(response.fanControl);
    fanStatusEl.textContent = response.message || "Fan action applied.";
    announce(response.message || "Fan action applied.");
    showGlobalFeedback(response.message || "Fan action applied.", "success");
    await loadMetrics();
  } catch (error) {
    dashboardState.fanActionBusy = false;
    fanStatusEl.textContent = error.message;
    announce(error.message);
    showGlobalFeedback(error.message, "error");
  }
}

async function saveSettings() {
  dashboardState.settingsBusy = true;
  saveSettingsButtonEl.disabled = true;
  settingsSaveStatusEl.textContent = "Saving configuration…";

  const dashboardConfig = getDashboardConfigFromUI();
  const widgetConfig = getWidgetConfigFromUI();

  const payload = {
    app: {
      refreshIntervalMs: Number(refreshSecondsEl.value) * 1000,
    },
    fan: {
      allowAdvancedRange: advancedFanRangeEl.checked,
    },
    automation: {
      fanCurveSelfHeal: {
        enabled: automationFanCurveSelfHealEl.checked,
        cooldownSeconds: Number(automationCooldownSecondsEl.value),
      },
    },
    alerts: {
      gpuTempWarning: Number(gpuTempWarningEl.value),
      gpuTempCritical: Number(gpuTempCriticalEl.value),
      cpuTempWarning: Number(cpuTempWarningEl.value),
      memoryWarning: Number(memoryWarningEl.value),
      diskWarning: Number(diskWarningEl.value),
    },
    dashboard: dashboardConfig,
    widget: widgetConfig,
  };

  try {
    const response = await postJSON("/api/config", payload);
    settingsSaveStatusEl.textContent = response.message || "Configuration saved.";
    announce(response.message || "Configuration saved.");
    showGlobalFeedback(response.message || "Configuration saved.", "success");
    await loadMetrics();
  } catch (error) {
    settingsSaveStatusEl.textContent = error.message;
    announce(error.message);
    showGlobalFeedback(error.message, "error");
  } finally {
    dashboardState.settingsBusy = false;
    saveSettingsButtonEl.disabled = false;
  }
}

async function loadMetrics(options = {}) {
  const { manual = false, reason = "timer" } = options;

  if (dashboardState.refreshInFlight) {
    if (manual || reason === "visibility") {
      dashboardState.queuedRefresh = true;
      setOperationsState(
        "loading",
        "Refresh already in progress…",
        manual
          ? "The current cycle is still finishing. Another refresh will start immediately after it."
          : "The dashboard will refresh again as soon as the current cycle completes.",
      );
      updateRefreshCountdown();
    }

    return dashboardState.refreshPromise;
  }

  if (dashboardState.refreshTimeout) {
    window.clearTimeout(dashboardState.refreshTimeout);
    dashboardState.refreshTimeout = null;
  }

  dashboardState.refreshAbortController?.abort();
  const controller = new AbortController();
  dashboardState.refreshAbortController = controller;
  dashboardState.refreshInFlight = true;
  dashboardState.nextRefreshAt = 0;
  updateRefreshCountdown();
  setShellLoadingState(true);
  setManualRefreshBusy(true);

  const isInitialLoad = !dashboardState.initialLoadComplete;
  setOperationsState(
    "loading",
    isInitialLoad ? "Loading local telemetry…" : (manual ? "Manual refresh in progress…" : "Refreshing dashboard telemetry…"),
    isInitialLoad
      ? "Requesting metrics, history, diagnostics and host exposure snapshots from the local dashboard service."
      : "Updating visible panels while keeping the refresh loop aligned with backend timing.",
  );

  const refreshWork = (async () => {
    try {
      const historyPromise = requestJSON("/api/history", {
        timeoutMs: 10000,
        signal: controller.signal,
      });
      const diagnosticsPromise = loadDiagnostics({ signal: controller.signal });
      const hostOverviewPromise = loadHostOverview({ signal: controller.signal });
      const auditLogPromise = requestJSON("/api/audit-log", {
        timeoutMs: 5000,
        signal: controller.signal,
      }).then((auditData) => {
        renderAuditLogStatus(auditData.metadata);
        renderAuditRotationStatus(auditData);
      }).catch(() => {});
      const alertHistoryPromise = requestJSON("/api/alert-history", {
        timeoutMs: 5000,
        signal: controller.signal,
      }).then((data) => renderAlertHistory(data)).catch(() => {});
      const eventsPromise = requestJSON("/api/events", {
        timeoutMs: 5000,
        signal: controller.signal,
      }).then((data) => renderEvents(data)).catch(() => {});

      const data = await requestJSON("/api/metrics", {
        timeoutMs: 12000,
        signal: controller.signal,
      });

      renderMetrics(data);

      if (dashboardState.selectedProcessPid) {
        await loadProcessDetail(dashboardState.selectedProcessPid, { silent: true });
      }

      try {
        const historyData = await historyPromise;
        renderHistory(historyData);
        renderHistoryStorageStatus(historyData);
      } catch (historyError) {
        if (isAbortError(historyError)) {
          throw historyError;
        }
        renderHistoryFallback(`History could not be loaded: ${historyError.message}`);
      }

      const [diagnosticsResult, hostOverviewResult] = await Promise.allSettled([
        diagnosticsPromise,
        hostOverviewPromise,
        auditLogPromise,
      ]);

      if (diagnosticsResult.status === "rejected" && isAbortError(diagnosticsResult.reason)) {
        throw diagnosticsResult.reason;
      }

      if (hostOverviewResult.status === "rejected" && isAbortError(hostOverviewResult.reason)) {
        throw hostOverviewResult.reason;
      }

      dashboardState.consecutiveFailures = 0;
      dashboardState.lastSuccessfulRefreshAt = Date.now();
      dashboardState.initialLoadComplete = true;
      clearGlobalFeedback();
      setOperationsState(
        "ready",
        "Telemetry synced",
        `${data.health?.summary || "All primary dashboard surfaces are up to date."} ${manual ? "Manual refresh completed successfully." : "Automatic refresh loop is healthy."}`,
      );
      scheduleRefresh(dashboardState.refreshMs);
      return data;
    } catch (error) {
      if (isAbortError(error)) {
        return null;
      }

      dashboardState.consecutiveFailures += 1;
      const retryDelay = getRetryDelayMs();
      healthStateEl.textContent = "Offline";
      if (healthStateEl.parentElement) {
        const chip = healthStateEl.parentElement;
        chip.classList.remove("success", "warning");
        chip.classList.add("danger");
      }
      notesEl.replaceChildren(createListItem(`Dashboard API error: ${error.message}`));
      alertsEl.replaceChildren(createListItem("Live metrics could not be refreshed."));
      renderHistoryFallback(`History could not be loaded: ${error.message}`);
      setOperationsState(
        "error",
        "Dashboard connection interrupted",
        `${error.message} Retrying in ${Math.ceil(retryDelay / 1000)}s while preserving the last successful layout state.`,
      );
      showGlobalFeedback(`Live refresh failed: ${error.message}`, "error", { persist: true });
      announce(`Dashboard refresh failed: ${error.message}`);
      scheduleRefresh(retryDelay);
      return null;
    } finally {
      dashboardState.refreshInFlight = false;
      dashboardState.refreshAbortController = null;
      dashboardState.refreshPromise = null;
      setShellLoadingState(false);
      setManualRefreshBusy(false);

      if (dashboardState.queuedRefresh) {
        dashboardState.queuedRefresh = false;
        window.setTimeout(() => {
          void loadMetrics({ reason: "queued" });
        }, 0);
      }
    }
  })();

  dashboardState.refreshPromise = refreshWork;
  return refreshWork;
}

fanSpeedSliderEl.addEventListener("input", () => {
  fanSpeedValueEl.textContent = `${fanSpeedSliderEl.value}%`;
});

fanSpeedSliderEl.addEventListener("change", () => {
  applyFanAction({ action: "manual", speed: Number(fanSpeedSliderEl.value) });
});

for (const button of fanActionButtons) {
  button.addEventListener("click", () => {
    const action = button.dataset.fanAction;
    if (action === "profile") {
      applyFanAction({ action, profile: button.dataset.fanProfile });
      return;
    }

    applyFanAction({ action });
  });
}

saveSettingsButtonEl.addEventListener("click", () => {
  saveSettings();
});

manualRefreshButtonEl?.addEventListener("click", () => {
  void loadMetrics({ manual: true, reason: "manual" });
});

processSafeActionButtonEl.addEventListener("click", () => {
  const pid = Number(processSafeActionButtonEl.dataset.pid || 0);
  if (pid > 0) {
    applyProcessPriorityAction(pid);
  }
});

[
  actionPriorityButtonEl,
  actionThermalButtonEl,
  actionStorageButtonEl,
  actionDeveloperButtonEl,
  actionNetworkButtonEl,
].forEach((button) => {
  button.addEventListener("click", actionButtonHandler);
});

document.querySelectorAll('input[name="dashboard-layout"]').forEach((radio) => {
  radio.addEventListener("change", () => {
    applyWidgetLayout(radio.value);
  });
});

pageLinkEls.forEach((button) => {
  button.addEventListener("click", () => {
    setActivePage(button.dataset.pageTarget);
  });
});

dashboardCardTogglesEl.addEventListener("change", (event) => {
  if (event.target.matches('input[type="checkbox"][data-card]')) {
    const visibleCards = new Set();
    dashboardCardTogglesEl.querySelectorAll('input[type="checkbox"][data-card]:checked').forEach((cb) => {
      visibleCards.add(cb.dataset.card);
    });
    applyCardVisibility(visibleCards);
  }
});

document.addEventListener("visibilitychange", () => {
  if (!document.hidden && dashboardState.initialLoadComplete) {
    void loadMetrics({ reason: "visibility" });
  }
});

window.addEventListener("beforeunload", () => {
  if (dashboardState.refreshTimeout) {
    window.clearTimeout(dashboardState.refreshTimeout);
  }
  if (dashboardState.refreshCountdownTimer) {
    window.clearInterval(dashboardState.refreshCountdownTimer);
  }
  dashboardState.refreshAbortController?.abort();
});

setActivePage(readPreferredPage(), { persist: false, scroll: false });
initializeCollapsibles();
updateActiveWorkspaceChip(dashboardState.activePage);
setRefreshInterval(5);
startRefreshCountdownTimer();
setOperationsState("loading", "Connecting to local telemetry…", "Preparing the first refresh cycle and optional host/diagnostics snapshots.");
updateRefreshCountdown();
void loadMetrics({ reason: "initial" });
