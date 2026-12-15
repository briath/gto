export type Street = "preflop" | "flop" | "turn" | "river";

export type ActionType =
  | "fold"
  | "check"
  | "call"
  | "bet"
  | "raise"
  | "all_in"
  | "post_blind"
  | "post_ante";

export type LegalActionType = "fold" | "check" | "call" | "bet" | "raise" | "all_in";

export type Verdict = "best" | "plus_ev" | "mixed" | "minus_ev" | "bad";

export interface Player {
  seat: number;
  stack: number;
  is_active: boolean;
  name?: string | null;
  position?: string | null;
}

export interface ActionHistoryItem {
  player_seat: number;
  street: Street;
  action_type: ActionType;
  amount: number;
  pot_after_action?: number | null;
}

export interface PokerSituation {
  hero_cards: string[];
  board_cards: string[];
  players: Player[];
  hero_seat: number;
  acting_seat?: number | null;
  button_seat: number;
  small_blind: number;
  big_blind: number;
  ante: number;
  pot_size: number;
  current_bet: number;
  street: Street;
  action_history: ActionHistoryItem[];
  tournament_context?: Record<string, unknown> | null;
}

export interface SolverSettings {
  ip_range: string;
  oop_range: string;
  bet_sizes: number[];
  raise_sizes: number[];
  all_in_enabled: boolean;
  allin_threshold?: number | null;
  accuracy: number;
  max_iteration: number;
  threads: number;
  dump_rounds: number;
}

export interface SolverAnalysisRequest {
  situation: PokerSituation;
  settings: SolverSettings;
}

export interface RealAnswerRequest {
  situation: PokerSituation;
  settings: SolverSettings;
  solver_kind: string;
  solver_version?: string | null;
  config_name: string;
  auto_queue: boolean;
  allow_mock_fallback: boolean;
  allow_similar: boolean;
  queue_if_similar: boolean;
  min_similarity: number;
}

export type KnowledgeBaseSpotRouteAction =
  | "get_real_answer"
  | "queue_exact_solve"
  | "use_similar_with_warning"
  | "create_branch_candidate"
  | "show_unsupported";

export interface KnowledgeBaseSpotRouteActionRequest extends RealAnswerRequest {
  action: KnowledgeBaseSpotRouteAction;
}

export interface KnowledgeBaseBranchCandidateCreateRequest {
  situation?: PokerSituation | null;
  candidate_branch?: KnowledgeBaseBranchCandidateDraft | null;
  source_spot_id?: string | null;
  reason?: string | null;
  priority?: number;
  status?: "draft" | "planned" | "promoted" | "rejected";
}

export interface KnowledgeBaseBranchCandidateUpdateRequest {
  status?: "draft" | "planned" | "promoted" | "rejected" | null;
  reason?: string | null;
  priority?: number | null;
  promoted_build_id?: string | null;
}

export interface KnowledgeBaseBranchCandidatePromotionOverrides {
  preset_id?: string | null;
  name?: string | null;
  pot_bb?: number | null;
  board_textures?: string[] | null;
  hero_buckets?: string[] | null;
  runout_textures?: string[] | null;
  max_boards?: number | null;
  hands_per_board?: number | null;
  max_runouts_per_board?: number | null;
  action_line_tags?: string[] | null;
  range_profile_id?: string | null;
}

export interface KnowledgeBaseBranchCandidatePromotionPreviewRequest extends KnowledgeBaseBranchCandidatePromotionOverrides {
  config_id: string;
}

export interface KnowledgeBaseBranchCandidatePromotionPresetRead {
  preset_id: string;
  label: string;
  description: string;
  overrides: KnowledgeBaseBranchCandidatePromotionOverrides;
}

export interface KnowledgeBaseBranchCandidatePromotionPresetsResponse {
  presets: KnowledgeBaseBranchCandidatePromotionPresetRead[];
}

export interface KnowledgeBaseBranchCandidatePromotionPresetEstimate {
  preset_id: string;
  total_spots: number;
  can_promote: boolean;
  warnings: string[];
}

export interface KnowledgeBaseBranchCandidatePromotionPresetRecommendationResponse {
  candidate: KnowledgeBaseBranchCandidateRead;
  saved_preset_id?: string | null;
  saved_overrides: Record<string, unknown>;
  recommended_preset_id?: string | null;
  allowed_preset_ids: string[];
  blocked_preset_ids: string[];
  reason: string;
  warnings: string[];
  estimates: KnowledgeBaseBranchCandidatePromotionPresetEstimate[];
  estimated_spots_by_preset: Record<string, number>;
}

export interface KnowledgeBaseBranchCandidatePromoteRequest extends KnowledgeBaseBranchCandidatePromotionOverrides {
  config_id: string;
  auto_run?: boolean;
  max_items?: number;
}

export interface KnowledgeBaseBranchCandidatePromotionPlanSaveRequest {
  preset_id?: string | null;
  overrides: KnowledgeBaseBranchCandidatePromotionOverrides;
  notes?: string | null;
}

export interface KnowledgeBaseCandidatePlanQueueRequest {
  config_id: string;
  include_promoted?: boolean;
  include_rejected?: boolean;
  limit?: number;
}

export interface KnowledgeBaseCandidatePlanQueueBulkActionRequest {
  config_id: string;
  action: "preview_ready" | "promote_ready" | "run_promoted_smoke";
  limit?: number;
  include_promoted?: boolean;
  stop_on_error?: boolean;
  audit_token?: string | null;
}

export interface KnowledgeBaseCandidatePlanQueueAuditRequest {
  config_id: string;
  include_promoted?: boolean;
  include_rejected?: boolean;
  limit?: number;
  intended_action?: "preview_ready" | "promote_ready" | "run_promoted_smoke";
}

export interface KnowledgeBaseBranchCandidateBuildRunRequest {
  mode: "smoke" | "chunk" | "full";
  max_items?: number | null;
}

export interface KnowledgeBaseBranchCandidateRetryFailedRequest {
  run_after_retry: boolean;
  max_items?: number;
}

export interface KnowledgeBaseBranchCandidateFailureItem {
  batch_item_id: number;
  spot_id: string;
  solution_id: string;
  status: string;
  attempt_count: number;
  error?: string | null;
  board_cards: string[];
  hero_cards: string[];
  tags: Record<string, unknown>;
}

export interface KnowledgeBaseBranchCandidateFailuresResponse {
  candidate: KnowledgeBaseBranchCandidateRead;
  build: KnowledgeBaseBuildSummary;
  failed_items: KnowledgeBaseBranchCandidateFailureItem[];
  failed_count: number;
  recommendation: "retry_failed" | "inspect_solver_config" | "rebuild_candidate" | "no_failures";
  message: string;
}

export interface LegalAction {
  action_type: LegalActionType;
  amount: number;
  label: string;
}

export interface DerivedMetrics {
  effective_stack: number;
  hero_stack_bb: number;
  pot_bb: number;
  spr: number | null;
  amount_to_call: number;
  pot_odds: number | null;
  min_raise: number;
}

export interface ActionEvaluation {
  action_type: LegalActionType;
  amount: number;
  label: string;
  ev_bb: number;
  profitability_percent: number;
  frequency_percent: number;
  verdict: Verdict;
}

export interface DecisionAnalysis {
  source: "mock" | "cache" | "solver" | "approx_model";
  recommended_action: ActionEvaluation;
  legal_actions: LegalAction[];
  action_evaluations: ActionEvaluation[];
  metrics: DerivedMetrics;
  confidence: number;
  explanation: string;
  metadata?: Record<string, unknown> | null;
}

export interface RecommendationAction {
  action_type: string;
  label: string;
  amount: number;
  ev_bb: number;
  ev_delta_from_best: number;
  frequency_percent: number;
  profitability_percent: number;
  verdict: string;
  is_best: boolean;
  is_plus_ev: boolean;
  is_minus_ev: boolean;
}

export interface RealRecommendation {
  recommended_action?: RecommendationAction | null;
  best_ev_bb?: number | null;
  best_frequency_percent?: number | null;
  profitability_percent?: number | null;
  confidence: number;
  source: string;
  status: string;
  is_exact: boolean;
  is_similar: boolean;
  is_fallback: boolean;
  similarity_score?: number | null;
  warning?: string | null;
  actions: RecommendationAction[];
}

export type RealAnswerStatus = "ready" | "similar" | "queued" | "unsupported" | "fallback" | "no_solution" | "error";
export type RealAnswerSource = "library" | "similar_library" | "cache" | "queued" | "mock_fallback" | "unsupported" | "none" | "error";

export interface LegalActionsResponse {
  legal_actions: LegalAction[];
  metrics: DerivedMetrics;
}

export interface ValidationResponse {
  valid: boolean;
  situation: PokerSituation;
}

export interface SolveJobCreate {
  situation: PokerSituation;
  solver_name?: string;
  settings?: SolverSettings;
}

export interface SolveJobRead {
  id: number;
  cache_key: string;
  status: "queued" | "running" | "done" | "failed";
  solver_name: string;
  settings?: SolverSettings | null;
  error?: string | null;
  created_at: string;
  started_at?: string | null;
  finished_at?: string | null;
}

export interface SolverCapability {
  can_solve: boolean;
  reason?: string | null;
  solver_name: string;
  supported_scope: Record<string, unknown>;
}

export interface SolverStatus {
  real_solver_enabled: boolean;
  solver_kind: string;
  selected_adapter: string;
  command_configured: boolean;
  binary_found: boolean;
  version?: string | null;
  fallback: string;
  workdir?: string | null;
}

export interface QualityCheck {
  name: string;
  status: "ok" | "warning" | "failed" | "unsupported";
  message: string;
}

export interface SolverQualityResult {
  status: "validated" | "warning" | "failed" | "unsupported";
  checks: QualityCheck[];
  warnings: string[];
}

export interface SolverQualityResponse {
  analysis: DecisionAnalysis;
  quality: SolverQualityResult;
}

export interface SpotDefinitionRead {
  id: number;
  spot_id: string;
  game: string;
  format: string;
  street: string;
  position_family: string;
  stack_depth_bb: number;
  pot_type: string;
  board_cards_json: string;
  action_line: string;
  situation_json: string;
  created_at: string;
}

export interface SolverConfigRead {
  id: number;
  config_id: string;
  name: string;
  solver_kind: string;
  solver_version?: string | null;
  settings_hash: string;
  settings_json: string;
  created_at: string;
}

export interface SolutionRecordRead {
  id: number;
  solution_id: string;
  spot_id: string;
  config_id: string;
  status: "queued" | "running" | "done" | "failed";
  analysis_json: string;
  quality_status?: string | null;
  node_path?: string | null;
  ev_source?: string | null;
  run_dir?: string | null;
  error?: string | null;
  created_at: string;
  updated_at: string;
  started_at?: string | null;
  finished_at?: string | null;
}

export interface SpotLibrarySaveResponse {
  spot: SpotDefinitionRead;
  config: SolverConfigRead;
  solution: SolutionRecordRead;
}

export interface SolutionLibrarySearchRequest {
  street?: "flop" | "turn" | "river" | null;
  position_family?: "BTN_vs_BB" | "SB_vs_BB" | "CO_vs_BTN" | "BB_vs_UTG" | null;
  board_tags: string[];
  hero_tags: string[];
  runout_tags: string[];
  action_line_tags: string[];
  node_path?: string | null;
  range_profile_ids: string[];
  solved_status: "all" | "solved" | "unsolved" | "failed";
  quality_status?: string | null;
  limit: number;
  offset: number;
}

export interface SolutionLibrarySearchItem {
  spot_id: string;
  solution_id?: string | null;
  pack_id: string;
  pack_name: string;
  config_id: string;
  status: "unsolved" | "queued" | "running" | "done" | "failed" | "skipped" | "cancelled";
  street: string;
  position_family: string;
  board_cards: string[];
  hero_cards: string[];
  tags: Record<string, unknown>;
  node_path?: string | null;
  range_profile?: string | null;
  range_profile_name?: string | null;
  recommended_action?: string | null;
  recommended_frequency_percent?: number | null;
  best_ev_bb?: number | null;
  top_actions: ActionEvaluation[];
  confidence?: number | null;
  ev_source?: string | null;
  quality_status?: string | null;
  solver_kind?: string | null;
  is_real_solver: boolean;
  is_demo_solver: boolean;
  created_at: string;
  updated_at?: string | null;
}

export interface SolutionLibrarySearchResponse {
  total_count: number;
  limit: number;
  offset: number;
  items: SolutionLibrarySearchItem[];
}

export interface SolutionPackContext {
  pack_id: string;
  pack_name: string;
  tags: Record<string, unknown>;
  board_cards: string[];
  hero_cards: string[];
}

export interface SolutionDetailResponse {
  spot: SpotDefinitionRead;
  config: SolverConfigRead;
  solution?: SolutionRecordRead | null;
  analysis?: DecisionAnalysis | null;
  situation: PokerSituation;
  settings: SolverSettings;
  pack_context?: SolutionPackContext | null;
  status: "unsolved" | "queued" | "running" | "done" | "failed" | "skipped" | "cancelled";
  action_evaluations: ActionEvaluation[];
  recommended_action?: ActionEvaluation | null;
  quality_status?: string | null;
  ev_source?: string | null;
  solver_kind?: string | null;
  is_real_solver: boolean;
  is_demo_solver: boolean;
  node_path?: string | null;
  range_profile?: string | null;
  range_profile_name?: string | null;
  run_dir?: string | null;
}

export interface RealAnswerResponse {
  status: RealAnswerStatus;
  source: RealAnswerSource;
  spot_id?: string | null;
  config_id?: string | null;
  solution_id?: string | null;
  job_id?: number | null;
  similarity_score?: number | null;
  matched_spot_id?: string | null;
  matched_solution_id?: string | null;
  match_reasons: string[];
  match_warnings: string[];
  detail?: SolutionDetailResponse | null;
  analysis?: DecisionAnalysis | null;
  recommendation?: RealRecommendation | null;
  job?: SolveJobRead | null;
  solver_kind?: string | null;
  is_real_solver: boolean;
  is_demo_solver: boolean;
  quality_status?: string | null;
  ev_source?: string | null;
  branch_key?: string | null;
  branch_build_id?: string | null;
  branch_usage_status?: string | null;
  message: string;
}

export interface DecisionAdvisorRequest extends RealAnswerRequest {
  actor?: string | null;
  request_label?: string | null;
}

export interface DecisionAdvisorResponse {
  decision_id?: number | null;
  status: RealAnswerStatus;
  source: RealAnswerSource;
  confidence: number;
  confidence_level: "high" | "medium" | "low" | "unavailable";
  best_action?: RecommendationAction | null;
  actions: RecommendationAction[];
  spot_id?: string | null;
  config_id?: string | null;
  solution_id?: string | null;
  job_id?: number | null;
  matched_spot_id?: string | null;
  matched_solution_id?: string | null;
  similarity_score?: number | null;
  normalized_spot: Record<string, unknown>;
  warnings: string[];
  explanation: string;
  answer: RealAnswerResponse;
}

export interface DecisionActionOption {
  action_type: string;
  label: string;
  amount: number;
  ev_bb: number;
  ev_delta_from_best: number;
  frequency_percent: number;
  profitability_percent: number;
  verdict: string;
  category: "best" | "plus_ev" | "mixed" | "minus_ev" | "unavailable";
  summary_ru: string;
  is_best: boolean;
  is_plus_ev: boolean;
  is_minus_ev: boolean;
}

export interface DecisionResponse {
  status: string;
  source: string;
  source_label_ru: string;
  confidence: number;
  confidence_level: "high" | "medium" | "low" | "unavailable";
  best_action?: DecisionActionOption | null;
  actions: DecisionActionOption[];
  legal_actions: string[];
  spot_id?: string | null;
  config_id?: string | null;
  solution_id?: string | null;
  job_id?: number | null;
  matched_spot_id?: string | null;
  matched_solution_id?: string | null;
  similarity_score?: number | null;
  normalized_spot: Record<string, unknown>;
  summary_ru: string;
  explanation_ru: string;
  warnings: string[];
  next_steps: string[];
  advisor_response: DecisionAdvisorResponse;
}

export interface DecisionAdvisorHistoryResponse {
  events: KnowledgeBaseEventRead[];
  actor_counts: Record<string, number>;
  status_counts: Record<string, number>;
  source_counts: Record<string, number>;
  total_count: number;
}

export interface SituationParseDefaults {
  hero_position?: string | null;
  villain_position?: string | null;
  hero_stack?: number | null;
  villain_stack?: number | null;
  pot_size?: number | null;
  to_call?: number | null;
  street?: Street | null;
  small_blind?: number;
  big_blind?: number;
  ante?: number;
  tournament_stage?: string | null;
}

export interface SituationParseRequest {
  text: string;
  actor?: string | null;
  save_draft?: boolean;
  defaults?: SituationParseDefaults;
}

export interface SituationParseResponse {
  valid: boolean;
  situation?: PokerSituation | null;
  confidence: number;
  confidence_level: "high" | "medium" | "low" | "invalid";
  warnings: string[];
  missing_fields: string[];
  errors: string[];
  parsed_fields: Record<string, unknown>;
  draft_event_id?: number | null;
}

export interface SituationInboxRequest {
  source: string;
  source_ref?: string | null;
  mode: "text" | "structured" | "hybrid";
  text?: string | null;
  situation?: PokerSituation | null;
  actor?: string | null;
  auto_parse?: boolean;
  defaults?: SituationParseDefaults;
  external_artifacts?: Record<string, unknown>[];
}

export interface SituationInboxItem {
  inbox_id: number;
  status: "received" | "parsed" | "invalid" | "duplicate" | "ignored";
  source: string;
  source_ref?: string | null;
  mode: "text" | "structured" | "hybrid";
  valid: boolean;
  situation?: PokerSituation | null;
  parse_result?: SituationParseResponse | null;
  warnings: string[];
  external_artifacts: Record<string, unknown>[];
  normalized_spot: Record<string, unknown>;
  spot_id?: string | null;
  created_at: string;
}

export interface SituationInboxResponse extends SituationInboxItem {}

export interface SituationInboxHistoryResponse {
  items: SituationInboxItem[];
  status_counts: Record<string, number>;
  source_counts: Record<string, number>;
  total_count: number;
}

export interface CaptureRect {
  left: number;
  top: number;
  width: number;
  height: number;
}

export interface CaptureOcrPreprocess {
  grayscale: boolean;
  threshold: boolean;
  scale: number;
}

export interface CaptureOcrSettings {
  enabled: boolean;
  provider: string;
  tesseract_cmd: string;
  lang: string;
  min_confidence: number;
  save_debug: boolean;
  preprocess: CaptureOcrPreprocess;
  [key: string]: unknown;
}

export interface CaptureRegion {
  id: string;
  kind: string;
  left: number;
  top: number;
  width: number;
  height: number;
  ocr?: Record<string, unknown> | null;
  card_hint?: string[] | null;
  expected_card_count?: number | null;
  template_threshold?: number | null;
  rank_roi?: Record<string, number> | null;
  suit_roi?: Record<string, number> | null;
  template_dir?: string | null;
}

export interface CaptureConfig {
  api_base_url: string;
  source: string;
  table_id: string;
  region: CaptureRect;
  captures_dir: string;
  region_profile: string;
  regions: CaptureRegion[];
  interval_ms: number;
  auto_send: boolean;
  actor: string;
  ocr: CaptureOcrSettings;
  defaults: Record<string, unknown>;
  [key: string]: unknown;
}

export interface CaptureConfigResponse {
  config: CaptureConfig;
  path: string;
  exists: boolean;
  using_example: boolean;
}

export interface CaptureScreenshotItem {
  name: string;
  path: string;
  created_at: string;
  size_bytes: number;
}

export interface CaptureScreenshotListResponse {
  items: CaptureScreenshotItem[];
  total_count: number;
}

export interface CaptureRegionTestRequest {
  screenshot_filename: string;
  config?: CaptureConfig | null;
  regions?: CaptureRegion[] | null;
  run_ocr: boolean;
}

export interface CaptureRegionTestItem {
  region_id: string;
  region_kind: string;
  crop_path: string;
  text: string;
  provider: string;
  confidence: number;
  warnings: string[];
  processed_image_path?: string | null;
}

export interface CaptureRegionTestResponse {
  screenshot: string;
  regions: CaptureRegionTestItem[];
  artifacts: Record<string, unknown>[];
}

export interface CardRecognitionRequest {
  screenshot_filename: string;
  config?: CaptureConfig | null;
  regions?: CaptureRegion[] | null;
  expected_cards_by_region?: Record<string, string[]>;
}

export interface CardRecognitionRegionResult {
  region_id: string;
  region_kind: string;
  cards: string[];
  confidence: number;
  method: string;
  warnings: string[];
  crop_path: string;
  debug: Record<string, unknown>;
}

export interface CardRecognitionResponse {
  screenshot: string;
  regions: CardRecognitionRegionResult[];
  artifacts: Record<string, unknown>[];
}

export interface CaptureSessionStartRequest {
  config?: CaptureConfig | null;
  interval_ms: number;
  auto_ocr: boolean;
  auto_recognize_cards: boolean;
  auto_send_inbox: boolean;
}

export interface CaptureSessionTickResult {
  session_id: string;
  source_ref: string;
  screenshot: string;
  captured_at: string;
  text: string;
  ocr_regions: CaptureRegionTestItem[];
  card_regions: CardRecognitionRegionResult[];
  parse_result?: SituationParseResponse | null;
  situation?: PokerSituation | null;
  advisor_response?: DecisionAdvisorResponse | null;
  decision_status: "captured" | "parsed" | "needs_review" | "recommended" | "failed";
  missing_fields: string[];
  warnings: string[];
  artifacts: Record<string, unknown>[];
  inbox_id?: number | null;
}

export interface CaptureSessionRead {
  session_id: string;
  status: string;
  started_at: string;
  stopped_at?: string | null;
  last_tick_at?: string | null;
  tick_count: number;
  interval_ms: number;
  auto_ocr: boolean;
  auto_recognize_cards: boolean;
  auto_send_inbox: boolean;
  source: string;
  config: CaptureConfig;
  last_tick?: CaptureSessionTickResult | null;
  last_error?: string | null;
}

export interface CaptureSessionListResponse {
  sessions: CaptureSessionRead[];
  total_count: number;
}

export interface CaptureTickSummary {
  source_ref: string;
  session_id: string;
  source: string;
  screenshot: string;
  captured_at: string;
  decision_status: string;
  best_action_label?: string | null;
  missing_fields: string[];
  warnings_count: number;
  review_status: string;
  review_reason: string;
  inbox_id?: number | null;
}

export interface CaptureTickHistoryResponse {
  items: CaptureTickSummary[];
  total_count: number;
  status_counts: Record<string, number>;
  review_count: number;
  warning_count: number;
}

export interface CaptureTickDetailResponse {
  tick: CaptureSessionTickResult;
  review_status: string;
  review_reason: string;
  review_notes?: string | null;
  corrected_text?: string | null;
  corrected_cards: Record<string, string[]>;
  corrected_situation?: PokerSituation | null;
  correction_source?: string | null;
  expected_best_action?: string | null;
  expected_action_notes?: string | null;
  quality_label?: string | null;
  reviewed_at?: string | null;
  reviewed_by?: string | null;
}

export interface CaptureTickReviewRequest {
  review_status: "new" | "needs_region_fix" | "needs_template_fix" | "needs_parser_fix" | "needs_solution" | "accepted" | "ignored";
  notes?: string | null;
  corrected_text?: string | null;
  corrected_cards?: Record<string, string[]>;
  corrected_situation?: PokerSituation | null;
  correction_source?: string | null;
  expected_best_action?: string | null;
  expected_action_notes?: string | null;
  quality_label?: "good_capture" | "bad_ocr" | "bad_cards" | "parser_gap" | "missing_solution" | null;
  actor?: string | null;
}

export interface CaptureTickReviewResponse {
  source_ref: string;
  review_status: string;
  review_reason: string;
  notes?: string | null;
  corrected_text?: string | null;
  corrected_cards: Record<string, string[]>;
  corrected_situation?: PokerSituation | null;
  reviewed_at: string;
  reviewed_by?: string | null;
}

export interface CaptureCorrectionDiff {
  original_valid: boolean;
  corrected_valid: boolean;
  original_best_action?: string | null;
  corrected_best_action?: string | null;
  missing_fields_removed: string[];
  missing_fields_added: string[];
  confidence_delta: number;
  recommendation_changed: boolean;
  improvement_score: number;
}

export interface CaptureTickReplayCorrectionResponse {
  source_ref: string;
  original_decision_status: string;
  corrected_parse_result?: SituationParseResponse | null;
  corrected_situation?: PokerSituation | null;
  corrected_advisor_response?: DecisionAdvisorResponse | null;
  diff: CaptureCorrectionDiff;
  warnings: string[];
}

export interface CaptureFeedbackTaskCreateRequest {
  task_type?: "capture_region_fix" | "card_template_needed" | "parser_rule_needed" | "solution_needed" | "quality_sample" | null;
  priority: number;
  reason?: string | null;
  suggested_action?: string | null;
  actor?: string | null;
}

export interface CaptureFeedbackTaskRead {
  task_id: number;
  source_ref: string;
  task_type: string;
  status: string;
  priority: number;
  reason: string;
  suggested_action: string;
  payload: Record<string, unknown>;
  created_at: string;
  updated_at?: string | null;
  actor?: string | null;
}

export interface CaptureFeedbackTaskListResponse {
  items: CaptureFeedbackTaskRead[];
  total_count: number;
  status_counts: Record<string, number>;
  type_counts: Record<string, number>;
}

export interface CaptureRegressionCaseCreateRequest {
  case_type?: "parser_regression" | "card_regression" | "advisor_regression" | "capture_quality_sample" | null;
  tags?: string[];
  actor?: string | null;
}

export interface CaptureRegressionCaseRead {
  case_id: string;
  source_ref: string;
  case_type: string;
  quality_label?: string | null;
  input_text: string;
  expected_situation?: PokerSituation | null;
  expected_cards: Record<string, string[]>;
  expected_best_action?: string | null;
  expected_missing_fields: string[];
  expected_valid: boolean;
  tags: string[];
  created_at: string;
  created_by?: string | null;
}

export interface CaptureRegressionCaseListResponse {
  items: CaptureRegressionCaseRead[];
  total_count: number;
  type_counts: Record<string, number>;
  quality_counts: Record<string, number>;
}

export interface CaptureRegressionCheck {
  name: string;
  passed: boolean;
  expected?: unknown;
  actual?: unknown;
}

export interface CaptureRegressionCaseRunResponse {
  case_id: string;
  passed: boolean;
  checks: CaptureRegressionCheck[];
  actual_parse_result?: SituationParseResponse | null;
  actual_advisor_response?: DecisionAdvisorResponse | null;
  failures: string[];
}

export interface CaptureRegressionBatchRunResponse {
  total: number;
  passed: number;
  failed: number;
  pass_rate: number;
  results: CaptureRegressionCaseRunResponse[];
}

export interface CaptureRegressionInventoryResponse {
  total_cases: number;
  cases_by_type: Record<string, number>;
  cases_by_quality: Record<string, number>;
  cases_by_tag: Record<string, number>;
  newest_case_at?: string | null;
  oldest_case_at?: string | null;
  recent_run_count: number;
  recent_pass_rate: number;
  failed_case_ids: string[];
  stale_case_ids: string[];
}

export interface CaptureRegressionQualityGateResponse {
  status: "pass" | "warning" | "fail";
  score: number;
  checks: Array<{ name: string; status: "pass" | "warning" | "fail"; expected?: unknown; actual?: unknown; message: string }>;
  recommendation: string;
  blocking_failures: string[];
  warnings: string[];
}

export interface CaptureRegressionFailureItem {
  case_id: string;
  case_type: string;
  source_ref: string;
  failures: string[];
  last_run_at: string;
  suggested_fix: string;
}

export interface CaptureRegressionFailuresResponse {
  items: CaptureRegressionFailureItem[];
  total_count: number;
}

export interface CaptureRegressionExportRequest {
  case_type?: string | null;
  quality_label?: string | null;
  tag?: string | null;
  limit: number;
  overwrite: boolean;
  target_dir: string;
}

export interface CaptureRegressionExportResponse {
  exported_count: number;
  skipped_count: number;
  files: string[];
  warnings: string[];
}

export interface CardTemplateRoi {
  left: number;
  top: number;
  width: number;
  height: number;
}

export interface CardTemplateSaveRequest {
  screenshot_filename: string;
  config?: CaptureConfig | null;
  region: CaptureRegion;
  segment_index: number;
  template_type: "rank" | "suit";
  template_key: string;
  roi: CardTemplateRoi;
  template_dir?: string | null;
}

export interface CardTemplateSaveResponse {
  template_type: string;
  template_key: string;
  path: string;
  width: number;
  height: number;
  segment_index: number;
  roi: CardTemplateRoi;
  warnings: string[];
}

export interface CardTemplateRead {
  key: string;
  path: string;
  width: number;
  height: number;
  updated_at: number;
}

export interface CardTemplateListResponse {
  template_dir: string;
  ranks: CardTemplateRead[];
  suits: CardTemplateRead[];
}

export interface SolutionComparisonSide {
  config_id: string;
  config_name: string;
  status: "unsolved" | "queued" | "running" | "done" | "failed" | "skipped" | "cancelled";
  recommended_action?: ActionEvaluation | null;
  action_evaluations: ActionEvaluation[];
  quality_status?: string | null;
  ev_source?: string | null;
}

export interface ActionDelta {
  action_key: string;
  label: string;
  base_ev_bb?: number | null;
  compare_ev_bb?: number | null;
  delta_ev_bb?: number | null;
  base_frequency_percent?: number | null;
  compare_frequency_percent?: number | null;
  delta_frequency_percent?: number | null;
}

export interface SolutionCompareRequest {
  spot_id: string;
  base_config_id: string;
  compare_config_id: string;
}

export interface SolutionCompareResponse {
  spot_id: string;
  base: SolutionComparisonSide;
  compare: SolutionComparisonSide;
  deltas: ActionDelta[];
  summary: string;
}

export interface StudyMarkCreate {
  spot_id: string;
  config_id: string;
  mark_type: "review" | "hard" | "mistake" | "favorite";
  note?: string | null;
}

export interface StudyMarkRead {
  id: number;
  spot_id: string;
  config_id: string;
  mark_type: "review" | "hard" | "mistake" | "favorite";
  note?: string | null;
  status: "open" | "done" | "snoozed" | "archived";
  last_reviewed_at?: string | null;
  review_count: number;
  next_review_at?: string | null;
  created_at: string;
  updated_at: string;
}

export interface ReviewQueueRequest {
  mark_types: Array<"review" | "hard" | "mistake" | "favorite">;
  status?: "open" | "done" | "snoozed" | "archived" | null;
  due_only: boolean;
  limit: number;
  offset: number;
}

export interface ReviewQueueItem {
  mark: StudyMarkRead;
  detail: SolutionDetailResponse;
  due_now: boolean;
}

export interface ReviewQueueResponse {
  total_count: number;
  open_count: number;
  due_count: number;
  limit: number;
  offset: number;
  items: ReviewQueueItem[];
}

export interface ReviewActionRequest {
  action: "done" | "again" | "later" | "archive";
}

export interface StudyProgressRequest {
  period?: "all" | "today" | "7d" | "30d" | "custom";
  date_from?: string | null;
  date_to?: string | null;
  mark_types: Array<"review" | "hard" | "mistake" | "favorite">;
  statuses: Array<"open" | "done" | "snoozed" | "archived">;
}

export interface LeakBreakdownItem {
  key: string;
  label: string;
  street: string;
  action_line: string;
  range_profile: string;
  total_marks: number;
  open_count: number;
  due_count: number;
  mistake_count: number;
  hard_count: number;
  reviewed_count: number;
  average_review_count: number;
}

export interface StudyProgressResponse {
  period_label: string;
  total_marks: number;
  open_count: number;
  due_count: number;
  done_count: number;
  snoozed_count: number;
  archived_count: number;
  reviewed_count: number;
  average_review_count: number;
  reviewed_in_period: number;
  again_count: number;
  later_count: number;
  done_action_count: number;
  archive_action_count: number;
  again_rate: number;
  hard_mistake_share: number;
  due_open_ratio: number;
  mark_type_distribution: Record<string, number>;
  status_distribution: Record<string, number>;
  street_distribution: Record<string, number>;
  position_family_distribution: Record<string, number>;
  action_line_distribution: Record<string, number>;
  range_profile_distribution: Record<string, number>;
  board_tag_distribution: Record<string, number>;
  hero_tag_distribution: Record<string, number>;
  daily_review_counts: Record<string, number>;
  leak_breakdown: LeakBreakdownItem[];
  top_due_items: ReviewQueueItem[];
}

export interface DrillRecommendationRequest {
  period?: "all" | "today" | "7d" | "30d" | "custom";
  date_from?: string | null;
  date_to?: string | null;
  mark_types: Array<"review" | "hard" | "mistake" | "favorite">;
  streets: Array<"flop" | "turn" | "river">;
  action_lines: string[];
  range_profiles: string[];
  include_done: boolean;
  limit: number;
}

export interface DrillRecommendationItem {
  spot_id: string;
  config_id: string;
  mark_id: number;
  priority_score: number;
  reason: string;
  street: string;
  action_line: string;
  range_profile: string;
  mark_type: string;
  status: string;
  review_count: number;
  due_now: boolean;
  last_reviewed_at?: string | null;
  detail: SolutionDetailResponse;
}

export interface DrillRecommendationResponse {
  total_count: number;
  period_label: string;
  limit: number;
  items: DrillRecommendationItem[];
  reason_summary: Record<string, number>;
}

export interface DrillSessionCreateRequest {
  recommendation_request: DrillRecommendationRequest;
}

export interface DrillSessionRead {
  id: number;
  session_id: string;
  status: string;
  source: string;
  total_count: number;
  current_index: number;
  settings_json: string;
  created_at: string;
  completed_at?: string | null;
}

export interface DrillSessionItemRead {
  id: number;
  session_id: string;
  mark_id: number;
  spot_id: string;
  config_id: string;
  order_index: number;
  status: string;
  selected_action?: string | null;
  selected_amount?: number | null;
  is_correct?: boolean | null;
  score_delta?: number | null;
  answered_at?: string | null;
  detail?: SolutionDetailResponse | null;
}

export interface DrillSessionSummary {
  total_count: number;
  answered_count: number;
  pending_count: number;
  skipped_count: number;
  correct_count: number;
  incorrect_count: number;
  ungraded_count: number;
  accuracy_percent: number;
}

export interface DrillSessionResponse {
  session: DrillSessionRead;
  items: DrillSessionItemRead[];
  current_item?: DrillSessionItemRead | null;
  summary: DrillSessionSummary;
}

export interface DrillAnswerRequest {
  selected_action: string;
  selected_amount?: number | null;
}

export interface DrillAnswerResponse {
  item: DrillSessionItemRead;
  session: DrillSessionRead;
  is_correct?: boolean | null;
  expected_action?: string | null;
  expected_amount?: number | null;
  explanation: string;
  summary: DrillSessionSummary;
}

export interface SpotPackGenerateRequest {
  name: string;
  description?: string | null;
  position_family: "BTN_vs_BB" | "SB_vs_BB" | "CO_vs_BTN" | "BB_vs_UTG";
  street: "flop" | "turn" | "river";
  config_id: string;
  stack_bb: number;
  pot_bb: number;
  board_textures: string[];
  hero_buckets: string[];
  runout_textures: string[];
  max_boards: number;
  max_runouts_per_board: number;
  hands_per_board: number;
  action_line_template_id?: string | null;
  action_line_tags: string[];
  range_profile_id?: string | null;
}

export interface SpotPackRead {
  id: number;
  pack_id: string;
  name: string;
  description?: string | null;
  spot_family: string;
  street: string;
  position_family: string;
  config_id: string;
  generation_params_json: string;
  total_count: number;
  created_at: string;
}

export interface SpotPackItemRead {
  id: number;
  pack_id: string;
  spot_id: string;
  board_cards_json: string;
  hero_cards_json: string;
  tags_json: string;
  created_at: string;
}

export interface SpotPackSummary {
  pack: SpotPackRead;
  items: SpotPackItemRead[];
}

export interface SpotPackPreviewItem {
  spot_id: string;
  board_cards: string[];
  hero_cards: string[];
  board_tags: string[];
  hero_tags: string[];
  runout_tags: string[];
  action_line_tags: string[];
  node_path: string;
  range_profile_id: string;
  range_profile_name: string;
  range_profile_tags: string[];
  pot_size: number;
  current_bet: number;
  acting_position?: string | null;
  situation: PokerSituation;
}

export interface SpotPackQuality {
  total_spots: number;
  unique_boards: number;
  unique_hero_hands: number;
  board_tag_distribution: Record<string, number>;
  hero_tag_distribution: Record<string, number>;
  runout_tag_distribution: Record<string, number>;
  street_distribution: Record<string, number>;
  action_line_distribution: Record<string, number>;
  node_path_distribution: Record<string, number>;
  range_profile_distribution: Record<string, number>;
  turn_count: number;
  river_count: number;
  solved_count: number;
  batchable_count: number;
  warnings: string[];
}

export interface SpotPackPreviewResponse {
  items: SpotPackPreviewItem[];
  quality: SpotPackQuality;
}

export interface SpotPackTemplateRead {
  template_id: string;
  name: string;
  description: string;
  position_family: string;
  street: string;
  stack_bb: number;
  pot_bb: number;
  board_textures: string[];
  hero_buckets: string[];
  runout_textures: string[];
  max_boards: number;
  max_runouts_per_board: number;
  hands_per_board: number;
}

export interface ActionLineTemplateRead {
  template_id: string;
  name: string;
  street: string;
  position_family: string;
  pot_size_bb: number;
  current_bet_bb: number;
  acting_position: string;
  tags: string[];
  node_path: string;
}

export interface RangeProfileRead {
  profile_id: string;
  name: string;
  description: string;
  position_family: string;
  street: string;
  action_line_tags: string[];
  node_path_patterns: string[];
  ip_range: string;
  oop_range: string;
  tags: string[];
}

export interface BatchSolveRead {
  id: number;
  name: string;
  config_id: string;
  status: "queued" | "running" | "paused" | "done" | "failed" | "warning" | "cancelled";
  total_count: number;
  queued_count: number;
  running_count: number;
  done_count: number;
  failed_count: number;
  skipped_count: number;
  cancelled_count: number;
  progress_percent: number;
  items_per_minute?: number | null;
  estimated_seconds_remaining?: number | null;
  last_processed_spot_id?: string | null;
  last_error?: string | null;
  created_at: string;
  started_at?: string | null;
  finished_at?: string | null;
}

export interface BatchSolveItemRead {
  id: number;
  batch_id: number;
  spot_id: string;
  solution_id: string;
  status: "queued" | "running" | "done" | "failed" | "skipped" | "cancelled";
  worker_id?: string | null;
  attempt_count: number;
  error?: string | null;
  created_at: string;
  locked_at?: string | null;
  heartbeat_at?: string | null;
  started_at?: string | null;
  finished_at?: string | null;
}

export interface BatchSolveSummary {
  batch: BatchSolveRead;
  items: BatchSolveItemRead[];
}

export interface MvpCoverageCell {
  stack_bucket: string;
  board_texture: string;
  hero_bucket: string;
  action_line: string;
  status?: string | null;
  spot_count: number;
  solution_count: number;
  exact_ready_count: number;
  priority: number;
}

export interface MvpCoverageResponse {
  scope_id: string;
  total_target_cells: number;
  covered_cells: number;
  missing_cells: number;
  exact_ready_cells: number;
  coverage_percent: number;
  exact_ready_percent: number;
  distributions: Record<string, Record<string, number>>;
  top_missing_cells: MvpCoverageCell[];
  cells: MvpCoverageCell[];
  warnings: string[];
}

export interface MvpReadinessResponse {
  scope_id: string;
  title: string;
  quality_rules: Record<string, unknown>;
  primary_build_id?: string | null;
  active_build_ids: string[];
  coverage: Record<string, unknown>;
  known_gaps: string[];
  warnings: string[];
  recommendation: string;
}

export interface MvpRecommendedConfigResponse {
  config_id?: string | null;
  name?: string | null;
  solver_kind?: string | null;
  solver_version?: string | null;
  is_real: boolean;
  is_demo: boolean;
  needs_config: boolean;
  available_count: number;
  recommendation: string;
  warnings: string[];
}

export interface MvpGateCheck {
  name: string;
  status: "pass" | "warning" | "fail";
  score_delta: number;
  message: string;
  actual?: unknown;
  expected?: unknown;
}

export interface MvpGateResponse {
  scope_id: string;
  status: "ready" | "warning" | "blocked";
  score: number;
  can_use_for_study: boolean;
  can_label_as_gto_like_mvp: boolean;
  coverage_percent: number;
  exact_ready_percent: number;
  checks: MvpGateCheck[];
  blocking_reasons: string[];
  warnings: string[];
  next_actions: string[];
  batch_backlog: Record<string, unknown>;
}

export interface MvpMissingCoverageBatchRequest {
  config_id: string;
  name?: string;
  max_cells: number;
  boards_per_cell: number;
  hands_per_cell: number;
  skip_existing: boolean;
  dry_run: boolean;
}

export interface MvpMissingCoverageBatchResponse {
  scope_id: string;
  dry_run: boolean;
  pack?: SpotPackRead | null;
  batch?: BatchSolveRead | null;
  selected_cells: MvpCoverageCell[];
  generated_count: number;
  new_spot_count: number;
  existing_spot_count: number;
  queued_count: number;
  skipped_count: number;
  generation_request: Record<string, unknown>;
  sample_spots: Record<string, unknown>[];
  warnings: string[];
  next_step: string;
}

export interface MvpSolveNextRequest {
  config_id: string;
  max_cells: number;
  boards_per_cell: number;
  hands_per_cell: number;
  max_items: number;
  retry_failed: boolean;
  stop_on_error: boolean;
  skip_existing: boolean;
  dry_run: boolean;
}

export interface MvpSolveNextResponse {
  scope_id: string;
  dry_run: boolean;
  created_batch: boolean;
  pack?: SpotPackRead | null;
  batch?: BatchSolveRead | null;
  selected_cells: MvpCoverageCell[];
  generated_count: number;
  new_spot_count: number;
  existing_spot_count: number;
  queued_count: number;
  skipped_count: number;
  requested_max_items: number;
  processed_count: number;
  done_delta: number;
  failed_delta: number;
  queued_delta: number;
  skipped_delta: number;
  coverage_before: Record<string, unknown>;
  coverage_after: Record<string, unknown>;
  warnings: string[];
  next_step: string;
}

export interface MvpBatchRunChunkRequest {
  max_items: number;
  retry_failed: boolean;
  stop_on_error: boolean;
}

export interface MvpBatchStatusResponse {
  scope_id: string;
  batch: BatchSolveRead;
  pack: SpotPackRead;
  total_count: number;
  queued_count: number;
  running_count: number;
  done_count: number;
  failed_count: number;
  skipped_count: number;
  progress_percent: number;
  mvp_coverage_percent: number;
  mvp_exact_ready_percent: number;
  can_continue: boolean;
  warnings: string[];
  next_step: string;
}

export interface MvpBatchRunChunkResponse {
  scope_id: string;
  batch: BatchSolveRead;
  pack: SpotPackRead;
  requested_max_items: number;
  processed_count: number;
  done_delta: number;
  failed_delta: number;
  queued_delta: number;
  skipped_delta: number;
  coverage_before: Record<string, unknown>;
  coverage_after: Record<string, unknown>;
  warnings: string[];
  next_step: string;
}

export interface MvpRunUntilLimitRequest {
  max_chunks: number;
  max_items_per_chunk: number;
  retry_failed: boolean;
  stop_on_error: boolean;
  stop_when_queue_empty: boolean;
  dry_run: boolean;
}

export interface MvpRunChunkIteration {
  index: number;
  batch_id: number;
  processed_count: number;
  done_delta: number;
  failed_delta: number;
  queued_delta: number;
  skipped_delta: number;
  queued_after: number;
  failed_after: number;
  progress_percent_after: number;
  stopped_after_iteration: boolean;
  note?: string | null;
}

export interface MvpRunUntilLimitResponse {
  scope_id: string;
  dry_run: boolean;
  batch: BatchSolveRead;
  pack: SpotPackRead;
  requested_max_chunks: number;
  requested_max_items_per_chunk: number;
  iterations: MvpRunChunkIteration[];
  total_processed_count: number;
  total_done_delta: number;
  total_failed_delta: number;
  total_queued_delta: number;
  total_skipped_delta: number;
  coverage_before: Record<string, unknown>;
  coverage_after: Record<string, unknown>;
  stopped_reason: string;
  warnings: string[];
  next_step: string;
}

export interface MvpRunProgressChunk {
  index: number;
  processed_count: number;
  done_delta: number;
  failed_delta: number;
  queued_after: number;
  failed_after: number;
  progress_percent_after: number;
  note?: string | null;
}

export interface MvpRunProgressSnapshot {
  run_id: number;
  batch_id: number;
  status: string;
  current_chunk_index: number;
  processed_chunks_count: number;
  requested_max_chunks: number;
  requested_max_items_per_chunk: number;
  total_processed_count: number;
  total_done_delta: number;
  total_failed_delta: number;
  queued_after: number;
  failed_after: number;
  stopped_reason?: string | null;
  last_note?: string | null;
  last_chunk?: MvpRunProgressChunk | null;
  updated_at: string;
}

export interface MvpRunJobCreateRequest {
  batch_id: number;
  max_chunks: number;
  max_items_per_chunk: number;
  retry_failed: boolean;
  stop_on_error: boolean;
  stop_when_queue_empty: boolean;
  start_immediately: boolean;
}

export interface MvpRunJobRead {
  id: number;
  batch_id: number;
  status: "queued" | "running" | "done" | "failed" | "cancelled";
  max_chunks: number;
  max_items_per_chunk: number;
  retry_failed: boolean;
  stop_on_error: boolean;
  stop_when_queue_empty: boolean;
  total_processed_count: number;
  total_done_delta: number;
  total_failed_delta: number;
  stopped_reason?: string | null;
  error?: string | null;
  claimed_by?: string | null;
  claimed_at?: string | null;
  heartbeat_at?: string | null;
  claim_expires_at?: string | null;
  attempt_count: number;
  is_claim_expired: boolean;
  cancel_requested: boolean;
  cancel_requested_at?: string | null;
  cancel_requested_by?: string | null;
  cancel_reason?: string | null;
  progress?: MvpRunProgressSnapshot | null;
  last_progress_at?: string | null;
  current_chunk_index: number;
  processed_chunks_count: number;
  created_at: string;
  started_at?: string | null;
  finished_at?: string | null;
}

export interface MvpRunJobStatusResponse {
  run: MvpRunJobRead;
  result?: MvpRunUntilLimitResponse | null;
  warnings: string[];
  next_step: string;
}

export interface MvpRunJobListResponse {
  runs: MvpRunJobRead[];
  total_count: number;
}

export interface MvpRunEventRead {
  id: number;
  run_id: number;
  batch_id: number;
  worker_id?: string | null;
  event_type: string;
  message: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface MvpRunEventListResponse {
  events: MvpRunEventRead[];
  total_count: number;
}

export interface MvpRunRecoveryRequest {
  max_age_seconds: number;
  dry_run: boolean;
  limit: number;
}

export interface MvpRunRecoveryItem {
  run_id: number;
  batch_id: number;
  status: string;
  claimed_by?: string | null;
  claim_expires_at?: string | null;
  heartbeat_at?: string | null;
  age_seconds?: number | null;
  reason: string;
  action: string;
}

export interface MvpRunRecoveryResponse {
  dry_run: boolean;
  selected_count: number;
  recovered_count: number;
  items: MvpRunRecoveryItem[];
  warnings: string[];
  next_step: string;
}

export interface MvpWorkerStatusRead {
  worker_id: string;
  status: "idle" | "running" | "stopping" | "stopped" | "failed";
  last_heartbeat_at?: string | null;
  last_run_job_id?: number | null;
  processed_jobs_count: number;
  failed_jobs_count: number;
  last_error?: string | null;
  metadata: Record<string, unknown>;
  heartbeat_age_seconds?: number | null;
  is_stale: boolean;
  started_at?: string | null;
  stopped_at?: string | null;
  updated_at: string;
}

export interface MvpWorkerStatusListResponse {
  workers: MvpWorkerStatusRead[];
  total_count: number;
  queued_run_jobs_count: number;
}

export interface MvpWorkerAlert {
  alert_id: string;
  severity: "info" | "warning" | "critical";
  category: "worker" | "run_job" | "recovery" | "cancel" | "queue";
  title: string;
  message: string;
  run_id?: number | null;
  worker_id?: string | null;
  action_label?: string | null;
  action_hint?: string | null;
  created_at: string;
  state_status: "open" | "acknowledged" | "snoozed" | "resolved";
  acknowledged_at?: string | null;
  acknowledged_by?: string | null;
  snoozed_until?: string | null;
  assigned_to?: string | null;
  assigned_at?: string | null;
  assigned_by?: string | null;
  note?: string | null;
  is_snoozed: boolean;
  is_acknowledged: boolean;
}

export interface MvpWorkerAlertResponse {
  alerts: MvpWorkerAlert[];
  total_count: number;
  critical_count: number;
  warning_count: number;
  info_count: number;
}

export interface MvpWorkerAlertActionRequest {
  actor: string;
  note?: string | null;
}

export interface MvpWorkerAlertSnoozeRequest extends MvpWorkerAlertActionRequest {
  minutes: number;
}

export interface MvpWorkerAlertAssignRequest extends MvpWorkerAlertActionRequest {
  assigned_to: string;
}

export interface MvpWorkerAlertStateRead {
  alert_id: string;
  status: "open" | "acknowledged" | "snoozed" | "resolved";
  acknowledged_at?: string | null;
  acknowledged_by?: string | null;
  snoozed_until?: string | null;
  assigned_to?: string | null;
  assigned_at?: string | null;
  assigned_by?: string | null;
  note?: string | null;
  created_at: string;
  updated_at: string;
}

export interface MvpWorkerAlertEventRead {
  id: number;
  alert_id: string;
  event_type: "acknowledged" | "snoozed" | "unsnoozed" | "resolved" | "assigned" | "unassigned";
  actor: string;
  note?: string | null;
  previous_status?: string | null;
  next_status: string;
  snoozed_until?: string | null;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface MvpWorkerAlertEventListResponse {
  events: MvpWorkerAlertEventRead[];
  total_count: number;
}

export interface MvpAlertNotificationRead {
  id: number;
  alert_id: string;
  notification_type: string;
  severity: "info" | "warning" | "critical";
  recipient: string;
  channel: string;
  status: "queued" | "sent" | "failed" | "skipped";
  dedupe_key: string;
  message: string;
  metadata: Record<string, unknown>;
  attempt_count: number;
  max_attempts: number;
  next_retry_at?: string | null;
  last_attempt_at?: string | null;
  dead_letter_at?: string | null;
  created_at: string;
  sent_at?: string | null;
  failed_at?: string | null;
  error?: string | null;
}

export interface MvpAlertNotificationListResponse {
  notifications: MvpAlertNotificationRead[];
  total_count: number;
}

export interface MvpAlertNotificationBuildRequest {
  recipient: string;
  channel: "dashboard" | "log" | "telegram";
  limit: number;
}

export interface MvpAlertNotificationBuildResponse {
  created_count: number;
  skipped_count: number;
  notifications: MvpAlertNotificationRead[];
}

export interface MvpNotificationSchedulerStateRead {
  scheduler_id: string;
  status: "idle" | "running" | "failed" | "stopped";
  last_started_at?: string | null;
  last_finished_at?: string | null;
  last_heartbeat_at?: string | null;
  last_created_count: number;
  last_skipped_count: number;
  last_error?: string | null;
  interval_seconds: number;
  metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface MvpNotificationSchedulerRunRequest {
  scheduler_id: string;
  recipient: string;
  channel: "dashboard" | "log" | "telegram";
  limit: number;
  interval_seconds: number;
}

export interface MvpNotificationSchedulerRunResponse {
  state: MvpNotificationSchedulerStateRead;
  created_count: number;
  skipped_count: number;
  notifications: MvpAlertNotificationRead[];
}

export interface MvpNotificationDeliveryRequest {
  limit: number;
  channel?: "dashboard" | "log" | "telegram" | null;
}

export interface MvpNotificationDeliveryItem {
  notification_id: number;
  alert_id: string;
  channel: string;
  status_before: string;
  status_after: string;
  delivered: boolean;
  error?: string | null;
}

export interface MvpNotificationDeliveryResponse {
  processed_count: number;
  sent_count: number;
  skipped_count: number;
  failed_count: number;
  items: MvpNotificationDeliveryItem[];
}

export interface MvpNotificationRetryRequest {
  limit: number;
  channel?: "dashboard" | "log" | "telegram" | null;
}

export interface MvpNotificationRetryResponse {
  retryable_count: number;
  reset_count: number;
  delivery_result: MvpNotificationDeliveryResponse;
}

export interface MvpNotificationChannelConfigRead {
  channel: string;
  recipient: string;
  enabled: boolean;
  min_severity: "info" | "warning" | "critical";
  max_per_run: number;
  max_attempts: number;
  backoff_seconds: number[];
  dry_run: boolean;
  metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface MvpNotificationChannelConfigUpdateRequest {
  enabled?: boolean | null;
  min_severity?: "info" | "warning" | "critical" | null;
  max_per_run?: number | null;
  max_attempts?: number | null;
  backoff_seconds?: number[] | null;
  dry_run?: boolean | null;
  metadata?: Record<string, unknown> | null;
}

export interface MvpNotificationChannelConfigListResponse {
  configs: MvpNotificationChannelConfigRead[];
  total_count: number;
}

export interface KnowledgeBaseScopeRead {
  scope_id: string;
  name: string;
  description: string;
  spot_pack_request: Record<string, unknown>;
}

export interface KnowledgeBaseBuildCreate {
  scope_id: string;
  config_id: string;
  name: string;
  allow_broken_primary?: boolean;
}

export interface KnowledgeBaseExpansionPreviewRequest {
  scope_id: string;
  config_id: string;
  name?: string | null;
}

export interface KnowledgeBaseExpansionPreviewResponse {
  scope_id: string;
  config_id: string;
  total_spots: number;
  unique_spot_count: number;
  duplicate_in_preview_count: number;
  existing_spot_count: number;
  new_spot_count: number;
  solved_count: number;
  queued_count: number;
  running_count: number;
  failed_count: number;
  skipped_count: number;
  archived_overlap_count: number;
  board_texture_distribution: Record<string, number>;
  hero_bucket_distribution: Record<string, number>;
  sample_new_spot_ids: string[];
  sample_existing_spot_ids: string[];
  warnings: string[];
  recommendation: string;
}

export interface KnowledgeBaseBuildRead {
  id: number;
  build_id: string;
  scope_id: string;
  name: string;
  status: string;
  pack_id?: string | null;
  batch_id?: number | null;
  config_id: string;
  planned_count: number;
  solved_count: number;
  failed_count: number;
  coverage_json: string;
  is_archived: number;
  archived_at?: string | null;
  is_primary: number;
  primary_at?: string | null;
  activated_from_build_id?: string | null;
  created_at: string;
  updated_at: string;
}

export interface KnowledgeBaseBuildSummary {
  build: KnowledgeBaseBuildRead;
  pack?: SpotPackRead | null;
  batch?: BatchSolveRead | null;
  coverage: Record<string, unknown>;
}

export interface KnowledgeBaseInventoryBuild {
  build_id: string;
  name: string;
  status: string;
  usage_status: string;
  is_archived: boolean;
  archived_at?: string | null;
  is_primary: boolean;
  primary_at?: string | null;
  activated_from_build_id?: string | null;
  scope_id: string;
  config_id: string;
  solver_kind?: string | null;
  pack_id?: string | null;
  batch_id?: number | null;
  planned_count: number;
  solved_count: number;
  failed_count: number;
  solved_percent: number;
  quality_status_distribution: Record<string, number>;
  solver_kind_distribution: Record<string, number>;
  solver_source_distribution: Record<string, number>;
  ev_source_distribution: Record<string, number>;
  duplicate_spot_count: number;
  recommendation: string;
}

export interface KnowledgeBaseInventoryResponse {
  builds: KnowledgeBaseInventoryBuild[];
  solution_counts: Record<string, number>;
  build_status_counts: Record<string, number>;
  primary_build_id?: string | null;
  primary_candidate_ids: string[];
  previous_primary_build_ids: string[];
  active_build_ids: string[];
  archived_build_ids: string[];
  recommended_archive_build_ids: string[];
  warnings: string[];
}

export interface KnowledgeBaseReadinessResponse {
  build_id: string;
  status: string;
  usage_status: string;
  recommendation: "continue" | "pause_and_debug" | "archive_candidate" | "ready_for_activation";
  next_action: string;
  can_continue: boolean;
  can_activate: boolean;
  blocking_reasons: string[];
  planned_count: number;
  solved_count: number;
  failed_count: number;
  queued_count: number;
  running_count: number;
  skipped_count: number;
  remaining_count: number;
  completed_count: number;
  solved_percent: number;
  validated_count: number;
  ev_backed_count: number;
  unknown_count: number;
  warning_count: number;
  failed_item_count: number;
  quality_status_distribution: Record<string, number>;
  ev_source_distribution: Record<string, number>;
  estimated_seconds_remaining?: number | null;
  message: string;
  warnings: string[];
}

export interface KnowledgeBaseBuildCompareResponse {
  build_id: string;
  other_build_id: string;
  recommendation: "primary_superset" | "primary_equivalent" | "primary_missing_coverage" | "pause_and_debug";
  build_planned_count: number;
  other_planned_count: number;
  build_validated_count: number;
  other_validated_count: number;
  build_ev_backed_count: number;
  other_ev_backed_count: number;
  build_failed_count: number;
  other_failed_count: number;
  shared_spot_count: number;
  build_only_spot_count: number;
  other_only_spot_count: number;
  shared_exact_solution_count: number;
  board_texture_delta: Record<string, number>;
  hero_bucket_delta: Record<string, number>;
  action_line_delta: Record<string, number>;
  range_profile_delta: Record<string, number>;
  warnings: string[];
}

export interface KnowledgeBaseActivationDecisionResponse {
  build_id: string;
  current_primary_build_id?: string | null;
  decision: "activate_as_primary" | "keep_as_active_branch" | "pause_and_debug" | "not_ready";
  can_activate: boolean;
  should_replace_primary: boolean;
  reason: string;
  compare_to_primary?: KnowledgeBaseBuildCompareResponse | null;
  warnings: string[];
}

export interface KnowledgeBaseAuditCheck {
  name: string;
  status: "ok" | "warning" | "broken";
  message: string;
}

export interface KnowledgeBaseRealAnswerSample {
  spot_id: string;
  build_id: string;
  status: string;
  source: string;
  solver_kind?: string | null;
  quality_status?: string | null;
  ev_source?: string | null;
  has_recommendation: boolean;
}

export interface KnowledgeBasePrimaryAuditResponse {
  status: "healthy" | "warning" | "broken";
  primary_build_id?: string | null;
  previous_primary_build_ids: string[];
  checks: KnowledgeBaseAuditCheck[];
  recommendation: string;
  compare_to_previous?: KnowledgeBaseBuildCompareResponse | null;
  sample_real_answer_results: KnowledgeBaseRealAnswerSample[];
}

export interface KnowledgeBaseRollbackRequest {
  reason: string;
}

export interface KnowledgeBaseEventRead {
  id: number;
  event_type: string;
  build_id?: string | null;
  related_build_id?: string | null;
  status: string;
  message: string;
  metadata_json: string;
  created_at: string;
}

export interface KnowledgeBaseManualActionEventRequest {
  action: "candidate_promote" | "candidate_build_run" | "build_run";
  candidate_id?: string | null;
  build_id?: string | null;
  from_approval?: string | null;
  from_candidate?: string | null;
  mode?: string | null;
  max_items?: number | null;
  require_text?: string | null;
  actor?: string | null;
  checks?: Array<Record<string, unknown>>;
  message?: string | null;
}

export interface KnowledgeBaseManualActionEventResponse {
  event: KnowledgeBaseEventRead;
}

export interface KnowledgeBaseManualActionEventHistoryResponse {
  events: KnowledgeBaseEventRead[];
  actor_counts: Record<string, number>;
  action_counts: Record<string, number>;
  total_count: number;
}

export interface KnowledgeBaseCoverageGapsResponse {
  primary_build_id?: string | null;
  audit_status: "healthy" | "warning" | "broken";
  gate_status: "allowed" | "warning" | "blocked";
  covered_scope_ids: string[];
  missing_scope_ids: string[];
  board_texture_coverage: Record<string, number>;
  hero_bucket_coverage: Record<string, number>;
  action_line_coverage: Record<string, number>;
  range_profile_coverage: Record<string, number>;
  street_coverage: Record<string, number>;
  stack_depth_coverage: Record<string, number>;
  position_family_coverage: Record<string, number>;
  warnings: string[];
}

export interface KnowledgeBaseNextExpansionRecommendation {
  scope_id: string;
  name: string;
  priority: number;
  reason: string;
  risk: "low" | "medium" | "high";
  estimated_spots: number;
  estimated_new_spots: number;
  estimated_existing_spots: number;
  estimated_solved_spots: number;
  estimated_seconds?: number | null;
  recommendation: string;
  warnings: string[];
}

export interface KnowledgeBaseNextExpansionsResponse {
  primary_build_id?: string | null;
  audit_status: "healthy" | "warning" | "broken";
  gate_status: "allowed" | "warning" | "blocked";
  reason: string;
  config_id?: string | null;
  recommendations: KnowledgeBaseNextExpansionRecommendation[];
}

export interface KnowledgeBaseBranchRead {
  branch_key: string;
  build_id: string;
  usage_status: string;
  position_family: string;
  street: string;
  stack_depth: string;
  action_line: string;
  range_profile?: string | null;
  planned_count: number;
  solved_count: number;
  validated_count: number;
  ev_backed_count: number;
  is_primary: boolean;
  is_ready: boolean;
  is_archived: boolean;
}

export interface KnowledgeBaseBranchesResponse {
  branches: KnowledgeBaseBranchRead[];
}

export interface KnowledgeBaseBranchMatchPreviewResponse {
  spot_id?: string | null;
  status: "exact_match" | "similar_branch_available" | "unsupported_spot" | "missing_branch" | "queued_or_unsolved";
  matched_branch?: KnowledgeBaseBranchRead | null;
  candidate_branches: KnowledgeBaseBranchRead[];
  missing_reason?: string | null;
  recommended_next_action: "use_real_answer" | "queue_exact_solve" | "create_branch_candidate" | "use_similar_with_warning" | "unsupported";
}

export interface KnowledgeBaseBranchCandidateDraft {
  position_family: string;
  street: string;
  stack_depth: string;
  action_line: string;
  recommended_scope_name: string;
}

export interface KnowledgeBaseBranchCandidateRead {
  id: number;
  candidate_id: string;
  status: string;
  source_spot_id?: string | null;
  position_family: string;
  street: string;
  stack_depth: string;
  action_line: string;
  recommended_scope_name: string;
  reason?: string | null;
  priority: number;
  promoted_build_id?: string | null;
  promotion_preset_id?: string | null;
  promotion_overrides: Record<string, unknown>;
  promotion_notes?: string | null;
  created_at: string;
  updated_at: string;
}

export interface KnowledgeBaseBranchCandidateCreateResponse {
  candidate: KnowledgeBaseBranchCandidateRead;
  created: boolean;
  message: string;
}

export interface KnowledgeBaseBranchCandidateListResponse {
  candidates: KnowledgeBaseBranchCandidateRead[];
}

export interface KnowledgeBaseBranchCandidatePromotionPreviewResponse {
  candidate: KnowledgeBaseBranchCandidateRead;
  spot_pack_request?: SpotPackGenerateRequest | null;
  preview?: SpotPackPreviewResponse | null;
  can_promote: boolean;
  warnings: string[];
}

export interface KnowledgeBaseBranchCandidatePromotionResponse {
  candidate: KnowledgeBaseBranchCandidateRead;
  build: KnowledgeBaseBuildSummary;
  preview: KnowledgeBaseBranchCandidatePromotionPreviewResponse;
  created: boolean;
  message: string;
}

export interface KnowledgeBaseCandidatePlanQueueItem {
  candidate: KnowledgeBaseBranchCandidateRead;
  readiness: "ready" | "blocked" | "needs_plan" | "already_promoted";
  recommended_action: "promote" | "run_build" | "save_plan" | "inspect";
  estimated_spots: number;
  can_promote: boolean;
  warnings: string[];
  reason: string;
}

export interface KnowledgeBaseCandidatePlanQueueResponse {
  items: KnowledgeBaseCandidatePlanQueueItem[];
  ready_count: number;
  blocked_count: number;
  needs_plan_count: number;
  already_promoted_count: number;
  warnings: string[];
}

export interface KnowledgeBaseCandidatePlanQueueBulkActionItem {
  candidate: KnowledgeBaseBranchCandidateRead;
  action: string;
  status: "planned" | "done" | "skipped" | "failed";
  build_id?: string | null;
  message: string;
  warnings: string[];
}

export interface KnowledgeBaseCandidatePlanQueueBulkActionResponse {
  action: string;
  dry_run: boolean;
  requested_limit: number;
  processed_count: number;
  done_count: number;
  skipped_count: number;
  failed_count: number;
  items: KnowledgeBaseCandidatePlanQueueBulkActionItem[];
  warnings: string[];
}

export interface KnowledgeBaseCandidatePlanQueueAuditCheck {
  name: string;
  status: "ok" | "warning" | "blocked";
  message: string;
  affected_candidate_ids: string[];
}

export interface KnowledgeBaseCandidatePlanQueueAuditResponse {
  status: "ok" | "warning" | "blocked";
  intended_action: string;
  can_run_bulk: boolean;
  recommendation: string;
  queue: KnowledgeBaseCandidatePlanQueueResponse;
  checks: KnowledgeBaseCandidatePlanQueueAuditCheck[];
  audit_token?: string | null;
  audit_token_expires_at?: string | null;
}

export interface KnowledgeBaseCandidatePlanQueueAuditApprovalRead {
  id: number;
  token: string;
  config_id: string;
  intended_action: string;
  include_promoted: boolean;
  include_rejected: boolean;
  limit: number;
  status: string;
  can_run_bulk: boolean;
  queue_fingerprint: string;
  candidate_ids: string[];
  check_statuses: Record<string, unknown>;
  is_expired: boolean;
  is_used: boolean;
  is_active: boolean;
  used_at?: string | null;
  expires_at: string;
  created_at: string;
}

export interface KnowledgeBaseCandidatePlanQueueAuditApprovalHistoryResponse {
  approvals: KnowledgeBaseCandidatePlanQueueAuditApprovalRead[];
  active_count: number;
  used_count: number;
  expired_count: number;
}

export interface KnowledgeBaseCandidatePlanQueueAuditApprovalDiffItem {
  candidate_id: string;
  change_type: "unchanged" | "added" | "removed" | "readiness_changed" | "updated" | "build_changed";
  before: Record<string, unknown>;
  after: Record<string, unknown>;
  message: string;
}

export interface KnowledgeBaseCandidatePlanQueueAuditApprovalDetailResponse {
  approval: KnowledgeBaseCandidatePlanQueueAuditApprovalRead;
  related_events: KnowledgeBaseEventRead[];
  bulk_events: KnowledgeBaseEventRead[];
  candidate_ids: string[];
  build_ids: string[];
  messages: string[];
  queue_diff: KnowledgeBaseCandidatePlanQueueAuditApprovalDiffItem[];
  queue_changed: boolean;
  current_queue_fingerprint?: string | null;
}

export interface KnowledgeBaseBranchCandidateBuildStatusResponse {
  candidate: KnowledgeBaseBranchCandidateRead;
  build?: KnowledgeBaseBuildSummary | null;
  readiness?: KnowledgeBaseReadinessResponse | null;
  activation_decision?: KnowledgeBaseActivationDecisionResponse | null;
  events: KnowledgeBaseEventRead[];
  next_action: "promote_first" | "run_smoke" | "run_next_chunk" | "inspect_failures" | "check_readiness" | "request_activation_decision" | "ready_for_activation" | "done";
  message: string;
}

export interface KnowledgeBaseSpotRouteDecisionResponse {
  spot_id?: string | null;
  route: "use_exact_answer" | "use_active_branch_answer" | "queue_exact_solve" | "use_similar_with_warning" | "create_branch_candidate" | "unsupported";
  confidence: "high" | "medium" | "low" | "none";
  primary_action: "get_real_answer" | "queue_exact_solve" | "create_branch_candidate" | "show_unsupported";
  secondary_actions: string[];
  reason: string;
  can_answer_now: boolean;
  should_queue: boolean;
  should_create_branch: boolean;
  preview: KnowledgeBaseBranchMatchPreviewResponse;
  branch?: KnowledgeBaseBranchRead | null;
  candidate_branch?: KnowledgeBaseBranchCandidateDraft | null;
  job_id?: number | null;
  job?: SolveJobRead | null;
}

export interface KnowledgeBaseSpotRouteActionResponse {
  action: string;
  status: "done" | "blocked" | "queued" | "error";
  message: string;
  decision: KnowledgeBaseSpotRouteDecisionResponse;
  answer?: RealAnswerResponse | null;
  job?: SolveJobRead | null;
  candidate_branch?: KnowledgeBaseBranchCandidateDraft | null;
  saved_candidate?: KnowledgeBaseBranchCandidateRead | null;
}
