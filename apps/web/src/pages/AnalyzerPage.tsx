import { useEffect, useMemo, useState } from "react";

import {
  analyzeDecision,
  answerDrillItem,
  applyReviewAction,
  auditKnowledgeBaseBranchCandidatePlanQueue,
  activateKnowledgeBaseBuild,
  archiveKnowledgeBaseBuild,
  cancelBatchSolve,
  checkSolverCapability,
  compareKnowledgeBaseBuild,
  compareSolutions,
  createBatchFromSpotPack,
  createDrillSession,
  createKnowledgeBaseBuild,
  createBatchSolve,
  createSolveJob,
  createStudyMark,
  decideKnowledgeBaseSpotRoute,
  deleteStudyMark,
  generateSpotPack,
  getDrillSession,
  getKnowledgeBaseInventory,
  getKnowledgeBaseCoverageGaps,
  getKnowledgeBaseNextExpansions,
  getKnowledgeBaseActivationDecision,
  getKnowledgeBaseBranches,
  getKnowledgeBaseBranchCandidates,
  getKnowledgeBaseBranchCandidatePromotionPresets,
  getKnowledgeBaseBranchCandidatePromotionPresetRecommendation,
  getKnowledgeBaseBranchCandidatePlanQueueAuditApprovalDetail,
  getKnowledgeBaseBranchCandidateBuildStatus,
  getKnowledgeBaseBranchCandidateActivationDecision,
  getKnowledgeBaseBranchCandidateFailures,
  getKnowledgeBasePrimaryAudit,
  getKnowledgeBaseReadiness,
  getRealAnswer,
  getSolutionDetail,
  getSpotSolutionDetail,
  listStudyMarks,
  listActionLineTemplates,
  listRangeProfiles,
  listBatchSolves,
  listSpotPackItems,
  listSpotPackTemplates,
  listSpotPacks,
  listSpotLibraryConfigs,
  listKnowledgeBaseBuilds,
  listKnowledgeBaseEvents,
  listKnowledgeBaseScopes,
  listKnowledgeBaseBranchCandidatePlanQueueAuditApprovals,
  loadKnowledgeBaseBranchCandidatePlanQueue,
  loadDrillRecommendations,
  loadReviewQueue,
  loadStudyProgress,
  getHealth,
  getSolverStatus,
  listSpotLibrarySolutions,
  pauseBatchSolve,
  previewKnowledgeBaseExpansion,
  previewKnowledgeBaseBranchCandidatePromotion,
  promoteKnowledgeBaseBranchCandidate,
  previewSpotPack,
  resumeBatchSolve,
  restoreKnowledgeBaseBuild,
  rollbackKnowledgeBasePrimary,
  retryFailedBatchSolve,
  runSolveJob,
  runBatchSolve,
  runKnowledgeBaseBuild,
  runKnowledgeBaseBranchCandidateBuild,
  runKnowledgeBaseBranchCandidatePlanQueueBulkAction,
  retryKnowledgeBaseBranchCandidateFailures,
  runKnowledgeBaseSpotRouteAction,
  saveKnowledgeBaseBranchCandidatePromotionPlan,
  saveCurrentToSpotLibrary,
  searchSolutionLibrary,
  skipDrillItem,
} from "../api/client";
import type { ActionLineTemplateRead, BatchSolveRead, DecisionAnalysis, DrillAnswerResponse, DrillRecommendationRequest, DrillRecommendationResponse, DrillSessionResponse, KnowledgeBaseActivationDecisionResponse, KnowledgeBaseBranchCandidateBuildStatusResponse, KnowledgeBaseBranchCandidateFailuresResponse, KnowledgeBaseBranchCandidateListResponse, KnowledgeBaseBranchCandidatePromotionOverrides, KnowledgeBaseBranchCandidatePromotionPresetRecommendationResponse, KnowledgeBaseBranchCandidatePromotionPresetsResponse, KnowledgeBaseBranchCandidatePromotionPreviewResponse, KnowledgeBaseCandidatePlanQueueAuditApprovalDetailResponse, KnowledgeBaseCandidatePlanQueueAuditApprovalHistoryResponse, KnowledgeBaseCandidatePlanQueueAuditResponse, KnowledgeBaseCandidatePlanQueueBulkActionResponse, KnowledgeBaseCandidatePlanQueueResponse, KnowledgeBaseBranchMatchPreviewResponse, KnowledgeBaseBranchesResponse, KnowledgeBaseBuildCompareResponse, KnowledgeBaseBuildSummary, KnowledgeBaseCoverageGapsResponse, KnowledgeBaseEventRead, KnowledgeBaseExpansionPreviewResponse, KnowledgeBaseInventoryResponse, KnowledgeBaseNextExpansionsResponse, KnowledgeBasePrimaryAuditResponse, KnowledgeBaseReadinessResponse, KnowledgeBaseScopeRead, KnowledgeBaseSpotRouteAction, KnowledgeBaseSpotRouteDecisionResponse, Player, PokerSituation, RangeProfileRead, RealAnswerResponse, ReviewActionRequest, ReviewQueueRequest, ReviewQueueResponse, SolutionCompareResponse, SolutionDetailResponse, SolutionLibrarySearchItem, SolutionLibrarySearchRequest, SolutionLibrarySearchResponse, SolutionRecordRead, SolverCapability, SolverConfigRead, SolverStatus, SolveJobRead, SpotPackItemRead, SpotPackPreviewResponse, SpotPackRead, SpotPackTemplateRead, Street, StudyMarkRead, StudyProgressRequest, StudyProgressResponse } from "../api/types";
import { ActionHistoryEditor } from "../components/ActionHistoryEditor";
import { BatchSolvePanel } from "../components/BatchSolvePanel";
import { CardPicker } from "../components/CardPicker";
import { DrillRecommendationsPanel } from "../components/DrillRecommendationsPanel";
import { DrillSessionPanel } from "../components/DrillSessionPanel";
import { KnowledgeBasePanel } from "../components/KnowledgeBasePanel";
import { PlayerEditor } from "../components/PlayerEditor";
import { RealAnswerPanel } from "../components/RealAnswerPanel";
import { ResultPanel } from "../components/ResultPanel";
import { ReviewQueuePanel } from "../components/ReviewQueuePanel";
import { SolverSettingsEditor } from "../components/SolverSettingsEditor";
import { SolverStatusPanel } from "../components/SolverStatusPanel";
import { SolutionDetailPanel } from "../components/SolutionDetailPanel";
import { SolutionLibraryBrowser } from "../components/SolutionLibraryBrowser";
import { SpotPackBuilder, type SpotPackBatchFilters, type SpotPackFormState } from "../components/SpotPackBuilder";
import { SpotLibraryPanel } from "../components/SpotLibraryPanel";
import { StudyProgressPanel } from "../components/StudyProgressPanel";
import { defaultSolverSettings, presets } from "../presets";
import { healthLabels, jobStatusLabels, streetLabels } from "../utils/i18n";

const BOARD_COUNT_BY_STREET: Record<Street, number> = {
  preflop: 0,
  flop: 3,
  turn: 4,
  river: 5,
};

const defaultSituation = cloneSituation(presets[0].situation);

export function AnalyzerPage() {
  const [situation, setSituation] = useState<PokerSituation>(defaultSituation);
  const [solverSettings, setSolverSettings] = useState(defaultSolverSettings);
  const [analysis, setAnalysis] = useState<DecisionAnalysis | null>(null);
  const [realAnswer, setRealAnswer] = useState<RealAnswerResponse | null>(null);
  const [branchMatchPreview, setBranchMatchPreview] = useState<KnowledgeBaseBranchMatchPreviewResponse | null>(null);
  const [spotRouteDecision, setSpotRouteDecision] = useState<KnowledgeBaseSpotRouteDecisionResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [realAnswerMessage, setRealAnswerMessage] = useState<string | null>(null);
  const [jobError, setJobError] = useState<string | null>(null);
  const [solveJob, setSolveJob] = useState<SolveJobRead | null>(null);
  const [capability, setCapability] = useState<SolverCapability | null>(null);
  const [solverStatus, setSolverStatus] = useState<SolverStatus | null>(null);
  const [librarySolutions, setLibrarySolutions] = useState<SolutionRecordRead[]>([]);
  const [libraryConfigs, setLibraryConfigs] = useState<SolverConfigRead[]>([]);
  const [batchSolves, setBatchSolves] = useState<BatchSolveRead[]>([]);
  const [spotPacks, setSpotPacks] = useState<SpotPackRead[]>([]);
  const [spotPackTemplates, setSpotPackTemplates] = useState<SpotPackTemplateRead[]>([]);
  const [actionLineTemplates, setActionLineTemplates] = useState<ActionLineTemplateRead[]>([]);
  const [rangeProfiles, setRangeProfiles] = useState<RangeProfileRead[]>([]);
  const [kbScopes, setKbScopes] = useState<KnowledgeBaseScopeRead[]>([]);
  const [kbBuilds, setKbBuilds] = useState<KnowledgeBaseBuildSummary[]>([]);
  const [kbInventory, setKbInventory] = useState<KnowledgeBaseInventoryResponse | null>(null);
  const [kbExpansionPreview, setKbExpansionPreview] = useState<KnowledgeBaseExpansionPreviewResponse | null>(null);
  const [kbPrimaryAudit, setKbPrimaryAudit] = useState<KnowledgeBasePrimaryAuditResponse | null>(null);
  const [kbBuildCompare, setKbBuildCompare] = useState<KnowledgeBaseBuildCompareResponse | null>(null);
  const [kbActivationDecision, setKbActivationDecision] = useState<KnowledgeBaseActivationDecisionResponse | null>(null);
  const [kbEvents, setKbEvents] = useState<KnowledgeBaseEventRead[]>([]);
  const [kbCoverageGaps, setKbCoverageGaps] = useState<KnowledgeBaseCoverageGapsResponse | null>(null);
  const [kbNextExpansions, setKbNextExpansions] = useState<KnowledgeBaseNextExpansionsResponse | null>(null);
  const [kbBranches, setKbBranches] = useState<KnowledgeBaseBranchesResponse | null>(null);
  const [kbBranchCandidates, setKbBranchCandidates] = useState<KnowledgeBaseBranchCandidateListResponse | null>(null);
  const [kbPlanQueue, setKbPlanQueue] = useState<KnowledgeBaseCandidatePlanQueueResponse | null>(null);
  const [kbPlanQueueAudit, setKbPlanQueueAudit] = useState<KnowledgeBaseCandidatePlanQueueAuditResponse | null>(null);
  const [kbAuditApprovals, setKbAuditApprovals] = useState<KnowledgeBaseCandidatePlanQueueAuditApprovalHistoryResponse | null>(null);
  const [kbAuditApprovalDetail, setKbAuditApprovalDetail] = useState<KnowledgeBaseCandidatePlanQueueAuditApprovalDetailResponse | null>(null);
  const [kbPlanQueueBulkResult, setKbPlanQueueBulkResult] = useState<KnowledgeBaseCandidatePlanQueueBulkActionResponse | null>(null);
  const [kbPromotionPresets, setKbPromotionPresets] = useState<KnowledgeBaseBranchCandidatePromotionPresetsResponse | null>(null);
  const [kbPresetRecommendation, setKbPresetRecommendation] = useState<KnowledgeBaseBranchCandidatePromotionPresetRecommendationResponse | null>(null);
  const [kbCandidatePromotionPreview, setKbCandidatePromotionPreview] = useState<KnowledgeBaseBranchCandidatePromotionPreviewResponse | null>(null);
  const [kbCandidateBuildStatus, setKbCandidateBuildStatus] = useState<KnowledgeBaseBranchCandidateBuildStatusResponse | null>(null);
  const [kbCandidateFailures, setKbCandidateFailures] = useState<KnowledgeBaseBranchCandidateFailuresResponse | null>(null);
  const [kbReadiness, setKbReadiness] = useState<Record<string, KnowledgeBaseReadinessResponse>>({});
  const [solutionSearchResult, setSolutionSearchResult] = useState<SolutionLibrarySearchResponse | null>(null);
  const [solutionDetail, setSolutionDetail] = useState<SolutionDetailResponse | null>(null);
  const [solutionComparison, setSolutionComparison] = useState<SolutionCompareResponse | null>(null);
  const [studyMarks, setStudyMarks] = useState<StudyMarkRead[]>([]);
  const [reviewQueue, setReviewQueue] = useState<ReviewQueueResponse | null>(null);
  const [studyProgress, setStudyProgress] = useState<StudyProgressResponse | null>(null);
  const [drillRecommendations, setDrillRecommendations] = useState<DrillRecommendationResponse | null>(null);
  const [drillSession, setDrillSession] = useState<DrillSessionResponse | null>(null);
  const [drillAnswer, setDrillAnswer] = useState<DrillAnswerResponse | null>(null);
  const [spotPackPreview, setSpotPackPreview] = useState<SpotPackPreviewResponse | null>(null);
  const [spotPackItems, setSpotPackItems] = useState<SpotPackItemRead[]>([]);
  const [libraryMessage, setLibraryMessage] = useState<string | null>(null);
  const [batchMessage, setBatchMessage] = useState<string | null>(null);
  const [kbMessage, setKbMessage] = useState<string | null>(null);
  const [spotPackMessage, setSpotPackMessage] = useState<string | null>(null);
  const [solutionSearchMessage, setSolutionSearchMessage] = useState<string | null>(null);
  const [solutionDetailMessage, setSolutionDetailMessage] = useState<string | null>(null);
  const [reviewQueueMessage, setReviewQueueMessage] = useState<string | null>(null);
  const [studyProgressMessage, setStudyProgressMessage] = useState<string | null>(null);
  const [drillRecommendationsMessage, setDrillRecommendationsMessage] = useState<string | null>(null);
  const [drillSessionMessage, setDrillSessionMessage] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isRealAnswerBusy, setIsRealAnswerBusy] = useState(false);
  const [isBranchPreviewBusy, setIsBranchPreviewBusy] = useState(false);
  const [isQueueing, setIsQueueing] = useState(false);
  const [isRunningJob, setIsRunningJob] = useState(false);
  const [isSavingLibrary, setIsSavingLibrary] = useState(false);
  const [isBatchBusy, setIsBatchBusy] = useState(false);
  const [isKbBusy, setIsKbBusy] = useState(false);
  const [isSearchingSolutions, setIsSearchingSolutions] = useState(false);
  const [isLoadingSolutionDetail, setIsLoadingSolutionDetail] = useState(false);
  const [isStudyBusy, setIsStudyBusy] = useState(false);
  const [isReviewBusy, setIsReviewBusy] = useState(false);
  const [isStudyProgressBusy, setIsStudyProgressBusy] = useState(false);
  const [isDrillRecommendationsBusy, setIsDrillRecommendationsBusy] = useState(false);
  const [isDrillSessionBusy, setIsDrillSessionBusy] = useState(false);
  const [health, setHealth] = useState<"checking" | "ok" | "offline">("checking");
  const [realAnswerAutoQueue, setRealAnswerAutoQueue] = useState(true);
  const [realAnswerAllowFallback, setRealAnswerAllowFallback] = useState(true);
  const [realAnswerAllowSimilar, setRealAnswerAllowSimilar] = useState(true);
  const [realAnswerQueueIfSimilar, setRealAnswerQueueIfSimilar] = useState(false);
  const [realAnswerMinSimilarity, setRealAnswerMinSimilarity] = useState(0.65);

  useEffect(() => {
    getHealth()
      .then(() => setHealth("ok"))
      .catch(() => setHealth("offline"));
    getSolverStatus()
      .then(setSolverStatus)
      .catch(() => setSolverStatus(null));
    listSpotLibrarySolutions()
      .then(setLibrarySolutions)
      .catch(() => setLibrarySolutions([]));
    listSpotLibraryConfigs()
      .then(setLibraryConfigs)
      .catch(() => setLibraryConfigs([]));
    listKnowledgeBaseScopes()
      .then(setKbScopes)
      .catch(() => setKbScopes([]));
    listKnowledgeBaseBuilds()
      .then(setKbBuilds)
      .catch(() => setKbBuilds([]));
    getKnowledgeBaseInventory()
      .then(setKbInventory)
      .catch(() => setKbInventory(null));
    listKnowledgeBaseEvents(10)
      .then(setKbEvents)
      .catch(() => setKbEvents([]));
    getKnowledgeBaseCoverageGaps()
      .then(setKbCoverageGaps)
      .catch(() => setKbCoverageGaps(null));
    getKnowledgeBaseNextExpansions()
      .then(setKbNextExpansions)
      .catch(() => setKbNextExpansions(null));
    getKnowledgeBaseBranches()
      .then(setKbBranches)
      .catch(() => setKbBranches(null));
    getKnowledgeBaseBranchCandidates()
      .then(setKbBranchCandidates)
      .catch(() => setKbBranchCandidates(null));
    getKnowledgeBaseBranchCandidatePromotionPresets()
      .then(setKbPromotionPresets)
      .catch(() => setKbPromotionPresets(null));
    listBatchSolves()
      .then(setBatchSolves)
      .catch(() => setBatchSolves([]));
    listSpotPacks()
      .then(setSpotPacks)
      .catch(() => setSpotPacks([]));
    listSpotPackTemplates()
      .then(setSpotPackTemplates)
      .catch(() => setSpotPackTemplates([]));
    listActionLineTemplates()
      .then(setActionLineTemplates)
      .catch(() => setActionLineTemplates([]));
    listRangeProfiles()
      .then(setRangeProfiles)
      .catch(() => setRangeProfiles([]));
  }, []);

  useEffect(() => {
    const timer = window.setInterval(() => {
      listBatchSolves()
        .then(setBatchSolves)
        .catch(() => undefined);
    }, 5000);
    return () => window.clearInterval(timer);
  }, []);

  const selectedHeroCards = situation.hero_cards;
  const selectedBoardCards = situation.board_cards;
  const expectedBoardCount = BOARD_COUNT_BY_STREET[situation.street];

  const formWarnings = useMemo(() => {
    const warnings: string[] = [];
    if (situation.hero_cards.length !== 2) warnings.push("У героя должно быть ровно 2 карты.");
    if (situation.board_cards.length !== expectedBoardCount) {
      warnings.push(`${streetLabels[situation.street]}: нужно карт на столе: ${expectedBoardCount}.`);
    }
    if (situation.players.filter((player) => player.is_active).length < 2) {
      warnings.push("Нужно минимум 2 активных игрока.");
    }
    return warnings;
  }, [expectedBoardCount, situation]);

  useEffect(() => {
    let cancelled = false;
    checkSolverCapability(situation, solverSettings)
      .then((result) => {
        if (!cancelled) setCapability(result);
      })
      .catch(() => {
        if (!cancelled) {
          setCapability({
            can_solve: false,
            reason: "Не удалось проверить доступность solver.",
            solver_name: "fake_external_solver",
            supported_scope: {},
          });
        }
      });
    return () => {
      cancelled = true;
    };
  }, [situation, solverSettings]);

  function patchSituation(patch: Partial<PokerSituation>) {
    setSituation((current) => ({ ...current, ...patch }));
  }

  function updateStreet(street: Street) {
    const expectedCards = BOARD_COUNT_BY_STREET[street];
    setSituation((current) => ({
      ...current,
      street,
      board_cards: current.board_cards.slice(0, expectedCards),
      action_history: current.action_history.map((action) => ({ ...action, street })),
    }));
  }

  function updatePlayers(players: Player[]) {
    setSituation((current) => ({ ...current, players }));
  }

  function loadPreset(id: string) {
    const preset = presets.find((item) => item.id === id);
    if (!preset) return;
    setSituation(cloneSituation(preset.situation));
    setAnalysis(null);
    setError(null);
  }

  async function handleAnalyze() {
    setIsLoading(true);
    setError(null);
    try {
      const result = await analyzeDecision(situation, solverSettings);
      setAnalysis(result);
    } catch (caught) {
      setAnalysis(null);
      setError(caught instanceof Error ? caught.message : "Неизвестная ошибка анализа.");
    } finally {
      setIsLoading(false);
    }
  }

  async function handleRealAnswer() {
    setIsRealAnswerBusy(true);
    setRealAnswerMessage(null);
    try {
      const answer = await getRealAnswer({
        situation,
        settings: solverSettings,
        solver_kind: "fake_external_solver",
        config_name: "manual-real-answer",
        auto_queue: realAnswerAutoQueue,
        allow_mock_fallback: realAnswerAllowFallback,
        allow_similar: realAnswerAllowSimilar,
        queue_if_similar: realAnswerQueueIfSimilar,
        min_similarity: realAnswerMinSimilarity,
      });
      setRealAnswer(answer);
      setRealAnswerMessage(answer.message);
      if (answer.analysis) {
        setAnalysis(answer.analysis);
      }
      if (answer.job) {
        setSolveJob(answer.job);
      }
      if (answer.detail) {
        setSolutionDetail(answer.detail);
      }
    } catch (caught) {
      setRealAnswer(null);
      setRealAnswerMessage(caught instanceof Error ? caught.message : "Не удалось получить real answer.");
    } finally {
      setIsRealAnswerBusy(false);
    }
  }

  async function handleBranchMatchPreview() {
    setIsBranchPreviewBusy(true);
    setRealAnswerMessage(null);
    try {
      const route = await decideKnowledgeBaseSpotRoute({
        situation,
        settings: solverSettings,
        solver_kind: "fake_external_solver",
        config_name: "manual-real-answer",
        auto_queue: realAnswerAutoQueue,
        allow_mock_fallback: realAnswerAllowFallback,
        allow_similar: realAnswerAllowSimilar,
        queue_if_similar: realAnswerQueueIfSimilar,
        min_similarity: realAnswerMinSimilarity,
      });
      setSpotRouteDecision(route);
      setBranchMatchPreview(route.preview);
      if (route.job) {
        setSolveJob(route.job);
      }
    } catch (caught) {
      setBranchMatchPreview(null);
      setSpotRouteDecision(null);
      setRealAnswerMessage(caught instanceof Error ? caught.message : "Не удалось проверить ветку базы знаний.");
    } finally {
      setIsBranchPreviewBusy(false);
    }
  }

  async function handleSpotRouteAction(action: KnowledgeBaseSpotRouteAction) {
    setIsRealAnswerBusy(true);
    setRealAnswerMessage(null);
    try {
      const result = await runKnowledgeBaseSpotRouteAction({
        action,
        situation,
        settings: solverSettings,
        solver_kind: "fake_external_solver",
        config_name: "manual-route-action",
        auto_queue: false,
        allow_mock_fallback: false,
        allow_similar: action === "use_similar_with_warning" || realAnswerAllowSimilar,
        queue_if_similar: false,
        min_similarity: realAnswerMinSimilarity,
      });
      setSpotRouteDecision(result.decision);
      setBranchMatchPreview(result.decision.preview);
      setRealAnswerMessage(result.message);
      if (result.answer) {
        setRealAnswer(result.answer);
        if (result.answer.analysis) {
          setAnalysis(result.answer.analysis);
        }
        if (result.answer.detail) {
          setSolutionDetail(result.answer.detail);
        }
      }
      if (result.job) {
        setSolveJob(result.job);
      }
      if (result.saved_candidate) {
        setKbBranchCandidates(await getKnowledgeBaseBranchCandidates());
      }
    } catch (caught) {
      setRealAnswerMessage(caught instanceof Error ? caught.message : "Не удалось выполнить действие маршрута.");
    } finally {
      setIsRealAnswerBusy(false);
    }
  }

  async function handleQueueSolve() {
    setIsQueueing(true);
    setJobError(null);
    try {
      const job = await createSolveJob(situation, "texas_solver", solverSettings);
      setSolveJob(job);
    } catch (caught) {
      setSolveJob(null);
      setJobError(caught instanceof Error ? caught.message : "Неизвестная ошибка постановки задачи.");
    } finally {
      setIsQueueing(false);
    }
  }

  async function handleRunSolveJob() {
    if (!solveJob) return;
    setIsRunningJob(true);
    setJobError(null);
    try {
      const job = await runSolveJob(solveJob.id);
      setSolveJob(job);
      if (job.status === "done") {
        const refreshed = await analyzeDecision(situation, solverSettings);
        setAnalysis(refreshed);
      }
      if (job.status === "failed") {
        setJobError(job.error ?? "Solver не смог выполнить расчет.");
      }
    } catch (caught) {
      setJobError(caught instanceof Error ? caught.message : "Неизвестная ошибка запуска solver.");
    } finally {
      setIsRunningJob(false);
    }
  }

  async function handleSaveToLibrary() {
    if (!analysis) return;
    setIsSavingLibrary(true);
    setLibraryMessage(null);
    try {
      const saved = await saveCurrentToSpotLibrary(situation, solverSettings, analysis);
      setLibraryMessage(`Сохранено: ${saved.solution.solution_id}`);
      const refreshed = await listSpotLibrarySolutions();
      setLibrarySolutions(refreshed);
      const configs = await listSpotLibraryConfigs();
      setLibraryConfigs(configs);
    } catch (caught) {
      setLibraryMessage(caught instanceof Error ? caught.message : "Не удалось сохранить решение.");
    } finally {
      setIsSavingLibrary(false);
    }
  }

  async function handleCreateBatch() {
    if (librarySolutions.length === 0 || libraryConfigs.length === 0) return;
    setIsBatchBusy(true);
    setBatchMessage(null);
    try {
      const spotIds = Array.from(new Set(librarySolutions.map((solution) => solution.spot_id)));
      const configId = libraryConfigs[0].config_id;
      const batch = await createBatchSolve("UI saved spots", spotIds, configId);
      setBatchMessage(`Batch создан: #${batch.id}`);
      setBatchSolves(await listBatchSolves());
    } catch (caught) {
      setBatchMessage(caught instanceof Error ? caught.message : "Не удалось создать batch.");
    } finally {
      setIsBatchBusy(false);
    }
  }

  async function handleRunBatch(batchId: number) {
    setIsBatchBusy(true);
    setBatchMessage(null);
    try {
      const batch = await runBatchSolve(batchId, 5);
      setBatchMessage(`Batch #${batch.id}: ${batch.status}`);
      setBatchSolves(await listBatchSolves());
      setLibrarySolutions(await listSpotLibrarySolutions());
    } catch (caught) {
      setBatchMessage(caught instanceof Error ? caught.message : "Не удалось запустить batch.");
    } finally {
      setIsBatchBusy(false);
    }
  }

  async function handleBatchAction(action: (batchId: number) => Promise<BatchSolveRead>, batchId: number, message: string) {
    setIsBatchBusy(true);
    setBatchMessage(null);
    try {
      const batch = await action(batchId);
      setBatchMessage(`${message}: #${batch.id}`);
      setBatchSolves(await listBatchSolves());
      setLibrarySolutions(await listSpotLibrarySolutions());
    } catch (caught) {
      setBatchMessage(caught instanceof Error ? caught.message : "Не удалось выполнить действие batch.");
    } finally {
      setIsBatchBusy(false);
    }
  }

  async function handleGenerateSpotPack(form: SpotPackFormState) {
    setIsBatchBusy(true);
    setSpotPackMessage(null);
    try {
      const summary = await generateSpotPack({
        name: form.name,
        position_family: form.positionFamily,
        street: form.street,
        config_id: form.configId,
        stack_bb: form.stackBb,
        pot_bb: form.potBb,
        board_textures: form.boardTextures,
        hero_buckets: form.heroBuckets,
        runout_textures: form.runoutTextures,
        max_boards: form.maxBoards,
        max_runouts_per_board: form.maxRunoutsPerBoard,
        hands_per_board: form.handsPerBoard,
        action_line_template_id: form.actionLineTemplateId || null,
        action_line_tags: form.actionLineTags,
        range_profile_id: form.rangeProfileId || null,
      });
      setSpotPackMessage(`Pack создан: ${summary.pack.total_count} spots`);
      setSpotPacks(await listSpotPacks());
    } catch (caught) {
      setSpotPackMessage(caught instanceof Error ? caught.message : "Не удалось создать spot pack.");
    } finally {
      setIsBatchBusy(false);
    }
  }

  async function handlePreviewSpotPack(form: SpotPackFormState) {
    setIsBatchBusy(true);
    setSpotPackMessage(null);
    try {
      const preview = await previewSpotPack({
        name: form.name,
        position_family: form.positionFamily,
        street: form.street,
        config_id: form.configId,
        stack_bb: form.stackBb,
        pot_bb: form.potBb,
        board_textures: form.boardTextures,
        hero_buckets: form.heroBuckets,
        runout_textures: form.runoutTextures,
        max_boards: form.maxBoards,
        max_runouts_per_board: form.maxRunoutsPerBoard,
        hands_per_board: form.handsPerBoard,
        action_line_template_id: form.actionLineTemplateId || null,
        action_line_tags: form.actionLineTags,
        range_profile_id: form.rangeProfileId || null,
      });
      setSpotPackPreview(preview);
      setSpotPackMessage(`Preview: ${preview.quality.total_spots} spots`);
    } catch (caught) {
      setSpotPackPreview(null);
      setSpotPackMessage(caught instanceof Error ? caught.message : "Не удалось собрать preview spot pack.");
    } finally {
      setIsBatchBusy(false);
    }
  }

  async function handleCreateBatchFromPack(packId: string, configId: string, filters: SpotPackBatchFilters) {
    setIsBatchBusy(true);
    setSpotPackMessage(null);
    try {
      const batch = await createBatchFromSpotPack(
        packId,
        configId,
        filters.boardTags,
        filters.heroTags,
        filters.runoutTags,
        filters.actionLineTags,
        filters.rangeProfileIds,
        filters.street,
        filters.nodePath,
      );
      setSpotPackMessage(`Batch из pack создан: #${batch.id}`);
      setBatchSolves(await listBatchSolves());
    } catch (caught) {
      setSpotPackMessage(caught instanceof Error ? caught.message : "Не удалось создать batch из pack.");
    } finally {
      setIsBatchBusy(false);
    }
  }

  async function handleLoadSpotPackItems(packId: string) {
    setIsBatchBusy(true);
    setSpotPackMessage(null);
    try {
      const items = await listSpotPackItems(packId, { limit: 20 });
      setSpotPackItems(items);
      setSpotPackMessage(`Загружено items: ${items.length}`);
    } catch (caught) {
      setSpotPackItems([]);
      setSpotPackMessage(caught instanceof Error ? caught.message : "Не удалось загрузить items pack.");
    } finally {
      setIsBatchBusy(false);
    }
  }

  async function handleCreateKnowledgeBaseBuild(scopeId: string, configId: string, name: string) {
    setIsKbBusy(true);
    setKbMessage(null);
    try {
      const build = await createKnowledgeBaseBuild({ scope_id: scopeId, config_id: configId, name });
      setKbMessage(`KB build создан: ${build.build.build_id}`);
      await refreshKnowledgeBaseState();
      setSpotPacks(await listSpotPacks());
      setBatchSolves(await listBatchSolves());
    } catch (caught) {
      setKbMessage(caught instanceof Error ? caught.message : "Не удалось создать KB build.");
    } finally {
      setIsKbBusy(false);
    }
  }

  async function refreshKnowledgeBaseState() {
    const [builds, inventory, events, gaps, nextExpansions, branches, branchCandidates, promotionPresets] = await Promise.all([
      listKnowledgeBaseBuilds(),
      getKnowledgeBaseInventory(),
      listKnowledgeBaseEvents(10),
      getKnowledgeBaseCoverageGaps(),
      getKnowledgeBaseNextExpansions(),
      getKnowledgeBaseBranches(),
      getKnowledgeBaseBranchCandidates(),
      getKnowledgeBaseBranchCandidatePromotionPresets(),
    ]);
    setKbBuilds(builds);
    setKbInventory(inventory);
    setKbEvents(events);
    setKbCoverageGaps(gaps);
    setKbNextExpansions(nextExpansions);
    setKbBranches(branches);
    setKbBranchCandidates(branchCandidates);
    setKbPromotionPresets(promotionPresets);
    const readinessPairs = await Promise.all(
      builds.slice(0, 8).map(async (summary) => {
        try {
          return [summary.build.build_id, await getKnowledgeBaseReadiness(summary.build.build_id)] as const;
        } catch {
          return null;
        }
      }),
    );
    setKbReadiness(Object.fromEntries(readinessPairs.filter((item): item is readonly [string, KnowledgeBaseReadinessResponse] => Boolean(item))));
  }

  async function handleAuditKnowledgeBasePrimary() {
    setIsKbBusy(true);
    setKbMessage(null);
    try {
      const audit = await getKnowledgeBasePrimaryAudit();
      setKbPrimaryAudit(audit);
      setKbBuildCompare(audit.compare_to_previous ?? null);
      setKbEvents(await listKnowledgeBaseEvents(10));
      setKbMessage(`Primary audit: ${audit.status}`);
    } catch (caught) {
      setKbPrimaryAudit(null);
      setKbMessage(caught instanceof Error ? caught.message : "Не удалось выполнить аудит primary KB.");
    } finally {
      setIsKbBusy(false);
    }
  }

  async function handleCompareKnowledgeBaseBuilds(buildId: string, otherBuildId: string) {
    setIsKbBusy(true);
    setKbMessage(null);
    try {
      const comparison = await compareKnowledgeBaseBuild(buildId, otherBuildId);
      setKbBuildCompare(comparison);
      setKbMessage(`KB compare: ${comparison.recommendation}`);
    } catch (caught) {
      setKbBuildCompare(null);
      setKbMessage(caught instanceof Error ? caught.message : "Не удалось сравнить KB builds.");
    } finally {
      setIsKbBusy(false);
    }
  }

  async function handleLoadKnowledgeBaseActivationDecision(buildId: string) {
    setIsKbBusy(true);
    setKbMessage(null);
    try {
      const decision = await getKnowledgeBaseActivationDecision(buildId);
      setKbActivationDecision(decision);
      setKbBuildCompare(decision.compare_to_primary ?? null);
      setKbMessage(`Activation decision: ${decision.decision}`);
    } catch (caught) {
      setKbActivationDecision(null);
      setKbMessage(caught instanceof Error ? caught.message : "Не удалось загрузить activation decision.");
    } finally {
      setIsKbBusy(false);
    }
  }

  async function handleLoadKnowledgeBaseNextExpansions(configId?: string) {
    setIsKbBusy(true);
    setKbMessage(null);
    try {
      const [gaps, nextExpansions] = await Promise.all([getKnowledgeBaseCoverageGaps(), getKnowledgeBaseNextExpansions(configId)]);
      setKbCoverageGaps(gaps);
      setKbNextExpansions(nextExpansions);
      setKbMessage(`Next expansions: ${nextExpansions.recommendations.length}`);
    } catch (caught) {
      setKbMessage(caught instanceof Error ? caught.message : "Не удалось загрузить план расширения KB.");
    } finally {
      setIsKbBusy(false);
    }
  }

  async function handleRollbackKnowledgeBasePrimary() {
    setIsKbBusy(true);
    setKbMessage(null);
    try {
      const inventory = await rollbackKnowledgeBasePrimary({ reason: "Manual rollback from Knowledge Base panel" });
      setKbInventory(inventory);
      setKbPrimaryAudit(null);
      setKbBuildCompare(null);
      setKbMessage(`Primary rollback complete: ${inventory.primary_build_id}`);
      await refreshKnowledgeBaseState();
    } catch (caught) {
      setKbMessage(caught instanceof Error ? caught.message : "Не удалось откатить primary KB.");
    } finally {
      setIsKbBusy(false);
    }
  }

  async function handleRunKnowledgeBaseBuild(buildId: string, maxItems: number) {
    setIsKbBusy(true);
    setKbMessage(null);
    try {
      const build = await runKnowledgeBaseBuild(buildId, maxItems);
      setKbMessage(`KB build обновлен: solved ${build.build.solved_count}/${build.build.planned_count}`);
      await refreshKnowledgeBaseState();
      setLibrarySolutions(await listSpotLibrarySolutions());
      setBatchSolves(await listBatchSolves());
    } catch (caught) {
      setKbMessage(caught instanceof Error ? caught.message : "Не удалось запустить KB build.");
    } finally {
      setIsKbBusy(false);
    }
  }

  async function handleArchiveKnowledgeBaseBuild(buildId: string) {
    setIsKbBusy(true);
    setKbMessage(null);
    try {
      const build = await archiveKnowledgeBaseBuild(buildId);
      setKbMessage(`KB build archived: ${build.build.build_id}`);
      await refreshKnowledgeBaseState();
    } catch (caught) {
      setKbMessage(caught instanceof Error ? caught.message : "Не удалось архивировать KB build.");
    } finally {
      setIsKbBusy(false);
    }
  }

  async function handleRestoreKnowledgeBaseBuild(buildId: string) {
    setIsKbBusy(true);
    setKbMessage(null);
    try {
      const build = await restoreKnowledgeBaseBuild(buildId);
      setKbMessage(`KB build restored: ${build.build.build_id}`);
      await refreshKnowledgeBaseState();
    } catch (caught) {
      setKbMessage(caught instanceof Error ? caught.message : "Не удалось восстановить KB build.");
    } finally {
      setIsKbBusy(false);
    }
  }

  async function handleActivateKnowledgeBaseBuild(buildId: string) {
    setIsKbBusy(true);
    setKbMessage(null);
    try {
      const inventory = await activateKnowledgeBaseBuild(buildId);
      setKbInventory(inventory);
      setKbMessage(`KB build activated: ${buildId}`);
      await refreshKnowledgeBaseState();
    } catch (caught) {
      setKbMessage(caught instanceof Error ? caught.message : "Не удалось активировать KB build.");
    } finally {
      setIsKbBusy(false);
    }
  }

  async function handlePreviewKnowledgeBaseExpansion(scopeId: string, configId: string, name: string) {
    setIsKbBusy(true);
    setKbMessage(null);
    try {
      const preview = await previewKnowledgeBaseExpansion({ scope_id: scopeId, config_id: configId, name });
      setKbExpansionPreview(preview);
      setKbMessage(`Expansion preview: new ${preview.new_spot_count}, existing ${preview.existing_spot_count}, solved ${preview.solved_count}`);
    } catch (caught) {
      setKbExpansionPreview(null);
      setKbMessage(caught instanceof Error ? caught.message : "Не удалось собрать KB expansion preview.");
    } finally {
      setIsKbBusy(false);
    }
  }

  async function handlePreviewBranchCandidatePromotion(candidateId: string, configId: string, overrides?: KnowledgeBaseBranchCandidatePromotionOverrides) {
    setIsKbBusy(true);
    setKbMessage(null);
    try {
      const preview = await previewKnowledgeBaseBranchCandidatePromotion(candidateId, { config_id: configId, ...(overrides ?? {}) });
      setKbCandidatePromotionPreview(preview);
      setKbMessage(`Candidate promotion preview: ${preview.can_promote ? "ready" : "blocked"}`);
    } catch (caught) {
      setKbCandidatePromotionPreview(null);
      setKbMessage(caught instanceof Error ? caught.message : "Не удалось собрать preview promotion candidate.");
    } finally {
      setIsKbBusy(false);
    }
  }

  async function handleLoadCandidatePresetRecommendation(candidateId: string, configId: string) {
    setIsKbBusy(true);
    setKbMessage(null);
    try {
      const recommendation = await getKnowledgeBaseBranchCandidatePromotionPresetRecommendation(candidateId, configId);
      setKbPresetRecommendation(recommendation);
      setKbMessage(`Preset recommendation: ${recommendation.recommended_preset_id ?? "none"}`);
    } catch (caught) {
      setKbPresetRecommendation(null);
      setKbMessage(caught instanceof Error ? caught.message : "Не удалось подобрать preset для candidate.");
    } finally {
      setIsKbBusy(false);
    }
  }

  async function handleLoadCandidatePlanQueue(configId: string, includePromoted: boolean) {
    setIsKbBusy(true);
    setKbMessage(null);
    try {
      const queue = await loadKnowledgeBaseBranchCandidatePlanQueue({ config_id: configId, include_promoted: includePromoted, include_rejected: false, limit: 25 });
      setKbPlanQueue(queue);
      setKbMessage(`Plan queue: ready ${queue.ready_count}, blocked ${queue.blocked_count}, needs plan ${queue.needs_plan_count}`);
    } catch (caught) {
      setKbPlanQueue(null);
      setKbMessage(caught instanceof Error ? caught.message : "Не удалось загрузить plan queue.");
    } finally {
      setIsKbBusy(false);
    }
  }

  async function handleRunCandidatePlanQueueBulkAction(configId: string, action: "preview_ready" | "promote_ready" | "run_promoted_smoke", limit: number, includePromoted: boolean, auditToken?: string | null) {
    setIsKbBusy(true);
    setKbMessage(null);
    try {
      const result = await runKnowledgeBaseBranchCandidatePlanQueueBulkAction({
        config_id: configId,
        action,
        limit,
        include_promoted: includePromoted,
        stop_on_error: true,
        audit_token: auditToken ?? null,
      });
      setKbPlanQueueBulkResult(result);
      if (action !== "preview_ready") setKbPlanQueueAudit(null);
      setKbMessage(`Bulk ${action}: processed ${result.processed_count}, done ${result.done_count}, failed ${result.failed_count}`);
      await refreshKnowledgeBaseState();
      setKbPlanQueue(await loadKnowledgeBaseBranchCandidatePlanQueue({ config_id: configId, include_promoted: includePromoted || action === "run_promoted_smoke", include_rejected: false, limit: 25 }));
      setBatchSolves(await listBatchSolves());
    } catch (caught) {
      setKbMessage(caught instanceof Error ? caught.message : "Не удалось выполнить bulk action.");
    } finally {
      setIsKbBusy(false);
    }
  }

  async function handleAuditCandidatePlanQueue(configId: string, intendedAction: "preview_ready" | "promote_ready" | "run_promoted_smoke", limit: number, includePromoted: boolean) {
    setIsKbBusy(true);
    setKbMessage(null);
    try {
      const audit = await auditKnowledgeBaseBranchCandidatePlanQueue({
        config_id: configId,
        intended_action: intendedAction,
        include_promoted: includePromoted,
        include_rejected: false,
        limit,
      });
      setKbPlanQueueAudit(audit);
      setKbPlanQueue(audit.queue);
      setKbMessage(`Queue audit: ${audit.status} / ${audit.recommendation}`);
      setKbEvents(await listKnowledgeBaseEvents(10));
    } catch (caught) {
      setKbPlanQueueAudit(null);
      setKbMessage(caught instanceof Error ? caught.message : "Не удалось выполнить audit очереди.");
    } finally {
      setIsKbBusy(false);
    }
  }

  async function handleLoadCandidateAuditApprovals(intendedAction?: string, activeOnly = false) {
    setIsKbBusy(true);
    setKbMessage(null);
    try {
      const approvals = await listKnowledgeBaseBranchCandidatePlanQueueAuditApprovals({
        limit: 50,
        intended_action: intendedAction || undefined,
        active_only: activeOnly,
      });
      setKbAuditApprovals(approvals);
      setKbMessage(`Audit approvals: active ${approvals.active_count}, used ${approvals.used_count}, expired ${approvals.expired_count}`);
    } catch (caught) {
      setKbAuditApprovals(null);
      setKbMessage(caught instanceof Error ? caught.message : "Не удалось загрузить audit approvals.");
    } finally {
      setIsKbBusy(false);
    }
  }

  async function handleInspectCandidateAuditApproval(token: string) {
    setIsKbBusy(true);
    setKbMessage(null);
    try {
      const detail = await getKnowledgeBaseBranchCandidatePlanQueueAuditApprovalDetail(token);
      setKbAuditApprovalDetail(detail);
      setKbMessage(`Approval detail: events ${detail.related_events.length}, bulk ${detail.bulk_events.length}`);
    } catch (caught) {
      setKbAuditApprovalDetail(null);
      setKbMessage(caught instanceof Error ? caught.message : "Не удалось загрузить approval detail.");
    } finally {
      setIsKbBusy(false);
    }
  }

  async function handleSaveCandidatePromotionPlan(candidateId: string, presetId: string | null, overrides: KnowledgeBaseBranchCandidatePromotionOverrides, notes: string | null) {
    setIsKbBusy(true);
    setKbMessage(null);
    try {
      const candidate = await saveKnowledgeBaseBranchCandidatePromotionPlan(candidateId, { preset_id: presetId, overrides, notes });
      setKbMessage(`Promotion plan saved: ${candidate.promotion_preset_id ?? "custom"}`);
      setKbBranchCandidates(await getKnowledgeBaseBranchCandidates());
      if (kbCandidatePromotionPreview?.candidate.candidate_id === candidateId) {
        setKbCandidatePromotionPreview({ ...kbCandidatePromotionPreview, candidate });
      }
    } catch (caught) {
      setKbMessage(caught instanceof Error ? caught.message : "Не удалось сохранить promotion plan.");
    } finally {
      setIsKbBusy(false);
    }
  }

  async function handlePromoteBranchCandidate(candidateId: string, configId: string, overrides?: KnowledgeBaseBranchCandidatePromotionOverrides) {
    setIsKbBusy(true);
    setKbMessage(null);
    try {
      const promoted = await promoteKnowledgeBaseBranchCandidate(candidateId, {
        config_id: configId,
        ...(overrides ?? {}),
        auto_run: false,
        max_items: 5,
      });
      setKbCandidatePromotionPreview(promoted.preview);
      setKbMessage(promoted.message + ` ${promoted.build.build.build_id}`);
      setKbCandidateBuildStatus(await getKnowledgeBaseBranchCandidateBuildStatus(candidateId));
      await refreshKnowledgeBaseState();
      setSpotPacks(await listSpotPacks());
      setBatchSolves(await listBatchSolves());
    } catch (caught) {
      setKbMessage(caught instanceof Error ? caught.message : "Не удалось promote candidate в KB build.");
    } finally {
      setIsKbBusy(false);
    }
  }

  async function handleLoadCandidateBuildStatus(candidateId: string) {
    setIsKbBusy(true);
    setKbMessage(null);
    try {
      const status = await getKnowledgeBaseBranchCandidateBuildStatus(candidateId);
      setKbCandidateBuildStatus(status);
      setKbMessage(`Candidate build status: ${status.next_action}`);
    } catch (caught) {
      setKbCandidateBuildStatus(null);
      setKbMessage(caught instanceof Error ? caught.message : "Не удалось загрузить status candidate build.");
    } finally {
      setIsKbBusy(false);
    }
  }

  async function handleRunCandidateBuild(candidateId: string, mode: "smoke" | "chunk" | "full") {
    setIsKbBusy(true);
    setKbMessage(null);
    try {
      const status = await runKnowledgeBaseBranchCandidateBuild(candidateId, { mode });
      setKbCandidateBuildStatus(status);
      setKbMessage(`Candidate build run: ${status.next_action}`);
      await refreshKnowledgeBaseState();
      setLibrarySolutions(await listSpotLibrarySolutions());
      setBatchSolves(await listBatchSolves());
    } catch (caught) {
      setKbMessage(caught instanceof Error ? caught.message : "Не удалось запустить candidate build.");
    } finally {
      setIsKbBusy(false);
    }
  }

  async function handleLoadCandidateActivationDecision(candidateId: string) {
    setIsKbBusy(true);
    setKbMessage(null);
    try {
      const status = await getKnowledgeBaseBranchCandidateActivationDecision(candidateId);
      setKbCandidateBuildStatus(status);
      setKbActivationDecision(status.activation_decision ?? null);
      setKbMessage(`Candidate activation: ${status.activation_decision?.decision ?? status.next_action}`);
    } catch (caught) {
      setKbMessage(caught instanceof Error ? caught.message : "Не удалось загрузить activation decision candidate.");
    } finally {
      setIsKbBusy(false);
    }
  }

  async function handleInspectCandidateFailures(candidateId: string) {
    setIsKbBusy(true);
    setKbMessage(null);
    try {
      const failures = await getKnowledgeBaseBranchCandidateFailures(candidateId);
      setKbCandidateFailures(failures);
      setKbMessage(`Candidate failures: ${failures.failed_count}`);
    } catch (caught) {
      setKbCandidateFailures(null);
      setKbMessage(caught instanceof Error ? caught.message : "Не удалось загрузить failures candidate build.");
    } finally {
      setIsKbBusy(false);
    }
  }

  async function handleRetryCandidateFailures(candidateId: string, runAfterRetry: boolean) {
    setIsKbBusy(true);
    setKbMessage(null);
    try {
      const status = await retryKnowledgeBaseBranchCandidateFailures(candidateId, { run_after_retry: runAfterRetry, max_items: 5 });
      setKbCandidateBuildStatus(status);
      setKbCandidateFailures(await getKnowledgeBaseBranchCandidateFailures(candidateId));
      setKbMessage(runAfterRetry ? "Retried failed items and ran chunk." : "Retried failed items.");
      await refreshKnowledgeBaseState();
      setBatchSolves(await listBatchSolves());
    } catch (caught) {
      setKbMessage(caught instanceof Error ? caught.message : "Не удалось retry failed candidate items.");
    } finally {
      setIsKbBusy(false);
    }
  }

  async function handleSearchSolutionLibrary(payload: SolutionLibrarySearchRequest) {
    setIsSearchingSolutions(true);
    setSolutionSearchMessage(null);
    try {
      const result = await searchSolutionLibrary(payload);
      setSolutionSearchResult(result);
      setSolutionSearchMessage(`Найдено решений: ${result.total_count}`);
    } catch (caught) {
      setSolutionSearchResult(null);
      setSolutionSearchMessage(caught instanceof Error ? caught.message : "Не удалось выполнить поиск по базе решений.");
    } finally {
      setIsSearchingSolutions(false);
    }
  }

  async function handleOpenSolutionDetail(item: SolutionLibrarySearchItem) {
    setIsLoadingSolutionDetail(true);
    setSolutionDetailMessage(null);
    try {
      const detail = item.solution_id
        ? await getSolutionDetail(item.solution_id)
        : await getSpotSolutionDetail(item.spot_id, item.config_id);
      setSolutionDetail(detail);
      setSolutionComparison(null);
      setStudyMarks(await listStudyMarks({ spotId: detail.spot.spot_id, configId: detail.config.config_id }));
      setSolutionDetailMessage(item.solution_id ? "Решение открыто." : "Открыт unsolved node.");
    } catch (caught) {
      setSolutionDetail(null);
      setSolutionDetailMessage(caught instanceof Error ? caught.message : "Не удалось открыть детали решения.");
    } finally {
      setIsLoadingSolutionDetail(false);
    }
  }

  async function handleCompareSolution(compareConfigId: string) {
    if (!solutionDetail) return;
    setIsStudyBusy(true);
    setSolutionDetailMessage(null);
    try {
      const comparison = await compareSolutions({
        spot_id: solutionDetail.spot.spot_id,
        base_config_id: solutionDetail.config.config_id,
        compare_config_id: compareConfigId,
      });
      setSolutionComparison(comparison);
      setSolutionDetailMessage("Сравнение готово.");
    } catch (caught) {
      setSolutionComparison(null);
      setSolutionDetailMessage(caught instanceof Error ? caught.message : "Не удалось сравнить configs.");
    } finally {
      setIsStudyBusy(false);
    }
  }

  async function handleCreateStudyMark(markType: "review" | "hard" | "mistake" | "favorite", note: string) {
    if (!solutionDetail) return;
    setIsStudyBusy(true);
    setSolutionDetailMessage(null);
    try {
      await createStudyMark({
        spot_id: solutionDetail.spot.spot_id,
        config_id: solutionDetail.config.config_id,
        mark_type: markType,
        note: note || null,
      });
      setStudyMarks(await listStudyMarks({ spotId: solutionDetail.spot.spot_id, configId: solutionDetail.config.config_id }));
      setSolutionDetailMessage(`Spot помечен: ${markType}`);
    } catch (caught) {
      setSolutionDetailMessage(caught instanceof Error ? caught.message : "Не удалось создать study mark.");
    } finally {
      setIsStudyBusy(false);
    }
  }

  async function handleDeleteStudyMark(markId: number) {
    if (!solutionDetail) return;
    setIsStudyBusy(true);
    setSolutionDetailMessage(null);
    try {
      await deleteStudyMark(markId);
      setStudyMarks(await listStudyMarks({ spotId: solutionDetail.spot.spot_id, configId: solutionDetail.config.config_id }));
      setSolutionDetailMessage("Study mark удален.");
    } catch (caught) {
      setSolutionDetailMessage(caught instanceof Error ? caught.message : "Не удалось удалить study mark.");
    } finally {
      setIsStudyBusy(false);
    }
  }

  async function handleLoadReviewQueue(payload: ReviewQueueRequest) {
    setIsReviewBusy(true);
    setReviewQueueMessage(null);
    try {
      const queue = await loadReviewQueue(payload);
      setReviewQueue(queue);
      setReviewQueueMessage(`В очереди: ${queue.total_count}, due: ${queue.due_count}`);
    } catch (caught) {
      setReviewQueue(null);
      setReviewQueueMessage(caught instanceof Error ? caught.message : "Не удалось загрузить очередь повторения.");
    } finally {
      setIsReviewBusy(false);
    }
  }

  async function handleReviewAction(markId: number, action: ReviewActionRequest["action"]) {
    setIsReviewBusy(true);
    setReviewQueueMessage(null);
    try {
      await applyReviewAction(markId, action);
      const queue = await loadReviewQueue({ mark_types: ["review", "hard", "mistake"], status: "open", due_only: false, limit: 20, offset: 0 });
      setReviewQueue(queue);
      if (solutionDetail) {
        setStudyMarks(await listStudyMarks({ spotId: solutionDetail.spot.spot_id, configId: solutionDetail.config.config_id }));
      }
      setReviewQueueMessage(`Review action: ${action}`);
    } catch (caught) {
      setReviewQueueMessage(caught instanceof Error ? caught.message : "Не удалось применить review action.");
    } finally {
      setIsReviewBusy(false);
    }
  }

  function handleOpenReviewDetail(detail: SolutionDetailResponse) {
    setSolutionDetail(detail);
    setSolutionComparison(null);
    setSolutionDetailMessage("Открыт spot из очереди повторения.");
    listStudyMarks({ spotId: detail.spot.spot_id, configId: detail.config.config_id })
      .then(setStudyMarks)
      .catch(() => setStudyMarks([]));
  }

  async function handleLoadStudyProgress(payload: StudyProgressRequest) {
    setIsStudyProgressBusy(true);
    setStudyProgressMessage(null);
    try {
      const progress = await loadStudyProgress(payload);
      setStudyProgress(progress);
      setStudyProgressMessage(`Отметки: ${progress.total_marks}, due: ${progress.due_count}, повторено за период: ${progress.reviewed_in_period}`);
    } catch (caught) {
      setStudyProgress(null);
      setStudyProgressMessage(caught instanceof Error ? caught.message : "Не удалось загрузить study progress.");
    } finally {
      setIsStudyProgressBusy(false);
    }
  }

  async function handleLoadDrillRecommendations(payload: DrillRecommendationRequest) {
    setIsDrillRecommendationsBusy(true);
    setDrillRecommendationsMessage(null);
    try {
      const recommendations = await loadDrillRecommendations(payload);
      setDrillRecommendations(recommendations);
      setDrillRecommendationsMessage(`Рекомендации: ${recommendations.total_count}, в сессии: ${recommendations.items.length}`);
    } catch (caught) {
      setDrillRecommendations(null);
      setDrillRecommendationsMessage(caught instanceof Error ? caught.message : "Не удалось загрузить drill-рекомендации.");
    } finally {
      setIsDrillRecommendationsBusy(false);
    }
  }

  async function handleStartDrillSession(payload: DrillRecommendationRequest) {
    setIsDrillSessionBusy(true);
    setDrillSessionMessage(null);
    setDrillAnswer(null);
    try {
      const session = await createDrillSession({ recommendation_request: payload });
      setDrillSession(session);
      setDrillSessionMessage(`Drill-сессия создана: ${session.session.total_count} spots.`);
    } catch (caught) {
      setDrillSession(null);
      setDrillSessionMessage(caught instanceof Error ? caught.message : "Не удалось создать drill-сессию.");
    } finally {
      setIsDrillSessionBusy(false);
    }
  }

  async function handleAnswerDrillItem(itemId: number, selectedAction: string, selectedAmount: number | null) {
    if (!drillSession) return;
    setIsDrillSessionBusy(true);
    setDrillSessionMessage(null);
    try {
      const answer = await answerDrillItem(drillSession.session.session_id, itemId, { selected_action: selectedAction, selected_amount: selectedAmount });
      setDrillAnswer(answer);
      const refreshed = await getDrillSession(answer.session.session_id);
      setDrillSession(refreshed);
      setDrillSessionMessage(answer.explanation);
    } catch (caught) {
      setDrillSessionMessage(caught instanceof Error ? caught.message : "Не удалось сохранить ответ drill.");
    } finally {
      setIsDrillSessionBusy(false);
    }
  }

  async function handleSkipDrillItem(itemId: number) {
    if (!drillSession) return;
    setIsDrillSessionBusy(true);
    setDrillSessionMessage(null);
    setDrillAnswer(null);
    try {
      const session = await skipDrillItem(drillSession.session.session_id, itemId);
      setDrillSession(session);
      setDrillSessionMessage("Spot пропущен.");
    } catch (caught) {
      setDrillSessionMessage(caught instanceof Error ? caught.message : "Не удалось пропустить drill item.");
    } finally {
      setIsDrillSessionBusy(false);
    }
  }

  return (
    <main className="app-shell">
      <header className="top-bar">
        <div>
          <h1>PokerBOT Анализатор</h1>
          <p>Ручной разбор NLHE турнирных спотов вне игровой сессии.</p>
        </div>
        <div className="context-actions">
          <a className="secondary-button link-button" href="/kb/decision-advisor">Совет по раздаче</a>
          <a className="secondary-button link-button" href="/kb/mvp-dashboard">MVP Dashboard</a>
          <span className={`health health-${health}`}>API: {healthLabels[health]}</span>
        </div>
      </header>

      <section className="preset-strip">
        {presets.map((preset) => (
          <button key={preset.id} type="button" className="preset-button" onClick={() => loadPreset(preset.id)}>
            <strong>{preset.name}</strong>
            <span>{preset.description}</span>
          </button>
        ))}
      </section>

      <div className="workspace-grid">
        <div className="input-stack">
          <section className="panel">
            <div className="panel-header">
              <h2>Спот</h2>
              <div className="button-row">
                <button className="secondary-button" type="button" disabled={isQueueing || !capability?.can_solve} onClick={handleQueueSolve}>
                  {isQueueing ? "Ставим в очередь..." : "Поставить расчет"}
                </button>
                <button className="primary-button" type="button" disabled={isLoading} onClick={handleAnalyze}>
                  {isLoading ? "Анализируем..." : "Анализировать"}
                </button>
              </div>
            </div>

            <div className={capability?.can_solve ? "solver-capability is-available" : "solver-capability is-unavailable"}>
              <strong>Solver MVP: {capability?.can_solve ? "доступен" : "недоступен"}</strong>
              <span>{capability?.can_solve ? "Heads-up флоп chipEV spot можно отправить в расчет." : capability?.reason ?? "Проверяем доступность..."}</span>
            </div>

            <div className="form-grid">
              <label>
                Улица
                <select value={situation.street} onChange={(event) => updateStreet(event.target.value as Street)}>
                  <option value="preflop">Префлоп</option>
                  <option value="flop">Флоп</option>
                  <option value="turn">Терн</option>
                  <option value="river">Ривер</option>
                </select>
              </label>
              <NumberField label="Малый блайнд" value={situation.small_blind} onChange={(value) => patchSituation({ small_blind: value })} />
              <NumberField label="Большой блайнд" value={situation.big_blind} onChange={(value) => patchSituation({ big_blind: value })} />
              <NumberField label="Анте" value={situation.ante} onChange={(value) => patchSituation({ ante: value })} />
              <NumberField label="Размер банка" value={situation.pot_size} onChange={(value) => patchSituation({ pot_size: value })} />
              <NumberField label="Текущая ставка" value={situation.current_bet} onChange={(value) => patchSituation({ current_bet: value })} />
            </div>

            {formWarnings.length > 0 && (
              <div className="warning-list">
                {formWarnings.map((warning) => (
                  <span key={warning}>{warning}</span>
                ))}
              </div>
            )}

            {(solveJob || jobError) && (
              <div className={jobError ? "job-status job-error" : "job-status"}>
                {jobError ? (
                  <span>{jobError}</span>
                ) : solveJob ? (
                  <>
                    <strong>Задача #{solveJob.id}</strong>
                    <span>{jobStatusLabels[solveJob.status]}</span>
                    <span>{solveJob.solver_name}</span>
                    {solveJob.status === "queued" && (
                      <button className="secondary-button" type="button" disabled={isRunningJob} onClick={handleRunSolveJob}>
                        {isRunningJob ? "Считаем..." : "Запустить расчет"}
                      </button>
                    )}
                  </>
                ) : null}
              </div>
            )}
          </section>

          <SolverStatusPanel status={solverStatus} />

          <SolverSettingsEditor settings={solverSettings} onChange={setSolverSettings} />

          <SpotPackBuilder
            packs={spotPacks}
            configs={libraryConfigs}
            templates={spotPackTemplates}
            actionLineTemplates={actionLineTemplates}
            rangeProfiles={rangeProfiles}
            preview={spotPackPreview}
            browserItems={spotPackItems}
            message={spotPackMessage}
            isBusy={isBatchBusy}
            onPreview={handlePreviewSpotPack}
            onGenerate={handleGenerateSpotPack}
            onCreateBatch={handleCreateBatchFromPack}
            onLoadItems={handleLoadSpotPackItems}
          />

          <SpotLibraryPanel
            analysis={analysis}
            situation={situation}
            settings={solverSettings}
            solutions={librarySolutions}
            isSaving={isSavingLibrary}
            message={libraryMessage}
            onSave={handleSaveToLibrary}
          />

          <KnowledgeBasePanel
            scopes={kbScopes}
            builds={kbBuilds}
            inventory={kbInventory}
            expansionPreview={kbExpansionPreview}
            primaryAudit={kbPrimaryAudit}
            buildCompare={kbBuildCompare}
            activationDecision={kbActivationDecision}
            events={kbEvents}
            coverageGaps={kbCoverageGaps}
            nextExpansions={kbNextExpansions}
            branches={kbBranches}
            branchCandidates={kbBranchCandidates}
            planQueue={kbPlanQueue}
            planQueueAudit={kbPlanQueueAudit}
            auditApprovals={kbAuditApprovals}
            auditApprovalDetail={kbAuditApprovalDetail}
            planQueueBulkResult={kbPlanQueueBulkResult}
            promotionPresets={kbPromotionPresets}
            presetRecommendation={kbPresetRecommendation}
            candidatePromotionPreview={kbCandidatePromotionPreview}
            candidateBuildStatus={kbCandidateBuildStatus}
            candidateFailures={kbCandidateFailures}
            readiness={kbReadiness}
            configs={libraryConfigs}
            message={kbMessage}
            isBusy={isKbBusy}
            onCreate={handleCreateKnowledgeBaseBuild}
            onRun={handleRunKnowledgeBaseBuild}
            onPreviewExpansion={handlePreviewKnowledgeBaseExpansion}
            onAuditPrimary={handleAuditKnowledgeBasePrimary}
            onCompareBuilds={handleCompareKnowledgeBaseBuilds}
            onLoadActivationDecision={handleLoadKnowledgeBaseActivationDecision}
            onRollbackPrimary={handleRollbackKnowledgeBasePrimary}
            onLoadNextExpansions={handleLoadKnowledgeBaseNextExpansions}
            onArchive={handleArchiveKnowledgeBaseBuild}
            onRestore={handleRestoreKnowledgeBaseBuild}
            onActivate={handleActivateKnowledgeBaseBuild}
            onPreviewCandidatePromotion={handlePreviewBranchCandidatePromotion}
            onLoadCandidatePlanQueue={handleLoadCandidatePlanQueue}
            onAuditCandidatePlanQueue={handleAuditCandidatePlanQueue}
            onLoadCandidateAuditApprovals={handleLoadCandidateAuditApprovals}
            onInspectCandidateAuditApproval={handleInspectCandidateAuditApproval}
            onRunCandidatePlanQueueBulkAction={handleRunCandidatePlanQueueBulkAction}
            onLoadCandidatePresetRecommendation={handleLoadCandidatePresetRecommendation}
            onSaveCandidatePromotionPlan={handleSaveCandidatePromotionPlan}
            onPromoteCandidate={handlePromoteBranchCandidate}
            onLoadCandidateBuildStatus={handleLoadCandidateBuildStatus}
            onRunCandidateBuild={handleRunCandidateBuild}
            onLoadCandidateActivationDecision={handleLoadCandidateActivationDecision}
            onInspectCandidateFailures={handleInspectCandidateFailures}
            onRetryCandidateFailures={handleRetryCandidateFailures}
          />

          <SolutionLibraryBrowser
            actionLineTemplates={actionLineTemplates}
            rangeProfiles={rangeProfiles}
            result={solutionSearchResult}
            message={solutionSearchMessage}
            isBusy={isSearchingSolutions}
            onSearch={handleSearchSolutionLibrary}
            onOpen={handleOpenSolutionDetail}
          />

          <SolutionDetailPanel
            detail={solutionDetail}
            configs={libraryConfigs}
            comparison={solutionComparison}
            marks={studyMarks}
            message={solutionDetailMessage}
            isLoading={isLoadingSolutionDetail}
            isBusy={isStudyBusy}
            onCompare={handleCompareSolution}
            onCreateMark={handleCreateStudyMark}
            onDeleteMark={handleDeleteStudyMark}
          />

          <ReviewQueuePanel
            queue={reviewQueue}
            message={reviewQueueMessage}
            isBusy={isReviewBusy}
            onLoad={handleLoadReviewQueue}
            onAction={handleReviewAction}
            onOpenDetail={handleOpenReviewDetail}
          />

          <StudyProgressPanel
            progress={studyProgress}
            message={studyProgressMessage}
            isBusy={isStudyProgressBusy}
            onLoad={handleLoadStudyProgress}
            onOpenDetail={handleOpenReviewDetail}
          />

          <DrillRecommendationsPanel
            result={drillRecommendations}
            message={drillRecommendationsMessage}
            isBusy={isDrillRecommendationsBusy}
            onLoad={handleLoadDrillRecommendations}
            onStartSession={handleStartDrillSession}
            onOpenDetail={handleOpenReviewDetail}
          />

          <DrillSessionPanel
            session={drillSession}
            answer={drillAnswer}
            message={drillSessionMessage}
            isBusy={isDrillSessionBusy}
            onAnswer={handleAnswerDrillItem}
            onSkip={handleSkipDrillItem}
            onReviewAction={handleReviewAction}
          />

          <BatchSolvePanel
            batches={batchSolves}
            solutions={librarySolutions}
            configs={libraryConfigs}
            message={batchMessage}
            isBusy={isBatchBusy}
            onCreate={handleCreateBatch}
            onRun={handleRunBatch}
            onPause={(batchId) => handleBatchAction(pauseBatchSolve, batchId, "Batch поставлен на паузу")}
            onResume={(batchId) => handleBatchAction(resumeBatchSolve, batchId, "Batch продолжен")}
            onCancel={(batchId) => handleBatchAction(cancelBatchSolve, batchId, "Batch отменен")}
            onRetryFailed={(batchId) => handleBatchAction(retryFailedBatchSolve, batchId, "Ошибки возвращены в очередь")}
          />

          <div className="cards-grid">
            <CardPicker
              title="Карты героя"
              selectedCards={selectedHeroCards}
              blockedCards={selectedBoardCards}
              maxCards={2}
              onChange={(hero_cards) => patchSituation({ hero_cards })}
            />
            <CardPicker
              title={`Карты на столе (${streetLabels[situation.street]})`}
              selectedCards={selectedBoardCards}
              blockedCards={selectedHeroCards}
              maxCards={expectedBoardCount}
              onChange={(board_cards) => patchSituation({ board_cards })}
            />
          </div>

          <PlayerEditor
            players={situation.players}
            heroSeat={situation.hero_seat}
            actingSeat={situation.acting_seat}
            buttonSeat={situation.button_seat}
            onPlayersChange={updatePlayers}
            onHeroSeatChange={(hero_seat) => patchSituation({ hero_seat })}
            onActingSeatChange={(acting_seat) => patchSituation({ acting_seat })}
            onButtonSeatChange={(button_seat) => patchSituation({ button_seat })}
          />

          <ActionHistoryEditor
            actions={situation.action_history}
            players={situation.players}
            currentStreet={situation.street}
            onChange={(action_history) => patchSituation({ action_history })}
          />
        </div>

        <div className="result-stack">
          <ResultPanel analysis={analysis} isLoading={isLoading} error={error} />
          <RealAnswerPanel
            answer={realAnswer}
            branchPreview={branchMatchPreview}
            spotRouteDecision={spotRouteDecision}
            message={realAnswerMessage}
            isBusy={isRealAnswerBusy || isBranchPreviewBusy}
            autoQueue={realAnswerAutoQueue}
            allowFallback={realAnswerAllowFallback}
            allowSimilar={realAnswerAllowSimilar}
            queueIfSimilar={realAnswerQueueIfSimilar}
            minSimilarity={realAnswerMinSimilarity}
            onAutoQueueChange={setRealAnswerAutoQueue}
            onAllowFallbackChange={setRealAnswerAllowFallback}
            onAllowSimilarChange={setRealAnswerAllowSimilar}
            onQueueIfSimilarChange={setRealAnswerQueueIfSimilar}
            onMinSimilarityChange={setRealAnswerMinSimilarity}
            onLoad={handleRealAnswer}
            onPreviewBranchMatch={handleBranchMatchPreview}
            onRunRouteAction={handleSpotRouteAction}
          />
        </div>
      </div>
    </main>
  );
}

function NumberField({ label, value, onChange }: { label: string; value: number; onChange: (value: number) => void }) {
  return (
    <label>
      {label}
      <input
        type="number"
        min="0"
        step="0.125"
        value={value}
        onChange={(event) => onChange(Number(event.target.value) || 0)}
      />
    </label>
  );
}

function cloneSituation(situation: PokerSituation): PokerSituation {
  return JSON.parse(JSON.stringify(situation)) as PokerSituation;
}
