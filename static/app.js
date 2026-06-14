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

/* Phase 5 — Notification Center Elements */
const notificationCenterSummaryEl = document.getElementById("notification-center-summary");
const notificationPolicyInfoEl = document.getElementById("notification-policy-info");
const notificationCapabilityInfoEl = document.getElementById("notification-capability-info");
const notificationCountsEl = document.getElementById("notification-counts");
const notificationQuietInfoEl = document.getElementById("notification-quiet-info");
const notificationListEl = document.getElementById("notification-list");
const notifTestTitleEl = document.getElementById("notif-test-title");
const notifTestMessageEl = document.getElementById("notif-test-message");
const notifTestSeverityEl = document.getElementById("notif-test-severity");
const notifTestChannelEl = document.getElementById("notif-test-channel");
const notifTestBtnEl = document.getElementById("notif-test-btn");
const notifTestResultEl = document.getElementById("notif-test-result");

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
  language: "en",
};

const activeInputs = new Set();
function registerInputProtection(inputEl) {
  if (!inputEl) return;
  inputEl.addEventListener("focus", () => activeInputs.add(inputEl.id));
  inputEl.addEventListener("blur", () => activeInputs.delete(inputEl.id));
  inputEl.addEventListener("input", () => activeInputs.add(inputEl.id));
}

function setProtectedValue(el, value) {
  if (!el || activeInputs.has(el.id)) return;
  el.value = value;
}

function setProtectedChecked(el, checked) {
  if (!el || activeInputs.has(el.id)) return;
  el.checked = checked;
}

const DASHBOARD_CARDS = [
  { id: "summary", label: "Özet Kartları" },
  { id: "alerts", label: "Uyarılar ve Operasyonel Notlar" },
  { id: "cpu", label: "CPU Aktivitesi" },
  { id: "power", label: "Güç ve CPU Politikası" },
  { id: "network", label: "Ağ I/O" },
  { id: "ping", label: "Ping Monitörü" },
  { id: "disk_io", label: "Disk I/O" },
  { id: "developer", label: "Geliştirici Durumu" },
  { id: "heartbeat", label: "Ajan Kalp Atışı" },
  { id: "temperatures", label: "Sıcaklıklar" },
  { id: "disks", label: "Diskler" },
  { id: "top_processes", label: "En Çok Kaynak Tüketen Süreçler" },
  { id: "swap_process", label: "Sürece Göre Swap" },
  { id: "fans_gpu", label: "Fanlar ve GPU Detayları" },
  { id: "history", label: "Geçmiş ve Eğilimler" },
  { id: "audit_log", label: "Eylem Denetim Günlüğü" },
  { id: "automation", label: "Otomasyon ve Yerel Kurallar" },
  { id: "diagnostics", label: "Teşhis ve Doktor" },
  { id: "host_overview", label: "Ana Makine Genel Bakış" },
  { id: "phase2_alerts", label: "Aktif Uyarılar (Aşama 2)" },
  { id: "doctor_panel", label: "Doktor ve Teşhis" },
  { id: "capability_matrix", label: "Yetenek Matrisi" },
  { id: "exposure_risk", label: "Ana Makine Risk Etiketleri" },
  { id: "audit_log_status", label: "Denetim Günlüğü Durumu" },
  { id: "alert_history", label: "Uyarı Geçmişi" },
  { id: "events", label: "Son Olaylar" },
  { id: "history_storage_status", label: "Geçmiş Depolama Durumu" },
  { id: "audit_rotation_status", label: "Denetim Döndürme Durumu" },
  { id: "automation_control_center", label: "Otomasyon Kontrol Merkezi" },
  { id: "audit_explorer", label: "Denetim Gezgini" },
  { id: "notification_center", label: "Bildirim Merkezi" },
  { id: "history_management", label: "Geçmiş Yönetimi" }
];

const WIDGET_CARDS = [
  { id: "summary", label: "Özet" },
  { id: "cpu", label: "CPU Karosu" },
  { id: "memory", label: "Bellek Karosu" },
  { id: "gpu", label: "GPU Karosu" },
  { id: "disk", label: "Disk Karosu" },
  { id: "fan_control", label: "Fan Kontrolü" },
  { id: "status", label: "Durum Çubuğu" }
];

function renderCardToggles() {
  if (dashboardCardTogglesEl) {
    dashboardCardTogglesEl.replaceChildren();
    const visibleCards = dashboardState.lastMetrics?.config?.dashboard?.cards 
      ? new Set(dashboardState.lastMetrics.config.dashboard.cards)
      : new Set();
      
    DASHBOARD_CARDS.forEach(card => {
      const label = document.createElement("label");
      label.className = "toggle-row";
      label.htmlFor = `dashboard-card-${card.id}`;
      
      const input = document.createElement("input");
      input.type = "checkbox";
      input.id = `dashboard-card-${card.id}`;
      input.dataset.card = card.id;
      input.checked = visibleCards.size > 0 ? visibleCards.has(card.id) : true;
      
      const span = document.createElement("span");
      span.textContent = card.label;
      
      label.appendChild(input);
      label.appendChild(span);
      dashboardCardTogglesEl.appendChild(label);
    });
  }
  
  if (widgetCardTogglesEl) {
    widgetCardTogglesEl.replaceChildren();
    const visibleWidgets = dashboardState.lastMetrics?.config?.widget
      ? new Set(Object.keys(dashboardState.lastMetrics.config.widget).filter(k => dashboardState.lastMetrics.config.widget[k]))
      : new Set();
      
    WIDGET_CARDS.forEach(card => {
      const label = document.createElement("label");
      label.className = "toggle-row";
      label.htmlFor = `widget-card-${card.id}`;
      
      const input = document.createElement("input");
      input.type = "checkbox";
      input.id = `widget-card-${card.id}`;
      input.dataset.card = card.id;
      input.checked = visibleWidgets.size > 0 ? visibleWidgets.has(card.id) : true;
      
      const span = document.createElement("span");
      span.textContent = card.label;
      
      label.appendChild(input);
      label.appendChild(span);
      widgetCardTogglesEl.appendChild(label);
    });
  }
}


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
  // Disabled global viewport flashing/opacity dimming to prevent user eye fatigue during 5s refresh cycles.
  // Operations-ribbon data-sync-state and header status indicators convey refresh activity cleanly.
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

    /* Accessibility: set panel name as aria-label on the toggle button */
    const panelHeading = panel.querySelector("h2, h3");
    if (panelHeading && !button.hasAttribute("aria-label")) {
      button.setAttribute("aria-label", "Toggle " + panelHeading.textContent.trim());
    }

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

function formatProfileLabel(profile, fallback = "Özel") {
  if (!profile) {
    return fallback;
  }

  const normalized = String(profile).trim().toLowerCase();
  const labels = {
    curve: "Eğri",
    silent: "Sessiz",
    balanced: "Dengeli",
    performance: "Performans",
    extreme: "Ekstrem",
    custom: "Özel",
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
    return `${totalSeconds}sn önce`;
  }

  const minutes = Math.floor(totalSeconds / 60);
  const remainder = totalSeconds % 60;
  if (minutes < 60) {
    return `${minutes}dk ${remainder}sn önce`;
  }

  const hours = Math.floor(minutes / 60);
  return `${hours}sa ${minutes % 60}dk önce`;
}

function formatTemperature(value) {
  return value != null && Number.isFinite(Number(value)) ? `${Number(value).toFixed(1)}°C` : "unavailable";
}

function formatCount(value, singular, plural = singular) {
  const count = Number(value) || 0;
  return `${count} ${singular}`;
}

function normalizeRiskText(value) {
  const normalized = String(value || "unknown").toLowerCase();
  const risks = {
    local_only: "Yalnızca Yerel",
    review: "İnceleme",
    unknown: "Bilinmiyor",
    high: "Yüksek",
    medium: "Orta",
    low: "Düşük",
  };
  return risks[normalized] || normalized;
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
      title: `${formatCount(alerts.length, "aktif uyarı")} inceleme bekliyor`,
      copy: alerts[0],
      buttonLabel: "Uyarıları aç",
      target: { panelId: "alerts" },
    });
  }
  if (fanControl.available && fanControl.readOnly) {
    attentionCandidates.push({
      score: 3,
      title: "Fan yazma işlemleri engellendi",
      copy: fanControl.readOnlyReason || "Telemetri canlı, ancak manuel fan değişiklikleri şu anda yapılamıyor.",
      buttonLabel: "Fan kontrollerini aç",
      target: { selector: ".fan-control-panel" },
    });
  }
  if (hottestDisk && hottestDisk.percent >= 85) {
    attentionCandidates.push({
      score: 3,
      title: `${hottestDisk.mountpoint} depolama baskısı altında`,
      copy: `%${formatPercent(hottestDisk.percent).replace('%', '')} kullanıldı • En kısıtlı görünür bağlama noktasında ${formatBytes(hottestDisk.available)} boş.`,
      buttonLabel: "Diskleri aç",
      target: { panelId: "disks" },
    });
  }
  if ((watchedPortSummary.closed || 0) > 0 || ((serviceSummary.count || 0) > 0 && (serviceSummary.active || 0) < (serviceSummary.count || 0))) {
    attentionCandidates.push({
      score: 2,
      title: "Yerel çalışma zamanı kontrol gerektiriyor",
      copy: `İzlenen portların ${watchedPortSummary.open || 0}/${watchedPortSummary.count || 0} tanesi açık • ${serviceSummary.active || 0}/${serviceSummary.count || 0} servis aktif.`,
      buttonLabel: "Geliştirici durumunu aç",
      target: { panelId: "developer" },
    });
  }
  if (hostOverview && (networkVisible > 0 || hostOverall.risk === "review" || hostOverall.risk === "unknown")) {
    attentionCandidates.push({
      score: 2,
      title: networkVisible > 0 ? `${formatCount(networkVisible, "ağa açık dinleyici")} maruz kalıyor` : "Ana makine maruziyeti incelenmeli",
      copy: hostOverall.summary || hostOverview.networkExposure?.summary || "Ana makine genel bakışı kontrol edilmeye değer bir ağ maruziyeti anlık görüntüsü topladı.",
      buttonLabel: "Ana makineyi aç",
      target: { panelId: "host_overview" },
    });
  }

  const topAttention = attentionCandidates.sort((left, right) => right.score - left.score)[0] || {
    title: "Belirgin bir sorun tespit edilmedi",
    copy: metrics.health?.summary || "Sistem sağlığı, şu anda görünür olan yerel telemetri genelinde kararlı görünüyor.",
    buttonLabel: "Uyarıları aç",
    target: { panelId: "alerts" },
  };

  actionPriorityTitleEl.textContent = topAttention.title;
  actionPriorityCopyEl.textContent = topAttention.copy;
  configureActionButton(actionPriorityButtonEl, topAttention.buttonLabel, topAttention.target);

  const fanWriteState = !fanControl.available
    ? "Fan kontrolü kullanılamıyor"
    : fanControl.readOnly
      ? "Salt Okunur"
      : `${formatProfileLabel(fanControl.profileLabel || fanControl.profile, fanControl.mode || "Custom")} hazır`;
  const fanTargetText = fanControl.summaryTarget != null ? `hedef %${fanControl.summaryTarget}` : `mod ${fanControl.mode || "bilinmiyor"}`;
  actionThermalTitleEl.textContent = `${fanWriteState} • ${fanTargetText}`;
  actionThermalCopyEl.textContent = `${thermalSummaryBits.join(" • ")} • ${fanControl.readOnlyReason || fanStatusEl.textContent || "Fan kılavuzunu ve canlı fan telemetrisini inceleyin."}`;
  configureActionButton(actionThermalButtonEl, "Fan kontrollerini aç", { selector: ".fan-control-panel" });

  const storageTitle = hottestDisk
    ? `%${formatPercent(hottestDisk.percent).replace('%', '')} dolulukla ${hottestDisk.mountpoint}`
    : "Henüz disk anlık görüntüsü yok";
  const busiestDiskIo = Array.isArray(metrics.diskIo)
    ? [...metrics.diskIo].sort((left, right) => (right.busyPercent || 0) - (left.busyPercent || 0))[0]
    : null;
  const storageCopy = hottestDisk
    ? `${formatBytes(hottestDisk.available)} boş • ${busiestDiskIo ? `${busiestDiskIo.name} meşgul %${formatPercent(busiestDiskIo.busyPercent).replace('%', '')}` : "Disk I/O örneği bekleniyor."}`
    : "Disk kullanımı ve etkinliği, sunucu bir disk anlık görüntüsü döndürdüğünde görünecektir.";
  actionStorageTitleEl.textContent = storageTitle;
  actionStorageCopyEl.textContent = storageCopy;
  configureActionButton(actionStorageButtonEl, hottestDisk && hottestDisk.percent >= 85 ? "Diskleri şimdi aç" : "Diskleri aç", { panelId: "disks" });

  const closedPorts = watchedPortSummary.closed || Math.max((watchedPortSummary.count || 0) - (watchedPortSummary.open || 0), 0);
  const inactiveServices = Math.max((serviceSummary.count || 0) - (serviceSummary.active || 0), 0);
  actionDeveloperTitleEl.textContent = `${formatCount(closedPorts, "kapalı port")} • ${formatCount(inactiveServices, "aktif olmayan servis")}`;
  actionDeveloperCopyEl.textContent = `İzlenen portların ${watchedPortSummary.open || 0}/${watchedPortSummary.count || 0} tanesi açık • Mevcut çalışma zamanı anlık görüntüsünde ${serviceSummary.active || 0}/${serviceSummary.count || 0} servis aktif.`;
  configureActionButton(actionDeveloperButtonEl, "Geliştirici durumunu aç", { panelId: "developer" });

  const busiestInterface = Array.isArray(metrics.network)
    ? [...metrics.network].sort((left, right) => ((right.rxBytesPerSecond || 0) + (right.txBytesPerSecond || 0)) - ((left.rxBytesPerSecond || 0) + (left.txBytesPerSecond || 0)))[0]
    : null;
  const hostMeta = hostOverview?.meta || {};
  const isCached = hostMeta.cached;
  const cacheAge = hostMeta.cacheAgeSeconds;
  const staleAfter = hostMeta.staleAfterSeconds;
  const cacheContext = isCached && cacheAge != null
    ? staleAfter != null && cacheAge >= staleAfter
      ? ` • ${cacheAge}sn eski (bayat)`
      : ` • ${cacheAge}sn eski`
    : "";
  actionNetworkTitleEl.textContent = hostOverview
    ? `${normalizeRiskText(hostOverall.risk)} • ${formatCount(networkVisible, "ağa açık dinleyici")}`
    : "Ana makine genel bakış anlık görüntüsü bekleniyor";
  actionNetworkCopyEl.textContent = hostOverview
    ? `${hostOverall.summary || hostOverview.networkExposure?.summary || "Maruziyet anlık görüntüsü hazır."}${cacheContext}${busiestInterface ? ` • En yoğun arayüz ${busiestInterface.name}` : ""}`
    : `${networkDetailEl.textContent || "Ağ etkinliği kullanılabilir, ancak ana makine maruziyeti hala yükleniyor."}`;
  configureActionButton(actionNetworkButtonEl, hostOverview ? "Ana makineyi aç" : "Ağ I/O aç", hostOverview ? { panelId: "host_overview" } : { panelId: "network" });
}

function createListItem(text, className = "") {
  const li = document.createElement("li");
  li.textContent = text;
  if (className) {
    li.className = className;
  }
  return li;
}

function setRows(target, newRows) {
  if (!target) return;
  
  const currentRows = Array.from(target.rows || target.children || []);
  
  if (newRows.length === 0 || (newRows[0] && newRows[0].classList && newRows[0].classList.contains("empty-state"))) {
    target.replaceChildren(...newRows);
    return;
  }
  
  const maxLen = Math.max(currentRows.length, newRows.length);
  for (let i = 0; i < maxLen; i++) {
    const current = currentRows[i];
    const replacement = newRows[i];
    
    if (!current && replacement) {
      target.appendChild(replacement);
    } else if (current && !replacement) {
      current.remove();
    } else if (current && replacement) {
      const currentCells = Array.from(current.cells || current.children || []);
      const replacementCells = Array.from(replacement.cells || replacement.children || []);
      
      if (currentCells.length !== replacementCells.length) {
        current.replaceWith(replacement);
      } else {
        for (let j = 0; j < currentCells.length; j++) {
          const cCell = currentCells[j];
          const rCell = replacementCells[j];
          
          const hasComplexElement = rCell.querySelector("button, input, select, a, div.progress-fill");
          
          if (hasComplexElement) {
            const cBtn = cCell.querySelector("button");
            const rBtn = rCell.querySelector("button");
            if (cBtn && rBtn) {
              if (cBtn.disabled !== rBtn.disabled) cBtn.disabled = rBtn.disabled;
              if (cBtn.textContent !== rBtn.textContent) cBtn.textContent = rBtn.textContent;
              if (cBtn.dataset.pid !== rBtn.dataset.pid) cBtn.dataset.pid = rBtn.dataset.pid;
            } else {
              cCell.replaceWith(rCell.cloneNode(true));
            }
          } else {
            if (cCell.textContent !== rCell.textContent) {
              cCell.textContent = rCell.textContent;
            }
            if (cCell.className !== rCell.className) {
              cCell.className = rCell.className;
            }
          }
        }
      }
    }
  }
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
      return " • SMART sağlıklı";
    }
    if (status === "failed") {
      return " • SMART başarısız";
    }
    return " • SMART kullanılabilir";
  }

  if (health.reason) {
    return ` • SMART kullanılamıyor (${health.reason})`;
  }

  return " • SMART kullanılamıyor";
}

function createEmptyState(message) {
  const div = document.createElement("div");
  div.className = "empty-state";
  div.setAttribute("role", "status");
  div.innerHTML = `<span class="empty-state-icon" aria-hidden="true">🛈</span> <span class="empty-state-text">${message}</span>`;
  return div;
}

function createLoadingState(message) {
  const div = document.createElement("div");
  div.className = "empty-state loading-state";
  div.setAttribute("role", "status");
  div.setAttribute("aria-live", "polite");
  div.innerHTML = `<span class="loading-spinner" aria-hidden="true"></span> <span class="loading-state-text">${message || "Loading telemetry data..."}</span>`;
  return div;
}

function createErrorState(message) {
  const div = document.createElement("div");
  div.className = "empty-state error-state";
  div.setAttribute("role", "alert");
  div.innerHTML = `<span class="error-state-icon" aria-hidden="true">⚠</span> <span class="error-state-text">${message || "An error occurred."}</span>`;
  return div;
}

function safeRender(target, children) {
  if (!target) return;
  if (!children || (Array.isArray(children) && children.length === 0)) {
    target.replaceChildren(createEmptyState("No data available."));
    return;
  }
  target.replaceChildren(...(Array.isArray(children) ? children : [children]));
}

function truncateText(text, maxLen) {
  if (!text) return "";
  return text.length > maxLen ? text.slice(0, maxLen) + "…" : text;
}

function createInspectButton(pid) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "secondary-button table-action-button";
  button.textContent = dashboardState.selectedProcessPid === pid ? "Seçildi" : "İncele";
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
    healthFactorsToggleEl.textContent = expanded ? "Detayları göster" : "Detayları gizle";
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
  track.setAttribute("aria-valuetext", `yüzde ${safePercent.toFixed(1)}`);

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
  label.textContent = `Çekirdek ${index}`;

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
  message.textContent = entry.message || "Detay bulunmuyor.";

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
    ? `Son ${Math.round((history.retentionSeconds || 0) / 60)} dakika • ${history.sampleCount} örnek`
    : "Geçmiş verisi bekleniyor...";

  const latest = samples.at(-1);
  if (!latest) {
    historyCardsEl.replaceChildren(createEmptyState("Geçmiş örnekleri birkaç yenilemeden sonra görünecektir."));
  } else {
    const cards = [
      createHistoryCard({
        title: "CPU eğilimi",
        value: formatPercent(latest.cpuTotalPercent ?? 0),
        subtitle: "Kısa geçmiş penceresindeki toplam CPU aktivitesi",
        values: samples.map((sample) => sample.cpuTotalPercent ?? 0),
      }),
      createHistoryCard({
        title: "GPU sıcaklık eğilimi",
        value: latest.gpuTemp !== null && latest.gpuTemp !== undefined ? `${latest.gpuTemp}°C` : "Kullanılamıyor",
        subtitle: "Birincil GPU sıcaklık eğilimi",
        values: samples.map((sample) => sample.gpuTemp ?? 0),
      }),
      createHistoryCard({
        title: "Ağ eğilimi",
        value: `${formatRate(latest.networkRxBytesPerSecond ?? 0)} ↓`,
        subtitle: `Tüm arayüzlerde ${formatRate(latest.networkTxBytesPerSecond ?? 0)} ↑`,
        values: samples.map((sample) => (sample.networkRxBytesPerSecond ?? 0) + (sample.networkTxBytesPerSecond ?? 0)),
      }),
      createHistoryCard({
        title: "Disk I/O eğilimi",
        value: `${formatRate(latest.diskReadBytesPerSecond ?? 0)} okuma`,
        subtitle: `Görünür disklerde ${formatRate(latest.diskWriteBytesPerSecond ?? 0)} yazma`,
        values: samples.map((sample) => (sample.diskReadBytesPerSecond ?? 0) + (sample.diskWriteBytesPerSecond ?? 0)),
      }),
      createHistoryCard({
        title: "Fan RPM eğilimi",
        value: `${latest.fanMaxRpm ?? 0} RPM`,
        subtitle: `Mod ${formatProfileLabel(latest.fanProfile, latest.fanMode || "Özel")} • hedef %${latest.fanTargetPercent ?? 0}`,
        values: samples.map((sample) => sample.fanMaxRpm ?? 0),
      }),
      createHistoryCard({
        title: "Bellek baskısı",
        value: formatPercent(latest.memoryPercent ?? 0),
        subtitle: "Kısa geçmiş penceresindeki RAM kullanım eğilimi",
        values: samples.map((sample) => sample.memoryPercent ?? 0),
      }),
    ];

    historyCardsEl.replaceChildren(...cards);
  }

  fanHistoryEventsEl.replaceChildren(
    ...(history.fanEvents?.length
      ? history.fanEvents.map(createAuditEntry)
      : [createListItem("Henüz fan kontrol olayı kaydedilmedi.", "ok")]),
  );
}

function renderHistoryFallback(message) {
  historyStatusEl.textContent = "Geçmiş kullanılamıyor";
  historyCardsEl.replaceChildren(createEmptyState(message));
  fanHistoryEventsEl.replaceChildren(createListItem("Geçmiş uç noktası kullanılamıyor.", ""));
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

  setProtectedValue(refreshSecondsEl, Math.round(config.app.refreshIntervalMs / 1000));
  setProtectedValue(gpuTempWarningEl, config.alerts.gpuTempWarning);
  setProtectedValue(gpuTempCriticalEl, config.alerts.gpuTempCritical);
  setProtectedValue(cpuTempWarningEl, config.alerts.cpuTempWarning);
  setProtectedValue(memoryWarningEl, config.alerts.memoryWarning);
  setProtectedValue(diskWarningEl, config.alerts.diskWarning);
  setProtectedChecked(advancedFanRangeEl, Boolean(config.fan.allowAdvancedRange));
  setProtectedChecked(automationFanCurveSelfHealEl, Boolean(config.automation?.fanCurveSelfHeal?.enabled));
  setProtectedValue(automationCooldownSecondsEl, Number(config.automation?.fanCurveSelfHeal?.cooldownSeconds || 900));
  settingsSaveStatusEl.textContent = `Config path: ${meta.configPath}`;

  renderDashboardSettings(config.dashboard);
  renderWidgetSettings(config.widget);
  renderSettingsControlCenter(config, meta);
}

/* Phase 7 — Settings Control Center Render */
function renderSettingsControlCenter(config, meta) {
  const widgetVisEl = document.getElementById("widget-visibility-toggles");
  const notifEnabledEl = document.getElementById("notif-policy-enabled");
  const ccStatusEl = document.getElementById("settings-cc-status");
  const ccFooterEl = document.getElementById("settings-cc-footer");

  if (!widgetVisEl || !ccStatusEl) return;

  // Widget Visibility Settings
  const widgetConfig = config.widget || {};
  const wvCheckboxes = widgetVisEl.querySelectorAll('input[type="checkbox"][data-widget-visibility]');
  wvCheckboxes.forEach(function (cb) {
    var key = cb.dataset.widgetVisibility;
    cb.checked = widgetConfig[key] !== false; // default true
  });

  // Notification Policy Settings
  var notif = config.notifications || {};
  setCheckboxValue("notif-policy-enabled", notif.enabled);
  setCheckboxValue("notif-desktop-enabled", notif.desktop?.enabled);
  setCheckboxValue("notif-dashboard-enabled", notif.dashboard?.enabled !== false); // default true
  setCheckboxValue("notif-quiet-hours-enabled", notif.quietHours?.enabled);
  setSelectValue("notif-desktop-command", notif.desktop?.command || "auto");
  setSelectValue("notif-desktop-min-severity", notif.desktop?.minSeverity || "critical");
  setSelectValue("notif-dashboard-min-severity", notif.dashboard?.minSeverity || "warning");
  setInputValue("notif-cooldown-seconds", notif.cooldownSeconds || 900);
  setInputValue("notif-quiet-hours-start", notif.quietHours?.start || "23:00");
  setInputValue("notif-quiet-hours-end", notif.quietHours?.end || "07:00");

  // Notification categories
  var cats = notif.categories || {};
  var catToggles = document.getElementById("notif-category-toggles");
  if (catToggles) {
    var catCbs = catToggles.querySelectorAll('input[type="checkbox"][data-notif-category]');
    catCbs.forEach(function (cb) {
      var catKey = cb.dataset.notifCategory;
      cb.checked = cats[catKey] !== false;
    });
  }

  // Audit Rotation Policy
  var audit = config.audit || {};
  var rotation = audit.rotation || {};
  setCheckboxValue("audit-rotation-enabled", rotation.enabled);
  setSelectValue("audit-rotation-mode", rotation.mode || "suggested");
  setInputValue("audit-rotation-max-bytes", rotation.maxBytes || 10485760);
  setInputValue("audit-rotation-max-entries", rotation.maxEntries || 5000);
  setInputValue("audit-rotation-keep-archives", rotation.keepArchives || 5);

  // Audit rotation mode warning
  var auditWarnEl = document.getElementById("audit-rotation-warning");
  if (auditWarnEl) {
    if (rotation.mode === "automatic") {
      auditWarnEl.textContent = "Automatic mode will rotate the audit log without user confirmation when thresholds are reached.";
    } else {
      auditWarnEl.textContent = "";
    }
  }

  // Automation Preferences
  var autoUi = config.automation?.ui || {};
  setCheckboxValue("automation-ui-show-suggestions", autoUi.showSuggestions !== false);
  setCheckboxValue("automation-ui-show-history", autoUi.showRecentHistory !== false);

  // Dashboard Card Visibility Manager (Phase 8: single source of truth)
  var dashConfig = config.dashboard || {};
  var visibleCards = new Set(dashConfig.cards || []);
  var ccDashCards = document.getElementById("settings-cc-dashboard-cards");
  if (ccDashCards) {
    ccDashCards.replaceChildren();
    // Use the same card IDs as the existing dashboard card toggles
    var existingToggles = document.getElementById("dashboard-card-toggles");
    if (existingToggles) {
      existingToggles.querySelectorAll('input[type="checkbox"][data-card]').forEach(function (cb) {
        var cardId = cb.dataset.card;
        var label = document.createElement("label");
        label.className = "toggle-row";
        var newCb = document.createElement("input");
        newCb.type = "checkbox";
        newCb.dataset.card = cardId;
        newCb.checked = visibleCards.has(cardId);
        // Sync both views and apply visibility when CC toggle changes
        newCb.addEventListener("change", function () {
          syncCardTogglesFromCC();
        });
        var span = document.createElement("span");
        span.textContent = cb.parentElement.querySelector("span").textContent || cardId;
        label.appendChild(newCb);
        label.appendChild(span);
        ccDashCards.appendChild(label);
      });
    }
  }

  // Config Status (Phase 8: enhanced)
  var configStatusEl = document.getElementById("settings-cc-config-status");
  if (configStatusEl) {
    var configPath = meta?.configPath || config?.configPath || "unknown";
    var dataPath = meta?.auditLogPath ? meta.auditLogPath.replace("/actions.log", "") : "~/.local/share/linux-status-dashboard";
    var statusChildren = [
      createDiagItem("Config path", configPath),
      createDiagItem("Data path", dataPath),
      createDiagItem("Config version", "Phase 8"),
    ];
    // Add storage status summary if available
    var configStatusFromMeta = meta?.configStatus || null;
    if (window._lastStorageStatus) {
      var ss = window._lastStorageStatus.summary || {};
      statusChildren.push(createDiagItem("Storage stores", String(ss.totalStores || 0)));
      statusChildren.push(createDiagItem("Storage entries", String(ss.totalEntries || 0)));
      if (ss.warnings) statusChildren.push(createDiagItem("Storage warnings", String(ss.warnings)));
    }
    // Add defaults/sanitization note
    var noteEl = document.createElement("div");
    noteEl.className = "helper-text";
    noteEl.textContent = "All config keys have safe defaults. Invalid values are clamped to valid ranges on save.";
    statusChildren.push(noteEl);
    configStatusEl.replaceChildren.apply(configStatusEl, statusChildren);
  }

  renderHistoryRetentionSettings(config);
  ccStatusEl.textContent = "Settings loaded";
  if (ccFooterEl) ccFooterEl.textContent = "Settings control center — changes saved to local config file via POST /api/config.";
}

function setCheckboxValue(id, value) {
  var el = document.getElementById(id);
  if (el) el.checked = Boolean(value);
}

function setSelectValue(id, value) {
  var el = document.getElementById(id);
  if (el) el.value = value;
}

function setInputValue(id, value) {
  var el = document.getElementById(id);
  if (el) el.value = value;
}

function getWidgetVisibilityFromUI() {
  var widgetVisEl = document.getElementById("widget-visibility-toggles");
  if (!widgetVisEl) return {};
  var result = {};
  widgetVisEl.querySelectorAll('input[type="checkbox"][data-widget-visibility]').forEach(function (cb) {
    result[cb.dataset.widgetVisibility] = cb.checked;
  });
  return result;
}

function getNotificationPolicyFromUI() {
  var result = {};

  result.enabled = document.getElementById("notif-policy-enabled")?.checked || false;

  result.desktop = {
    enabled: document.getElementById("notif-desktop-enabled")?.checked || false,
    command: document.getElementById("notif-desktop-command")?.value || "auto",
    minSeverity: document.getElementById("notif-desktop-min-severity")?.value || "critical",
  };

  result.dashboard = {
    enabled: document.getElementById("notif-dashboard-enabled")?.checked !== false,
    minSeverity: document.getElementById("notif-dashboard-min-severity")?.value || "warning",
  };

  var cooldownRaw = document.getElementById("notif-cooldown-seconds")?.value;
  result.cooldownSeconds = Number(cooldownRaw) || 900;

  result.quietHours = {
    enabled: document.getElementById("notif-quiet-hours-enabled")?.checked || false,
    start: document.getElementById("notif-quiet-hours-start")?.value || "23:00",
    end: document.getElementById("notif-quiet-hours-end")?.value || "07:00",
  };

  result.categories = {};
  var catToggles = document.getElementById("notif-category-toggles");
  if (catToggles) {
    catToggles.querySelectorAll('input[type="checkbox"][data-notif-category]').forEach(function (cb) {
      result.categories[cb.dataset.notifCategory] = cb.checked;
    });
  }

  return result;
}

function getAuditRotationFromUI() {
  return {
    enabled: document.getElementById("audit-rotation-enabled")?.checked || false,
    mode: document.getElementById("audit-rotation-mode")?.value || "suggested",
    maxBytes: Number(document.getElementById("audit-rotation-max-bytes")?.value) || 10485760,
    maxEntries: Number(document.getElementById("audit-rotation-max-entries")?.value) || 5000,
    keepArchives: Number(document.getElementById("audit-rotation-keep-archives")?.value) || 5,
  };
}

function getAutomationUIPrefsFromUI() {
  return {
    showSuggestions: document.getElementById("automation-ui-show-suggestions")?.checked !== false,
    showRecentHistory: document.getElementById("automation-ui-show-history")?.checked !== false,
  };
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

  fanModeEl.textContent = fanControl.available ? (fanControl.readOnly ? "Salt Okunur" : (fanControl.mode === "curve" ? "Eğri" : (fanControl.mode === "manual" ? "Manuel" : fanControl.mode))) : "Kullanılamıyor";
  fanProfileEl.textContent = `Profil: ${fanControl.profileLabel || formatProfileLabel(fanControl.profile)}`;
  fanSpeedRangeEl.textContent = `Aralık: ${fanControl.speedRange.min}–${fanControl.speedRange.max}%`;

  if (!fanControl.available) {
    fanStatusEl.textContent = fanControl.reason || "GPU fan kontrolü kullanılamıyor.";
  } else if (fanControl.readOnly) {
    fanStatusEl.textContent = fanControl.readOnlyReason || "Telemetri çalışıyor ancak fan yazma işlemleri şu anda engellendi.";
  } else if (fanControl.targets?.length) {
    fanStatusEl.textContent = fanControl.targets.map((item) => `Fan ${item.id}: %${item.targetSpeed}`).join(" • ");
  } else {
    fanStatusEl.textContent = "Fan kontrolü hazır.";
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
  developerStatusSummaryEl.textContent = `İzlenen portların ${portSummary.open || 0}/${portSummary.count || watchedPorts.length} tanesi açık • ${serviceSummary.active || 0}/${serviceSummary.count || services.length} servis aktif • ${containers.length} konteyner çalışıyor`;

  const portRows = watchedPorts.map((entry) =>
    createCellRow([
      entry.label,
      entry.target,
      createBadge(entry.open ? "Açık" : "Kapalı", entry.open ? "ok" : "muted"),
      entry.latencyMs !== null && entry.latencyMs !== undefined ? `${entry.detail} • ${entry.latencyMs} ms` : (entry.detail || "-"),
    ]),
  );
  setRows(developerPortRowsEl, portRows.length ? portRows : [createCellRow(["-", "-", createBadge("Boş", "muted"), "Yapılandırılmış izlenen port yok."])]);

  const statusLabels = {
    active: "aktif",
    inactive: "aktif değil",
    listening: "dinliyor",
    running: "çalışıyor",
    stopped: "durduruldu",
    failed: "başarısız",
    unknown: "bilinmiyor",
  };

  const serviceRows = services.map((service) => {
    const tone = service.status === "active" || service.status === "listening"
      ? "ok"
      : service.status === "unknown"
        ? "muted"
        : "warn";
    const actionButtons = createServiceActionButtons(service, applyServiceAction);
    const displayStatus = statusLabels[service.status.toLowerCase()] || service.status;
    return createCellRow([
      service.label,
      createBadge(displayStatus, tone),
      service.unit === "-" ? service.scope : `${service.scope} • ${service.unit}`,
      service.detail || "-",
      actionButtons,
    ]);
  });
  setRows(developerServiceRowsEl, serviceRows.length ? serviceRows : [createCellRow(["-", createBadge("Boş", "muted"), "-", "Yapılandırılmış servis yok.", "-"])]);

  const containerRows = containers.map((c) => {
    return createCellRow([
      c.name,
      createBadge(c.status === "running" ? "çalışıyor" : c.status, "ok"),
      `${c.cpu}%`,
      c.memory,
      `${c.memPercent}%`
    ]);
  });
  setRows(developerContainerRowsEl, containerRows.length ? containerRows : [createCellRow(["-", createBadge("Boş", "muted"), "-", "-", "-"])]);
}

function renderHeartbeats(heartbeats) {
  const entries = heartbeats?.entries || [];
  const summary = heartbeats?.summary || {};
  heartbeatSummaryEl.textContent = entries.length
    ? `${summary.fresh || 0} taze • ${summary.stale || 0} bayat • ${summary.error || 0} hata • ${summary.warn || 0} uyarı`
    : "Henüz yerel yaşam sinyali alınmadı.";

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

    const entryStatus = entry.status === "error" ? "hata" : (entry.status === "warn" ? "uyarı" : (entry.status === "idle" ? "boşta" : entry.status));

    return createCellRow([
      entry.source,
      createBadge(entry.stale ? `${entryStatus} / bayat` : entryStatus, tone),
      `${formatTimestamp(entry.lastSeenTs)} • ${formatAge(entry.ageSeconds)}`,
      `${entry.ttlSeconds}sn`,
      entry.message || "-",
    ]);
  });

  setRows(heartbeatRowsEl, rows.length ? rows : [createCellRow(["-", createBadge("Bekleniyor", "muted"), "-", "-", "Bu tabloyu doldurmak için POST /api/v1/heartbeat isteği atın."])]);
}

function renderPingMonitor(ping) {
  const summary = ping?.summary || {};
  const targets = ping?.targets || [];

  if (!ping?.available) {
    pingSummaryEl.textContent = "Bu ana makinede ping komutu kullanılamıyor.";
  } else {
    pingSummaryEl.textContent = `İzlenen ${summary.count || targets.length} hedeften ${summary.reachable || 0} tanesine erişilebiliyor • ${summary.unreachable || 0} erişilemez`;
  }

  const checkedAt = ping?.checkedAt ? formatTimestamp(ping.checkedAt) : "-";
  const age = ping?.cacheAgeSeconds != null ? `${ping.cacheAgeSeconds}sn eski` : "-";
  const ttl = ping?.cacheTtlSeconds != null ? `${ping.cacheTtlSeconds}sn ttl` : "-";
  pingCacheMetaEl.textContent = `Önbellek: ${age} • ${ttl} • ${checkedAt}`;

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

    const statusLabel = target.status === "reachable" ? "erişilebilir" : (target.status === "unreachable" ? "erişilemez" : (target.status || "bilinmiyor"));

    return createCellRow([
      target.label,
      target.host,
      createBadge(statusLabel, tone),
      detail,
    ]);
  });

  setRows(pingRowsEl, rows.length ? rows : [createCellRow(["-", "-", createBadge("Boş", "muted"), "Yapılandırılmış ping hedefi yok."])]);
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
    processDetailMetaEl.replaceChildren(createDiagItem("Durum", createBadge("Boşta", "muted")));
    processDetailCommandEl.textContent = "İşlem seçilmedi.";
    processDetailPathsEl.textContent = "İşlem seçilmedi.";
    renderProcessDetailState("Sahiplik, komut satırı ve güvenli işlem uygunluğunu incelemek için tablodan bir PID seçin.");
    return;
  }

  const safety = process.safety || {};
  const safeAction = process.safeAction || {};
  const tone = safety.allowed ? "ok" : "warn";
  const stateValue = String(process.state || "unknown").split(" ")[0];
  const ownerMeta = process.ownerUid != null ? `${process.owner} (${process.ownerUid})` : (process.owner || "unknown");

  const displayState = stateValue === "running" ? "çalışıyor" : (stateValue === "sleeping" ? "uyuyor" : (stateValue === "idle" ? "boşta" : stateValue));

  processDetailMetaEl.replaceChildren(
    createDiagItem("PID", String(process.pid)),
    createDiagItem("Parent PID (PPID)", process.parentPid != null ? String(process.parentPid) : "-"),
    createDiagItem("Durum", createBadge(displayState, tone)),
    createDiagItem("Sahip", ownerMeta),
    createDiagItem("Nice (Öncelik)", process.nice != null ? String(process.nice) : "Kullanılamıyor"),
    createDiagItem("İş Parçacığı (Threads)", String(process.threads ?? 0)),
    createDiagItem("RAM / Swap", `${formatBytes(process.rss || 0)} / ${formatBytes(process.swap || 0)}`),
    createDiagItem("Sanal Bellek", process.virtualMemory ? formatBytes(process.virtualMemory) : "-"),
    createDiagItem("VRAM", process.gpuMemoryMiB ? `${process.gpuMemoryMiB} MiB${process.gpuName ? ` • ${process.gpuName}` : ""}` : "-"),
    createDiagItem("Güvenli İşlem", createBadge(safeAction.allowed ? "İzin Verildi" : "Engellendi", safeAction.allowed ? "ok" : "warn")),
  );


  processDetailCommandEl.textContent = process.commandLine || process.command || "-";
  processDetailPathsEl.textContent = `cwd: ${process.cwd || "kullanılamıyor"}\nexe: ${process.exe || "kullanılamıyor"}`;
  renderProcessDetailState(safeAction.summary || safety.summary || "İşlem detayı yüklendi.", tone);

  processSafeActionButtonEl.dataset.pid = String(process.pid);
  processSafeActionButtonEl.disabled = !safeAction.allowed || dashboardState.processActionBusy;
}

async function loadProcessDetail(pid, options = {}) {
  const { silent = false } = options;
  const previousStatus = processDetailStatusEl.textContent;
  const previousStatusClass = processDetailStatusEl.className;
  dashboardState.selectedProcessPid = pid;
  if (!silent) {
    renderProcessDetailState(`PID ${pid} inceleniyor…`);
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
    processDetailMetaEl.replaceChildren(createDiagItem("Durum", createBadge("Kullanılamıyor", "warn")));
    processDetailCommandEl.textContent = "İşlem detayları yüklenemedi.";
    processDetailPathsEl.textContent = "Seçilen PID sonlanmış olabilir veya incelemeye izin vermiyor.";
    renderProcessDetailState(error.message, "warn");
  }
}

async function applyProcessPriorityAction(pid) {
  dashboardState.processActionBusy = true;
  processSafeActionButtonEl.disabled = true;
  renderProcessDetailState(`PID ${pid} için öncelik düşürülüyor…`);

  try {
    const response = await postJSON("/api/process-action", {
      action: "lower_priority",
      pid,
      increaseBy: 5,
    });
    dashboardState.processActionBusy = false;
    renderProcessDetail(response.process);
    renderProcessDetailState(response.message || "Güvenli öncelik değişikliği uygulandı.", "ok");
    announce(response.message || `PID ${pid} için öncelik düşürüldü.`);
    showGlobalFeedback(response.message || `PID ${pid} için öncelik düşürüldü.`, "success");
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
    announce(`${serviceId} için ${action} kontrolü bulunamadı.`);
    return;
  }
  const originalText = button.textContent;
  button.disabled = true;
  button.textContent = "...";
  announce(`${serviceId} servisi için ${action} işlemi uygulanıyor…`);

  try {
    const response = await postJSON("/api/service-action", {
      serviceId,
      action,
    });
    button.disabled = false;
    button.textContent = originalText;
    announce(response.message || `Servis ${serviceId} için ${action} işlemi uygulandı.`);
    showGlobalFeedback(response.message || `Servis ${serviceId} için ${action} işlemi uygulandı.`, "success");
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

  diagnosticsTimestampEl.textContent = data.timestamp ? `Anlık Görüntü: ${formatTimestamp(data.timestamp)}` : "Teşhis anlık görüntüsü";

  const health = data.health || {};
  const healthTone = health.status === "ok" ? "ok" : "warn";
  diagnosticsHealthEl.textContent = health.status || "bilinmiyor";
  diagnosticsHealthEl.parentElement.className = `chip ${healthTone}`;

  const portProbe = health.portProbe || {};
  const healthMetaChildren = [
    createDiagItem("Ana Makine (Host)", health.host || "-"),
    createDiagItem("Port", String(health.port ?? "-")),
    createDiagItem("Yalnızca Geri Döngü", health.loopbackOnly ? "Evet" : "Hayır"),
    createDiagItem("Port Yoklaması", createBadge(portProbe.status === "open" ? "açık" : (portProbe.status === "closed" ? "kapalı" : (portProbe.status || "bilinmiyor")), portProbe.open ? "ok" : "muted")),
    portProbe.latencyMs != null ? createDiagItem("Port Gecikmesi", `${portProbe.latencyMs} ms`) : null,
    health.listener ? createDiagItem("Dinleyici", health.listener) : null,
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
      createBadge(cmd.available ? "Kullanılabilir" : "Eksik", cmd.available ? "ok" : "muted"),
      cmd.path || "-",
    ]),
  );
  setRows(diagnosticsCommandRowsEl, commandRows.length ? commandRows : [createCellRow(["-", createBadge("Boş", "muted"), "-"])]);

  const config = data.config || {};
  const configStatusBadge = config.exists
    ? (config.validJson ? (config.sanitized ? createBadge("Geçerli", "ok") : createBadge("Geçerli (temizlenmemiş)", "warn")) : createBadge("Geçersiz JSON", "danger"))
    : createBadge("Eksik", "muted");
  const configMetaChildren = [
    createDiagItem("Durum", configStatusBadge),
    createDiagItem("Yol", config.path || "-"),
    config.error ? createDiagItem("Hata", config.error) : null,
  ].filter(Boolean);
  diagnosticsConfigMetaEl.replaceChildren(...configMetaChildren);

  const fanControl = data.fanControl || {};
  const fanStatusBadge = fanControl.available
    ? (fanControl.writeAllowed ? createBadge("Yazılabilir", "ok") : createBadge("Salt Okunur", "warn"))
    : createBadge("Kullanılamıyor", "muted");
  const fanMetaChildren = [
    createDiagItem("Durum", fanStatusBadge),
    createDiagItem("Mod", fanControl.mode === "curve" ? "Eğri" : (fanControl.mode === "manual" ? "Manuel" : (fanControl.mode || "-"))),
    fanControl.fanIds?.length ? createDiagItem("Fan ID'leri", fanControl.fanIds.join(", ")) : null,
  ];
  if (fanControl.curveService?.exists) {
    const curveBadge = createBadge(fanControl.curveService.active ? "Aktif" : fanControl.curveService.subState, fanControl.curveService.active ? "ok" : "muted");
    fanMetaChildren.push(createDiagItem("Eğri servisi", curveBadge));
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
        : [createListItem("Aktif çalışma zamanı uyarısı bulunmuyor.", "ok")]),
    );
  }

  const alertHistory = data.recentState?.alertHistory || [];
  diagnosticsAlertHistoryEl.replaceChildren(
    ...(alertHistory.length
      ? alertHistory.map((entry) => {
          const tone = entry.severity === "critical" ? "" : entry.severity === "normal" ? "ok" : "";
          return createListItem(`${entry.source}: ${entry.previous} → ${entry.severity} — ${entry.message}`, tone);
        })
      : [createListItem("Kaydedilmiş uyarı geçişi yok.", "ok")]),
  );

  const auditEntries = data.recentState?.auditLog || [];
  diagnosticsAuditEntriesEl.replaceChildren(
    ...(auditEntries.length ? auditEntries.map(createAuditEntry) : [createListItem("Denetim kaydı bulunmuyor.", "ok")]),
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
          error.textContent = log.error || "Günlükler kullanılamıyor.";
          block.append(heading, error);
        }
        return block;
      }),
    );
  } else {
    diagnosticsServiceLogsEl.replaceChildren(createEmptyState("Kullanılabilir servis günlüğü kesiti yok."));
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

const automationControlSummaryEl = document.getElementById("automation-control-summary");
const automationControlStatusEl = document.getElementById("automation-control-status");
const automationControlRulesEl = document.getElementById("automation-control-rules");
const automationControlHistoryListEl = document.getElementById("automation-control-history-list");

const auditExplorerSummaryEl = document.getElementById("audit-explorer-summary");
const auditExplorerQEl = document.getElementById("audit-explorer-q");
const auditExplorerTypeEl = document.getElementById("audit-explorer-type");
const auditExplorerSeverityEl = document.getElementById("audit-explorer-severity");
const auditExplorerLimitEl = document.getElementById("audit-explorer-limit");
const auditExplorerSearchBtnEl = document.getElementById("audit-explorer-search-btn");
const auditExplorerMetaEl = document.getElementById("audit-explorer-meta");
const auditExplorerResultsEl = document.getElementById("audit-explorer-results");
const auditExplorerRotationStatusEl = document.getElementById("audit-explorer-rotation-status");

function renderPhase2Alerts(alerts) {
  if (!phase2AlertsSummaryEl || !phase2AlertsListEl) return;
  const activeAlerts = Array.isArray(alerts) ? alerts : [];
  if (activeAlerts.length === 0) {
    phase2AlertsSummaryEl.textContent = "Aktif Aşama 2 uyarısı bulunmuyor.";
    phase2AlertsListEl.replaceChildren(createListItem("Tüm metrikler normal sınırlar içinde.", "ok"));
    return;
  }
  const criticalCount = activeAlerts.filter((a) => a.severity === "critical").length;
  const warningCount = activeAlerts.filter((a) => a.severity === "warning").length;
  phase2AlertsSummaryEl.textContent = `${activeAlerts.length} uyarı — ${criticalCount} kritik, ${warningCount} uyarı`;
  const items = activeAlerts.map((alert) => {
    const tone = alert.severity === "critical" ? "" : alert.severity === "warning" ? "" : "ok";
    const severityLabel = alert.severity ? `[${alert.severity === "critical" ? "KRİTİK" : "UYARI"}] ` : "";
    const categoryLabel = alert.category ? `${alert.category}: ` : "";
    const valueInfo = alert.value != null && alert.threshold != null ? ` (${alert.value}${alert.unit || ""} / eşik ${alert.threshold}${alert.unit || ""})` : "";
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
    return createCellRow([cmdLabels[key] || key, createBadge(cmd.available ? "Kullanılabilir" : "Eksik", cmd.available ? "ok" : "muted"), cmd.path || "-"]);
  });
  if (doctorCommandRowsEl) setRows(doctorCommandRowsEl, cmdRows);

  if (doctorPermissionsMetaEl) {
    const permChildren = [];
    permChildren.push(createDiagItem("Fan yazma yetkisi", permissions.fanWritePermission?.allowed ? "İzin verildi" : (permissions.fanWritePermission?.reason || "Engellendi")));
    permChildren.push(createDiagItem("Oturum ortamı", permissions.sessionEnvironment?.available ? permissions.sessionEnvironment.sessionType : "Kullanılamıyor"));
    permChildren.push(createDiagItem("Servis sınırlandırması", permissions.serviceActionBoundary?.boundary || "bilinmiyor"));
    permChildren.push(createDiagItem("Port çakışması", permissions.portBindingConflict?.status || "bilinmiyor"));
    permChildren.push(createDiagItem("Yapılandırma yazılabilir", permissions.configPathWritable ? "Evet" : "Hayır"));
    permChildren.push(createDiagItem("Veri yazılabilir", permissions.dataPathWritable ? "Evet" : "Hayır"));
    doctorPermissionsMetaEl.replaceChildren(...permChildren);
  }

  if (doctorIssuesListEl) {
    const issueItems = issues.length > 0 ? issues.map((issue) => {
      const tone = issue.severity === "critical" ? "" : issue.severity === "warning" ? "" : "ok";
      const sev = issue.severity ? `[${issue.severity === "critical" ? "KRİTİK" : "UYARI"}] ` : "";
      return createListItem(`${sev}${issue.title} — ${issue.message}`, tone);
    }) : [createListItem("Sistem hekimi herhangi bir sorun tespit etmedi.", "ok")];
    doctorIssuesListEl.replaceChildren(...issueItems);
    const issueCountText = issues.length > 0 ? `${issues.length} sorun tespit edildi` : "Tüm kontroller geçti";
    doctorPanelSummaryEl.textContent = `Hekim: ${issueCountText}`;
  }
}

function renderCapabilityMatrix(capabilities) {
  if (!capabilityMatrixSummaryEl || !capabilityMatrixRowsEl) return;
  const caps = capabilities || {};
  const keys = Object.keys(caps);
  if (keys.length === 0) {
    capabilityMatrixSummaryEl.textContent = "Yetenek matrisi kullanılamıyor.";
    setRows(capabilityMatrixRowsEl, [createCellRow(["-", createBadge("Kullanılamıyor", "muted"), "Yetenek verisi yok"])]);
    return;
  }
  const availableCount = keys.filter((k) => caps[k]?.available).length;
  capabilityMatrixSummaryEl.textContent = `${availableCount}/${keys.length} yetenek kullanılabilir`;
  const rows = keys.map((key) => {
    const cap = caps[key] || {};
    const label = key.replace(/([A-Z])/g, " $1").replace(/^./, (s) => s.toUpperCase()).trim();
    const statusLabel = cap.status === "available" ? "kullanılabilir" : (cap.status === "unavailable" ? "kullanılamıyor" : (cap.status || "bilinmiyor"));
    return createCellRow([label, createBadge(statusLabel, cap.available ? "ok" : "muted"), cap.reason || "-"]);
  });
  setRows(capabilityMatrixRowsEl, rows);
}

function renderExposureRisk(riskLabels) {
  if (!exposureRiskSummaryEl || !exposureRiskRowsEl) return;
  const labels = Array.isArray(riskLabels) ? riskLabels : [];
  if (labels.length === 0) {
    exposureRiskSummaryEl.textContent = "Açık maruziyet riski verisi yok.";
    setRows(exposureRiskRowsEl, [createCellRow(["-", "Dinlenen soket algılanmadı", "-", "-", "-"])]);
    return;
  }
  const highCount = labels.filter((l) => l.risk === "high").length;
  const mediumCount = labels.filter((l) => l.risk === "medium").length;
  exposureRiskSummaryEl.textContent = `${labels.length} etiket — ${highCount} yüksek, ${mediumCount} orta`;
  const rows = labels.map((label) => {
    const tone = label.risk === "high" ? "danger" : label.risk === "medium" ? "warn" : "ok";
    const riskText = label.risk === "high" ? "yüksek" : (label.risk === "medium" ? "orta" : (label.risk === "low" ? "düşük" : (label.risk || "bilinmiyor")));
    return createCellRow([createBadge(riskText, tone), label.reason || "-", label.port != null ? String(label.port) : "-", label.address || "-", label.service || "-"]);
  });
  setRows(exposureRiskRowsEl, rows);
}

function renderAuditLogStatus(metadata) {
  if (!auditLogStatusSummaryEl || !auditLogStatusMetaEl) return;
  const meta = metadata || {};
  if (!meta.exists) {
    auditLogStatusSummaryEl.textContent = "Denetim günlüğü henüz mevcut değil.";
    auditLogStatusMetaEl.replaceChildren(createDiagItem("Durum", createBadge("Günlük dosyası yok", "muted")));
    return;
  }
  const sizeMB = (meta.totalApproxBytes / 1024 / 1024).toFixed(2);
  auditLogStatusSummaryEl.textContent = `${meta.entries} kayıt, ${sizeMB} MB — ${meta.rotationRecommended ? "Rotasyon öneriliyor" : "Sağlıklı"}`;
  auditLogStatusMetaEl.replaceChildren(
    createDiagItem("Kayıt Sayısı", String(meta.entries)),
    createDiagItem("Yaklaşık boyut", `${sizeMB} MB`),
    createDiagItem("Rotasyon gerekli", meta.rotationRecommended ? "Evet" : "Hayır"),
    createDiagItem("En eski kayıt", meta.oldestEntryAt ? formatTimestamp(meta.oldestEntryAt) : "Kullanılamıyor"),
    createDiagItem("En yeni kayıt", meta.newestEntryAt ? formatTimestamp(meta.newestEntryAt) : "Kullanılamıyor"),
  );
}

function renderAlertHistory(alertHistory) {
  if (!alertHistorySummaryEl || !alertHistoryMetaEl || !alertHistoryListEl) return;
  const data = alertHistory || {};
  const summary = data.summary || {};
  const retention = data.retention || {};
  const items = data.items || [];

  if (items.length === 0) {
    alertHistorySummaryEl.textContent = "Henüz kayıtlı uyarı yok.";
    alertHistoryMetaEl.replaceChildren(createDiagItem("Durum", createBadge("Boş", "muted")));
    alertHistoryListEl.replaceChildren(createListItem("Koşullar algılandıkça uyarı geçmişi otomatik olarak dolacaktır.", "ok"));
    return;
  }

  const total = summary.total || 0;
  const active = summary.active || 0;
  const resolved = summary.resolved || 0;
  alertHistorySummaryEl.textContent = `${total} toplam — ${active} aktif, ${resolved} çözüldü (maksimum ${retention.maxRecords || 500} kayıt)`;
  alertHistoryMetaEl.replaceChildren(
    createDiagItem("Toplam", String(total)),
    createDiagItem("Aktif", String(active)),
    createDiagItem("Çözüldü", String(resolved)),
    createDiagItem("Maksimum kayıt", String(retention.maxRecords || 500)),
  );

  const listItems = items.map((item) => {
    const tone = item.severity === "critical" ? "" : item.severity === "warning" ? "" : "ok";
    const statusTag = item.status === "active" ? "[AKTİF] " : "[ÇÖZÜLDÜ] ";
    const severityTag = item.severity ? `[${item.severity === "critical" ? "KRİTİK" : "UYARI"}] ` : "";
    const valueInfo = item.lastValue != null ? ` (değer: ${item.lastValue}${item.unit || ""})` : "";
    const occInfo = item.occurrences > 1 ? ` • ${item.occurrences} kez tetiklendi` : "";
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
    eventsSummaryEl.textContent = "Henüz olay kaydedilmedi.";
    eventsListEl.replaceChildren(createListItem("Uyarılar, denetim eylemleri ve teşhisler toplandıkça olaylar burada görünecektir.", "ok"));
    return;
  }

  const severity = summary.severity || {};
  eventsSummaryEl.textContent = `${summary.total || 0} olay — ${severity.critical || 0} kritik, ${severity.warning || 0} uyarı, ${severity.info || 0} bilgi`;

  const listItems = items.map((event) => {
    let tone = "ok";
    if (event.severity === "critical") tone = "";
    else if (event.severity === "warning") tone = "";
    else tone = "ok";
    const typeLabels = {
      alert: "UYARI",
      audit: "DENETİM",
      diagnostic: "TEŞHİS",
      automation: "OTOMASYON",
      notification: "BİLDİRİM",
    };
    const displayType = typeLabels[event.type.toLowerCase()] || event.type.toUpperCase();
    const typeTag = event.type ? `[${displayType}] ` : "";
    const timeStr = event.timestamp ? formatTimestamp(event.timestamp) : "";
    return createListItem(`${typeTag}${event.title} — ${event.message}${timeStr ? ` (${timeStr})` : ""}`, tone);
  });
  eventsListEl.replaceChildren(...listItems);
}

function renderHistoryStorageStatus(historyData) {
  if (!historyStorageSummaryEl || !historyStorageMetaEl) return;
  const metadata = historyData?.metadata || {};
  const storagePath = metadata.storagePath || "bilinmiyor";
  const entryCount = metadata.entryCount || 0;
  const maxEntries = metadata.maxEntries || 0;
  const oldest = metadata.oldestEntryAt ? formatTimestamp(metadata.oldestEntryAt) : "N/A";
  const newest = metadata.newestEntryAt ? formatTimestamp(metadata.newestEntryAt) : "N/A";
  const retentionPolicy = metadata.retentionPolicy || "bilinmiyor";
  const sizeWarning = metadata.sizeWarning;

  historyStorageSummaryEl.textContent = `${entryCount}/${maxEntries} kayıt — ${sizeWarning || "Sağlıklı"}`;
  historyStorageMetaEl.replaceChildren(
    createDiagItem("Depolama yolu", storagePath),
    createDiagItem("Kayıt sayısı", `${entryCount} / ${maxEntries}`),
    createDiagItem("Saklama politikası", retentionPolicy),
    createDiagItem("En eski kayıt", oldest),
    createDiagItem("En yeni kayıt", newest),
    sizeWarning ? createDiagItem("Boyut uyarısı", sizeWarning) : null,
  );
}

function renderAuditRotationStatus(auditLogData) {
  if (!auditRotationSummaryEl || !auditRotationMetaEl) return;
  const meta = auditLogData?.auditLogMetadata || auditLogData?.metadata || {};
  if (!meta.exists) {
    auditRotationSummaryEl.textContent = "Denetim günlüğü henüz mevcut değil.";
    auditRotationMetaEl.replaceChildren(createDiagItem("Durum", createBadge("Günlük dosyası yok", "muted")));
    return;
  }
  const sizeMB = (meta.totalApproxBytes / 1024 / 1024).toFixed(2);
  const rotationReason = meta.rotationReason;
  const maxBytes = meta.maxRecommendedBytes ? `${(meta.maxRecommendedBytes / 1024 / 1024).toFixed(0)} MB` : "10 MB";
  const archives = meta.archiveCandidates || [];
  const archiveCount = archives.length;

  auditRotationSummaryEl.textContent = `${meta.entries} kayıt, ${sizeMB} MB — ${rotationReason ? "Rotasyon gerekiyor" : "Tamam"}`;
  const metaChildren = [
    createDiagItem("Kayıt sayısı", String(meta.entries || 0)),
    createDiagItem("Boyut", `${sizeMB} MB`),
    createDiagItem("Önerilen maksimum", maxBytes),
    createDiagItem("Rotasyon nedeni", rotationReason || "Yok — limitler dahilinde"),
    createDiagItem("Arşivler", String(archiveCount)),
  ];
  auditRotationMetaEl.replaceChildren(...metaChildren);
}

function renderAutomationControlCenter(automationData) {
  if (!automationControlSummaryEl) return;
  const data = automationData || {};
  const summary = data.summary || {};
  const rules = data.rules || [];
  const recentHistory = data.recentHistory || [];

  automationControlSummaryEl.textContent = `${summary.totalRules || 0} kural — ${summary.enabled || 0} etkin, ${summary.blocked || 0} engellendi, ${summary.suggestions || 0} öneri`;

  if (automationControlStatusEl) {
    const children = [
      createDiagItem("Toplam kural", String(summary.totalRules || 0)),
      createDiagItem("Etkin", String(summary.enabled || 0)),
      createDiagItem("Engellendi", String(summary.blocked || 0)),
      createDiagItem("Öneriler", String(summary.suggestions || 0)),
    ];
    automationControlStatusEl.replaceChildren(...children);
  }

  if (automationControlRulesEl) {
    if (rules.length === 0) {
      automationControlRulesEl.replaceChildren(createEmptyState("Otomasyon kuralı yüklenmedi."));
    } else {
      const ruleItems = rules.map((rule) => {
        const tone = rule.status === "active" || rule.status === "idle" ? "ok"
          : rule.status === "suggested" || rule.status === "warning" ? "warn"
          : rule.status === "blocked" || rule.status === "disabled" ? "muted"
          : "muted";
        const lastRun = rule.lastRunAt ? formatTimestamp(rule.lastRunAt) : "Hiçbir zaman";
        const cooldown = rule.cooldownSeconds ? `${rule.cooldownSeconds}sn` : "-";
        const blocked = rule.blockedReason ? ` [ENGELLENDİ: ${rule.blockedReason}]` : "";
        const safeTag = rule.safeToRun ? " [Güvenli çalışma]" : "";
        const requiresLocal = rule.requiresLocalhost ? " [yalnızca geri döngü]" : "";

        const container = document.createElement("div");
        container.className = "automation-rule-entry";

        const statusLabels = {
          active: "aktif",
          idle: "boşta",
          suggested: "önerilen",
          warning: "uyarı",
          blocked: "engellendi",
          disabled: "devre dışı",
        };
        const displayStatus = (statusLabels[rule.status.toLowerCase()] || rule.status).toUpperCase();

        const row = createListItem(
          `[${displayStatus}] ${rule.label}${blocked}${safeTag}${requiresLocal} — ${rule.lastMessage || ""} (Son çalışma: ${lastRun}, bekleme süresi: ${cooldown})`,
          tone
        );

        if (rule.id === "audit_log_rotation" && rule.safeToRun) {
          const actionBtn = document.createElement("button");
          actionBtn.type = "button";
          actionBtn.className = "secondary-button small-button";
          actionBtn.style.marginLeft = "0.5rem";
          actionBtn.textContent = "Rotasyonu çalıştır";
          actionBtn.addEventListener("click", async () => {
            actionBtn.disabled = true;
            actionBtn.textContent = "Döndürülüyor...";
            try {
              const result = await postJSON("/api/automation/action", {
                ruleId: "audit_log_rotation",
                action: "run_now",
              });
              showGlobalFeedback(result.message || "Rotasyon tamamlandı.", "success");
              await loadMetrics();
            } catch (error) {
              showGlobalFeedback(error.message, "error");
            } finally {
              actionBtn.disabled = false;
              actionBtn.textContent = "Rotasyonu çalıştır";
            }
          });
          row.appendChild(actionBtn);
        }

        container.appendChild(row);
        return container;
      });
      automationControlRulesEl.replaceChildren(...ruleItems);
    }
  }

  if (automationControlHistoryListEl) {
    if (recentHistory.length === 0) {
      automationControlHistoryListEl.replaceChildren(createListItem("Otomasyon geçmişi olayı bulunmuyor.", "ok"));
    } else {
      const items = recentHistory.map((event) => {
        const tone = event.severity === "warning" || event.severity === "critical" ? "" : "ok";
        const typeLabels = {
          alert: "UYARI",
          audit: "DENETİM",
          diagnostic: "TEŞHİS",
          automation: "OTOMASYON",
          notification: "BİLDİRİM",
        };
        const displayType = typeLabels[event.type?.toLowerCase()] || event.type?.toUpperCase() || "OLAY";
        const typeTag = event.type ? `[${displayType}] ` : "";
        const timeStr = event.timestamp ? formatTimestamp(event.timestamp) : "";
        const reasonText = event.reason ? ` — ${event.reason}` : "";
        return createListItem(`${typeTag}${event.title || event.message}${reasonText} (${timeStr})`, tone);
      });
      automationControlHistoryListEl.replaceChildren(...items);
    }
  }
}

function renderAuditExplorer(data) {
  if (!auditExplorerSummaryEl) return;
  const searchData = data || {};
  const summary = searchData.summary || {};
  const items = searchData.items || [];
  const query = searchData.query || {};
  const performance = searchData.performance || {};

  var summaryParts = [];
  if (summary.matched != null) summaryParts.push(summary.matched + " eşleşti");
  if (summary.returned != null) summaryParts.push(summary.returned + " döndürüldü");
  if (summary.truncated) summaryParts.push("kırpıldı");
  auditExplorerSummaryEl.textContent = summaryParts.length ? summaryParts.join(", ") : "Sonuç bulunamadı";

  /* Performance warning */
  if (performance.scanLimit && performance.truncatedDueToScanLimit) {
    auditExplorerSummaryEl.textContent += " — tarama sınırlandırıldı (~" + (performance.scannedApproxLines || "?") + " satır)";
  }

  if (auditExplorerMetaEl) {
    var metaChildren = [
      createDiagItem("Eşleşen", String(summary.matched || 0)),
      createDiagItem("Döndürülen", String(summary.returned || 0)),
      summary.truncated ? createDiagItem("Kırpıldı", "Evet") : null,
      query.q ? createDiagItem("Arama", truncateText(query.q, 40)) : null,
      query.type ? createDiagItem("Tür", query.type) : null,
      query.severity ? createDiagItem("Önem derecesi", query.severity) : null,
    ].filter(Boolean);
    if (performance.scanLimit) {
      metaChildren.push(createDiagItem("Tarama sınırı", performance.scannedApproxLines ? performance.scannedApproxLines + " satır" : String(performance.scanLimit)));
    }
    auditExplorerMetaEl.replaceChildren.apply(auditExplorerMetaEl, metaChildren.length ? metaChildren : [createDiagItem("Durum", "Henüz arama yapılmadı")]);
  }

  if (auditExplorerResultsEl) {
    if (items.length === 0) {
      auditExplorerResultsEl.replaceChildren(createListItem("Eşleşen denetim kaydı bulunamadı.", "ok"));
    } else {
      const listItems = items.map((entry) => {
        const resultTone = entry.result === "success" ? "ok" : entry.result === "failure" || entry.result === "blocked" ? "" : "ok";
        const timeStr = entry.time || formatTimestamp(entry.ts);
        /* Truncate message, hide raw payload from list */
        const truncatedMsg = truncateText(entry.message || "", 180);
        const resultLabels = {
          success: "başarılı",
          failure: "hata",
          blocked: "engellendi",
        };
        const displayResult = resultLabels[entry.result?.toLowerCase()] || entry.result;
        const sevTag = entry.result ? "[" + displayResult.toUpperCase() + "] " : "";
        return createListItem(sevTag + entry.actor + " • " + entry.action + " — " + truncatedMsg + " (" + timeStr + ")", resultTone);
      });
      auditExplorerResultsEl.replaceChildren(...listItems);
    }
  }

  if (auditExplorerRotationStatusEl) {
    auditExplorerRotationStatusEl.replaceChildren(
      createDiagItem("Durum", "Rotasyon durumu denetim günlüğü uç noktasından yüklendi."),
    );
  }
}

/* Phase 5 — Notification Center Rendering (Phase 9 simplified) */
function renderNotificationCenter(data) {
  if (!notificationCenterSummaryEl) return;
  const notifData = data || {};
  const summary = notifData.summary || {};
  const policy = notifData.policy || {};
  const capabilities = notifData.capabilities || {};
  const items = notifData.items || [];

  const dtCap = capabilities.desktopNotifications || {};
  const dtAvailable = dtCap.available || false;
  const dtProvider = dtCap.provider || null;

  const deskPolicy = policy.desktop || {};
  const dashPolicy = policy.dashboard || {};
  const qhPolicy = policy.quietHours || {};
  const cats = policy.categories || {};
  const cooldownSec = policy.cooldownSeconds || 900;
  const notifEnabled = policy.enabled || false;

  /* Summary with consistent badges */
  const total = summary.total || 0;
  const sent = summary.sent || 0;
  const suppressed = summary.suppressed || 0;
  const failed = summary.failed || 0;
  const dismissed = summary.dismissed || 0;
  const snoozed = summary.snoozed || 0;

  var summaryBadgeParts = [];
  if (total > 0) summaryBadgeParts.push(total + " toplam");
  if (sent > 0) summaryBadgeParts.push(sent + " gönderildi");
  if (suppressed > 0) summaryBadgeParts.push(suppressed + " engellendi");
  if (failed > 0) summaryBadgeParts.push(failed + " hata");
  if (dismissed > 0) summaryBadgeParts.push(dismissed + " yoksayıldı");
  if (snoozed > 0) summaryBadgeParts.push(snoozed + " ertelendi");
  notificationCenterSummaryEl.textContent = summaryBadgeParts.length ? summaryBadgeParts.join(", ") : "Bildirim yok";

  /* Policy info — simplified */
  if (notificationPolicyInfoEl) {
    var enabledBadge = createBadge(notifEnabled ? "etkin" : "devre dışı", notifEnabled ? "ok" : "muted");
    var deskTxt = deskPolicy.enabled ? "masaüstü açık" : "masaüstü kapalı";
    var dashTxt = dashPolicy.enabled ? "panel açık" : "panel kapalı";
    notificationPolicyInfoEl.replaceChildren(
      createDiagItem("Bildirimler", enabledBadge),
      createDiagItem("Masaüstü", deskTxt + " (min " + (deskPolicy.minSeverity === "critical" ? "kritik" : (deskPolicy.minSeverity === "warning" ? "uyarı" : "bilgi")) + ")"),
      createDiagItem("Panel", dashTxt + " (min " + (dashPolicy.minSeverity === "critical" ? "kritik" : (dashPolicy.minSeverity === "warning" ? "uyarı" : "bilgi")) + ")"),
      createDiagItem("Komut", deskPolicy.command || "otomatik"),
      createDiagItem("Bekleme süresi", cooldownSec + "sn"),
      createDiagItem("Kategoriler", Object.keys(cats).filter(function (k) { return cats[k]; }).join(", ") || "hepsi"),
    );
  }

  /* Capability info */
  if (notificationCapabilityInfoEl) {
    var capBadge = createBadge(dtAvailable ? "kullanılabilir" : "kullanılamıyor", dtAvailable ? "ok" : "muted");
    notificationCapabilityInfoEl.replaceChildren(
      createDiagItem("Masaüstü bildirimleri", capBadge),
      createDiagItem("Sağlayıcı", dtProvider || "yok"),
    );
  }

  /* Counts with badges */
  if (notificationCountsEl) {
    var countChildren = [
      createDiagItem("Toplam", String(total)),
      createDiagItem("Gönderildi", createBadge(String(sent), sent > 0 ? "ok" : "muted")),
      createDiagItem("Engellenen", createBadge(String(suppressed), suppressed > 0 ? "warn" : "muted")),
      createDiagItem("Başarısız", createBadge(String(failed), failed > 0 ? "danger" : "muted")),
      createDiagItem("Yoksayılan", createBadge(String(dismissed), dismissed > 0 ? "muted" : "muted")),
      createDiagItem("Ertelenen", createBadge(String(snoozed), snoozed > 0 ? "muted" : "muted")),
    ];
    notificationCountsEl.replaceChildren.apply(notificationCountsEl, countChildren);
  }

  /* Quiet hours */
  if (notificationQuietInfoEl) {
    var qhBadge = createBadge(qhPolicy.enabled ? "aktif" : "aktif değil", qhPolicy.enabled ? "warn" : "muted");
    var qhChildren = [createDiagItem("Sessiz saatler", qhBadge)];
    if (qhPolicy.enabled) {
      qhChildren.push(createDiagItem("Zamanlama", (qhPolicy.start || "23:00") + " — " + (qhPolicy.end || "07:00")));
    }
    notificationQuietInfoEl.replaceChildren.apply(notificationQuietInfoEl, qhChildren);
  }

  /* Notification list */
  if (notificationListEl) {
    if (items.length === 0) {
      notificationListEl.replaceChildren(createListItem("Henüz bildirim yok.", "ok"));
    } else {
      var listItems = items.map(function (n) {
        var tone = n.severity === "critical" ? "danger"
          : n.severity === "warning" ? "warn"
          : n.status === "dismissed" || n.status === "snoozed" ? "muted"
          : "ok";
        var timeStr = n.createdAt ? formatTimestamp(n.createdAt) : "";
        var statusBadge = createBadge(n.status === "dismissed" ? "yoksayıldı" : (n.status === "snoozed" ? "ertelendi" : (n.status === "sent" ? "gönderildi" : n.status)), tone);

        var container = document.createElement("div");
        container.className = "automation-rule-entry";
        container.style.marginBottom = "0.25rem";

        var text = document.createElement("span");
        text.textContent = truncateText(n.title || "", 60) + " — " + truncateText(n.message || "", 120) + " (" + timeStr + ")";
        container.appendChild(text);

        /* Only show dismiss/snooze for sent/queued status */
        if (n.status === "sent" || n.status === "queued") {
          var dismissBtn = document.createElement("button");
          dismissBtn.type = "button";
          dismissBtn.className = "secondary-button small-button";
          dismissBtn.style.marginLeft = "0.5rem";
          dismissBtn.textContent = "Yoksay";
          dismissBtn.setAttribute("aria-label", "Bildirimi yoksay: " + (n.title || ""));
          dismissBtn.addEventListener("click", function () {
            performNotificationAction(n.id, "dismiss");
          });
          container.appendChild(dismissBtn);

          var snoozeBtn = document.createElement("button");
          snoozeBtn.type = "button";
          snoozeBtn.className = "secondary-button small-button";
          snoozeBtn.style.marginLeft = "0.25rem";
          snoozeBtn.textContent = "1sa Ertele";
          snoozeBtn.setAttribute("aria-label", "Bildirimi 1 saat ertele: " + (n.title || ""));
          snoozeBtn.addEventListener("click", function () {
            performNotificationAction(n.id, "snooze", 3600);
          });
          container.appendChild(snoozeBtn);
        }

        var row = document.createElement("li");
        row.appendChild(container);
        return row;
      });
      notificationListEl.replaceChildren.apply(notificationListEl, listItems);
    }
  }
}

async function performNotificationAction(notificationId, action, durationSeconds) {
  try {
    const result = await postJSON("/api/notifications/action", {
      notificationId: notificationId,
      action: action,
      durationSeconds: durationSeconds || null,
    });
    showGlobalFeedback(result.message || action + " completed.", "success");
    await loadNotifications();
  } catch (error) {
    showGlobalFeedback(error.message, "error");
  }
}

/* Phase 8 — History Retention Controls */
const historyMaxSamplesEl = document.getElementById("history-max-samples");
const historyRetentionSecondsEl = document.getElementById("history-retention-seconds");
const historySizeWarningBytesEl = document.getElementById("history-size-warning-bytes");
const historyRetentionSaveBtnEl = document.getElementById("history-retention-save-btn");
const historyRetentionStatusEl = document.getElementById("history-retention-status");

function renderHistoryRetentionSettings(config) {
  if (!historyMaxSamplesEl || !historyRetentionSecondsEl || !historySizeWarningBytesEl) return;
  var historyCfg = config?.history?.metrics || {};
  historyMaxSamplesEl.value = historyCfg.maxSamples || 720;
  historyRetentionSecondsEl.value = historyCfg.retentionSeconds || 3600;
  historySizeWarningBytesEl.value = historyCfg.sizeWarningBytes || 5242880;
}

if (historyRetentionSaveBtnEl) {
  historyRetentionSaveBtnEl.addEventListener("click", async function () {
    historyRetentionSaveBtnEl.disabled = true;
    if (historyRetentionStatusEl) historyRetentionStatusEl.textContent = "Saving…";
    var payload = {
      history: {
        metrics: {
          maxSamples: Number(historyMaxSamplesEl?.value) || 720,
          retentionSeconds: Number(historyRetentionSecondsEl?.value) || 3600,
          sizeWarningBytes: Number(historySizeWarningBytesEl?.value) || 5242880,
        },
      },
    };
    try {
      var response = await postJSON("/api/config", payload);
      if (historyRetentionStatusEl) historyRetentionStatusEl.textContent = response.message || "Saved.";
      showGlobalFeedback("History retention settings saved.", "success");
      await loadMetrics();
    } catch (error) {
      if (historyRetentionStatusEl) historyRetentionStatusEl.textContent = "Error: " + error.message;
      showGlobalFeedback(error.message, "error");
    } finally {
      historyRetentionSaveBtnEl.disabled = false;
    }
  });
}

/* Phase 8 — History Management & Export Center */
const historyManagementSummaryEl = document.getElementById("history-management-summary");
const historyManagementStorageEl = document.getElementById("history-management-storage");
const exportTypeEl = document.getElementById("export-type");
const exportFormatEl = document.getElementById("export-format");
const exportLimitEl = document.getElementById("export-limit");
const exportBtnEl = document.getElementById("export-btn");
const exportDownloadBtnEl = document.getElementById("export-download-btn");
const exportResultEl = document.getElementById("export-result");
const exportJsonEl = document.getElementById("export-json");

function renderHistoryManagement(storageData) {
  if (!historyManagementSummaryEl || !historyManagementStorageEl) return;
  var data = storageData || {};
  var summary = data.summary || {};
  var items = data.items || [];

  if (items.length === 0) {
    historyManagementSummaryEl.textContent = "Depolama durumu kullanılamıyor.";
    historyManagementStorageEl.replaceChildren(createDiagItem("Durum", createBadge("Kullanılamıyor", "muted")));
    return;
  }

  var warnings = summary.warnings || 0;
  var totalEntries = summary.totalEntries || 0;
  var totalStores = summary.totalStores || 0;
  historyManagementSummaryEl.textContent = totalStores + " depo, " + totalEntries + " kayıt — " + (warnings > 0 ? warnings + " uyarı" : "Sağlıklı");

  var children = [];
  items.forEach(function (store) {
    var exists = store.exists;
    var sizeWarning = store.sizeWarning;
    var tone = !exists ? "muted" : sizeWarning ? "warn" : "ok";
    var statusText = !exists ? "Dosya yok" : sizeWarning ? "Uyarı" : "Tamam";

    /* Compact entry/size/retention layout */
    var labelText = store.label;
    var entrySize = store.entries + "/" + store.maxEntries + " kayıt" + (store.approxBytes > 0 ? ", " + formatBytes(store.approxBytes) : "");
    children.push(createDiagItem(labelText, createBadge(statusText, tone)));
    children.push(createDiagItem("Kullanım", entrySize));
    children.push(createDiagItem("Politika", store.retentionPolicy || "-"));
    if (sizeWarning) {
      children.push(createDiagItem("Boyut uyarısı", sizeWarning));
    }
  });

  /* Audit archives summary */
  var archiveItem = items.find(function (s) { return s.id === "audit_archives"; });
  if (archiveItem) {
    children.push(createDiagItem("Arşivler", String(archiveItem.entries || 0) + " arşiv, " + formatBytes(archiveItem.approxBytes || 0)));
  }

  historyManagementStorageEl.replaceChildren.apply(historyManagementStorageEl, children);
}

function renderHistoryManagementFallback(message) {
  if (historyManagementSummaryEl) historyManagementSummaryEl.textContent = "Geçmiş yönetimi kullanılamıyor";
  if (historyManagementStorageEl) {
    historyManagementStorageEl.replaceChildren(createDiagItem("Hata", message || "Arka uç kullanılamıyor"));
  }
}

if (exportBtnEl) {
  exportBtnEl.addEventListener("click", async function () {
    var type = exportTypeEl ? exportTypeEl.value : "metrics";
    var format = exportFormatEl ? exportFormatEl.value : "json";
    var limit = exportLimitEl ? Math.max(1, Math.min(5000, Number(exportLimitEl.value) || 500)) : 500;

    exportBtnEl.disabled = true;
    exportBtnEl.textContent = "Exporting…";
    if (exportResultEl) exportResultEl.replaceChildren(createDiagItem("Status", "Requesting export…"));
    if (exportJsonEl) exportJsonEl.style.display = "none";
    if (exportDownloadBtnEl) exportDownloadBtnEl.style.display = "none";

    try {
      var data = await requestJSON("/api/export/history?type=" + encodeURIComponent(type) + "&format=" + encodeURIComponent(format) + "&limit=" + limit, { timeoutMs: 15000 });
      if (data.ok === false) {
        if (exportResultEl) exportResultEl.replaceChildren(createDiagItem("Error", data.message || "Export failed"));
        showGlobalFeedback(data.message || "Export failed", "error");
        return;
      }
      var summary = data.summary || {};
      var items = data.items || [];
      if (exportResultEl) {
        exportResultEl.replaceChildren(
          createDiagItem("Type", type),
          createDiagItem("Format", format),
          createDiagItem("Exported", String(items.length) + " items"),
        );
      }
      showGlobalFeedback("Export prepared: " + items.length + " " + type + " items.", "success");

      // Store JSON for download only — avoid rendering large JSON in the DOM
      var jsonStr = JSON.stringify(data, null, 2);
      if (exportJsonEl) {
        if (jsonStr.length > 10000) {
          exportJsonEl.textContent = "Large export (" + formatBytes(jsonStr.length) + "). Use Download JSON to save the full file.";
        } else {
          exportJsonEl.textContent = jsonStr;
        }
        exportJsonEl.style.display = "block";
      }
      if (exportDownloadBtnEl) {
        exportDownloadBtnEl.style.display = "inline-block";
        exportDownloadBtnEl.dataset.json = jsonStr;
        exportDownloadBtnEl.dataset.filename = type + "-export-" + Math.floor(Date.now() / 1000) + ".json";
      }
    } catch (error) {
      if (exportResultEl) exportResultEl.replaceChildren(createDiagItem("Error", error.message));
      showGlobalFeedback("Export failed: " + error.message, "error");
    } finally {
      exportBtnEl.disabled = false;
      exportBtnEl.textContent = "Export";
    }
  });
}

if (exportDownloadBtnEl) {
  exportDownloadBtnEl.addEventListener("click", function () {
    var jsonStr = exportDownloadBtnEl.dataset.json;
    var filename = exportDownloadBtnEl.dataset.filename || "export.json";
    if (!jsonStr) return;
    var blob = new Blob([jsonStr], { type: "application/json" });
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
    showGlobalFeedback("Downloaded " + filename, "success");
  });
}

async function loadNotifications() {
  try {
    const data = await requestJSON("/api/notifications?limit=50", { timeoutMs: 5000 });
    renderNotificationCenter(data);
  } catch (error) {
    if (notificationCenterSummaryEl) {
      notificationCenterSummaryEl.textContent = "Notification center unavailable: " + error.message;
    }
  }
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

/* Phase 9 — Status header elements */
const statusHealthScoreEl = document.getElementById("status-health-score");
const statusAlertCountEl = document.getElementById("status-alert-count");
const statusBackendStateEl = document.getElementById("status-backend-state");
const statusNotifSummaryEl = document.getElementById("status-notif-summary");
const statusStorageWarningsEl = document.getElementById("status-storage-warnings");
const statusLastRefreshEl = document.getElementById("status-last-refresh");

/* Phase 10 — Metric Performance Panel */
function renderMetricPerformance(data) {
  var collectorPerf = data.collectorPerformance;
  var cacheStatus = data.cacheStatus;
  var summaryEl = document.getElementById("metric-performance-summary");
  var statsEl = document.getElementById("metric-performance-stats");
  var collectorsEl = document.getElementById("metric-performance-collectors");
  var cacheEl = document.getElementById("metric-performance-cache");
  if (!statsEl) { return; }

  if (!collectorPerf) {
    if (summaryEl) { summaryEl.textContent = "Collector performance data is not available."; }
    if (statsEl) { statsEl.replaceChildren(createEmptyState("No collector timing data.")); }
    if (collectorsEl) { collectorsEl.replaceChildren(); }
    if (cacheEl) { cacheEl.replaceChildren(); }
    return;
  }

  if (summaryEl) {
    var slowCount = (collectorPerf.slowCollectors || []).length;
    var failedCount = (collectorPerf.failedCollectors || []).length;
    var totalMs = collectorPerf.totalDurationMs || 0;
    var parts = [];
    parts.push("Total: " + totalMs.toFixed(1) + "ms");
    if (slowCount > 0) { parts.push(slowCount + " slow"); }
    if (failedCount > 0) { parts.push(failedCount + " failed"); }
    summaryEl.textContent = parts.join(" \u2022 ") || "All collectors ok";
  }

  // Stats row
  var statsHtml = "<div class=\"diag-grid\">";
  statsHtml += "<div class=\"diag-item\"><span class=\"diag-label\">Total duration</span><span class=\"diag-value\">" + (collectorPerf.totalDurationMs || 0).toFixed(1) + " ms</span></div>";
  statsHtml += "<div class=\"diag-item\"><span class=\"diag-label\">Collectors</span><span class=\"diag-value\">" + (collectorPerf.collectors || []).length + "</span></div>";
  statsHtml += "<div class=\"diag-item\"><span class=\"diag-label\">Slow threshold</span><span class=\"diag-value\">" + collectorPerf.slowCollectorThresholdMs + " ms</span></div>";
  statsHtml += "<div class=\"diag-item\"><span class=\"diag-label\">Generated</span><span class=\"diag-value\">" + formatTimestamp(collectorPerf.generatedAt) + "</span></div>";
  statsHtml += "</div>";
  statsEl.innerHTML = statsHtml;

  // Collector list
  if (collectorsEl) {
    var collectors = collectorPerf.collectors || [];
    if (collectors.length === 0) {
      collectorsEl.replaceChildren(createEmptyState("No collectors tracked."));
    } else {
      var collectorRows = collectors.map(function(c) {
        var statusBadge = createBadge(c.status, c.status === "failed" ? "danger" : (c.status === "slow" ? "warning" : "neutral"));
        var durationBadge = c.durationMs > (collectorPerf.slowCollectorThresholdMs || 2000)
          ? createBadge(c.durationMs.toFixed(1) + "ms", "warning")
          : createBadge(c.durationMs.toFixed(1) + "ms", "neutral");
        var errorPart = c.error ? " <span class=\"badge badge-danger\">" + truncateText(c.error, 80) + "</span>" : "";
        var cachedPart = c.cached ? " <span class=\"badge badge-neutral\">cached</span>" : "";
        return createCellRow([statusBadge, document.createTextNode(c.label || c.id), durationBadge]) + errorPart + cachedPart;
      });
      collectorsEl.innerHTML = "<h3>Collectors</h3>";
      collectorsEl.innerHTML += collectorRows.join("");
    }
  }

  // Cache status
  if (cacheEl) {
    if (!cacheStatus || Object.keys(cacheStatus).length === 0) {
      cacheEl.replaceChildren(createEmptyState("Cache status is not available."));
    } else {
      var cacheHtml = "<h3>Cache Status</h3><div class=\"diag-grid\">";
      for (var key in cacheStatus) {
        if (!cacheStatus.hasOwnProperty(key)) { continue; }
        var cs = cacheStatus[key];
        cacheHtml += "<div class=\"diag-item\">";
        cacheHtml += "<span class=\"diag-label\">" + key + "</span>";
        cacheHtml += "<span class=\"diag-value\">";
        cacheHtml += cs.cached ? "cached" : "uncached";
        if (cs.cacheAgeSeconds != null) { cacheHtml += " (" + formatAge(cs.cacheAgeSeconds) + " old)"; }
        cacheHtml += "</span></div>";
      }
      cacheHtml += "</div>";
      cacheEl.innerHTML = cacheHtml;
    }
  }
}

/* Phase 10 — Health Timeline Panel */
function renderHealthTimeline(data) {
  var metaEl = document.getElementById("health-timeline-meta");
  var recordsEl = document.getElementById("health-timeline-records");
  var summaryEl = document.getElementById("health-timeline-summary");

  if (!metaEl) { return; }

  if (!data || !data.items || !data.summary) {
    if (summaryEl) { summaryEl.textContent = "Health timeline data is not available."; }
    if (metaEl) { metaEl.replaceChildren(createEmptyState("No health timeline data received.")); }
    if (recordsEl) { recordsEl.replaceChildren(); }
    return;
  }

  var summary = data.summary;
  if (summaryEl) {
    summaryEl.textContent = "Total: " + summary.total + " records \u2022 " + summary.critical + " critical \u2022 " + summary.warning + " warning \u2022 " + summary.good + " good";
  }

  // Meta row
  var retention = data.retention || {};
  var metaHtml = "<div class=\"diag-grid\">";
  metaHtml += "<div class=\"diag-item\"><span class=\"diag-label\">Total records</span><span class=\"diag-value\">" + summary.total + "</span></div>";
  metaHtml += "<div class=\"diag-item\"><span class=\"diag-label\">Returned</span><span class=\"diag-value\">" + summary.returned + "</span></div>";
  metaHtml += "<div class=\"diag-item\"><span class=\"diag-label\">Critical</span><span class=\"diag-value badge badge-danger\">" + summary.critical + "</span></div>";
  metaHtml += "<div class=\"diag-item\"><span class=\"diag-label\">Warning</span><span class=\"diag-value badge badge-warning\">" + summary.warning + "</span></div>";
  metaHtml += "<div class=\"diag-item\"><span class=\"diag-label\">Good</span><span class=\"diag-value badge badge-neutral\">" + summary.good + "</span></div>";
  metaHtml += "<div class=\"diag-item\"><span class=\"diag-label\">Max records</span><span class=\"diag-value\">" + (retention.maxRecords || "-") + "</span></div>";
  if (retention.storagePath) { metaHtml += "<div class=\"diag-item\"><span class=\"diag-label\">Storage</span><span class=\"diag-value\">" + retention.storagePath + "</span></div>"; }
  metaHtml += "</div>";
  metaHtml += "<p class=\"helper-text\">Generated at: " + formatTimestamp(data.generatedAt) + "</p>";
  metaEl.innerHTML = metaHtml;

  // Records list
  if (recordsEl) {
    var items = data.items || [];
    if (items.length === 0) {
      recordsEl.replaceChildren(createEmptyState("No timeline records match the current filter."));
    } else {
      var recordHtml = "<h3>Recent Records</h3><ul class=\"audit-list compact-list\">";
      for (var i = items.length - 1; i >= 0; i--) {
        var rec = items[i];
        var statusClass = rec.status === "critical" ? "danger" : (rec.status === "warning" ? "warning" : "neutral");
        recordHtml += "<li class=\"audit-entry\">";
        recordHtml += "<span class=\"badge badge-" + statusClass + "\">" + (rec.score || "?") + "</span> ";
        recordHtml += "<span class=\"badge badge-" + statusClass + "\">" + truncateText(rec.status, 12) + "</span> ";
        if (rec.activeAlerts != null) { recordHtml += "<span class=\"badge badge-" + (rec.criticalAlerts > 0 ? "danger" : "neutral") + "\">" + rec.activeAlerts + " alerts</span> "; }
        if (rec.failedCollectors && rec.failedCollectors.length > 0) { recordHtml += "<span class=\"badge badge-danger\">" + rec.failedCollectors.length + " failed</span> "; }
        if (rec.slowCollectors && rec.slowCollectors.length > 0) { recordHtml += "<span class=\"badge badge-warning\">" + rec.slowCollectors.length + " slow</span> "; }
        recordHtml += "<span class=\"diag-meta-text\">" + formatTimestamp(rec.timestamp) + "</span>";
        if (rec.summary) { recordHtml += "<br/><span class=\"subtle-text\">" + truncateText(rec.summary, 120) + "</span>"; }
        recordHtml += "</li>";
      }
      recordHtml += "</ul>";
      recordsEl.innerHTML = recordHtml;
    }
  }
}

function renderStatusHeader(health, alerts, notifData, storageData) {
  if (!statusHealthScoreEl) return;
  /* Health score */
  var score = health?.score;
  var healthStatus = health?.status || "unknown";
  if (score != null) {
    statusHealthScoreEl.textContent = score + "/100";
    statusHealthScoreEl.className = "status-header-value health-" + (healthStatus === "excellent" || healthStatus === "good" ? "ok" : healthStatus === "warning" ? "warn" : "critical");
  } else {
    statusHealthScoreEl.textContent = "-";
    statusHealthScoreEl.className = "status-header-value";
  }

  /* Active critical/warning alerts */
  var activeAlerts = Array.isArray(alerts) ? alerts : [];
  var criticalCount = activeAlerts.filter(function (a) { return a.severity === "critical"; }).length;
  var warningCount = activeAlerts.filter(function (a) { return a.severity === "warning"; }).length;
  if (criticalCount > 0 || warningCount > 0) {
    statusAlertCountEl.textContent = criticalCount + " crit, " + warningCount + " warn";
    statusAlertCountEl.className = "status-header-value health-" + (criticalCount > 0 ? "critical" : "warn");
  } else {
    statusAlertCountEl.textContent = "0";
    statusAlertCountEl.className = "status-header-value health-ok";
  }

  /* Backend state */
  var isOnline = dashboardState.lastSuccessfulRefreshAt > 0;
  statusBackendStateEl.textContent = isOnline ? "Online" : "Offline";
  statusBackendStateEl.className = "status-header-value health-" + (isOnline ? "ok" : "offline");

  /* Notifications */
  var notifSummary = notifData?.summary || {};
  var failedCount = notifSummary.failed || 0;
  var suppressedCount = notifSummary.suppressed || 0;
  if (failedCount > 0 || suppressedCount > 0) {
    statusNotifSummaryEl.textContent = (failedCount > 0 ? failedCount + " fail" : "") + (failedCount > 0 && suppressedCount > 0 ? ", " : "") + (suppressedCount > 0 ? suppressedCount + " supp" : "");
    statusNotifSummaryEl.className = "status-header-value health-warn";
  } else {
    statusNotifSummaryEl.textContent = "OK";
    statusNotifSummaryEl.className = "status-header-value health-ok";
  }

  /* Storage warnings */
  var storageSummary = storageData?.summary || {};
  var storageWarn = storageSummary.warnings || 0;
  statusStorageWarningsEl.textContent = storageWarn > 0 ? storageWarn + " warn" : "OK";
  statusStorageWarningsEl.className = "status-header-value health-" + (storageWarn > 0 ? "warn" : "ok");

  /* Last refresh time */
  var lastRefresh = dashboardState.lastSuccessfulRefreshAt;
  if (lastRefresh > 0) {
    var secondsAgo = Math.floor((Date.now() - lastRefresh) / 1000);
    statusLastRefreshEl.textContent = secondsAgo < 60 ? secondsAgo + "s ago" : formatAge(secondsAgo);
  } else {
    statusLastRefreshEl.textContent = "pending";
  }
}

function renderMetrics(data) {
  dashboardState.lastMetrics = data;

  runProtected("hostname", () => {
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
  });

  runProtected("uptime", () => {
    uptimeEl.textContent = data.overview.uptimeHuman;
    loadAverageEl.textContent = `Load: ${data.overview.loadAverage.join(" / ")} • ${data.overview.cpuCount} cores`;
  });

  runProtected("cpu", () => {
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
  });

  runProtected("cpuThermal", () => {
    const cpu = data.cpu;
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
  });

  runProtected("ram", () => {
    const ram = data.memory.ram;
    ramUsageEl.textContent = formatPercent(ram.percent);
    ramAvailableEl.textContent = `Used ${formatBytes(ram.used)} • Available ${formatBytes(ram.available)}`;
  });

  runProtected("swap", () => {
    const swap = data.memory.swap;
    swapUsageEl.textContent = swap.total ? formatPercent(swap.percent) : "Disabled";
    swapDetailEl.textContent = swap.total ? `${formatBytes(swap.used)} / ${formatBytes(swap.total)}` : "No swap pressure";
  });

  runProtected("gpu", () => {
    const primaryGpu = data.gpus[0];
    if (primaryGpu) {
      gpuTempEl.textContent = `${primaryGpu.temperature}°C`;
      gpuDetailEl.textContent = `${primaryGpu.name} • %${primaryGpu.utilization} kullanım • ${primaryGpu.memoryUsedMiB}/${primaryGpu.memoryTotalMiB} MiB`;
    } else {
      gpuTempEl.textContent = "N/A";
      gpuDetailEl.textContent = "NVIDIA GPU telemetrisi algılanmadı";
    }
  });

  runProtected("network", () => {
    const busiestInterface = [...data.network].sort(
      (left, right) => (right.rxBytesPerSecond + right.txBytesPerSecond) - (left.rxBytesPerSecond + left.txBytesPerSecond),
    )[0];
    if (busiestInterface) {
      networkUsageSummaryEl.textContent = `${formatRate(busiestInterface.rxBytesPerSecond)} ↓`;
      networkDetailEl.textContent = `${busiestInterface.name} • ${formatRate(busiestInterface.txBytesPerSecond)} ↑`;
    } else {
      networkUsageSummaryEl.textContent = "Boşta";
      networkDetailEl.textContent = "Henüz aktif arayüz örneği yok.";
    }
  });

  runProtected("alerts", () => {
    alertsEl.replaceChildren(
      ...data.alerts.map((alert) => createListItem(alert, alert.startsWith("No immediate") ? "ok" : "")),
    );

    if (data.notes.length > 0) {
      notesEl.replaceChildren(...data.notes.map((note) => createListItem(note)));
    } else {
      notesEl.replaceChildren(createListItem("Canlı sensör veri toplama sağlıklı görünüyor."));
    }
  });

  runProtected("lastUpdated", () => {
    lastUpdatedEl.textContent = `Son güncelleme: ${formatTimestamp(data.meta.timestamp)}`;
  });

  runProtected("temperatures", () => {
    const temperatureRows = data.temperatures.map((sensor) =>
      createCellRow([
        sensor.category,
        sensor.label,
        sensor.chip,
        `${sensor.value.toFixed(1)}°C`,
      ]),
    );
    setRows(temperatureRowsEl, temperatureRows.length ? temperatureRows : [createCellRow(["-", "Sensör bulunamadı", "-", "-"])]);
  });

  runProtected("networkRows", () => {
    const networkRows = data.network.map((entry) =>
      createCellRow([
        entry.name,
        entry.type,
        formatRate(entry.rxBytesPerSecond),
        formatRate(entry.txBytesPerSecond),
      ]),
    );
    setRows(networkRowsEl, networkRows.length ? networkRows : [createCellRow(["-", "Veri yok", "-", "-"])]);
  });

  runProtected("pingMonitor", () => {
    renderPingMonitor(data.ping);
  });

  runProtected("diskIo", () => {
    const diskIoRows = data.diskIo.map((entry) =>
      createCellRow([
        entry.name,
        entry.model || "-",
        formatRate(entry.readBytesPerSecond),
        formatRate(entry.writeBytesPerSecond),
        formatPercent(entry.busyPercent),
      ]),
    );
    setRows(diskIoRowsEl, diskIoRows.length ? diskIoRows : [createCellRow(["-", "Örneklem yok", "-", "-", "-"])]);
  });

  runProtected("topProcesses", () => {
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
    setRows(processRowsEl, processRows.length ? processRows : [createCellRow(["-", "Veri yok", "-", "-", "-", "-", "-", "-"])]);
  });

  runProtected("processSwap", () => {
    const swapProcessRows = data.processSwap.map((process) =>
      createCellRow([
        String(process.pid),
        process.command,
        formatBytes(process.swap),
        formatBytes(process.rss),
      ]),
    );
    setRows(swapProcessRowsEl, swapProcessRows.length ? swapProcessRows : [createCellRow(["-", "Swap kullanan süreç yok", "-", "-"])]);
  });

  runProtected("fans", () => {
    const fanRows = data.fans.map((fan) => createCellRow([fan.label, fan.chip, `${fan.rpm} RPM`]));
    setRows(fanRowsEl, fanRows.length ? fanRows : [createCellRow(["-", "Fan telemetrisi yok", "-"])]);
  });

  runProtected("disks", () => {
    diskCardsEl.replaceChildren(
      ...(data.disks.length
        ? data.disks.map((disk) => {
            const health = disk.health || {};
            const healthSuffix = formatDiskHealthSuffix(health);
            return renderProgressCard({
              title: disk.mountpoint,
              subtitle: `${disk.model || disk.filesystem} • ${disk.fstype || "bilinmeyen dosya sistemi"}${healthSuffix}`,
              meta: `${formatBytes(disk.used)} kullanılan • ${formatBytes(disk.available)} boş • ${formatBytes(disk.size)} toplam`,
              percent: disk.percent,
              warn: disk.percent >= 85,
            });
          })
        : [createEmptyState("Disk metrikleri bulunamadı.")]),
    );
  });

  runProtected("power", () => {
    const power = data.power || {};
    if (power.available) {
      powerSummaryMetaEl.textContent = power.summary || "Güç mevcut";
      powerSummaryMetaEl.className = "diag-value";
      const sourceRows = (power.sources || []).map((source) => {
        const capacity = source.capacity != null ? `${source.capacity}%` : "-";
        const power = source.powerUw != null ? `${(source.powerUw / 1000000).toFixed(2)} W` : "-";
        return createCellRow([source.name, source.status, capacity, power]);
      });
      setRows(powerSourceRowsEl, sourceRows.length ? sourceRows : [createCellRow(["-", "Güç kaynağı bulunamadı", "-", "-"])]);
    } else {
      powerSummaryMetaEl.textContent = power.summary || "Güç bilgisi bulunamadı";
      powerSummaryMetaEl.className = "diag-value muted";
      setRows(powerSourceRowsEl, [createCellRow(["-", "Güç kaynağı algılanmadı", "-", "-"])]);
    }
  });

  runProtected("cpuPolicy", () => {
    const cpuPolicy = data.cpu || {};
    const cpuGovernor = cpuPolicy.governor;
    const cpuAvailableGovernors = cpuPolicy.availableGovernors || [];
    const cpuFreqRange = cpuPolicy.frequencyRange || {};
    cpuPolicyMetaEl.replaceChildren();
    if (cpuGovernor) {
      const governorLabel = document.createElement("span");
      governorLabel.className = "diag-label";
      governorLabel.textContent = "Vali (Governor):";
      const governorValue = document.createElement("span");
      governorValue.className = "diag-value";
      governorValue.textContent = cpuGovernor;
      cpuPolicyMetaEl.append(governorLabel, governorValue);
      if (cpuAvailableGovernors.length > 0) {
        cpuPolicyMetaEl.append(document.createElement("br"));
        const availableLabel = document.createElement("span");
        availableLabel.className = "diag-label";
        availableLabel.textContent = "Kullanılabilir:";
        const availableValue = document.createElement("span");
        availableValue.className = "diag-value muted";
        availableValue.textContent = cpuAvailableGovernors.join(", ");
        cpuPolicyMetaEl.append(availableLabel, availableValue);
      }
      if (cpuFreqRange.minMHz && cpuFreqRange.maxMHz) {
        cpuPolicyMetaEl.append(document.createElement("br"));
        const freqLabel = document.createElement("span");
        freqLabel.className = "diag-label";
        freqLabel.textContent = "Frekans aralığı:";
        const freqValue = document.createElement("span");
        freqValue.className = "diag-value";
        freqValue.textContent = `${cpuFreqRange.minMHz.toFixed(0)}-${cpuFreqRange.maxMHz.toFixed(0)} MHz`;
        cpuPolicyMetaEl.append(freqLabel, freqValue);
      }
    } else {
      const unavailableValue = document.createElement("span");
      unavailableValue.className = "diag-value muted";
      unavailableValue.textContent = "CPU politika bilgisi bulunamadı";
      cpuPolicyMetaEl.append(unavailableValue);
    }
  });

  runProtected("gpus", () => {
    gpuCardsEl.replaceChildren(
      ...(data.gpus.length
        ? data.gpus.map((gpu) =>
            renderProgressCard({
              title: gpu.name,
              subtitle: `${gpu.temperature}°C • %${gpu.utilization} kullanım`,
              meta: `${gpu.memoryUsedMiB}/${gpu.memoryTotalMiB} MiB VRAM kullanılan`,
              percent: gpu.memoryTotalMiB ? (gpu.memoryUsedMiB / gpu.memoryTotalMiB) * 100 : 0,
              warn: gpu.temperature >= 80,
            }),
          )
        : [createEmptyState("GPU metrikleri bulunamadı.")]),
    );
  });

  runProtected("gpuProcesses", () => {
    const gpuProcessRows = data.gpuProcesses.map((process) =>
      createCellRow([
        process.gpuName || `GPU ${process.gpuIndex ?? "?"}`,
        String(process.pid),
        process.processName,
        `${process.usedMemoryMiB} MiB`,
      ]),
    );
    setRows(gpuProcessRowsEl, gpuProcessRows.length ? gpuProcessRows : [createCellRow(["-", "-", "Süreç bazlı VRAM verisi yok", "-"])]);
  });

  runProtected("auditLog", () => {
    auditLogEl.replaceChildren(
      ...(data.auditLog.length ? data.auditLog.map(createAuditEntry) : [createListItem("Henüz denetim eylemi kaydedilmedi.", "ok")]),
    );
  });

  runProtected("otherRenders", () => {
    renderFanControl(data.fanControl);
    renderDeveloperStatus(data.developer);
    renderHeartbeats(data.developer?.heartbeats);
    renderAutomation(data.automation);
    renderPhase2Alerts(data.phase2Alerts);
    renderSettings(data.config, data.meta);
    renderHistoryRetentionSettings(data.config);
    renderActionOverview(data, dashboardState.lastHostOverview);
    setRefreshInterval(data.meta.refreshSeconds);
  });

  runProtected("a11yCaptions", () => {
    addAccessibilityCaptions();
  });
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

  // Phase 7 — Include settings control center payload
  var wv = getWidgetVisibilityFromUI();
  if (Object.keys(wv).length > 0) {
    payload.widget = payload.widget || {};
    Object.assign(payload.widget, wv);
  }

  var notifPayload = getNotificationPolicyFromUI();
  payload.notifications = notifPayload;

  var auditPayload = getAuditRotationFromUI();
  payload.audit = { rotation: auditPayload };

  var autoUiPayload = getAutomationUIPrefsFromUI();
  payload.automation = payload.automation || {};
  payload.automation.ui = autoUiPayload;

  // Dashboard card visibility from settings control center
  var ccDashCards = document.getElementById("settings-cc-dashboard-cards");
  if (ccDashCards) {
    var cards = [];
    ccDashCards.querySelectorAll('input[type="checkbox"][data-card]:checked').forEach(function (cb) {
      cards.push(cb.dataset.card);
    });
    if (cards.length > 0) {
      payload.dashboard = payload.dashboard || {};
      payload.dashboard.cards = cards;
    }
  }

  try {
    const response = await postJSON("/api/config", payload);
    settingsSaveStatusEl.textContent = response.message || "Configuration saved.";
    if (response.changed && Array.isArray(response.changed)) {
      settingsSaveStatusEl.textContent += " Changed: " + response.changed.join(", ");
    }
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
      const automationPromise = requestJSON("/api/automation?historyLimit=10", {
        timeoutMs: 5000,
        signal: controller.signal,
      }).then((data) => renderAutomationControlCenter(data)).catch(() => {});
      const notificationPromise = requestJSON("/api/notifications?limit=50", {
        timeoutMs: 5000,
        signal: controller.signal,
      }).then((data) => {
        window._lastNotificationData = data;
        renderNotificationCenter(data);
      }).catch(() => {});

      const storageStatusPromise = requestJSON("/api/storage-status", {
        timeoutMs: 5000,
        signal: controller.signal,
      }).then((data) => {
        window._lastStorageStatus = data;
        renderHistoryManagement(data);
      }).catch(() => {
        renderHistoryManagementFallback("Storage status unavailable.");
      });

      const healthTimelinePromise = requestJSON("/api/health-timeline?limit=50", {
        timeoutMs: 5000,
        signal: controller.signal,
      }).then((data) => {
        renderHealthTimeline(data);
      }).catch(() => {});

      const data = await requestJSON("/api/metrics", {
        timeoutMs: 12000,
        signal: controller.signal,
      });

      renderMetrics(data);

      /* Phase 10 — Metric performance panel */
      renderMetricPerformance(data);

      /* Phase 9 — Update status header after each refresh */
      renderStatusHeader(
        data.health,
        data.phase2Alerts,
        window._lastNotificationData || {},
        window._lastStorageStatus || {},
      );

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
        healthTimelinePromise,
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

/* Phase 7 — Settings Control Center event handlers */
(function () {
  var ccSaveBtn = document.getElementById("settings-cc-save-btn");
  var ccReloadBtn = document.getElementById("settings-cc-reload-btn");
  var ccStatusEl = document.getElementById("settings-cc-status");

  if (ccSaveBtn) {
    ccSaveBtn.addEventListener("click", async function () {
      ccSaveBtn.disabled = true;
      if (ccStatusEl) ccStatusEl.textContent = "Saving…";
      // Collect all settings from the control center
      var wv = getWidgetVisibilityFromUI();
      var notifPayload = getNotificationPolicyFromUI();
      var auditPayload = getAuditRotationFromUI();
      var autoUiPayload = getAutomationUIPrefsFromUI();

      var payload = {
        widget: Object.assign({}, wv),
        notifications: notifPayload,
        audit: { rotation: auditPayload },
        automation: { ui: autoUiPayload },
      };

      // Dashboard cards from control center
      var ccDashCards = document.getElementById("settings-cc-dashboard-cards");
      if (ccDashCards) {
        var cards = [];
        ccDashCards.querySelectorAll('input[type="checkbox"][data-card]:checked').forEach(function (cb) {
          cards.push(cb.dataset.card);
        });
        if (cards.length > 0) {
          payload.dashboard = { cards: cards };
        }
      }

      try {
        var response = await postJSON("/api/config", payload);
        if (ccStatusEl) {
          var msg = response.message || "Configuration saved.";
          if (response.changed && Array.isArray(response.changed)) {
            msg += " Changed: " + response.changed.join(", ");
          }
          ccStatusEl.textContent = msg;
        }
        showGlobalFeedback(response.message || "Settings saved.", "success");
        await loadMetrics();
      } catch (error) {
        if (ccStatusEl) ccStatusEl.textContent = "Error: " + error.message;
        showGlobalFeedback(error.message, "error");
      } finally {
        ccSaveBtn.disabled = false;
      }
    });
  }

  if (ccReloadBtn) {
    ccReloadBtn.addEventListener("click", async function () {
      ccReloadBtn.disabled = true;
      if (ccStatusEl) ccStatusEl.textContent = "Reloading…";
      try {
        await loadMetrics();
        if (ccStatusEl) ccStatusEl.textContent = "Config reloaded.";
        showGlobalFeedback("Configuration reloaded from backend.", "success");
      } catch (error) {
        if (ccStatusEl) ccStatusEl.textContent = "Error: " + error.message;
        showGlobalFeedback(error.message, "error");
      } finally {
        ccReloadBtn.disabled = false;
      }
    });
  }

  // Dashboard card batch buttons (Phase 8: sync both views)
  function syncCardTogglesFromCC() {
    var ccContainer = document.getElementById("settings-cc-dashboard-cards");
    var origContainer = document.getElementById("dashboard-card-toggles");
    if (!ccContainer || !origContainer) return;
    var cardState = {};
    ccContainer.querySelectorAll('input[type="checkbox"][data-card]').forEach(function (cb) {
      cardState[cb.dataset.card] = cb.checked;
    });
    origContainer.querySelectorAll('input[type="checkbox"][data-card]').forEach(function (cb) {
      if (cardState[cb.dataset.card] !== undefined) {
        cb.checked = cardState[cb.dataset.card];
      }
    });
    // Update visibility
    var visibleCards = new Set(Object.keys(cardState).filter(function (k) { return cardState[k]; }));
    applyCardVisibility(visibleCards);
  }

  var enableAllBtn = document.getElementById("dashboard-cards-enable-all");
  var disableAllBtn = document.getElementById("dashboard-cards-disable-all");
  var resetDefaultsBtn = document.getElementById("dashboard-cards-reset-defaults");

  if (enableAllBtn) {
    enableAllBtn.addEventListener("click", function () {
      var container = document.getElementById("settings-cc-dashboard-cards");
      if (container) {
        container.querySelectorAll('input[type="checkbox"][data-card]').forEach(function (cb) {
          cb.checked = true;
        });
        syncCardTogglesFromCC();
      }
      if (ccStatusEl) ccStatusEl.textContent = "All cards enabled. Save to persist.";
    });
  }

  if (disableAllBtn) {
    disableAllBtn.addEventListener("click", function () {
      var container = document.getElementById("settings-cc-dashboard-cards");
      if (container) {
        container.querySelectorAll('input[type="checkbox"][data-card]').forEach(function (cb) {
          cb.checked = false;
        });
        syncCardTogglesFromCC();
      }
      if (ccStatusEl) ccStatusEl.textContent = "All cards disabled. Save to persist.";
    });
  }

  if (resetDefaultsBtn) {
    resetDefaultsBtn.addEventListener("click", async function () {
      try {
        var data = await requestJSON("/api/config", { timeoutMs: 5000 });
        var defaultCards = data?.dashboard?.cards || [];
        var container = document.getElementById("settings-cc-dashboard-cards");
        if (container && defaultCards.length > 0) {
          var defaultSet = new Set(defaultCards);
          container.querySelectorAll('input[type="checkbox"][data-card]').forEach(function (cb) {
            cb.checked = defaultSet.has(cb.dataset.card);
          });
          syncCardTogglesFromCC();
          if (ccStatusEl) ccStatusEl.textContent = "Defaults loaded from backend config. Save to persist.";
        }
      } catch (error) {
        if (ccStatusEl) ccStatusEl.textContent = "Error loading defaults: " + error.message;
      }
    });
  }

  // Audit rotation mode change warning
  var auditModeEl = document.getElementById("audit-rotation-mode");
  if (auditModeEl) {
    auditModeEl.addEventListener("change", function () {
      var warnEl = document.getElementById("audit-rotation-warning");
      if (warnEl) {
        if (auditModeEl.value === "automatic") {
          warnEl.textContent = "Automatic mode will rotate the audit log without user confirmation when thresholds are reached.";
        } else {
          warnEl.textContent = "";
        }
      }
    });
  }
})();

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

async function performAuditExplorerSearch() {
  const q = auditExplorerQEl ? auditExplorerQEl.value.trim() : "";
  const typeFilter = auditExplorerTypeEl ? auditExplorerTypeEl.value.trim() : "";
  const severityFilter = auditExplorerSeverityEl ? auditExplorerSeverityEl.value.trim() : "";
  const limit = auditExplorerLimitEl ? Math.max(1, Math.min(200, Number(auditExplorerLimitEl.value) || 20)) : 20;

  const params = new URLSearchParams();
  params.set("limit", String(limit));
  if (q) params.set("q", q);
  if (typeFilter) params.set("type", typeFilter);
  if (severityFilter) params.set("severity", severityFilter);

  try {
    const data = await requestJSON(`/api/audit-log/search?${params.toString()}`, { timeoutMs: 8000 });
    renderAuditExplorer(data);
    announce(`Audit search returned ${data.summary?.returned || 0} results.`);
  } catch (error) {
    auditExplorerSummaryEl.textContent = `Search failed: ${error.message}`;
    auditExplorerResultsEl.replaceChildren(createListItem(`Search error: ${error.message}`, ""));
  }
}

let auditExplorerDebounceTimer = null;
function scheduleAuditExplorerSearch(delayMs = 500) {
  if (auditExplorerDebounceTimer) {
    window.clearTimeout(auditExplorerDebounceTimer);
  }
  auditExplorerDebounceTimer = window.setTimeout(() => {
    performAuditExplorerSearch();
  }, delayMs);
}

if (auditExplorerSearchBtnEl) {
  auditExplorerSearchBtnEl.addEventListener("click", () => {
    performAuditExplorerSearch();
  });
}

[auditExplorerQEl, auditExplorerTypeEl, auditExplorerSeverityEl].forEach((el) => {
  if (el) {
    el.addEventListener("input", () => scheduleAuditExplorerSearch(600));
  }
});
if (auditExplorerLimitEl) {
  auditExplorerLimitEl.addEventListener("change", () => scheduleAuditExplorerSearch(300));
}

/* Phase 5 — Notification test event handler */
if (notifTestBtnEl) {
  notifTestBtnEl.addEventListener("click", async () => {
    notifTestBtnEl.disabled = true;
    if (notifTestResultEl) notifTestResultEl.textContent = "Sending...";
    try {
      const title = notifTestTitleEl ? notifTestTitleEl.value.trim() || "Test notification" : "Test notification";
      const message = notifTestMessageEl ? notifTestMessageEl.value.trim() || "This is a test notification." : "This is a test notification.";
      const severity = notifTestSeverityEl ? notifTestSeverityEl.value : "info";
      const channel = notifTestChannelEl ? notifTestChannelEl.value : "dashboard";
      const result = await postJSON("/api/notifications/test", {
        title: title,
        message: message,
        severity: severity,
        channel: channel,
      });
      if (notifTestResultEl) notifTestResultEl.textContent = result.ok ? "Sent!" : "Failed: " + (result.message || "unknown error");
      if (result.ok) {
        showGlobalFeedback("Test notification sent via " + channel + ".", "success");
        await loadNotifications();
      } else {
        showGlobalFeedback(result.message || "Test notification failed.", "error");
      }
    } catch (error) {
      if (notifTestResultEl) notifTestResultEl.textContent = "Error: " + error.message;
      showGlobalFeedback(error.message, "error");
    } finally {
      notifTestBtnEl.disabled = false;
    }
  });
}

dashboardCardTogglesEl.addEventListener("change", (event) => {
  if (event.target.matches('input[type="checkbox"][data-card]')) {
    const visibleCards = new Set();
    dashboardCardTogglesEl.querySelectorAll('input[type="checkbox"][data-card]:checked').forEach((cb) => {
      visibleCards.add(cb.dataset.card);
    });
    applyCardVisibility(visibleCards);
    // Phase 8: sync to settings control center toggles
    var ccDashCards = document.getElementById("settings-cc-dashboard-cards");
    if (ccDashCards) {
      ccDashCards.querySelectorAll('input[type="checkbox"][data-card]').forEach(function (cb) {
        cb.checked = visibleCards.has(cb.dataset.card);
      });
    }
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

// Register input protection for settings form fields
registerInputProtection(refreshSecondsEl);
registerInputProtection(gpuTempWarningEl);
registerInputProtection(gpuTempCriticalEl);
registerInputProtection(cpuTempWarningEl);
registerInputProtection(memoryWarningEl);
registerInputProtection(diskWarningEl);
registerInputProtection(advancedFanRangeEl);
registerInputProtection(automationFanCurveSelfHealEl);
registerInputProtection(automationCooldownSecondsEl);

// Localize navigation buttons dynamically to preserve English test assertion tags in HTML
pageLinkEls.forEach((button) => {
  const target = button.dataset.pageTarget;
  if (target === "overview") button.textContent = "Genel Bakış";
  else if (target === "operations") button.textContent = "İşlemler";
  else if (target === "history") button.textContent = "Geçmiş";
  else if (target === "settings") button.textContent = "Ayarlar";
});

setActivePage(readPreferredPage(), { persist: false, scroll: false });
initializeCollapsibles();
updateActiveWorkspaceChip(dashboardState.activePage);
setRefreshInterval(5);
startRefreshCountdownTimer();
setOperationsState("loading", "Connecting to local telemetry…", "Preparing the first refresh cycle and optional host/diagnostics snapshots.");
updateRefreshCountdown();
void loadMetrics({ reason: "initial" });
