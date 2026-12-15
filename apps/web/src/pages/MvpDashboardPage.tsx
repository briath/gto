import { useEffect, useRef, useState } from "react";
import type { ReactNode } from "react";

import { acknowledgeMvpWorkerAlert, assignMvpWorkerAlert, buildMvpAlertNotifications, cancelMvpRunJob, createMvpMissingBatch, createMvpRunJob, deliverMvpAlertNotification, deliverMvpAlertNotifications, executeMvpRunJob, getMvpBatchStatus, getMvpCoverage, getMvpGate, getMvpNotificationChannelConfig, getMvpNotificationScheduler, getMvpReadiness, getMvpRecommendedConfig, getMvpWorkerAlerts, listMvpAlertNotifications, listMvpRunEvents, listMvpRunJobEvents, listMvpRunJobs, listMvpWorkerAlertEvents, listMvpWorkerAlertHistory, listMvpWorkers, markMvpAlertNotificationSent, markMvpAlertNotificationSkipped, recoverStuckMvpRunJobs, resolveMvpWorkerAlert, retryMvpAlertNotifications, runMvpBatchChunk, runMvpBatchUntilLimit, runMvpNotificationSchedulerOnce, snoozeMvpWorkerAlert, solveNextMvpBatch, stopMvpNotificationScheduler, unassignMvpWorkerAlert, unsnoozeMvpWorkerAlert, updateMvpNotificationChannelConfig } from "../api/client";
import type {
  MvpBatchRunChunkResponse,
  MvpBatchStatusResponse,
  MvpAlertNotificationBuildResponse,
  MvpAlertNotificationListResponse,
  MvpAlertNotificationRead,
  MvpNotificationSchedulerStateRead,
  MvpNotificationDeliveryResponse,
  MvpNotificationRetryResponse,
  MvpNotificationChannelConfigRead,
  MvpCoverageCell,
  MvpCoverageResponse,
  MvpGateResponse,
  MvpMissingCoverageBatchResponse,
  MvpReadinessResponse,
  MvpRecommendedConfigResponse,
  MvpRunEventRead,
  MvpRunEventListResponse,
  MvpRunJobListResponse,
  MvpRunRecoveryResponse,
  MvpRunJobStatusResponse,
  MvpRunUntilLimitResponse,
  MvpSolveNextResponse,
  MvpWorkerAlertEventRead,
  MvpWorkerAlertEventListResponse,
  MvpWorkerAlertResponse,
  MvpWorkerStatusListResponse,
} from "../api/types";
import { KbBreadcrumbs } from "../components/KbBreadcrumbs";

type BatchForm = {
  configId: string;
  maxCells: number;
  boardsPerCell: number;
  handsPerCell: number;
  skipExisting: boolean;
};

type RunnerForm = {
  batchId: string;
  maxItems: number;
  retryFailed: boolean;
  stopOnError: boolean;
  maxChunks: number;
  stopWhenQueueEmpty: boolean;
};

type NotificationChannel = "dashboard" | "log" | "telegram";

const initialBatchForm: BatchForm = {
  configId: "",
  maxCells: 6,
  boardsPerCell: 2,
  handsPerCell: 2,
  skipExisting: true,
};

const initialRunnerForm: RunnerForm = {
  batchId: "",
  maxItems: 3,
  retryFailed: false,
  stopOnError: false,
  maxChunks: 3,
  stopWhenQueueEmpty: true,
};

const eventFilters = ["all", "claimed", "started", "progress", "done", "failed", "cancel_requested", "cancelled", "recovered"];
const ALERT_OPERATOR = "dashboard";

export function MvpDashboardPage() {
  const [gate, setGate] = useState<MvpGateResponse | null>(null);
  const [coverage, setCoverage] = useState<MvpCoverageResponse | null>(null);
  const [readiness, setReadiness] = useState<MvpReadinessResponse | null>(null);
  const [recommendedConfig, setRecommendedConfig] = useState<MvpRecommendedConfigResponse | null>(null);
  const [batchForm, setBatchForm] = useState<BatchForm>(initialBatchForm);
  const [runnerForm, setRunnerForm] = useState<RunnerForm>(initialRunnerForm);
  const [batchResult, setBatchResult] = useState<MvpMissingCoverageBatchResponse | null>(null);
  const [batchStatus, setBatchStatus] = useState<MvpBatchStatusResponse | null>(null);
  const [chunkResult, setChunkResult] = useState<MvpBatchRunChunkResponse | null>(null);
  const [solveNextResult, setSolveNextResult] = useState<MvpSolveNextResponse | null>(null);
  const [runUntilResult, setRunUntilResult] = useState<MvpRunUntilLimitResponse | null>(null);
  const [runJobs, setRunJobs] = useState<MvpRunJobListResponse | null>(null);
  const [runEvents, setRunEvents] = useState<MvpRunEventListResponse | null>(null);
  const [selectedRunId, setSelectedRunId] = useState<number | null>(null);
  const [selectedRunEvents, setSelectedRunEvents] = useState<MvpRunEventListResponse | null>(null);
  const [eventFilter, setEventFilter] = useState("all");
  const [autoRefreshEnabled, setAutoRefreshEnabled] = useState(true);
  const [autoRefreshSeconds, setAutoRefreshSeconds] = useState(5);
  const [lastAutoRefreshAt, setLastAutoRefreshAt] = useState<string | null>(null);
  const [includeSnoozedAlerts, setIncludeSnoozedAlerts] = useState(false);
  const [alertOwnerFilter, setAlertOwnerFilter] = useState<"all" | "unassigned" | "mine">("all");
  const [runJobResult, setRunJobResult] = useState<MvpRunJobStatusResponse | null>(null);
  const [runRecoveryResult, setRunRecoveryResult] = useState<MvpRunRecoveryResponse | null>(null);
  const [workers, setWorkers] = useState<MvpWorkerStatusListResponse | null>(null);
  const [workerAlerts, setWorkerAlerts] = useState<MvpWorkerAlertResponse | null>(null);
  const [workerAlertEvents, setWorkerAlertEvents] = useState<MvpWorkerAlertEventListResponse | null>(null);
  const [selectedAlertId, setSelectedAlertId] = useState<string | null>(null);
  const [selectedAlertEvents, setSelectedAlertEvents] = useState<MvpWorkerAlertEventListResponse | null>(null);
  const [alertNotifications, setAlertNotifications] = useState<MvpAlertNotificationListResponse | null>(null);
  const [notificationBuildResult, setNotificationBuildResult] = useState<MvpAlertNotificationBuildResponse | null>(null);
  const [notificationScheduler, setNotificationScheduler] = useState<MvpNotificationSchedulerStateRead | null>(null);
  const [notificationDeliveryResult, setNotificationDeliveryResult] = useState<MvpNotificationDeliveryResponse | null>(null);
  const [notificationRetryResult, setNotificationRetryResult] = useState<MvpNotificationRetryResponse | null>(null);
  const [notificationChannelConfig, setNotificationChannelConfig] = useState<MvpNotificationChannelConfigRead | null>(null);
  const [notificationChannel, setNotificationChannel] = useState<NotificationChannel>("dashboard");
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isBatchBusy, setIsBatchBusy] = useState(false);
  const [isRunnerBusy, setIsRunnerBusy] = useState(false);
  const [isSolveNextBusy, setIsSolveNextBusy] = useState(false);
  const [isRunJobBusy, setIsRunJobBusy] = useState(false);
  const [isEventsBusy, setIsEventsBusy] = useState(false);
  const [isAutoRefreshing, setIsAutoRefreshing] = useState(false);
  const autoRefreshInFlight = useRef(false);
  const selectedRunIdRef = useRef<number | null>(null);
  const notificationRecipient = notificationChannel === "telegram" ? "telegram" : ALERT_OPERATOR;
  const isWorkerSurfaceActive = Boolean(
    selectedRunId ||
    (workers?.queued_run_jobs_count ?? 0) > 0 ||
    workers?.workers.some((worker) => worker.status === "running") ||
    runJobs?.runs.some((job) => job.status === "running" || job.status === "queued") ||
    (workerAlerts?.critical_count ?? 0) > 0 ||
    (workerAlerts?.warning_count ?? 0) > 0,
  );

  async function loadDashboard() {
    setIsLoading(true);
    setError(null);
    try {
      const [gateResponse, coverageResponse, readinessResponse, recommendedConfigResponse, runJobsResponse, workersResponse, runEventsResponse, workerAlertsResponse, workerAlertEventsResponse, alertNotificationsResponse, notificationSchedulerResponse, channelConfigResponse] = await Promise.all([
        getMvpGate(),
        getMvpCoverage(),
        getMvpReadiness(),
        getMvpRecommendedConfig(),
        listMvpRunJobs(10),
        listMvpWorkers(10),
        listMvpRunEvents(10),
        getMvpWorkerAlerts({ limit: 20, includeSnoozed: includeSnoozedAlerts, assignedTo: alertOwnerFilter === "mine" ? ALERT_OPERATOR : undefined, onlyUnassigned: alertOwnerFilter === "unassigned" }),
        listMvpWorkerAlertEvents({ limit: 10 }),
        listMvpAlertNotifications({ limit: 10 }),
        getMvpNotificationScheduler(),
        getMvpNotificationChannelConfig(notificationChannel, notificationRecipient),
      ]);
      setGate(gateResponse);
      setCoverage(coverageResponse);
      setReadiness(readinessResponse);
      setRecommendedConfig(recommendedConfigResponse);
      setRunJobs(runJobsResponse);
      setWorkers(workersResponse);
      setRunEvents(runEventsResponse);
      setWorkerAlerts(workerAlertsResponse);
      setWorkerAlertEvents(workerAlertEventsResponse);
      setAlertNotifications(alertNotificationsResponse);
      setNotificationScheduler(notificationSchedulerResponse);
      setNotificationChannelConfig(channelConfigResponse);
      setBatchForm((current) => (
        current.configId || !recommendedConfigResponse.config_id
          ? current
          : { ...current, configId: recommendedConfigResponse.config_id ?? "" }
      ));
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Не удалось загрузить MVP Dashboard.");
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => {
    void loadDashboard();
  }, []);

  useEffect(() => {
    selectedRunIdRef.current = selectedRunId;
  }, [selectedRunId]);

  useEffect(() => {
    void refreshMvpWorkerSurface();
  }, [includeSnoozedAlerts, alertOwnerFilter, notificationChannel]);

  useEffect(() => {
    if (!autoRefreshEnabled) return;
    const intervalSeconds = isWorkerSurfaceActive ? autoRefreshSeconds : Math.max(autoRefreshSeconds, 30);
    const timer = window.setInterval(() => {
      void refreshMvpWorkerSurface({ isAuto: true, selectedRunIdOverride: selectedRunIdRef.current });
    }, intervalSeconds * 1000);
    return () => window.clearInterval(timer);
  }, [autoRefreshEnabled, autoRefreshSeconds, isWorkerSurfaceActive]);

  async function loadRunJobEvents(runId: number) {
    setIsEventsBusy(true);
    setError(null);
    try {
      setSelectedRunEvents(await listMvpRunJobEvents(runId, 100));
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Не удалось загрузить timeline run job.");
    } finally {
      setIsEventsBusy(false);
    }
  }

  async function selectRunJob(runId: number) {
    setSelectedRunId(runId);
    await loadRunJobEvents(runId);
  }

  async function refreshMvpWorkerSurface(options: { isAuto?: boolean; selectedRunIdOverride?: number | null } = {}) {
    if (autoRefreshInFlight.current) return;
    autoRefreshInFlight.current = true;
    if (options.isAuto) setIsAutoRefreshing(true);
    try {
      const targetRunId = options.selectedRunIdOverride ?? selectedRunIdRef.current;
      const [jobsResponse, workersResponse, eventsResponse, alertsResponse, alertEventsResponse, alertNotificationsResponse, notificationSchedulerResponse, channelConfigResponse, selectedEventsResponse] = await Promise.all([
        listMvpRunJobs(10),
        listMvpWorkers(10),
        listMvpRunEvents(10),
        getMvpWorkerAlerts({ limit: 20, includeSnoozed: includeSnoozedAlerts, assignedTo: alertOwnerFilter === "mine" ? ALERT_OPERATOR : undefined, onlyUnassigned: alertOwnerFilter === "unassigned" }),
        listMvpWorkerAlertEvents({ limit: 10 }),
        listMvpAlertNotifications({ limit: 10 }),
        getMvpNotificationScheduler(),
        getMvpNotificationChannelConfig(notificationChannel, notificationRecipient),
        targetRunId ? listMvpRunJobEvents(targetRunId, 100) : Promise.resolve(null),
      ]);
      setRunJobs(jobsResponse);
      setWorkers(workersResponse);
      setRunEvents(eventsResponse);
      setWorkerAlerts(alertsResponse);
      setWorkerAlertEvents(alertEventsResponse);
      setAlertNotifications(alertNotificationsResponse);
      setNotificationScheduler(notificationSchedulerResponse);
      setNotificationChannelConfig(channelConfigResponse);
      if (targetRunId && selectedEventsResponse) {
        setSelectedRunEvents(selectedEventsResponse);
      }
      if (options.isAuto) {
        setLastAutoRefreshAt(new Date().toISOString());
      }
    } catch (exc) {
      if (!options.isAuto) {
        setError(exc instanceof Error ? exc.message : "Не удалось обновить MVP worker surface.");
      }
    } finally {
      if (options.isAuto) setIsAutoRefreshing(false);
      autoRefreshInFlight.current = false;
    }
  }

  async function refreshEvents() {
    await refreshMvpWorkerSurface();
  }

  async function submitBatch(dryRun: boolean) {
    setIsBatchBusy(true);
    setError(null);
    try {
      const response = await createMvpMissingBatch({
        config_id: batchForm.configId,
        name: "MVP Dashboard batch",
        max_cells: batchForm.maxCells,
        boards_per_cell: batchForm.boardsPerCell,
        hands_per_cell: batchForm.handsPerCell,
        skip_existing: batchForm.skipExisting,
        dry_run: dryRun,
      });
      setBatchResult(response);
      if (response.batch?.id) {
        setRunnerForm((current) => ({ ...current, batchId: String(response.batch?.id ?? "") }));
      }
      if (!dryRun) {
        await loadDashboard();
      }
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Не удалось создать MVP batch.");
    } finally {
      setIsBatchBusy(false);
    }
  }

  async function submitSolveNext(dryRun: boolean) {
    setIsSolveNextBusy(true);
    setError(null);
    try {
      const response = await solveNextMvpBatch({
        config_id: batchForm.configId,
        max_cells: batchForm.maxCells,
        boards_per_cell: batchForm.boardsPerCell,
        hands_per_cell: batchForm.handsPerCell,
        max_items: runnerForm.maxItems,
        retry_failed: runnerForm.retryFailed,
        stop_on_error: runnerForm.stopOnError,
        skip_existing: batchForm.skipExisting,
        dry_run: dryRun,
      });
      setSolveNextResult(response);
      if (response.batch?.id) {
        setRunnerForm((current) => ({ ...current, batchId: String(response.batch?.id ?? "") }));
      }
      if (response.batch && response.pack) {
        setBatchStatus({
          scope_id: response.scope_id,
          batch: response.batch,
          pack: response.pack,
          total_count: response.batch.total_count,
          queued_count: response.batch.queued_count,
          running_count: response.batch.running_count,
          done_count: response.batch.done_count,
          failed_count: response.batch.failed_count,
          skipped_count: response.batch.skipped_count,
          progress_percent: response.batch.progress_percent,
          mvp_coverage_percent: Number(response.coverage_after.coverage_percent ?? 0),
          mvp_exact_ready_percent: Number(response.coverage_after.exact_ready_percent ?? 0),
          can_continue: response.batch.queued_count > 0 || response.batch.failed_count > 0,
          warnings: response.warnings,
          next_step: response.next_step,
        });
      }
      if (!dryRun) {
        await loadDashboard();
      }
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Не удалось выполнить быстрый MVP solve.");
    } finally {
      setIsSolveNextBusy(false);
    }
  }

  async function loadBatchStatus() {
    const batchId = Number(runnerForm.batchId);
    if (!Number.isFinite(batchId) || batchId <= 0) {
      setError("Укажите корректный batch_id.");
      return;
    }
    setIsRunnerBusy(true);
    setError(null);
    try {
      setBatchStatus(await getMvpBatchStatus(batchId));
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Не удалось получить статус MVP batch.");
    } finally {
      setIsRunnerBusy(false);
    }
  }

  async function runChunk() {
    const batchId = Number(runnerForm.batchId);
    if (!Number.isFinite(batchId) || batchId <= 0) {
      setError("Укажите корректный batch_id.");
      return;
    }
    setIsRunnerBusy(true);
    setError(null);
    try {
      const response = await runMvpBatchChunk(batchId, {
        max_items: runnerForm.maxItems,
        retry_failed: runnerForm.retryFailed,
        stop_on_error: runnerForm.stopOnError,
      });
      setChunkResult(response);
      setBatchStatus({
        scope_id: response.scope_id,
        batch: response.batch,
        pack: response.pack,
        total_count: response.batch.total_count,
        queued_count: response.batch.queued_count,
        running_count: response.batch.running_count,
        done_count: response.batch.done_count,
        failed_count: response.batch.failed_count,
        skipped_count: response.batch.skipped_count,
        progress_percent: response.batch.progress_percent,
        mvp_coverage_percent: Number(response.coverage_after.coverage_percent ?? 0),
        mvp_exact_ready_percent: Number(response.coverage_after.exact_ready_percent ?? 0),
        can_continue: response.batch.queued_count > 0 || response.batch.failed_count > 0,
        warnings: response.warnings,
        next_step: response.next_step,
      });
      await loadDashboard();
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Не удалось запустить MVP chunk.");
    } finally {
      setIsRunnerBusy(false);
    }
  }

  async function runUntilLimit(dryRun: boolean) {
    const batchId = Number(runnerForm.batchId);
    if (!Number.isFinite(batchId) || batchId <= 0) {
      setError("Укажите корректный batch_id.");
      return;
    }
    setIsRunnerBusy(true);
    setError(null);
    try {
      const response = await runMvpBatchUntilLimit(batchId, {
        max_chunks: runnerForm.maxChunks,
        max_items_per_chunk: runnerForm.maxItems,
        retry_failed: runnerForm.retryFailed,
        stop_on_error: runnerForm.stopOnError,
        stop_when_queue_empty: runnerForm.stopWhenQueueEmpty,
        dry_run: dryRun,
      });
      setRunUntilResult(response);
      setBatchStatus({
        scope_id: response.scope_id,
        batch: response.batch,
        pack: response.pack,
        total_count: response.batch.total_count,
        queued_count: response.batch.queued_count,
        running_count: response.batch.running_count,
        done_count: response.batch.done_count,
        failed_count: response.batch.failed_count,
        skipped_count: response.batch.skipped_count,
        progress_percent: response.batch.progress_percent,
        mvp_coverage_percent: Number(response.coverage_after.coverage_percent ?? 0),
        mvp_exact_ready_percent: Number(response.coverage_after.exact_ready_percent ?? 0),
        can_continue: response.batch.queued_count > 0 || response.batch.failed_count > 0,
        warnings: response.warnings,
        next_step: response.next_step,
      });
      if (!dryRun) {
        await loadDashboard();
      }
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Не удалось запустить серию MVP chunks.");
    } finally {
      setIsRunnerBusy(false);
    }
  }

  async function createRunJob(startImmediately: boolean) {
    const batchId = Number(runnerForm.batchId);
    if (!Number.isFinite(batchId) || batchId <= 0) {
      setError("Укажите корректный batch_id.");
      return;
    }
    setIsRunJobBusy(true);
    setError(null);
    try {
      const response = await createMvpRunJob({
        batch_id: batchId,
        max_chunks: runnerForm.maxChunks,
        max_items_per_chunk: runnerForm.maxItems,
        retry_failed: runnerForm.retryFailed,
        stop_on_error: runnerForm.stopOnError,
        stop_when_queue_empty: runnerForm.stopWhenQueueEmpty,
        start_immediately: startImmediately,
      });
      setRunJobResult(response);
      await refreshMvpWorkerSurface();
      if (response.result) {
        setRunUntilResult(response.result);
      }
      if (startImmediately) {
        await loadDashboard();
      }
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Не удалось создать MVP run job.");
    } finally {
      setIsRunJobBusy(false);
    }
  }

  async function executeRunJob(runId: number) {
    setIsRunJobBusy(true);
    setError(null);
    try {
      const response = await executeMvpRunJob(runId);
      setRunJobResult(response);
      await refreshMvpWorkerSurface();
      if (response.result) {
        setRunUntilResult(response.result);
      }
      await loadDashboard();
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Не удалось выполнить MVP run job.");
    } finally {
      setIsRunJobBusy(false);
    }
  }

  async function cancelRunJob(runId: number) {
    setIsRunJobBusy(true);
    setError(null);
    try {
      setRunJobResult(await cancelMvpRunJob(runId));
      await refreshMvpWorkerSurface();
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Не удалось отменить MVP run job.");
    } finally {
      setIsRunJobBusy(false);
    }
  }

  async function recoverRunJobs(dryRun: boolean) {
    setIsRunJobBusy(true);
    setError(null);
    try {
      const response = await recoverStuckMvpRunJobs({
        max_age_seconds: 300,
        dry_run: dryRun,
        limit: 50,
      });
      setRunRecoveryResult(response);
      await refreshMvpWorkerSurface();
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Не удалось восстановить зависшие MVP run jobs.");
    } finally {
      setIsRunJobBusy(false);
    }
  }

  async function updateWorkerAlert(alertId: string, action: "acknowledge" | "snooze15" | "snooze60" | "unsnooze" | "resolve" | "assign_me" | "unassign") {
    setIsRunJobBusy(true);
    setError(null);
    try {
      const payload = { actor: "dashboard", note: action };
      if (action === "acknowledge") {
        await acknowledgeMvpWorkerAlert(alertId, payload);
      } else if (action === "snooze15") {
        await snoozeMvpWorkerAlert(alertId, { ...payload, minutes: 15 });
      } else if (action === "snooze60") {
        await snoozeMvpWorkerAlert(alertId, { ...payload, minutes: 60 });
      } else if (action === "unsnooze") {
        await unsnoozeMvpWorkerAlert(alertId, payload);
      } else if (action === "assign_me") {
        await assignMvpWorkerAlert(alertId, { ...payload, assigned_to: ALERT_OPERATOR });
      } else if (action === "unassign") {
        await unassignMvpWorkerAlert(alertId, payload);
      } else {
        await resolveMvpWorkerAlert(alertId, payload);
      }
      await refreshMvpWorkerSurface();
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Не удалось обновить состояние alert.");
    } finally {
      setIsRunJobBusy(false);
    }
  }

  async function showWorkerAlertHistory(alertId: string) {
    setIsRunJobBusy(true);
    setError(null);
    try {
      setSelectedAlertId(alertId);
      setSelectedAlertEvents(await listMvpWorkerAlertHistory(alertId, 20));
      setWorkerAlertEvents(await listMvpWorkerAlertEvents({ limit: 10 }));
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Не удалось загрузить историю alert.");
    } finally {
      setIsRunJobBusy(false);
    }
  }

  async function buildAlertNotifications() {
    setIsRunJobBusy(true);
    setError(null);
    try {
      setNotificationBuildResult(await buildMvpAlertNotifications({ recipient: notificationRecipient, channel: notificationChannel, limit: 50 }));
      setAlertNotifications(await listMvpAlertNotifications({ limit: 10 }));
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Не удалось собрать alert notifications.");
    } finally {
      setIsRunJobBusy(false);
    }
  }

  async function updateAlertNotification(notificationId: number, action: "sent" | "skipped") {
    setIsRunJobBusy(true);
    setError(null);
    try {
      if (action === "sent") {
        await markMvpAlertNotificationSent(notificationId);
      } else {
        await markMvpAlertNotificationSkipped(notificationId);
      }
      setAlertNotifications(await listMvpAlertNotifications({ limit: 10 }));
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Не удалось обновить notification.");
    } finally {
      setIsRunJobBusy(false);
    }
  }

  async function deliverAlertNotifications() {
    setIsRunJobBusy(true);
    setError(null);
    try {
      setNotificationDeliveryResult(await deliverMvpAlertNotifications({ limit: 20, channel: notificationChannel }));
      setAlertNotifications(await listMvpAlertNotifications({ limit: 10 }));
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Не удалось доставить notifications.");
    } finally {
      setIsRunJobBusy(false);
    }
  }

  async function deliverOneAlertNotification(notificationId: number) {
    setIsRunJobBusy(true);
    setError(null);
    try {
      setNotificationDeliveryResult(await deliverMvpAlertNotification(notificationId));
      setAlertNotifications(await listMvpAlertNotifications({ limit: 10 }));
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Не удалось доставить notification.");
    } finally {
      setIsRunJobBusy(false);
    }
  }

  async function retryFailedAlertNotifications() {
    setIsRunJobBusy(true);
    setError(null);
    try {
      setNotificationRetryResult(await retryMvpAlertNotifications({ limit: 20, channel: notificationChannel }));
      setAlertNotifications(await listMvpAlertNotifications({ limit: 10 }));
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Не удалось повторить failed notifications.");
    } finally {
      setIsRunJobBusy(false);
    }
  }

  async function saveNotificationChannelConfig(next: MvpNotificationChannelConfigRead) {
    setIsRunJobBusy(true);
    setError(null);
    try {
      setNotificationChannelConfig(await updateMvpNotificationChannelConfig(next.channel, next.recipient, {
        enabled: next.enabled,
        min_severity: next.min_severity,
        max_per_run: next.max_per_run,
        max_attempts: next.max_attempts,
        dry_run: next.dry_run,
        backoff_seconds: next.backoff_seconds,
        metadata: next.metadata,
      }));
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Не удалось сохранить channel config.");
    } finally {
      setIsRunJobBusy(false);
    }
  }

  async function runNotificationSchedulerOnceFromUi() {
    setIsRunJobBusy(true);
    setError(null);
    try {
      const response = await runMvpNotificationSchedulerOnce({
        scheduler_id: "dashboard-scheduler",
        recipient: notificationRecipient,
        channel: notificationChannel,
        limit: 50,
        interval_seconds: 30,
      });
      setNotificationScheduler(response.state);
      setAlertNotifications(await listMvpAlertNotifications({ limit: 10 }));
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Не удалось запустить notification scheduler.");
    } finally {
      setIsRunJobBusy(false);
    }
  }

  async function stopNotificationSchedulerFromUi() {
    setIsRunJobBusy(true);
    setError(null);
    try {
      setNotificationScheduler(await stopMvpNotificationScheduler("dashboard-scheduler"));
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Не удалось остановить notification scheduler.");
    } finally {
      setIsRunJobBusy(false);
    }
  }

  return (
    <main className="app-shell">
      <KbBreadcrumbs items={[{ label: "Analyzer", href: "/" }, { label: "MVP Dashboard" }]} />
      <header className="top-bar">
        <div>
          <h1>MVP Dashboard</h1>
          <p>Контроль готовности, покрытия и batch solving для первого BTN vs BB flop MVP.</p>
        </div>
        <div className="context-actions">
          <a className="secondary-button link-button" href="/kb/decision-advisor">Советник</a>
          <button className="primary-button" type="button" onClick={loadDashboard} disabled={isLoading}>
            {isLoading ? "Обновляем..." : "Обновить"}
          </button>
        </div>
      </header>

      {error && <div className="warning-list">{error}</div>}

      <section className="mvp-dashboard-grid">
        <div className="result-stack">
          <GatePanel gate={gate} />
          <CoveragePanel coverage={coverage} />
          <MissingCellsPanel cells={coverage?.top_missing_cells ?? []} />
        </div>
        <div className="result-stack">
          <ConfigSelectorPanel
            recommended={recommendedConfig}
            selectedConfigId={batchForm.configId}
            onUse={(configId) => setBatchForm((current) => ({ ...current, configId }))}
          />
          <MvpSolveNextPanel
            config={recommendedConfig}
            form={batchForm}
            maxItems={runnerForm.maxItems}
            result={solveNextResult}
            isBusy={isSolveNextBusy}
            onBatchChange={setBatchForm}
            onMaxItemsChange={(maxItems) => setRunnerForm((current) => ({ ...current, maxItems }))}
            onSubmit={submitSolveNext}
          />
          <BatchBuilderPanel
            form={batchForm}
            result={batchResult}
            isBusy={isBatchBusy}
            onChange={setBatchForm}
            onSubmit={submitBatch}
          />
          <BatchRunnerPanel
            form={runnerForm}
            status={batchStatus}
            result={chunkResult}
            runUntilResult={runUntilResult}
            isBusy={isRunnerBusy}
            onChange={setRunnerForm}
            onStatus={loadBatchStatus}
            onRun={runChunk}
            onRunUntilLimit={runUntilLimit}
          />
          <MvpRunJobsPanel
            jobs={runJobs}
            events={runEvents}
            selectedRunId={selectedRunId}
            workers={workers}
            result={runJobResult}
            recoveryResult={runRecoveryResult}
            isBusy={isRunJobBusy}
            onCreate={createRunJob}
            onRefresh={async () => {
              setRunJobs(await listMvpRunJobs(10));
              setWorkers(await listMvpWorkers(10));
              await refreshEvents();
            }}
            onExecute={executeRunJob}
            onCancel={cancelRunJob}
            onRecover={recoverRunJobs}
            onSelectRun={selectRunJob}
          />
          <MvpWorkerAlertsPanel
            alerts={workerAlerts}
            recentEvents={workerAlertEvents}
            selectedAlertId={selectedAlertId}
            selectedEvents={selectedAlertEvents}
            isBusy={isRunJobBusy || isAutoRefreshing}
            includeSnoozed={includeSnoozedAlerts}
            ownerFilter={alertOwnerFilter}
            onRefresh={refreshMvpWorkerSurface}
            onRecoverPreview={() => recoverRunJobs(true)}
            onSelectRun={selectRunJob}
            onToggleSnoozed={setIncludeSnoozedAlerts}
            onOwnerFilterChange={setAlertOwnerFilter}
            onAlertAction={updateWorkerAlert}
            onShowHistory={showWorkerAlertHistory}
          />
          <MvpAlertNotificationsPanel
            notifications={alertNotifications}
            scheduler={notificationScheduler}
            channelConfig={notificationChannelConfig}
            selectedChannel={notificationChannel}
            buildResult={notificationBuildResult}
            deliveryResult={notificationDeliveryResult}
            retryResult={notificationRetryResult}
            isBusy={isRunJobBusy || isAutoRefreshing}
            onBuild={buildAlertNotifications}
            onRunSchedulerOnce={runNotificationSchedulerOnceFromUi}
            onStopScheduler={stopNotificationSchedulerFromUi}
            onUpdate={updateAlertNotification}
            onDeliverQueued={deliverAlertNotifications}
            onDeliverOne={deliverOneAlertNotification}
            onRetryFailed={retryFailedAlertNotifications}
            onSaveChannelConfig={saveNotificationChannelConfig}
            onChannelChange={setNotificationChannel}
          />
          <MvpRunTimelinePanel
            jobs={runJobs}
            selectedRunId={selectedRunId}
            selectedEvents={selectedRunEvents}
            recentEvents={runEvents}
            eventFilter={eventFilter}
            isBusy={isEventsBusy}
            autoRefreshEnabled={autoRefreshEnabled}
            autoRefreshSeconds={autoRefreshSeconds}
            lastAutoRefreshAt={lastAutoRefreshAt}
            isAutoRefreshing={isAutoRefreshing}
            isWorkerSurfaceActive={isWorkerSurfaceActive}
            onFilterChange={setEventFilter}
            onAutoRefreshEnabledChange={setAutoRefreshEnabled}
            onAutoRefreshSecondsChange={setAutoRefreshSeconds}
            onRefresh={refreshEvents}
          />
          <ReadinessPanel readiness={readiness} />
        </div>
      </section>
    </main>
  );
}

function ConfigSelectorPanel({
  recommended,
  selectedConfigId,
  onUse,
}: {
  recommended: MvpRecommendedConfigResponse | null;
  selectedConfigId: string;
  onUse: (configId: string) => void;
}) {
  const configId = recommended?.config_id ?? "";
  const badgeClass = recommended?.is_real ? "mvp-config-real" : recommended?.is_demo ? "mvp-config-demo" : "mvp-config-missing";
  const badgeLabel = recommended?.is_real ? "Real solver" : recommended?.is_demo ? "Demo" : "Config нужен";
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>MVP config</h2>
        <span className={`mvp-config-badge ${badgeClass}`}>{recommended ? badgeLabel : "Загрузка"}</span>
      </div>
      <div className="metric-grid">
        <Metric label="Config" value={configId ? shortId(configId) : "Не найден"} />
        <Metric label="Solver" value={recommended?.solver_kind ?? "-"} />
        <Metric label="Версия" value={recommended?.solver_version ?? "-"} />
        <Metric label="Доступно" value={String(recommended?.available_count ?? 0)} />
      </div>
      <p className="muted">{recommended?.recommendation ?? "Ищем подходящий solver config."}</p>
      {selectedConfigId ? <p className="muted">Выбран: {shortId(selectedConfigId)}</p> : null}
      {recommended?.warnings.length ? <MessageList title="Предупреждения" items={recommended.warnings} tone="warning" /> : null}
      <div className="button-row">
        <button className="secondary-button" type="button" disabled={!configId || selectedConfigId === configId} onClick={() => onUse(configId)}>
          Использовать config
        </button>
        {recommended?.needs_config ? <a className="secondary-button link-button" href="/">Создать config</a> : null}
      </div>
    </section>
  );
}

function MvpSolveNextPanel({
  config,
  form,
  maxItems,
  result,
  isBusy,
  onBatchChange,
  onMaxItemsChange,
  onSubmit,
}: {
  config: MvpRecommendedConfigResponse | null;
  form: BatchForm;
  maxItems: number;
  result: MvpSolveNextResponse | null;
  isBusy: boolean;
  onBatchChange: (next: BatchForm) => void;
  onMaxItemsChange: (value: number) => void;
  onSubmit: (dryRun: boolean) => void;
}) {
  const canRun = Boolean(form.configId);
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Быстрое пополнение MVP</h2>
        <span className="muted">{form.configId ? shortId(form.configId) : "config не выбран"}</span>
      </div>
      {config?.is_demo ? (
        <MessageList title="Внимание" items={["Demo/fake config проверяет pipeline, но не дает настоящую GTO-like базу."]} tone="warning" />
      ) : null}
      <div className="form-grid">
        <NumberField label="Max cells" value={form.maxCells} min={1} max={50} onChange={(value) => onBatchChange({ ...form, maxCells: value })} />
        <NumberField label="Boards/cell" value={form.boardsPerCell} min={1} max={20} onChange={(value) => onBatchChange({ ...form, boardsPerCell: value })} />
        <NumberField label="Hands/cell" value={form.handsPerCell} min={1} max={20} onChange={(value) => onBatchChange({ ...form, handsPerCell: value })} />
        <NumberField label="Chunk items" value={maxItems} min={1} max={25} onChange={onMaxItemsChange} />
      </div>
      <div className="button-row">
        <button className="secondary-button" type="button" disabled={isBusy || !canRun} onClick={() => onSubmit(true)}>
          Предпросмотр
        </button>
        <button className="primary-button" type="button" disabled={isBusy || !canRun} onClick={() => onSubmit(false)}>
          Создать и запустить chunk
        </button>
      </div>
      {result && <SolveNextResult result={result} />}
    </section>
  );
}

function GatePanel({ gate }: { gate: MvpGateResponse | null }) {
  const statusLabel = gate ? gateStatusLabel(gate.status) : "Загрузка";
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Светофор MVP</h2>
        <span className={`mvp-status-badge mvp-status-${gate?.status ?? "loading"}`}>{statusLabel}</span>
      </div>
      <div className="metric-grid">
        <Metric label="Score" value={gate ? `${gate.score}/100` : "-"} />
        <Metric label="Можно для обучения" value={gate?.can_use_for_study ? "Да" : "Нет"} />
        <Metric label="GTO-like MVP" value={gate?.can_label_as_gto_like_mvp ? "Да" : "Нет"} />
      </div>
      {gate?.blocking_reasons.length ? <MessageList title="Блокеры" items={gate.blocking_reasons} tone="blocked" /> : null}
      {gate?.warnings.length ? <MessageList title="Предупреждения" items={gate.warnings} tone="warning" /> : null}
      {gate?.next_actions.length ? <MessageList title="Следующие действия" items={gate.next_actions} /> : null}
      {gate?.checks.length ? (
        <div className="mvp-check-list">
          {gate.checks.map((check) => (
            <div className={`mvp-check mvp-check-${check.status}`} key={check.name}>
              <strong>{check.name}</strong>
              <span>{check.message}</span>
            </div>
          ))}
        </div>
      ) : null}
    </section>
  );
}

function CoveragePanel({ coverage }: { coverage: MvpCoverageResponse | null }) {
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Покрытие MVP</h2>
        <span className="muted">{coverage?.scope_id ?? "нет данных"}</span>
      </div>
      <div className="metric-grid">
        <Metric label="Покрытие" value={`${coverage?.coverage_percent ?? 0}%`} />
        <Metric label="Exact-ready" value={`${coverage?.exact_ready_percent ?? 0}%`} />
        <Metric label="Клетки" value={`${coverage?.covered_cells ?? 0}/${coverage?.total_target_cells ?? 0}`} />
        <Metric label="Exact-ready клетки" value={String(coverage?.exact_ready_cells ?? 0)} />
        <Metric label="Недостающие" value={String(coverage?.missing_cells ?? 0)} />
        <Metric label="Warnings" value={String(coverage?.warnings.length ?? 0)} />
      </div>
      <Progress label="Coverage" value={coverage?.coverage_percent ?? 0} />
      <Progress label="Exact-ready" value={coverage?.exact_ready_percent ?? 0} />
      <DistributionGrid distributions={coverage?.distributions ?? {}} />
    </section>
  );
}

function MissingCellsPanel({ cells }: { cells: MvpCoverageCell[] }) {
  return (
    <section className="panel wide-panel">
      <div className="panel-header">
        <h2>Недостающие клетки</h2>
        <span className="muted">Top {cells.length}</span>
      </div>
      <div className="mvp-table mvp-missing-table">
        <strong>Stack</strong>
        <strong>Board</strong>
        <strong>Hero</strong>
        <strong>Priority</strong>
        {cells.slice(0, 12).map((cell, index) => (
          <RowFragment key={`${cell.stack_bucket}-${cell.board_texture}-${cell.hero_bucket}-${index}`}>
            <span>{cell.stack_bucket}</span>
            <span>{cell.board_texture}</span>
            <span>{cell.hero_bucket}</span>
            <span>{cell.priority}</span>
          </RowFragment>
        ))}
      </div>
    </section>
  );
}

function BatchBuilderPanel({
  form,
  result,
  isBusy,
  onChange,
  onSubmit,
}: {
  form: BatchForm;
  result: MvpMissingCoverageBatchResponse | null;
  isBusy: boolean;
  onChange: (next: BatchForm) => void;
  onSubmit: (dryRun: boolean) => void;
}) {
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Missing batch builder</h2>
      </div>
      <div className="form-grid">
        <label>
          Config ID
          <input value={form.configId} onChange={(event) => onChange({ ...form, configId: event.target.value })} placeholder="texas_solver_..." />
        </label>
        <NumberField label="Max cells" value={form.maxCells} min={1} max={50} onChange={(value) => onChange({ ...form, maxCells: value })} />
        <NumberField label="Boards/cell" value={form.boardsPerCell} min={1} max={20} onChange={(value) => onChange({ ...form, boardsPerCell: value })} />
        <NumberField label="Hands/cell" value={form.handsPerCell} min={1} max={20} onChange={(value) => onChange({ ...form, handsPerCell: value })} />
        <label className="toggle-inline">
          <input type="checkbox" checked={form.skipExisting} onChange={(event) => onChange({ ...form, skipExisting: event.target.checked })} />
          Skip existing
        </label>
      </div>
      <div className="button-row">
        <button className="secondary-button" type="button" disabled={isBusy || !form.configId} onClick={() => onSubmit(true)}>
          Предпросмотр
        </button>
        <button className="primary-button" type="button" disabled={isBusy || !form.configId} onClick={() => onSubmit(false)}>
          Создать batch
        </button>
      </div>
      {result && <BatchResult result={result} />}
    </section>
  );
}

function BatchRunnerPanel({
  form,
  status,
  result,
  runUntilResult,
  isBusy,
  onChange,
  onStatus,
  onRun,
  onRunUntilLimit,
}: {
  form: RunnerForm;
  status: MvpBatchStatusResponse | null;
  result: MvpBatchRunChunkResponse | null;
  runUntilResult: MvpRunUntilLimitResponse | null;
  isBusy: boolean;
  onChange: (next: RunnerForm) => void;
  onStatus: () => void;
  onRun: () => void;
  onRunUntilLimit: (dryRun: boolean) => void;
}) {
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>MVP batch runner</h2>
      </div>
      <div className="form-grid">
        <label>
          Batch ID
          <input value={form.batchId} onChange={(event) => onChange({ ...form, batchId: event.target.value })} placeholder="123" />
        </label>
        <NumberField label="Max items" value={form.maxItems} min={1} max={25} onChange={(value) => onChange({ ...form, maxItems: value })} />
        <NumberField label="Max chunks" value={form.maxChunks} min={1} max={20} onChange={(value) => onChange({ ...form, maxChunks: value })} />
        <label className="toggle-inline">
          <input type="checkbox" checked={form.retryFailed} onChange={(event) => onChange({ ...form, retryFailed: event.target.checked })} />
          Retry failed
        </label>
        <label className="toggle-inline">
          <input type="checkbox" checked={form.stopOnError} onChange={(event) => onChange({ ...form, stopOnError: event.target.checked })} />
          Stop on error
        </label>
        <label className="toggle-inline">
          <input type="checkbox" checked={form.stopWhenQueueEmpty} onChange={(event) => onChange({ ...form, stopWhenQueueEmpty: event.target.checked })} />
          Stop when queue empty
        </label>
      </div>
      <div className="button-row">
        <button className="secondary-button" type="button" disabled={isBusy || !form.batchId} onClick={onStatus}>
          Проверить статус
        </button>
        <button className="primary-button" type="button" disabled={isBusy || !form.batchId} onClick={onRun}>
          Запустить chunk
        </button>
        <button className="secondary-button" type="button" disabled={isBusy || !form.batchId} onClick={() => onRunUntilLimit(true)}>
          План серии
        </button>
        <button className="primary-button" type="button" disabled={isBusy || !form.batchId} onClick={() => onRunUntilLimit(false)}>
          Запустить серию
        </button>
      </div>
      {status && <BatchStatus status={status} />}
      {runUntilResult && <RunUntilResult result={runUntilResult} />}
      {result && (
        <div className="job-status">
          <strong>Chunk:</strong>
          <span>processed {result.processed_count}</span>
          <span>done +{result.done_delta}</span>
          <span>failed +{result.failed_delta}</span>
          <span>{result.next_step}</span>
        </div>
      )}
    </section>
  );
}

function ReadinessPanel({ readiness }: { readiness: MvpReadinessResponse | null }) {
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Readiness details</h2>
        <span className="muted">{readiness?.primary_build_id ? `Primary ${readiness.primary_build_id}` : "Primary не выбран"}</span>
      </div>
      <p className="muted">{readiness?.recommendation ?? "Нет данных readiness."}</p>
      {readiness?.known_gaps.length ? <MessageList title="Ограничения" items={readiness.known_gaps.slice(0, 4)} /> : null}
    </section>
  );
}

function MvpWorkerAlertsPanel({
  alerts,
  recentEvents,
  selectedAlertId,
  selectedEvents,
  isBusy,
  includeSnoozed,
  ownerFilter,
  onRefresh,
  onRecoverPreview,
  onSelectRun,
  onToggleSnoozed,
  onOwnerFilterChange,
  onAlertAction,
  onShowHistory,
}: {
  alerts: MvpWorkerAlertResponse | null;
  recentEvents: MvpWorkerAlertEventListResponse | null;
  selectedAlertId: string | null;
  selectedEvents: MvpWorkerAlertEventListResponse | null;
  isBusy: boolean;
  includeSnoozed: boolean;
  ownerFilter: "all" | "unassigned" | "mine";
  onRefresh: () => void;
  onRecoverPreview: () => void;
  onSelectRun: (runId: number) => void;
  onToggleSnoozed: (value: boolean) => void;
  onOwnerFilterChange: (value: "all" | "unassigned" | "mine") => void;
  onAlertAction: (alertId: string, action: "acknowledge" | "snooze15" | "snooze60" | "unsnooze" | "resolve" | "assign_me" | "unassign") => void;
  onShowHistory: (alertId: string) => void;
}) {
  const visibleAlerts = alerts?.alerts.slice(0, 8) ?? [];
  const latestEventsByAlert = new Map((recentEvents?.events ?? []).map((event) => [event.alert_id, event]));
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Worker alerts</h2>
        <div className="alert-count-row">
          <span className="alert-count-badge alert-count-critical">critical {alerts?.critical_count ?? 0}</span>
          <span className="alert-count-badge alert-count-warning">warning {alerts?.warning_count ?? 0}</span>
          <span className="alert-count-badge alert-count-info">info {alerts?.info_count ?? 0}</span>
        </div>
      </div>
      <div className="button-row">
        <button className="secondary-button" type="button" disabled={isBusy} onClick={onRefresh}>
          {isBusy ? "Refreshing..." : "Refresh alerts"}
        </button>
        <button className={includeSnoozed ? "primary-button" : "secondary-button"} type="button" disabled={isBusy} onClick={() => onToggleSnoozed(!includeSnoozed)}>
          {includeSnoozed ? "Hide snoozed" : "Show snoozed"}
        </button>
        <button className="secondary-button" type="button" disabled={isBusy} onClick={onRecoverPreview}>
          Preview recovery
        </button>
      </div>
      <div className="segmented-control alert-owner-filter">
        {(["all", "unassigned", "mine"] as const).map((filter) => (
          <button
            className={ownerFilter === filter ? "primary-button" : "secondary-button"}
            type="button"
            disabled={isBusy}
            key={filter}
            onClick={() => onOwnerFilterChange(filter)}
          >
            {filter === "all" ? "All" : filter === "mine" ? "Mine" : "Unassigned"}
          </button>
        ))}
      </div>
      {visibleAlerts.length ? (
        <div className="worker-alert-list">
          {visibleAlerts.map((alert) => (
            <div className={`worker-alert worker-alert-${alert.severity}`} key={alert.alert_id}>
              <div className="worker-alert-heading">
                <strong>{alert.title}</strong>
                <span className={`event-badge alert-severity-${alert.severity}`}>
                  {alert.severity}{alert.state_status !== "open" ? ` / ${alert.state_status}` : ""}
                </span>
              </div>
              <span>{alert.message}</span>
              <span className="muted">
                {alert.category} · {formatShortDate(alert.created_at)}
                {alert.worker_id ? ` · worker ${alert.worker_id}` : ""}
              </span>
              {alert.action_hint ? <span className="muted">{alert.action_hint}</span> : null}
              {alert.note ? <span className="muted">note: {alert.note}</span> : null}
              <span className="muted">
                owner: {alert.assigned_to ?? "unassigned"}
                {alert.assigned_by ? ` by ${alert.assigned_by}` : ""}
              </span>
              {latestEventsByAlert.has(alert.alert_id) ? (
                <span className="muted">last action: {formatAlertEvent(latestEventsByAlert.get(alert.alert_id)!)} </span>
              ) : null}
              {alert.run_id || alert.category === "recovery" ? (
                <div className="button-row">
                  {alert.run_id ? (
                    <button className="ghost-button" type="button" disabled={isBusy} onClick={() => onSelectRun(alert.run_id ?? 0)}>
                      Timeline #{alert.run_id}
                    </button>
                  ) : null}
                  {alert.category === "recovery" ? (
                    <button className="ghost-button" type="button" disabled={isBusy} onClick={onRecoverPreview}>
                      Preview recovery
                    </button>
                  ) : null}
                </div>
              ) : null}
              <div className="button-row">
                <button className="ghost-button" type="button" disabled={isBusy || alert.is_acknowledged} onClick={() => onAlertAction(alert.alert_id, "acknowledge")}>
                  Acknowledge
                </button>
                {alert.is_snoozed ? (
                  <button className="ghost-button" type="button" disabled={isBusy} onClick={() => onAlertAction(alert.alert_id, "unsnooze")}>
                    Unsnooze
                  </button>
                ) : (
                  <>
                    <button className="ghost-button" type="button" disabled={isBusy} onClick={() => onAlertAction(alert.alert_id, "snooze15")}>
                      Snooze 15m
                    </button>
                    <button className="ghost-button" type="button" disabled={isBusy} onClick={() => onAlertAction(alert.alert_id, "snooze60")}>
                      Snooze 1h
                    </button>
                  </>
                )}
                <button className="ghost-button" type="button" disabled={isBusy} onClick={() => onAlertAction(alert.alert_id, "resolve")}>
                  Resolve
                </button>
                <button className="ghost-button" type="button" disabled={isBusy || alert.assigned_to === ALERT_OPERATOR} onClick={() => onAlertAction(alert.alert_id, "assign_me")}>
                  Assign to me
                </button>
                <button className="ghost-button" type="button" disabled={isBusy || !alert.assigned_to} onClick={() => onAlertAction(alert.alert_id, "unassign")}>
                  Unassign
                </button>
                <button className="ghost-button" type="button" disabled={isBusy} onClick={() => onShowHistory(alert.alert_id)}>
                  History
                </button>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <p className="muted">No active worker alerts.</p>
      )}
      {selectedAlertId ? (
        <div className="alert-event-list">
          <strong>History: {selectedAlertId}</strong>
          {selectedEvents?.events.length ? (
            selectedEvents.events.map((event) => <AlertEventRow event={event} key={event.id} />)
          ) : (
            <span className="muted">No history for this alert.</span>
          )}
        </div>
      ) : null}
      {recentEvents?.events.length ? (
        <div className="alert-event-list">
          <strong>Recent alert actions</strong>
          {recentEvents.events.slice(0, 10).map((event) => <AlertEventRow event={event} key={event.id} />)}
        </div>
      ) : null}
    </section>
  );
}

function AlertEventRow({ event }: { event: MvpWorkerAlertEventRead }) {
  return (
    <div className="alert-event-row">
      <span className="event-badge">{event.event_type}</span>
      <span>{event.alert_id}</span>
      <span className="muted">{event.previous_status ?? "-"} {"->"} {event.next_status}</span>
      <span className="muted">{event.actor} · {formatShortDate(event.created_at)}</span>
      {event.note ? <span className="muted">note: {event.note}</span> : null}
    </div>
  );
}

function formatAlertEvent(event: MvpWorkerAlertEventRead) {
  return `${event.event_type} by ${event.actor} (${formatShortDate(event.created_at)})`;
}

function MvpAlertNotificationsPanel({
  notifications,
  scheduler,
  channelConfig,
  selectedChannel,
  buildResult,
  deliveryResult,
  retryResult,
  isBusy,
  onBuild,
  onRunSchedulerOnce,
  onStopScheduler,
  onUpdate,
  onDeliverQueued,
  onDeliverOne,
  onRetryFailed,
  onSaveChannelConfig,
  onChannelChange,
}: {
  notifications: MvpAlertNotificationListResponse | null;
  scheduler: MvpNotificationSchedulerStateRead | null;
  channelConfig: MvpNotificationChannelConfigRead | null;
  selectedChannel: NotificationChannel;
  buildResult: MvpAlertNotificationBuildResponse | null;
  deliveryResult: MvpNotificationDeliveryResponse | null;
  retryResult: MvpNotificationRetryResponse | null;
  isBusy: boolean;
  onBuild: () => void;
  onRunSchedulerOnce: () => void;
  onStopScheduler: () => void;
  onUpdate: (notificationId: number, action: "sent" | "skipped") => void;
  onDeliverQueued: () => void;
  onDeliverOne: (notificationId: number) => void;
  onRetryFailed: () => void;
  onSaveChannelConfig: (next: MvpNotificationChannelConfigRead) => void;
  onChannelChange: (channel: NotificationChannel) => void;
}) {
  const rows = notifications?.notifications.slice(0, 10) ?? [];
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Alert notifications</h2>
        <span className="muted">{notifications?.total_count ?? 0} recent</span>
      </div>
      <div className="button-row">
        <button className="secondary-button" type="button" disabled={isBusy} onClick={onBuild}>
          Build notifications
        </button>
        <button className="secondary-button" type="button" disabled={isBusy} onClick={onDeliverQueued}>
          Deliver queued
        </button>
        <button className="secondary-button" type="button" disabled={isBusy} onClick={onRetryFailed}>
          Retry failed
        </button>
        <button className="primary-button" type="button" disabled={isBusy} onClick={onRunSchedulerOnce}>
          Run scheduler once
        </button>
        <button className="ghost-button" type="button" disabled={isBusy} onClick={onStopScheduler}>
          Stop scheduler
        </button>
      </div>
      {scheduler ? (
        <div className={`scheduler-status scheduler-status-${scheduler.status}`}>
          <strong>Scheduler: {scheduler.status}</strong>
          <span>created {scheduler.last_created_count}</span>
          <span>deduped {scheduler.last_skipped_count}</span>
          <span>interval {scheduler.interval_seconds}s</span>
          {scheduler.last_started_at ? <span>started {formatShortDate(scheduler.last_started_at)}</span> : null}
          {scheduler.last_finished_at ? <span>finished {formatShortDate(scheduler.last_finished_at)}</span> : null}
          {scheduler.last_error ? <span>{scheduler.last_error}</span> : null}
        </div>
      ) : null}
      {channelConfig ? (
        <div className="channel-config-box">
          <strong>Channel config</strong>
          <label>
            Channel
            <select
              value={selectedChannel}
              onChange={(event) => onChannelChange(event.target.value as NotificationChannel)}
            >
              <option value="dashboard">dashboard</option>
              <option value="log">log</option>
              <option value="telegram">telegram</option>
            </select>
          </label>
          <span className="muted">recipient {channelConfig.recipient}</span>
          <label className="toggle-line">
            <input
              type="checkbox"
              checked={channelConfig.enabled}
              onChange={(event) => onSaveChannelConfig({ ...channelConfig, enabled: event.target.checked })}
            />
            enabled
          </label>
          <label>
            Min severity
            <select
              value={channelConfig.min_severity}
              onChange={(event) => onSaveChannelConfig({ ...channelConfig, min_severity: event.target.value as "info" | "warning" | "critical" })}
            >
              <option value="info">info</option>
              <option value="warning">warning</option>
              <option value="critical">critical</option>
            </select>
          </label>
          <NumberField label="Max/run" value={channelConfig.max_per_run} min={1} max={500} onChange={(value) => onSaveChannelConfig({ ...channelConfig, max_per_run: value })} />
          <NumberField label="Attempts" value={channelConfig.max_attempts} min={1} max={20} onChange={(value) => onSaveChannelConfig({ ...channelConfig, max_attempts: value })} />
          <label className="toggle-line">
            <input
              type="checkbox"
              checked={channelConfig.dry_run}
              onChange={(event) => onSaveChannelConfig({ ...channelConfig, dry_run: event.target.checked })}
            />
            dry run
          </label>
        </div>
      ) : null}
      {buildResult ? (
        <div className="job-status">
          <strong>Notification build</strong>
          <span>created {buildResult.created_count}</span>
          <span>deduped {buildResult.skipped_count}</span>
        </div>
      ) : null}
      {deliveryResult ? (
        <div className="job-status">
          <strong>Delivery result</strong>
          <span>processed {deliveryResult.processed_count}</span>
          <span>sent {deliveryResult.sent_count}</span>
          <span>skipped {deliveryResult.skipped_count}</span>
          <span>failed {deliveryResult.failed_count}</span>
        </div>
      ) : null}
      {retryResult ? (
        <div className="job-status">
          <strong>Retry result</strong>
          <span>retryable {retryResult.retryable_count}</span>
          <span>reset {retryResult.reset_count}</span>
          <span>sent {retryResult.delivery_result.sent_count}</span>
          <span>failed {retryResult.delivery_result.failed_count}</span>
        </div>
      ) : null}
      {rows.length ? (
        <div className="alert-notification-list">
          {rows.map((notification) => <AlertNotificationRow key={notification.id} notification={notification} isBusy={isBusy} onUpdate={onUpdate} onDeliver={onDeliverOne} />)}
        </div>
      ) : (
        <p className="muted">No alert notifications yet.</p>
      )}
    </section>
  );
}

function AlertNotificationRow({
  notification,
  isBusy,
  onUpdate,
  onDeliver,
}: {
  notification: MvpAlertNotificationRead;
  isBusy: boolean;
  onUpdate: (notificationId: number, action: "sent" | "skipped") => void;
  onDeliver: (notificationId: number) => void;
}) {
  return (
    <div className={`alert-notification alert-notification-${notification.severity}`}>
      <div className="worker-alert-heading">
        <strong>{notification.notification_type}</strong>
        <span className="event-badge">{notification.status}</span>
      </div>
      <span>{notification.message}</span>
      <span className="muted">
        {notification.recipient} · {notification.channel} · {formatShortDate(notification.created_at)}
      </span>
      <span className="muted">
        attempts {notification.attempt_count}/{notification.max_attempts}
        {notification.next_retry_at ? ` · retry ${formatShortDate(notification.next_retry_at)}` : ""}
        {notification.dead_letter_at ? ` · dead-letter ${formatShortDate(notification.dead_letter_at)}` : ""}
      </span>
      <span className="muted">{notification.alert_id}</span>
      <div className="button-row">
        <button className="ghost-button" type="button" disabled={isBusy || notification.status !== "queued"} onClick={() => onDeliver(notification.id)}>
          Deliver
        </button>
        <button className="ghost-button" type="button" disabled={isBusy || notification.status === "sent"} onClick={() => onUpdate(notification.id, "sent")}>
          Mark sent
        </button>
        <button className="ghost-button" type="button" disabled={isBusy || notification.status === "skipped"} onClick={() => onUpdate(notification.id, "skipped")}>
          Skip
        </button>
      </div>
    </div>
  );
}

function MvpRunJobsPanel({
  jobs,
  events,
  selectedRunId,
  workers,
  result,
  recoveryResult,
  isBusy,
  onCreate,
  onRefresh,
  onExecute,
  onCancel,
  onRecover,
  onSelectRun,
}: {
  jobs: MvpRunJobListResponse | null;
  events: MvpRunEventListResponse | null;
  selectedRunId: number | null;
  workers: MvpWorkerStatusListResponse | null;
  result: MvpRunJobStatusResponse | null;
  recoveryResult: MvpRunRecoveryResponse | null;
  isBusy: boolean;
  onCreate: (startImmediately: boolean) => void;
  onRefresh: () => void;
  onExecute: (runId: number) => void;
  onCancel: (runId: number) => void;
  onRecover: (dryRun: boolean) => void;
  onSelectRun: (runId: number) => void;
}) {
  const queuedCount = jobs?.runs.filter((job) => job.status === "queued").length ?? 0;
  const workerQueuedCount = workers?.queued_run_jobs_count ?? queuedCount;
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>MVP run jobs</h2>
        <span className="muted">{jobs?.total_count ?? 0} recent</span>
      </div>
      {workerQueuedCount ? (
        <div className="job-status">
          <strong>Queued jobs: {workerQueuedCount}</strong>
          <span>python scripts/run_mvp_run_worker.py --loop --sleep-seconds 5 --max-jobs 1</span>
        </div>
      ) : null}
      {workers?.workers.length ? (
        <div className="mvp-table mvp-workers-table">
          <strong>Worker</strong>
          <strong>Status</strong>
          <strong>Heartbeat</strong>
          <strong>Jobs</strong>
          {workers.workers.slice(0, 4).map((worker) => (
            <RowFragment key={worker.worker_id}>
              <span>{worker.worker_id}</span>
              <span>{worker.status}{worker.is_stale ? " stale" : ""}</span>
              <span>{worker.heartbeat_age_seconds ?? "-"}s</span>
              <span>{worker.processed_jobs_count}/{worker.failed_jobs_count}</span>
            </RowFragment>
          ))}
        </div>
      ) : null}
      <div className="button-row">
        <button className="secondary-button" type="button" disabled={isBusy} onClick={() => onCreate(false)}>
          Создать run job
        </button>
        <button className="primary-button" type="button" disabled={isBusy} onClick={() => onCreate(true)}>
          Создать и выполнить
        </button>
        <button className="secondary-button" type="button" disabled={isBusy} onClick={onRefresh}>
          Обновить jobs
        </button>
        <button className="secondary-button" type="button" disabled={isBusy} onClick={() => onRecover(true)}>
          Найти зависшие
        </button>
        <button className="ghost-button" type="button" disabled={isBusy} onClick={() => onRecover(false)}>
          Восстановить
        </button>
      </div>
      {recoveryResult ? (
        <div className="job-status">
          <strong>{recoveryResult.dry_run ? "Проверка зависших jobs" : "Восстановление jobs"}</strong>
          <span>найдено {recoveryResult.selected_count}</span>
          <span>восстановлено {recoveryResult.recovered_count}</span>
          <span>{recoveryResult.next_step}</span>
          {recoveryResult.items.slice(0, 3).map((item) => (
            <span key={item.run_id}>#{item.run_id}: {item.reason} {"->"} {item.action}</span>
          ))}
        </div>
      ) : null}
      {result ? (
        <div className={`job-status ${result.run.status === "failed" ? "job-error" : ""}`}>
          <strong>Run {result.run.id}: {result.run.status}</strong>
          <span>processed {result.run.total_processed_count}</span>
          <span>done +{result.run.total_done_delta}</span>
          <span>failed +{result.run.total_failed_delta}</span>
          <span>{result.next_step}</span>
        </div>
      ) : null}
      {jobs?.runs.length ? (
        <div className="mvp-table mvp-run-jobs-table">
          <strong>ID</strong>
          <strong>Batch</strong>
          <strong>Status</strong>
          <strong>Claim</strong>
          <strong>Action</strong>
          {jobs.runs.slice(0, 8).map((job) => (
            <RowFragment key={job.id}>
              <span className={selectedRunId === job.id ? "is-selected-run" : ""}>{job.id}</span>
              <span>{job.batch_id}</span>
              <span>
                {job.status}{job.cancel_requested ? " cancel requested" : ""}
                {job.progress ? ` chunk ${job.progress.processed_chunks_count}/${job.progress.requested_max_chunks}` : ""}
              </span>
              <span>
                {job.claimed_by ? `${job.claimed_by}${job.is_claim_expired ? " expired" : ""} #${job.attempt_count}` : `- #${job.attempt_count}`}
                {job.heartbeat_at ? ` hb ${formatShortDate(job.heartbeat_at)}` : ""}
                {job.last_progress_at ? ` progress ${formatShortDate(job.last_progress_at)}` : ""}
              </span>
              <span className="batch-actions">
                {job.status === "queued" || job.status === "running" ? (
                  <>
                    {job.status === "queued" ? (
                      <button className="secondary-button" type="button" disabled={isBusy} onClick={() => onExecute(job.id)}>Run</button>
                    ) : null}
                    <button className="ghost-button" type="button" disabled={isBusy || job.cancel_requested} onClick={() => onCancel(job.id)}>
                      {job.cancel_requested ? "Cancel requested" : "Cancel"}
                    </button>
                    {job.cancel_reason ? <span>{job.cancel_reason}</span> : null}
                  </>
                ) : (
                  job.progress?.last_note ?? job.stopped_reason ?? job.error ?? "-"
                )}
                <button className="ghost-button" type="button" disabled={isBusy} onClick={() => onSelectRun(job.id)}>Timeline</button>
              </span>
            </RowFragment>
          ))}
        </div>
      ) : (
        <p className="muted">Run jobs пока нет.</p>
      )}
      {events?.events.length ? (
        <div className="job-status">
          <strong>Recent events</strong>
          {events.events.slice(0, 5).map((event) => (
            <span key={event.id}>#{event.run_id} {event.event_type}: {event.message} ({formatShortDate(event.created_at)})</span>
          ))}
        </div>
      ) : null}
    </section>
  );
}

function MvpRunTimelinePanel({
  jobs,
  selectedRunId,
  selectedEvents,
  recentEvents,
  eventFilter,
  isBusy,
  autoRefreshEnabled,
  autoRefreshSeconds,
  lastAutoRefreshAt,
  isAutoRefreshing,
  isWorkerSurfaceActive,
  onFilterChange,
  onAutoRefreshEnabledChange,
  onAutoRefreshSecondsChange,
  onRefresh,
}: {
  jobs: MvpRunJobListResponse | null;
  selectedRunId: number | null;
  selectedEvents: MvpRunEventListResponse | null;
  recentEvents: MvpRunEventListResponse | null;
  eventFilter: string;
  isBusy: boolean;
  autoRefreshEnabled: boolean;
  autoRefreshSeconds: number;
  lastAutoRefreshAt: string | null;
  isAutoRefreshing: boolean;
  isWorkerSurfaceActive: boolean;
  onFilterChange: (value: string) => void;
  onAutoRefreshEnabledChange: (value: boolean) => void;
  onAutoRefreshSecondsChange: (value: number) => void;
  onRefresh: () => void;
}) {
  const selectedJob = selectedRunId ? jobs?.runs.find((job) => job.id === selectedRunId) ?? null : null;
  const sourceEvents = selectedRunId ? selectedEvents?.events ?? [] : recentEvents?.events ?? [];
  const filteredEvents = eventFilter === "all" ? sourceEvents : sourceEvents.filter((event) => event.event_type === eventFilter);
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>{selectedRunId ? `Run #${selectedRunId} timeline` : "MVP event timeline"}</h2>
        <button className="secondary-button" type="button" disabled={isBusy} onClick={onRefresh}>
          {isBusy ? "Loading..." : "Refresh"}
        </button>
      </div>
      <div className="live-refresh-bar">
        <label className="toggle-line">
          <input
            type="checkbox"
            checked={autoRefreshEnabled}
            onChange={(event) => onAutoRefreshEnabledChange(event.target.checked)}
          />
          Live
        </label>
        <div className="segmented-control">
          {[5, 10, 30].map((seconds) => (
            <button
              className={seconds === autoRefreshSeconds ? "primary-button" : "secondary-button"}
              type="button"
              key={seconds}
              onClick={() => onAutoRefreshSecondsChange(seconds)}
            >
              {seconds}s
            </button>
          ))}
        </div>
        <span className="muted">{isWorkerSurfaceActive ? "active" : "idle"}</span>
        {isAutoRefreshing ? <span className="muted">refreshing...</span> : null}
        {lastAutoRefreshAt ? <span className="muted">updated {formatShortDate(lastAutoRefreshAt)}</span> : null}
      </div>
      {selectedJob ? (
        <div className="job-status">
          <strong>{selectedJob.status}</strong>
          <span>batch {selectedJob.batch_id}</span>
          <span>chunks {selectedJob.processed_chunks_count}/{selectedJob.max_chunks}</span>
          <span>processed {selectedJob.total_processed_count}</span>
          {selectedJob.progress?.last_note ? <span>{selectedJob.progress.last_note}</span> : null}
        </div>
      ) : (
        <p className="muted">Select a run job to inspect its timeline. Showing recent global events.</p>
      )}
      <div className="timeline-filters">
        {eventFilters.map((filter) => (
          <button
            className={filter === eventFilter ? "primary-button" : "secondary-button"}
            type="button"
            key={filter}
            onClick={() => onFilterChange(filter)}
          >
            {filter}
          </button>
        ))}
      </div>
      {filteredEvents.length ? (
        <div className="mvp-timeline-list">
          {filteredEvents.map((event) => <TimelineEvent key={event.id} event={event} />)}
        </div>
      ) : (
        <p className="muted">No events for this selection.</p>
      )}
    </section>
  );
}

function TimelineEvent({ event }: { event: MvpRunEventRead }) {
  return (
    <div className="timeline-event">
      <div>
        <span className={`event-badge event-${event.event_type}`}>{event.event_type}</span>
        <strong>Run #{event.run_id}</strong>
        <span className="muted">{formatShortDate(event.created_at)}</span>
      </div>
      <p>{event.message}</p>
      <span className="muted">{event.worker_id ? `worker ${event.worker_id}` : `batch ${event.batch_id}`}</span>
      {Object.keys(event.metadata).length ? (
        <pre>{JSON.stringify(event.metadata, null, 2)}</pre>
      ) : null}
    </div>
  );
}

function BatchResult({ result }: { result: MvpMissingCoverageBatchResponse }) {
  return (
    <div className="job-status">
      <strong>{result.dry_run ? "Dry-run" : "Batch создан"}</strong>
      <span>generated {result.generated_count}</span>
      <span>queued {result.queued_count}</span>
      <span>skipped {result.skipped_count}</span>
      {result.pack && <span>pack {result.pack.pack_id}</span>}
      {result.batch && <span>batch {result.batch.id}</span>}
      <span>{result.next_step}</span>
    </div>
  );
}

function SolveNextResult({ result }: { result: MvpSolveNextResponse }) {
  const before = Number(result.coverage_before.coverage_percent ?? 0);
  const after = Number(result.coverage_after.coverage_percent ?? before);
  return (
    <div className="mvp-status-box">
      <div className="metric-grid">
        <Metric label={result.dry_run ? "Режим" : "Batch"} value={result.dry_run ? "Preview" : result.batch ? String(result.batch.id) : "-"} />
        <Metric label="Generated" value={String(result.generated_count)} />
        <Metric label="Queued" value={String(result.queued_count)} />
        <Metric label="Processed" value={String(result.processed_count)} />
        <Metric label="Done delta" value={String(result.done_delta)} />
        <Metric label="Failed delta" value={String(result.failed_delta)} />
      </div>
      <Progress label="Coverage before" value={before} />
      <Progress label="Coverage after" value={after} />
      {result.warnings.length ? <MessageList title="Warnings" items={result.warnings} tone="warning" /> : null}
      <p className="muted">{result.next_step}</p>
    </div>
  );
}

function RunUntilResult({ result }: { result: MvpRunUntilLimitResponse }) {
  const before = Number(result.coverage_before.coverage_percent ?? 0);
  const after = Number(result.coverage_after.coverage_percent ?? before);
  return (
    <div className="mvp-status-box">
      <div className="metric-grid">
        <Metric label={result.dry_run ? "Режим" : "Chunks"} value={result.dry_run ? "Plan" : String(result.iterations.length)} />
        <Metric label="Processed" value={String(result.total_processed_count)} />
        <Metric label="Done delta" value={String(result.total_done_delta)} />
        <Metric label="Failed delta" value={String(result.total_failed_delta)} />
        <Metric label="Stopped" value={result.stopped_reason} />
        <Metric label="Batch" value={String(result.batch.id)} />
      </div>
      <Progress label="Coverage before" value={before} />
      <Progress label="Coverage after" value={after} />
      {result.iterations.length ? (
        <div className="mvp-table mvp-iteration-table">
          <strong>#</strong>
          <strong>Processed</strong>
          <strong>Done</strong>
          <strong>Failed</strong>
          <strong>Queued</strong>
          {result.iterations.slice(-5).map((iteration) => (
            <RowFragment key={`${iteration.batch_id}-${iteration.index}`}>
              <span>{iteration.index}</span>
              <span>{iteration.processed_count}</span>
              <span>{iteration.done_delta}</span>
              <span>{iteration.failed_delta}</span>
              <span>{iteration.queued_after}</span>
            </RowFragment>
          ))}
        </div>
      ) : null}
      {result.warnings.length ? <MessageList title="Warnings" items={result.warnings} tone="warning" /> : null}
      <p className="muted">{result.next_step}</p>
    </div>
  );
}

function BatchStatus({ status }: { status: MvpBatchStatusResponse }) {
  return (
    <div className="mvp-status-box">
      <div className="metric-grid">
        <Metric label="Progress" value={`${status.progress_percent}%`} />
        <Metric label="Queued" value={String(status.queued_count)} />
        <Metric label="Done" value={String(status.done_count)} />
        <Metric label="Failed" value={String(status.failed_count)} />
        <Metric label="MVP coverage" value={`${status.mvp_coverage_percent}%`} />
        <Metric label="Exact-ready" value={`${status.mvp_exact_ready_percent}%`} />
      </div>
      <Progress label="Batch progress" value={status.progress_percent} />
      <p className="muted">{status.next_step}</p>
    </div>
  );
}

function DistributionGrid({ distributions }: { distributions: Record<string, Record<string, number>> }) {
  const entries = Object.entries(distributions);
  if (!entries.length) return null;
  return (
    <div className="mvp-distribution-grid">
      {entries.map(([group, values]) => (
        <div className="metric" key={group}>
          <span>{group}</span>
          {Object.entries(values).slice(0, 6).map(([key, value]) => (
            <strong key={key}>{key}: {value}</strong>
          ))}
        </div>
      ))}
    </div>
  );
}

function MessageList({ title, items, tone = "default" }: { title: string; items: string[]; tone?: "default" | "warning" | "blocked" }) {
  return (
    <div className={`mvp-message-list mvp-message-${tone}`}>
      <strong>{title}</strong>
      {items.map((item, index) => <span key={`${item}-${index}`}>{item}</span>)}
    </div>
  );
}

function Progress({ label, value }: { label: string; value: number }) {
  const safeValue = Math.max(0, Math.min(100, value));
  return (
    <div className="batch-progress">
      <span className="muted">{label}: {safeValue}%</span>
      <div className="progress-track">
        <div className="progress-fill" style={{ width: `${safeValue}%` }} />
      </div>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="metric-card">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function NumberField({ label, value, min, max, onChange }: { label: string; value: number; min: number; max: number; onChange: (value: number) => void }) {
  return (
    <label>
      {label}
      <input
        type="number"
        min={min}
        max={max}
        value={value}
        onChange={(event) => onChange(Number(event.target.value))}
      />
    </label>
  );
}

function RowFragment({ children }: { children: ReactNode }) {
  return <>{children}</>;
}

function shortId(value: string) {
  if (value.length <= 18) return value;
  return `${value.slice(0, 10)}...${value.slice(-6)}`;
}

function formatShortDate(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleTimeString("ru-RU", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

function gateStatusLabel(status: MvpGateResponse["status"]) {
  if (status === "ready") return "Готово";
  if (status === "warning") return "Предупреждение";
  return "Заблокировано";
}
