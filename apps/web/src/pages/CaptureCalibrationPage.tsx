import { useEffect, useMemo, useState } from "react";
import type { PointerEvent as ReactPointerEvent } from "react";

import { createCaptureFeedbackTask, createCaptureRegressionCase, exportCaptureRegressionCases, getCaptureRegressionInventory, getCaptureRegressionQualityGate, getCaptureSessionLastTick, getCaptureTick, getCardTemplateImageUrl, getCaptureConfig, getCaptureScreenshotUrl, listCaptureFeedbackTasks, listCaptureRegressionCases, listCaptureRegressionFailures, listCaptureScreenshots, listCaptureSessions, listCaptureTicks, listCardTemplates, recognizeCaptureCards, replayCaptureTickCorrection, reviewCaptureTick, runCaptureRegressionCase, runCaptureRegressionCases, runCaptureSessionTick, saveCaptureConfig, saveCardTemplate, startCaptureSession, stopCaptureSession, testCaptureRegions, updateCaptureFeedbackTaskStatus } from "../api/client";
import type { CaptureConfig, CaptureFeedbackTaskRead, CaptureRegion, CaptureRegionTestItem, CaptureRegionTestResponse, CaptureRegressionBatchRunResponse, CaptureRegressionCaseRead, CaptureRegressionCaseRunResponse, CaptureRegressionExportResponse, CaptureRegressionFailureItem, CaptureRegressionInventoryResponse, CaptureRegressionQualityGateResponse, CaptureScreenshotItem, CaptureSessionRead, CaptureSessionTickResult, CaptureTickDetailResponse, CaptureTickReplayCorrectionResponse, CaptureTickSummary, CardRecognitionRegionResult, CardRecognitionResponse, CardTemplateListResponse, CardTemplateSaveResponse } from "../api/types";
import { KbBreadcrumbs } from "../components/KbBreadcrumbs";

type DragMode = "move" | "n" | "s" | "e" | "w" | "ne" | "nw" | "se" | "sw";

type DragState = {
  regionId: string;
  mode: DragMode;
  startX: number;
  startY: number;
  startRegion: CaptureRegion;
};

type RegionPreset = {
  id: string;
  label: string;
  kind: string;
  width: number;
  height: number;
  ocr: Record<string, unknown>;
};

const minRegionSize = 10;
const regionPresets: RegionPreset[] = [
  { id: "hero_cards", label: "Hero cards", kind: "cards", width: 180, height: 80, ocr: { enabled: false } },
  { id: "board", label: "Board", kind: "cards", width: 420, height: 90, ocr: { enabled: false } },
  { id: "pot", label: "Pot", kind: "text", width: 160, height: 42, ocr: { enabled: true, preprocess: { grayscale: true, threshold: true, scale: 3 } } },
  { id: "hero_stack", label: "Hero stack", kind: "stack", width: 150, height: 42, ocr: { enabled: true, preprocess: { grayscale: true, threshold: true, scale: 3 } } },
  { id: "villain_stack", label: "Villain stack", kind: "stack", width: 150, height: 42, ocr: { enabled: true, preprocess: { grayscale: true, threshold: true, scale: 3 } } },
  { id: "action_text", label: "Action text", kind: "action", width: 280, height: 72, ocr: { enabled: true, preprocess: { grayscale: true, threshold: false, scale: 2.5 } } },
  { id: "dealer_button", label: "Dealer", kind: "unknown", width: 48, height: 48, ocr: { enabled: false } },
];

const emptyRegion: CaptureRegion = {
  id: "new_region",
  kind: "text",
  left: 0,
  top: 0,
  width: 160,
  height: 60,
  ocr: { enabled: false, preprocess: { grayscale: true, threshold: false, scale: 2 } },
};

export function CaptureCalibrationPage() {
  const [config, setConfig] = useState<CaptureConfig | null>(null);
  const [configPath, setConfigPath] = useState("");
  const [usingExample, setUsingExample] = useState(false);
  const [screenshots, setScreenshots] = useState<CaptureScreenshotItem[]>([]);
  const [selectedScreenshot, setSelectedScreenshot] = useState("");
  const [selectedRegionId, setSelectedRegionId] = useState("");
  const [imageSize, setImageSize] = useState({ width: 1, height: 1 });
  const [testResult, setTestResult] = useState<CaptureRegionTestResponse | null>(null);
  const [selectedTestItem, setSelectedTestItem] = useState<CaptureRegionTestItem | null>(null);
  const [cardResult, setCardResult] = useState<CardRecognitionResponse | null>(null);
  const [selectedCardItem, setSelectedCardItem] = useState<CardRecognitionRegionResult | null>(null);
  const [templates, setTemplates] = useState<CardTemplateListResponse | null>(null);
  const [savedTemplate, setSavedTemplate] = useState<CardTemplateSaveResponse | null>(null);
  const [captureSessions, setCaptureSessions] = useState<CaptureSessionRead[]>([]);
  const [activeSession, setActiveSession] = useState<CaptureSessionRead | null>(null);
  const [lastTick, setLastTick] = useState<CaptureSessionTickResult | null>(null);
  const [tickHistory, setTickHistory] = useState<CaptureTickSummary[]>([]);
  const [selectedTickDetail, setSelectedTickDetail] = useState<CaptureTickDetailResponse | null>(null);
  const [tickFilter, setTickFilter] = useState<"all" | "needs_review" | "recommended" | "warnings">("all");
  const [reviewNotes, setReviewNotes] = useState("");
  const [correctedText, setCorrectedText] = useState("");
  const [qualityLabel, setQualityLabel] = useState("good_capture");
  const [expectedBestAction, setExpectedBestAction] = useState("");
  const [replayResult, setReplayResult] = useState<CaptureTickReplayCorrectionResponse | null>(null);
  const [feedbackTasks, setFeedbackTasks] = useState<CaptureFeedbackTaskRead[]>([]);
  const [regressionCases, setRegressionCases] = useState<CaptureRegressionCaseRead[]>([]);
  const [regressionResult, setRegressionResult] = useState<CaptureRegressionCaseRunResponse | CaptureRegressionBatchRunResponse | null>(null);
  const [regressionInventory, setRegressionInventory] = useState<CaptureRegressionInventoryResponse | null>(null);
  const [regressionGate, setRegressionGate] = useState<CaptureRegressionQualityGateResponse | null>(null);
  const [regressionFailures, setRegressionFailures] = useState<CaptureRegressionFailureItem[]>([]);
  const [exportResult, setExportResult] = useState<CaptureRegressionExportResponse | null>(null);
  const [sessionIntervalMs, setSessionIntervalMs] = useState(3000);
  const [sessionAutoOcr, setSessionAutoOcr] = useState(true);
  const [sessionAutoCards, setSessionAutoCards] = useState(true);
  const [sessionAutoInbox, setSessionAutoInbox] = useState(false);
  const [templateType, setTemplateType] = useState<"rank" | "suit">("rank");
  const [templateKey, setTemplateKey] = useState("A");
  const [templateSegmentIndex, setTemplateSegmentIndex] = useState(0);
  const [templateRoi, setTemplateRoi] = useState({ left: 0.04, top: 0.04, width: 0.22, height: 0.22 });
  const [drag, setDrag] = useState<DragState | null>(null);
  const [isDirty, setIsDirty] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [isBusy, setIsBusy] = useState(false);

  const selectedRegion = config?.regions.find((region) => region.id === selectedRegionId) ?? config?.regions[0] ?? null;
  const screenshotUrl = selectedScreenshot ? getCaptureScreenshotUrl(selectedScreenshot) : "";
  const selectedCropUrl = selectedTestItem?.crop_path ? getCaptureScreenshotUrl(fileNameFromPath(selectedTestItem.crop_path)) : "";
  const selectedCardCropUrl = selectedCardItem?.crop_path ? getCaptureScreenshotUrl(fileNameFromPath(selectedCardItem.crop_path)) : "";
  const savedTemplateUrl = savedTemplate ? getCardTemplateImageUrl(savedTemplate.template_type, savedTemplate.template_key) : "";
  const scale = useMemo(() => {
    if (!config) return { x: 1, y: 1 };
    return {
      x: imageSize.width / Math.max(config.region.width, 1),
      y: imageSize.height / Math.max(config.region.height, 1),
    };
  }, [config, imageSize]);

  useEffect(() => {
    void loadPage();
  }, []);

  useEffect(() => {
    function handlePointerMove(event: PointerEvent) {
      if (!drag || !config) return;
      const dx = (event.clientX - drag.startX) / Math.max(scale.x, 0.01);
      const dy = (event.clientY - drag.startY) / Math.max(scale.y, 0.01);
      const next = resizeOrMoveRegion(drag.startRegion, drag.mode, dx, dy, config.region.width, config.region.height);
      updateRegion(drag.regionId, next, { dirty: true });
    }
    function handlePointerUp() {
      setDrag(null);
    }
    window.addEventListener("pointermove", handlePointerMove);
    window.addEventListener("pointerup", handlePointerUp);
    return () => {
      window.removeEventListener("pointermove", handlePointerMove);
      window.removeEventListener("pointerup", handlePointerUp);
    };
  }, [drag, config, scale.x, scale.y]);

  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if (!config || !selectedRegion) return;
      if (!["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(event.key)) return;
      if (event.target instanceof HTMLInputElement || event.target instanceof HTMLSelectElement || event.target instanceof HTMLTextAreaElement) return;
      event.preventDefault();
      const step = event.shiftKey ? 10 : 1;
      const dx = event.key === "ArrowLeft" ? -step : event.key === "ArrowRight" ? step : 0;
      const dy = event.key === "ArrowUp" ? -step : event.key === "ArrowDown" ? step : 0;
      const patch = event.altKey
        ? clampRegion({ ...selectedRegion, width: selectedRegion.width + dx, height: selectedRegion.height + dy }, config.region.width, config.region.height)
        : clampRegion({ ...selectedRegion, left: selectedRegion.left + dx, top: selectedRegion.top + dy }, config.region.width, config.region.height);
      updateRegion(selectedRegion.id, patch, { dirty: true });
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [config, selectedRegion]);

  async function loadPage() {
    setError(null);
    try {
      const [configResponse, screenshotResponse, templateResponse, sessionResponse, tickResponse, taskResponse, regressionResponse, inventoryResponse, gateResponse, failureResponse] = await Promise.all([getCaptureConfig(), listCaptureScreenshots(30), listCardTemplates(), listCaptureSessions(), listCaptureTicks({ limit: 30 }), listCaptureFeedbackTasks({ limit: 20 }), listCaptureRegressionCases({ limit: 20 }), getCaptureRegressionInventory(), getCaptureRegressionQualityGate(), listCaptureRegressionFailures(20)]);
      setConfig(configResponse.config);
      setConfigPath(configResponse.path);
      setUsingExample(configResponse.using_example);
      setScreenshots(screenshotResponse.items);
      setTemplates(templateResponse);
      setCaptureSessions(sessionResponse.sessions);
      setActiveSession(sessionResponse.sessions.find((session) => session.status === "running") ?? sessionResponse.sessions[0] ?? null);
      setLastTick(sessionResponse.sessions.find((session) => session.status === "running")?.last_tick ?? sessionResponse.sessions[0]?.last_tick ?? null);
      setTickHistory(tickResponse.items);
      setFeedbackTasks(taskResponse.items);
      setRegressionCases(regressionResponse.items);
      setRegressionInventory(inventoryResponse);
      setRegressionGate(gateResponse);
      setRegressionFailures(failureResponse.items);
      setSessionIntervalMs(configResponse.config.interval_ms ?? 3000);
      setSessionAutoInbox(Boolean(configResponse.config.auto_send));
      setSelectedRegionId(configResponse.config.regions[0]?.id ?? "");
      setSelectedScreenshot((current) => current || screenshotResponse.items[0]?.name || "");
      setIsDirty(false);
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Could not load capture calibration settings.");
    }
  }

  async function saveConfig() {
    if (!config) return;
    setIsBusy(true);
    setError(null);
    setMessage(null);
    try {
      const response = await saveCaptureConfig(config);
      setConfig(response.config);
      setConfigPath(response.path);
      setUsingExample(response.using_example);
      setIsDirty(false);
      setMessage("Profile saved.");
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Could not save profile.");
    } finally {
      setIsBusy(false);
    }
  }

  async function runRegionTest(regions: CaptureRegion[] | null = null) {
    if (!config || !selectedScreenshot) return;
    const regionsToTest = regions ?? config.regions;
    setIsBusy(true);
    setError(null);
    setMessage(null);
    try {
      const response = await testCaptureRegions({ screenshot_filename: selectedScreenshot, config, regions: regionsToTest, run_ocr: true });
      setTestResult(response);
      setSelectedTestItem(response.regions.find((item) => item.region_id === selectedRegion?.id) ?? response.regions[0] ?? null);
      setMessage(regionsToTest.length === 1 ? "Selected region checked." : "All regions checked.");
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Could not test regions.");
    } finally {
      setIsBusy(false);
    }
  }

  async function runCardRecognition() {
    if (!config || !selectedScreenshot) return;
    const cardRegions = config.regions.filter(isCardRegion);
    setIsBusy(true);
    setError(null);
    setMessage(null);
    try {
      const response = await recognizeCaptureCards({ screenshot_filename: selectedScreenshot, config, regions: cardRegions });
      setCardResult(response);
      setSelectedCardItem(response.regions.find((item) => item.region_id === selectedRegion?.id) ?? response.regions[0] ?? null);
      setMessage(response.regions.length ? "Card regions checked." : "No card regions to check.");
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Could not recognize cards.");
    } finally {
      setIsBusy(false);
    }
  }

  async function refreshTemplates() {
    setTemplates(await listCardTemplates());
  }

  async function saveTemplateFromSelection() {
    if (!config || !selectedScreenshot || !selectedRegion) return;
    setIsBusy(true);
    setError(null);
    setMessage(null);
    try {
      const response = await saveCardTemplate({
        screenshot_filename: selectedScreenshot,
        config,
        region: selectedRegion,
        segment_index: templateSegmentIndex,
        template_type: templateType,
        template_key: templateKey,
        roi: templateRoi,
      });
      setSavedTemplate(response);
      await refreshTemplates();
      setMessage(`Template saved: ${response.path}`);
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Could not save template.");
    } finally {
      setIsBusy(false);
    }
  }

  async function refreshCaptureSessions() {
    const response = await listCaptureSessions();
    setCaptureSessions(response.sessions);
    const nextActive = response.sessions.find((session) => session.session_id === activeSession?.session_id) ?? response.sessions.find((session) => session.status === "running") ?? response.sessions[0] ?? null;
    setActiveSession(nextActive);
    setLastTick(nextActive?.last_tick ?? null);
  }

  async function refreshTickHistory(nextFilter: "all" | "needs_review" | "recommended" | "warnings" = tickFilter) {
    const response = await listCaptureTicks({
      limit: 30,
      needs_review: nextFilter === "needs_review" ? true : undefined,
      decision_status: nextFilter === "recommended" ? "recommended" : undefined,
      has_warnings: nextFilter === "warnings" ? true : undefined,
    });
    setTickHistory(response.items);
  }

  async function selectTick(sourceRef: string) {
    const detail = await getCaptureTick(sourceRef);
    setSelectedTickDetail(detail);
    setLastTick(detail.tick);
    setReviewNotes(detail.review_notes ?? "");
    setCorrectedText(detail.corrected_text ?? detail.tick.text ?? "");
    setQualityLabel(detail.quality_label ?? "good_capture");
    setExpectedBestAction(detail.expected_best_action ?? "");
    setReplayResult(null);
  }

  async function startRealtimeSession() {
    if (!config) return;
    setIsBusy(true);
    setError(null);
    setMessage(null);
    try {
      const session = await startCaptureSession({
        config: { ...config, interval_ms: sessionIntervalMs, auto_send: sessionAutoInbox },
        interval_ms: sessionIntervalMs,
        auto_ocr: sessionAutoOcr,
        auto_recognize_cards: sessionAutoCards,
        auto_send_inbox: sessionAutoInbox,
      });
      setActiveSession(session);
      setLastTick(session.last_tick ?? null);
      await refreshCaptureSessions();
      setMessage("Realtime capture session started.");
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Could not start capture session.");
    } finally {
      setIsBusy(false);
    }
  }

  async function stopRealtimeSession() {
    if (!activeSession) return;
    setIsBusy(true);
    setError(null);
    setMessage(null);
    try {
      const session = await stopCaptureSession(activeSession.session_id);
      setActiveSession(session);
      setLastTick(session.last_tick ?? null);
      await refreshCaptureSessions();
      setMessage("Realtime capture session stopped.");
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Could not stop capture session.");
    } finally {
      setIsBusy(false);
    }
  }

  async function refreshLastTick() {
    if (!activeSession) return;
    try {
      const tick = await getCaptureSessionLastTick(activeSession.session_id);
      setLastTick(tick);
      await refreshCaptureSessions();
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Could not refresh capture tick.");
    }
  }

  async function runTickNow() {
    if (!activeSession) return;
    setIsBusy(true);
    setError(null);
    setMessage(null);
    try {
      const tick = await runCaptureSessionTick(activeSession.session_id);
      setLastTick(tick);
      await refreshCaptureSessions();
      await refreshTickHistory();
      setMessage(tick.decision_status === "recommended" ? "Recommendation refreshed." : "Capture tick needs review.");
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Could not run capture tick.");
    } finally {
      setIsBusy(false);
    }
  }

  async function saveTickReview(review_status: "needs_region_fix" | "needs_template_fix" | "needs_parser_fix" | "needs_solution" | "accepted" | "ignored") {
    const sourceRef = selectedTickDetail?.tick.source_ref ?? lastTick?.source_ref;
    if (!sourceRef) return;
    setIsBusy(true);
    setError(null);
    setMessage(null);
    try {
      await reviewCaptureTick(sourceRef, {
        review_status,
        notes: reviewNotes || null,
        corrected_text: correctedText || selectedTickDetail?.tick.text || lastTick?.text || null,
        corrected_cards: {},
        quality_label: qualityLabel as "good_capture" | "bad_ocr" | "bad_cards" | "parser_gap" | "missing_solution",
        expected_best_action: expectedBestAction || null,
        correction_source: "manual_review",
        actor: config?.actor ?? "local_operator",
      });
      await refreshTickHistory();
      await selectTick(sourceRef);
      setMessage("Tick review saved.");
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Could not save tick review.");
    } finally {
      setIsBusy(false);
    }
  }

  async function replayCorrection() {
    const sourceRef = selectedTickDetail?.tick.source_ref ?? lastTick?.source_ref;
    if (!sourceRef) return;
    const currentStatus = selectedTickDetail?.review_status;
    await reviewCaptureTick(sourceRef, {
      review_status: currentStatus && currentStatus !== "new" ? currentStatus as "needs_region_fix" | "needs_template_fix" | "needs_parser_fix" | "needs_solution" | "accepted" | "ignored" : "needs_parser_fix",
      notes: reviewNotes || null,
      corrected_text: correctedText || null,
      corrected_cards: {},
      quality_label: qualityLabel as "good_capture" | "bad_ocr" | "bad_cards" | "parser_gap" | "missing_solution",
      expected_best_action: expectedBestAction || null,
      correction_source: "manual_replay",
      actor: config?.actor ?? "local_operator",
    });
    const result = await replayCaptureTickCorrection(sourceRef);
    setReplayResult(result);
    await selectTick(sourceRef);
  }

  async function createFeedbackTask() {
    const sourceRef = selectedTickDetail?.tick.source_ref ?? lastTick?.source_ref;
    if (!sourceRef) return;
    await createCaptureFeedbackTask(sourceRef, {
      priority: replayResult?.diff.improvement_score ? Math.min(100, 50 + Math.round(replayResult.diff.improvement_score / 2)) : 50,
      reason: selectedTickDetail?.review_reason ?? "manual_feedback",
      actor: config?.actor ?? "local_operator",
    });
    const response = await listCaptureFeedbackTasks({ limit: 20 });
    setFeedbackTasks(response.items);
    setMessage("Feedback task created.");
  }

  async function setFeedbackTaskStatus(taskId: number, status: "done" | "ignored") {
    await updateCaptureFeedbackTaskStatus(taskId, { status, actor: config?.actor ?? "local_operator" });
    const response = await listCaptureFeedbackTasks({ limit: 20 });
    setFeedbackTasks(response.items);
  }

  async function createRegressionCase() {
    const sourceRef = selectedTickDetail?.tick.source_ref ?? lastTick?.source_ref;
    if (!sourceRef) return;
    await createCaptureRegressionCase(sourceRef, { tags: ["ui"], actor: config?.actor ?? "local_operator" });
    const response = await listCaptureRegressionCases({ limit: 20 });
    setRegressionCases(response.items);
    setMessage("Regression case created.");
  }

  async function runRegressionCase(caseId: string) {
    setRegressionResult(await runCaptureRegressionCase(caseId));
  }

  async function runAllRegressionCases() {
    setRegressionResult(await runCaptureRegressionCases({ limit: 20 }));
    await refreshRegressionDashboard();
  }

  async function refreshRegressionDashboard() {
    const [inventoryResponse, gateResponse, failureResponse, caseResponse] = await Promise.all([getCaptureRegressionInventory(), getCaptureRegressionQualityGate(), listCaptureRegressionFailures(20), listCaptureRegressionCases({ limit: 20 })]);
    setRegressionInventory(inventoryResponse);
    setRegressionGate(gateResponse);
    setRegressionFailures(failureResponse.items);
    setRegressionCases(caseResponse.items);
  }

  async function exportRegressionFixtures() {
    const result = await exportCaptureRegressionCases({
      limit: 100,
      overwrite: false,
      target_dir: "apps/api/tests/fixtures/capture_regression",
    });
    setExportResult(result);
    setMessage(`Exported ${result.exported_count}, skipped ${result.skipped_count}.`);
  }

  function updateConfig(patch: Partial<CaptureConfig>, options: { dirty?: boolean } = { dirty: true }) {
    setConfig((current) => (current ? { ...current, ...patch } : current));
    if (options.dirty) setIsDirty(true);
  }

  function updateRegion(regionId: string, patch: Partial<CaptureRegion>, options: { dirty?: boolean } = { dirty: true }) {
    setConfig((current) => {
      if (!current) return current;
      return { ...current, regions: current.regions.map((region) => (region.id === regionId ? { ...region, ...patch } : region)) };
    });
    if (patch.id && selectedRegionId === regionId) setSelectedRegionId(patch.id);
    if (options.dirty) setIsDirty(true);
  }

  function updateSelectedOcr(patch: Record<string, unknown>) {
    if (!selectedRegion) return;
    updateRegion(selectedRegion.id, { ocr: { ...(selectedRegion.ocr ?? {}), ...patch } });
  }

  function updateSelectedPreprocess(patch: Record<string, unknown>) {
    if (!selectedRegion) return;
    const currentOcr = selectedRegion.ocr ?? {};
    const preprocess = typeof currentOcr.preprocess === "object" && currentOcr.preprocess ? currentOcr.preprocess as Record<string, unknown> : {};
    updateRegion(selectedRegion.id, { ocr: { ...currentOcr, preprocess: { ...preprocess, ...patch } } });
  }

  function addRegion(region: CaptureRegion = emptyRegion) {
    if (!config) return;
    const nextId = uniqueRegionId(config.regions, region.id);
    const next = clampRegion({ ...region, id: nextId }, config.region.width, config.region.height);
    updateConfig({ regions: [...config.regions, next] });
    setSelectedRegionId(nextId);
  }

  function addPreset(preset: RegionPreset) {
    const nextLeft = config ? Math.max(0, Math.round((config.region.width - preset.width) / 2)) : 0;
    const nextTop = config ? Math.max(0, Math.round((config.region.height - preset.height) / 2)) : 0;
    addRegion({ id: preset.id, kind: preset.kind, left: nextLeft, top: nextTop, width: preset.width, height: preset.height, ocr: preset.ocr });
  }

  function duplicateSelectedRegion() {
    if (!config || !selectedRegion) return;
    addRegion({ ...selectedRegion, id: uniqueRegionId(config.regions, `${selectedRegion.id}_copy`), left: selectedRegion.left + 20, top: selectedRegion.top + 20 });
  }

  function deleteRegion(regionId: string) {
    if (!config) return;
    const regions = config.regions.filter((region) => region.id !== regionId);
    updateConfig({ regions });
    setSelectedRegionId(regions[0]?.id ?? "");
  }

  function startDrag(event: ReactPointerEvent, region: CaptureRegion, mode: DragMode) {
    event.preventDefault();
    event.stopPropagation();
    setSelectedRegionId(region.id);
    setDrag({ regionId: region.id, mode, startX: event.clientX, startY: event.clientY, startRegion: region });
  }

  return (
    <main className="app-shell audit-detail-page">
      <header className="top-bar">
        <div>
          <KbBreadcrumbs items={[{ label: "Analyzer", href: "/" }, { label: "Capture Calibration" }]} />
          <h1>Калибровка захвата стола</h1>
          <p>Настрой зоны скриншота, проверь OCR по регионам и сохрани профиль для realtime-ввода.</p>
        </div>
        <a className="secondary-button link-button" href="/kb/decision-advisor">К советнику</a>
      </header>

      {error && <section className="panel job-error"><h2>Ошибка</h2><p>{error}</p></section>}
      {message && <section className="panel audit-usable-yes"><strong>{message}</strong></section>}

      <section className={isDirty ? "panel calibration-dirty" : "panel calibration-clean"}>
        <strong>{isDirty ? "Есть несохраненные изменения" : "Профиль сохранен"}</strong>
        <span className="muted">Drag перемещает регион. Resize handles меняют размер. Стрелки двигают, Shift ускоряет, Alt меняет размер.</span>
      </section>

      <section className="panel">
        <div className="panel-header">
          <h2>Realtime capture</h2>
          <div className="context-actions">
            <button className="ghost-button" type="button" onClick={refreshCaptureSessions}>Обновить</button>
            <button className="secondary-button" type="button" disabled={isBusy || !activeSession} onClick={refreshLastTick}>Последний тик</button>
            <button className="secondary-button" type="button" disabled={isBusy || !activeSession} onClick={runTickNow}>Проверить сейчас</button>
            <button className="secondary-button" type="button" disabled={isBusy || !activeSession || activeSession.status !== "running"} onClick={stopRealtimeSession}>Стоп</button>
            <button className="primary-button" type="button" disabled={isBusy || !config} onClick={startRealtimeSession}>Старт</button>
          </div>
        </div>
        <div className="form-grid">
          <NumberField label="Интервал, мс" value={sessionIntervalMs} onChange={setSessionIntervalMs} min={1000} step={500} />
          <ToggleField label="OCR" checked={sessionAutoOcr} onChange={setSessionAutoOcr} />
          <ToggleField label="Карты" checked={sessionAutoCards} onChange={setSessionAutoCards} />
          <ToggleField label="В inbox" checked={sessionAutoInbox} onChange={setSessionAutoInbox} />
        </div>
        <div className="calibration-result-table">
          <span className="table-heading">Session</span>
          <span className="table-heading">Status</span>
          <span className="table-heading">Ticks</span>
          <span className="table-heading">Last tick</span>
          <span className="table-heading">Error</span>
          {captureSessions.map((session) => (
            <button className="calibration-result-row" key={session.session_id} type="button" onClick={() => {
              setActiveSession(session);
              setLastTick(session.last_tick ?? null);
            }}>
              <span>{session.session_id}</span>
              <span>{session.status}</span>
              <span>{session.tick_count}</span>
              <span>{session.last_tick_at ?? "-"}</span>
              <span>{session.last_error ?? "-"}</span>
            </button>
          ))}
        </div>
        {lastTick && (
          <div className="selected-crop-preview">
            <div>
              <strong>{lastTick.source_ref}</strong>
              <span>Status: {lastTick.decision_status} · parse: {lastTick.parse_result?.confidence_level ?? "-"}</span>
              <span>{lastTick.text || "-"}</span>
              <span>Best: {formatBestAction(lastTick)}</span>
              <span>Missing: {lastTick.missing_fields.join(", ") || "-"}</span>
              <span>Inbox: {lastTick.inbox_id ?? "-"} · warnings: {lastTick.warnings.join(", ") || "-"}</span>
              <span>Cards: {lastTick.card_regions.map((region) => `${region.region_id}=${region.cards.join(" ") || "-"}`).join(" · ") || "-"}</span>
            </div>
          </div>
        )}
        <div className="button-row">
          {(["all", "needs_review", "recommended", "warnings"] as const).map((filter) => (
            <button className={tickFilter === filter ? "secondary-button active-tab" : "ghost-button"} type="button" key={filter} onClick={() => {
              setTickFilter(filter);
              void refreshTickHistory(filter);
            }}>{filter}</button>
          ))}
        </div>
        <div className="calibration-result-table">
          <span className="table-heading">Tick</span>
          <span className="table-heading">Status</span>
          <span className="table-heading">Best</span>
          <span className="table-heading">Review</span>
          <span className="table-heading">Warnings</span>
          {tickHistory.map((tick) => (
            <button className="calibration-result-row" key={tick.source_ref} type="button" onClick={() => selectTick(tick.source_ref)}>
              <span>{tick.captured_at}</span>
              <span>{tick.decision_status}</span>
              <span>{tick.best_action_label ?? "-"}</span>
              <span>{tick.review_status} · {tick.review_reason}</span>
              <span>{tick.warnings_count}</span>
            </button>
          ))}
        </div>
        {(selectedTickDetail || lastTick) && (
          <div className="selected-crop-preview">
            <div>
              <strong>Review</strong>
              <span>{selectedTickDetail?.review_status ?? "new"} · {selectedTickDetail?.review_reason ?? "new"}</span>
              <textarea value={reviewNotes} onChange={(event) => setReviewNotes(event.target.value)} placeholder="Review notes" />
              <textarea value={correctedText} onChange={(event) => setCorrectedText(event.target.value)} placeholder="Corrected text" />
              <div className="form-grid">
                <label>
                  Quality
                  <select value={qualityLabel} onChange={(event) => setQualityLabel(event.target.value)}>
                    <option value="good_capture">good_capture</option>
                    <option value="bad_ocr">bad_ocr</option>
                    <option value="bad_cards">bad_cards</option>
                    <option value="parser_gap">parser_gap</option>
                    <option value="missing_solution">missing_solution</option>
                  </select>
                </label>
                <TextField label="Expected action" value={expectedBestAction} onChange={setExpectedBestAction} />
              </div>
              {replayResult && (
                <span>
                  Replay: valid {String(replayResult.diff.original_valid)} → {String(replayResult.diff.corrected_valid)} ·
                  best {replayResult.diff.original_best_action ?? "-"} → {replayResult.diff.corrected_best_action ?? "-"} ·
                  confidence {replayResult.diff.confidence_delta.toFixed(2)} ·
                  score {Math.round(replayResult.diff.improvement_score)}
                </span>
              )}
              <div className="context-actions">
                <button className="secondary-button" type="button" disabled={isBusy} onClick={replayCorrection}>Replay correction</button>
                <button className="secondary-button" type="button" disabled={isBusy} onClick={createFeedbackTask}>Create task</button>
                <button className="secondary-button" type="button" disabled={isBusy} onClick={createRegressionCase}>Create regression</button>
                <button className="ghost-button" type="button" disabled={isBusy} onClick={() => saveTickReview("accepted")}>Принять</button>
                <button className="ghost-button" type="button" disabled={isBusy} onClick={() => saveTickReview("needs_region_fix")}>Регионы</button>
                <button className="ghost-button" type="button" disabled={isBusy} onClick={() => saveTickReview("needs_template_fix")}>Шаблоны</button>
                <button className="ghost-button" type="button" disabled={isBusy} onClick={() => saveTickReview("needs_parser_fix")}>Parser</button>
                <button className="ghost-button" type="button" disabled={isBusy} onClick={() => saveTickReview("needs_solution")}>База</button>
                <button className="ghost-button" type="button" disabled={isBusy} onClick={() => saveTickReview("ignored")}>Игнор</button>
              </div>
            </div>
          </div>
        )}
        <div className="calibration-result-table">
          <span className="table-heading">Task</span>
          <span className="table-heading">Type</span>
          <span className="table-heading">Status</span>
          <span className="table-heading">Priority</span>
          <span className="table-heading">Action</span>
          {feedbackTasks.map((task) => (
            <div className="calibration-result-row" key={task.task_id}>
              <span>{task.task_id}</span>
              <span>{task.task_type}</span>
              <span>{task.status}</span>
              <span>{task.priority}</span>
              <span>
                <button className="ghost-button" type="button" onClick={() => setFeedbackTaskStatus(task.task_id, "done")}>Done</button>
                <button className="ghost-button" type="button" onClick={() => setFeedbackTaskStatus(task.task_id, "ignored")}>Ignore</button>
              </span>
            </div>
          ))}
        </div>
        <div className="panel-header">
          <h2>Regression cases</h2>
          <div className="context-actions">
            <button className="ghost-button" type="button" onClick={refreshRegressionDashboard}>Refresh gate</button>
            <button className="ghost-button" type="button" onClick={exportRegressionFixtures}>Export fixtures</button>
            <button className="secondary-button" type="button" onClick={runAllRegressionCases}>Run all</button>
          </div>
        </div>
        <div className="selected-crop-preview">
          <div>
            <strong>Quality gate: {regressionGate?.status ?? "-"}</strong>
            <span>Score: {Math.round(regressionGate?.score ?? 0)} · Cases: {regressionInventory?.total_cases ?? 0} · Pass rate: {Math.round((regressionInventory?.recent_pass_rate ?? 0) * 100)}%</span>
            <span>{regressionGate?.recommendation ?? "No gate data."}</span>
            <span>Types: {formatCounts(regressionInventory?.cases_by_type ?? {})}</span>
          </div>
        </div>
        {regressionResult && (
          <div className="selected-crop-preview">
            <div>
              <strong>Regression result</strong>
              <span>{"pass_rate" in regressionResult ? `${regressionResult.passed}/${regressionResult.total} · ${Math.round(regressionResult.pass_rate * 100)}%` : `${regressionResult.case_id} · ${regressionResult.passed ? "passed" : "failed"}`}</span>
              <span>{"failures" in regressionResult ? regressionResult.failures.join(", ") || "-" : regressionResult.results.flatMap((result) => result.failures).join(", ") || "-"}</span>
            </div>
          </div>
        )}
        {exportResult && (
          <div className="selected-crop-preview">
            <div>
              <strong>Export fixtures</strong>
              <span>Exported {exportResult.exported_count} · skipped {exportResult.skipped_count}</span>
              <span>{exportResult.files.join(", ") || exportResult.warnings.join(", ") || "-"}</span>
            </div>
          </div>
        )}
        <div className="calibration-result-table">
          <span className="table-heading">Case</span>
          <span className="table-heading">Type</span>
          <span className="table-heading">Quality</span>
          <span className="table-heading">Expected</span>
          <span className="table-heading">Run</span>
          {regressionCases.map((item) => (
            <div className="calibration-result-row" key={item.case_id}>
              <span>{item.case_id}</span>
              <span>{item.case_type}</span>
              <span>{item.quality_label ?? "-"}</span>
              <span>{item.expected_best_action ?? String(item.expected_valid)}</span>
              <span><button className="ghost-button" type="button" onClick={() => runRegressionCase(item.case_id)}>Run</button></span>
            </div>
          ))}
        </div>
        {regressionFailures.length > 0 && (
          <div className="calibration-result-table">
            <span className="table-heading">Failed</span>
            <span className="table-heading">Type</span>
            <span className="table-heading">Failures</span>
            <span className="table-heading">Fix</span>
            <span className="table-heading">Run</span>
            {regressionFailures.map((item) => (
              <div className="calibration-result-row" key={item.case_id}>
                <span>{item.case_id}</span>
                <span>{item.case_type}</span>
                <span>{item.failures.join(", ") || "-"}</span>
                <span>{item.suggested_fix}</span>
                <span><button className="ghost-button" type="button" onClick={() => runRegressionCase(item.case_id)}>Run</button></span>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="calibration-grid">
        <div className="input-stack">
          <section className="panel">
            <div className="panel-header">
              <h2>Скриншот</h2>
              <div className="context-actions">
                <button className="ghost-button" type="button" onClick={loadPage}>Обновить</button>
                <button className="secondary-button" type="button" disabled={isBusy || !selectedScreenshot || !selectedRegion} onClick={() => selectedRegion && runRegionTest([selectedRegion])}>Проверить выбранный</button>
                <button className="secondary-button" type="button" disabled={isBusy || !selectedScreenshot || !config} onClick={() => runRegionTest()}>Проверить все</button>
                <button className="primary-button" type="button" disabled={isBusy || !config} onClick={saveConfig}>Сохранить</button>
              </div>
            </div>
            <div className="button-row">
              <button className="secondary-button" type="button" disabled={isBusy || !selectedScreenshot || !config} onClick={runCardRecognition}>Check cards</button>
            </div>
            <div className="form-grid">
              <label>
                Файл
                <select value={selectedScreenshot} onChange={(event) => setSelectedScreenshot(event.target.value)}>
                  <option value="">Нет скриншотов</option>
                  {screenshots.map((item) => <option value={item.name} key={item.name}>{item.name}</option>)}
                </select>
              </label>
              <TextField label="Профиль" value={config?.region_profile ?? ""} onChange={(regionProfile) => updateConfig({ region_profile: regionProfile })} />
              <TextField label="Config path" value={usingExample ? `${configPath} (example)` : configPath} readOnly />
            </div>
            <div className="preset-button-row">
              {regionPresets.map((preset) => (
                <button className="ghost-button" type="button" disabled={!config} key={preset.id} onClick={() => addPreset(preset)}>{preset.label}</button>
              ))}
            </div>
            <div className="calibration-stage">
              {screenshotUrl ? (
                <div className="calibration-image-wrap">
                  <img src={screenshotUrl} alt="table screenshot" onLoad={(event) => setImageSize({ width: event.currentTarget.clientWidth, height: event.currentTarget.clientHeight })} />
                  {config?.regions.map((region) => (
                    <button
                      className={region.id === selectedRegion?.id ? "region-box selected-region-box" : "region-box"}
                      key={region.id}
                      style={{
                        left: `${region.left * scale.x}px`,
                        top: `${region.top * scale.y}px`,
                        width: `${region.width * scale.x}px`,
                        height: `${region.height * scale.y}px`,
                      }}
                      type="button"
                      title={`${region.id} / ${region.kind}`}
                      onClick={() => setSelectedRegionId(region.id)}
                      onPointerDown={(event) => startDrag(event, region, "move")}
                    >
                      <span>{region.id}</span>
                      {region.id === selectedRegion?.id && resizeHandles.map((handle) => (
                        <span className={`resize-handle resize-${handle}`} key={handle} onPointerDown={(event) => startDrag(event, region, handle)} />
                      ))}
                    </button>
                  ))}
                </div>
              ) : (
                <div className="calibration-empty">Сначала сделай скриншот через capture bridge, затем обнови список.</div>
              )}
            </div>
          </section>

          <section className="panel">
            <div className="panel-header">
              <h2>OCR preview</h2>
              <span className="muted">{testResult ? `${testResult.regions.length} regions` : "нет результата"}</span>
            </div>
            {selectedTestItem && (
              <div className="selected-crop-preview">
                {selectedCropUrl && <img src={selectedCropUrl} alt={`${selectedTestItem.region_id} crop`} />}
                <div>
                  <strong>{selectedTestItem.region_id}</strong>
                  <span>{selectedTestItem.text || "-"}</span>
                  <span>{Math.round(selectedTestItem.confidence)}% · {selectedTestItem.warnings.join(", ") || "без предупреждений"}</span>
                </div>
              </div>
            )}
            <div className="calibration-result-table">
              <span className="table-heading">Регион</span>
              <span className="table-heading">Тип</span>
              <span className="table-heading">Текст</span>
              <span className="table-heading">Confidence</span>
              <span className="table-heading">Warnings</span>
              {testResult?.regions.map((item) => (
                <button className="calibration-result-row" key={item.region_id} type="button" onClick={() => setSelectedTestItem(item)}>
                  <span>{item.region_id}</span>
                  <span>{item.region_kind}</span>
                  <span>{item.text || "-"}</span>
                  <span>{Math.round(item.confidence)}%</span>
                  <span>{item.warnings.join(", ") || "-"}</span>
                </button>
              ))}
            </div>
          </section>

          <section className="panel">
            <div className="panel-header">
              <h2>Card preview</h2>
              <span className="muted">{cardResult ? `${cardResult.regions.length} regions` : "no result"}</span>
            </div>
            {selectedCardItem && (
              <div className="selected-crop-preview">
                {selectedCardCropUrl && <img src={selectedCardCropUrl} alt={`${selectedCardItem.region_id} card crop`} />}
                <div>
                  <strong>{selectedCardItem.region_id}</strong>
                  <span>{selectedCardItem.cards.join(" ") || "-"}</span>
                  <span>{formatCardDebug(selectedCardItem.debug)}</span>
                  <span>{Math.round(selectedCardItem.confidence * 100)}% · {selectedCardItem.method} · {selectedCardItem.warnings.join(", ") || "no warnings"}</span>
                </div>
              </div>
            )}
            <div className="card-result-table">
              <span className="table-heading">Region</span>
              <span className="table-heading">Cards</span>
              <span className="table-heading">Confidence</span>
              <span className="table-heading">Method</span>
              <span className="table-heading">Warnings</span>
              {cardResult?.regions.map((item) => (
                <button className="calibration-result-row" key={item.region_id} type="button" onClick={() => setSelectedCardItem(item)}>
                  <span>{item.region_id}</span>
                  <span>{item.cards.join(" ") || "-"}</span>
                  <span>{Math.round(item.confidence * 100)}%</span>
                  <span>{item.method}</span>
                  <span>{item.warnings.join(", ") || "-"}</span>
                </button>
              ))}
            </div>
          </section>
        </div>

        <div className="result-stack">
          <section className="panel">
            <div className="panel-header">
              <h2>Регионы</h2>
              <div className="context-actions">
                <button className="secondary-button" type="button" disabled={!config} onClick={() => addRegion()}>Добавить</button>
                <button className="ghost-button" type="button" disabled={!selectedRegion} onClick={duplicateSelectedRegion}>Дублировать</button>
              </div>
            </div>
            <div className="region-list">
              {config?.regions.map((region) => (
                <button className={region.id === selectedRegion?.id ? "region-list-item active-tab" : "region-list-item"} key={region.id} type="button" onClick={() => setSelectedRegionId(region.id)}>
                  <strong>{region.id}</strong>
                  <span>{region.kind} · {region.left},{region.top} · {region.width}x{region.height}</span>
                </button>
              ))}
            </div>
          </section>

          {selectedRegion && (
            <section className="panel">
              <div className="panel-header">
                <h2>Редактор региона</h2>
                <button className="ghost-button danger-button" type="button" onClick={() => deleteRegion(selectedRegion.id)}>Удалить</button>
              </div>
              <div className="form-grid">
                <TextField label="ID" value={selectedRegion.id} onChange={(id) => updateRegion(selectedRegion.id, { id })} />
                <label>
                  Тип
                  <select value={selectedRegion.kind} onChange={(event) => updateRegion(selectedRegion.id, { kind: event.target.value })}>
                    <option value="text">text</option>
                    <option value="cards">cards</option>
                    <option value="stack">stack</option>
                    <option value="action">action</option>
                    <option value="unknown">unknown</option>
                  </select>
                </label>
                <ToggleField label="OCR" checked={Boolean(selectedRegion.ocr?.enabled)} onChange={(enabled) => updateSelectedOcr({ enabled })} />
                <NumberField label="Left" value={selectedRegion.left} onChange={(left) => updateRegion(selectedRegion.id, clampRegion({ ...selectedRegion, left }, config?.region.width ?? 1, config?.region.height ?? 1))} />
                <NumberField label="Top" value={selectedRegion.top} onChange={(top) => updateRegion(selectedRegion.id, clampRegion({ ...selectedRegion, top }, config?.region.width ?? 1, config?.region.height ?? 1))} />
                <NumberField label="Width" value={selectedRegion.width} onChange={(width) => updateRegion(selectedRegion.id, clampRegion({ ...selectedRegion, width }, config?.region.width ?? 1, config?.region.height ?? 1))} min={1} />
                <NumberField label="Height" value={selectedRegion.height} onChange={(height) => updateRegion(selectedRegion.id, clampRegion({ ...selectedRegion, height }, config?.region.width ?? 1, config?.region.height ?? 1))} min={1} />
                <ToggleField label="Grayscale" checked={Boolean(getPreprocess(selectedRegion).grayscale ?? true)} onChange={(grayscale) => updateSelectedPreprocess({ grayscale })} />
                <ToggleField label="Threshold" checked={Boolean(getPreprocess(selectedRegion).threshold)} onChange={(threshold) => updateSelectedPreprocess({ threshold })} />
                <NumberField label="Scale" value={Number(getPreprocess(selectedRegion).scale ?? 2)} onChange={(scaleValue) => updateSelectedPreprocess({ scale: scaleValue })} min={0.25} step={0.25} />
              </div>
              {isCardRegion(selectedRegion) && (
                <label className="full-width-label">
                  Card hint
                  <input value={(selectedRegion.card_hint ?? []).join(" ")} onChange={(event) => updateRegion(selectedRegion.id, { card_hint: parseCardHint(event.target.value) })} placeholder="Ah Kh or As 7d 2c" />
                </label>
              )}
              {isCardRegion(selectedRegion) && (
                <div className="form-grid">
                  <NumberField label="Expected cards" value={Number(selectedRegion.expected_card_count ?? defaultExpectedCards(selectedRegion))} onChange={(expected_card_count) => updateRegion(selectedRegion.id, { expected_card_count })} min={1} />
                  <NumberField label="Template threshold" value={Number(selectedRegion.template_threshold ?? 0.72)} onChange={(template_threshold) => updateRegion(selectedRegion.id, { template_threshold })} min={0} step={0.01} />
                  <JsonField label="Rank ROI JSON" value={selectedRegion.rank_roi ?? { left: 0.04, top: 0.04, width: 0.22, height: 0.22 }} onChange={(rank_roi) => updateRegion(selectedRegion.id, { rank_roi })} />
                  <JsonField label="Suit ROI JSON" value={selectedRegion.suit_roi ?? { left: 0.04, top: 0.25, width: 0.18, height: 0.18 }} onChange={(suit_roi) => updateRegion(selectedRegion.id, { suit_roi })} />
                </div>
              )}
            </section>
          )}

          {selectedRegion && isCardRegion(selectedRegion) && (
            <section className="panel">
              <div className="panel-header">
                <h2>Template Builder</h2>
                <div className="context-actions">
                  <button className="ghost-button" type="button" onClick={refreshTemplates}>Refresh templates</button>
                  <button className="secondary-button" type="button" disabled={isBusy || !selectedScreenshot} onClick={saveTemplateFromSelection}>Save template</button>
                </div>
              </div>
              <div className="form-grid">
                <NumberField label="Segment index" value={templateSegmentIndex} onChange={setTemplateSegmentIndex} min={0} />
                <label>
                  Type
                  <select value={templateType} onChange={(event) => {
                    const next = event.target.value as "rank" | "suit";
                    setTemplateType(next);
                    setTemplateKey(next === "rank" ? "A" : "h");
                    setTemplateRoi(next === "rank" ? { left: 0.04, top: 0.04, width: 0.22, height: 0.22 } : { left: 0.04, top: 0.25, width: 0.18, height: 0.18 });
                  }}>
                    <option value="rank">rank</option>
                    <option value="suit">suit</option>
                  </select>
                </label>
                <label>
                  Key
                  <select value={templateKey} onChange={(event) => setTemplateKey(event.target.value)}>
                    {(templateType === "rank" ? ["A", "K", "Q", "J", "T", "9", "8", "7", "6", "5", "4", "3", "2"] : ["h", "d", "c", "s"]).map((key) => <option value={key} key={key}>{key}</option>)}
                  </select>
                </label>
                <JsonField label="Template ROI JSON" value={templateRoi} onChange={(roi) => setTemplateRoi(normalizeRoi(roi, templateRoi))} />
              </div>
              {savedTemplate && (
                <div className="selected-crop-preview">
                  <img src={savedTemplateUrl} alt={`${savedTemplate.template_type} ${savedTemplate.template_key}`} />
                  <div>
                    <strong>{savedTemplate.template_type} {savedTemplate.template_key}</strong>
                    <span>{savedTemplate.path}</span>
                    <span>{savedTemplate.width}x{savedTemplate.height} · segment {savedTemplate.segment_index}</span>
                  </div>
                </div>
              )}
              <div className="template-status-grid">
                <TemplateFamily title="Ranks" keys={["A", "K", "Q", "J", "T", "9", "8", "7", "6", "5", "4", "3", "2"]} existing={new Set((templates?.ranks ?? []).map((item) => item.key))} />
                <TemplateFamily title="Suits" keys={["h", "d", "c", "s"]} existing={new Set((templates?.suits ?? []).map((item) => item.key))} />
              </div>
              <button className="secondary-button" type="button" disabled={isBusy || !config || !selectedScreenshot} onClick={runCardRecognition}>Check cards again</button>
            </section>
          )}
        </div>
      </section>
    </main>
  );
}

const resizeHandles: DragMode[] = ["n", "s", "e", "w", "ne", "nw", "se", "sw"];

function resizeOrMoveRegion(region: CaptureRegion, mode: DragMode, dx: number, dy: number, maxWidth: number, maxHeight: number): CaptureRegion {
  let next = { ...region };
  if (mode === "move") {
    next.left = Math.round(region.left + dx);
    next.top = Math.round(region.top + dy);
    return clampRegion(next, maxWidth, maxHeight);
  }
  if (mode.includes("e")) next.width = Math.round(region.width + dx);
  if (mode.includes("s")) next.height = Math.round(region.height + dy);
  if (mode.includes("w")) {
    next.left = Math.round(region.left + dx);
    next.width = Math.round(region.width - dx);
  }
  if (mode.includes("n")) {
    next.top = Math.round(region.top + dy);
    next.height = Math.round(region.height - dy);
  }
  return clampRegion(next, maxWidth, maxHeight);
}

function clampRegion(region: CaptureRegion, maxWidth: number, maxHeight: number): CaptureRegion {
  const width = Math.min(Math.max(Math.round(region.width), minRegionSize), Math.max(minRegionSize, maxWidth));
  const height = Math.min(Math.max(Math.round(region.height), minRegionSize), Math.max(minRegionSize, maxHeight));
  const left = Math.min(Math.max(Math.round(region.left), 0), Math.max(0, maxWidth - width));
  const top = Math.min(Math.max(Math.round(region.top), 0), Math.max(0, maxHeight - height));
  return { ...region, left, top, width, height };
}

function uniqueRegionId(regions: CaptureRegion[], base: string): string {
  const existing = new Set(regions.map((region) => region.id));
  if (!existing.has(base)) return base;
  let index = 2;
  while (existing.has(`${base}_${index}`)) index += 1;
  return `${base}_${index}`;
}

function getPreprocess(region: CaptureRegion): Record<string, unknown> {
  const ocr = region.ocr ?? {};
  return typeof ocr.preprocess === "object" && ocr.preprocess ? ocr.preprocess as Record<string, unknown> : {};
}

function fileNameFromPath(path: string): string {
  return path.split(/[\\/]/).pop() ?? path;
}

function isCardRegion(region: CaptureRegion): boolean {
  const id = region.id.toLowerCase();
  return region.kind.toLowerCase() === "cards" || id === "hero_cards" || id === "board";
}

function parseCardHint(value: string): string[] {
  return value.split(/[,\s]+/).map((card) => card.trim()).filter(Boolean);
}

function defaultExpectedCards(region: CaptureRegion): number {
  if (region.id.toLowerCase() === "hero_cards") return 2;
  if (region.id.toLowerCase() === "board") return 5;
  return 1;
}

function formatCardDebug(debug: Record<string, unknown>): string {
  const templates = debug.templates_loaded as { ranks?: string[]; suits?: string[] } | undefined;
  const threshold = typeof debug.threshold === "number" ? debug.threshold : "-";
  const fallback = debug.fallback_used ? "fallback" : "no fallback";
  const rankCount = Array.isArray(templates?.ranks) ? templates.ranks.length : 0;
  const suitCount = Array.isArray(templates?.suits) ? templates.suits.length : 0;
  return `templates ${rankCount}/${suitCount} · threshold ${threshold} · ${fallback}`;
}

function formatBestAction(tick: CaptureSessionTickResult): string {
  const action = tick.advisor_response?.best_action;
  if (!action) return "-";
  const amount = action.amount ? ` ${action.amount}` : "";
  return `${action.label || action.action_type}${amount} · EV ${action.ev_bb.toFixed(2)}bb · ${Math.round(action.profitability_percent)}%`;
}

function formatCounts(counts: Record<string, number>): string {
  const items = Object.entries(counts);
  return items.length ? items.map(([key, value]) => `${key}:${value}`).join(" · ") : "-";
}

function normalizeRoi(value: Record<string, number>, fallback: { left: number; top: number; width: number; height: number }) {
  return {
    left: Number(value.left ?? fallback.left),
    top: Number(value.top ?? fallback.top),
    width: Number(value.width ?? fallback.width),
    height: Number(value.height ?? fallback.height),
  };
}

function TextField({ label, value, onChange, readOnly = false }: { label: string; value: string; onChange?: (value: string) => void; readOnly?: boolean }) {
  return <label>{label}<input readOnly={readOnly} value={value} onChange={(event) => onChange?.(event.target.value)} /></label>;
}

function NumberField({ label, value, onChange, min = 0, step = 1 }: { label: string; value: number; onChange: (value: number) => void; min?: number; step?: number }) {
  return <label>{label}<input min={min} step={step} type="number" value={value} onChange={(event) => onChange(Number(event.target.value))} /></label>;
}

function ToggleField({ label, checked, onChange }: { label: string; checked: boolean; onChange: (value: boolean) => void }) {
  return <label className="toggle-inline">{label}<input type="checkbox" checked={checked} onChange={(event) => onChange(event.target.checked)} /></label>;
}

function JsonField({ label, value, onChange }: { label: string; value: Record<string, number>; onChange: (value: Record<string, number>) => void }) {
  const [text, setText] = useState(() => JSON.stringify(value));
  useEffect(() => {
    setText(JSON.stringify(value));
  }, [value]);
  return (
    <label>
      {label}
      <textarea value={text} onChange={(event) => {
        const next = event.target.value;
        setText(next);
        try {
          const parsed = JSON.parse(next);
          if (parsed && typeof parsed === "object") onChange(parsed);
        } catch {
          // Keep local text while JSON is invalid.
        }
      }} />
    </label>
  );
}

function TemplateFamily({ title, keys, existing }: { title: string; keys: string[]; existing: Set<string> }) {
  return (
    <div className="template-family">
      <strong>{title}</strong>
      <div>
        {keys.map((key) => <span className={existing.has(key) ? "template-present" : "template-missing"} key={key}>{key} {existing.has(key) ? "ok" : "-"}</span>)}
      </div>
    </div>
  );
}
