from __future__ import annotations

import re
from datetime import date, datetime
from enum import Enum
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


CARD_RE = re.compile(r"^[2-9TJQKA][cdhs]$")
RANGE_TOKEN_RE = re.compile(r"^([2-9TJQKA]{2})([so])?(?::(0(?:\.\d+)?|1(?:\.0+)?))?$")
RANKS = "23456789TJQKA"
RANKS_DESC = "AKQJT98765432"
SUITS = "cdhs"

DEFAULT_IP_RANGE = (
    "AA,KK,QQ,JJ,TT,99:0.75,88:0.75,77:0.5,66:0.25,55:0.25,"
    "AK,AQs,AQo:0.75,AJs,AJo:0.5,ATs:0.75,A6s:0.25,A5s:0.75,A4s:0.75,"
    "A3s:0.5,A2s:0.5,KQs,KQo:0.5,KJs,KTs:0.75,K5s:0.25,K4s:0.25,"
    "QJs:0.75,QTs:0.75,Q9s:0.5,JTs:0.75,J9s:0.75,J8s:0.75,T9s:0.75,"
    "T8s:0.75,T7s:0.75,98s:0.75,97s:0.75,96s:0.5,87s:0.75,86s:0.5,"
    "85s:0.5,76s:0.75,75s:0.5,65s:0.75,64s:0.5,54s:0.75,53s:0.5,43s:0.5"
)
DEFAULT_OOP_RANGE = (
    "QQ:0.5,JJ:0.75,TT,99,88,77,66,55,44,33,22,AKo:0.25,AQs,AQo:0.75,"
    "AJs,AJo:0.75,ATs,ATo:0.75,A9s,A8s,A7s,A6s,A5s,A4s,A3s,A2s,"
    "KQ,KJ,KTs,KTo:0.5,K9s,K8s,K7s,K6s,K5s,K4s:0.5,K3s:0.5,K2s:0.5,"
    "QJ,QTs,Q9s,Q8s,Q7s,JTs,JTo:0.5,J9s,J8s,T9s,T8s,T7s,98s,97s,96s,"
    "87s,86s,76s,75s,65s,64s,54s,53s,43s"
)


class Street(str, Enum):
    PREFLOP = "preflop"
    FLOP = "flop"
    TURN = "turn"
    RIVER = "river"


class ActionType(str, Enum):
    FOLD = "fold"
    CHECK = "check"
    CALL = "call"
    BET = "bet"
    RAISE = "raise"
    ALL_IN = "all_in"
    POST_BLIND = "post_blind"
    POST_ANTE = "post_ante"


class LegalActionType(str, Enum):
    FOLD = "fold"
    CHECK = "check"
    CALL = "call"
    BET = "bet"
    RAISE = "raise"
    ALL_IN = "all_in"


class Verdict(str, Enum):
    BEST = "best"
    PLUS_EV = "plus_ev"
    MIXED = "mixed"
    MINUS_EV = "minus_ev"
    BAD = "bad"


class CaptureRect(BaseModel):
    model_config = ConfigDict(extra="forbid")

    left: int = Field(ge=0)
    top: int = Field(ge=0)
    width: int = Field(gt=0)
    height: int = Field(gt=0)


class CaptureOcrPreprocess(BaseModel):
    model_config = ConfigDict(extra="forbid")

    grayscale: bool = True
    threshold: bool = False
    scale: float = Field(default=2.0, gt=0, le=8)


class CaptureOcrSettings(BaseModel):
    model_config = ConfigDict(extra="allow")

    enabled: bool = False
    provider: str = "tesseract"
    tesseract_cmd: str = ""
    lang: str = "eng"
    min_confidence: float = Field(default=45, ge=0, le=100)
    save_debug: bool = True
    preprocess: CaptureOcrPreprocess = Field(default_factory=CaptureOcrPreprocess)


class CaptureRegion(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str = Field(min_length=1, max_length=80)
    kind: str = "unknown"
    left: int = Field(ge=0)
    top: int = Field(ge=0)
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    ocr: Optional[Dict[str, Any]] = None
    card_hint: Optional[List[str]] = None

    @field_validator("card_hint")
    @classmethod
    def validate_card_hint(cls, value: Optional[List[str]]) -> Optional[List[str]]:
        if value is None:
            return None
        normalized = []
        for card in value:
            candidate = str(card).strip()
            if not candidate:
                continue
            candidate = candidate[0].upper() + candidate[1:].lower()
            if not CARD_RE.match(candidate):
                raise ValueError(f"Invalid card hint: {card}")
            normalized.append(candidate)
        return normalized


class CaptureConfig(BaseModel):
    model_config = ConfigDict(extra="allow")

    api_base_url: str = "http://127.0.0.1:8000"
    source: str = "screen_capture_local"
    table_id: str = "table_1"
    region: CaptureRect = Field(default_factory=lambda: CaptureRect(left=0, top=0, width=1280, height=720))
    captures_dir: str = "captures"
    region_profile: str = "default_table"
    regions: List[CaptureRegion] = Field(default_factory=list)
    interval_ms: int = Field(default=3000, ge=250)
    auto_send: bool = False
    actor: str = "local_operator"
    ocr: CaptureOcrSettings = Field(default_factory=CaptureOcrSettings)
    defaults: Dict[str, Any] = Field(default_factory=dict)


class CaptureConfigResponse(BaseModel):
    config: CaptureConfig
    path: str
    exists: bool
    using_example: bool


class CaptureScreenshotItem(BaseModel):
    name: str
    path: str
    created_at: datetime
    size_bytes: int


class CaptureScreenshotListResponse(BaseModel):
    items: List[CaptureScreenshotItem]
    total_count: int


class CaptureRegionTestRequest(BaseModel):
    screenshot_filename: str
    config: Optional[CaptureConfig] = None
    regions: Optional[List[CaptureRegion]] = None
    run_ocr: bool = True


class CaptureRegionTestItem(BaseModel):
    region_id: str
    region_kind: str
    crop_path: str
    text: str = ""
    provider: str = "none"
    confidence: float = 0.0
    warnings: List[str] = Field(default_factory=list)
    processed_image_path: Optional[str] = None


class CaptureRegionTestResponse(BaseModel):
    screenshot: str
    regions: List[CaptureRegionTestItem]
    artifacts: List[Dict[str, Any]]


class CardRecognitionRequest(BaseModel):
    screenshot_filename: str
    config: Optional[CaptureConfig] = None
    regions: Optional[List[CaptureRegion]] = None
    expected_cards_by_region: Dict[str, List[str]] = Field(default_factory=dict)


class CardRecognitionCard(BaseModel):
    card: str
    confidence: float = Field(ge=0, le=1)


class CardRecognitionRegionResult(BaseModel):
    region_id: str
    region_kind: str
    cards: List[str] = Field(default_factory=list)
    confidence: float = Field(ge=0, le=1)
    method: str
    warnings: List[str] = Field(default_factory=list)
    crop_path: str
    debug: Dict[str, Any] = Field(default_factory=dict)


class CardRecognitionResponse(BaseModel):
    screenshot: str
    regions: List[CardRecognitionRegionResult]
    artifacts: List[Dict[str, Any]]


class CaptureSessionStartRequest(BaseModel):
    config: Optional[CaptureConfig] = None
    interval_ms: int = Field(default=3000, ge=1000, le=60000)
    auto_ocr: bool = True
    auto_recognize_cards: bool = True
    auto_send_inbox: bool = False


class CaptureSessionTickResult(BaseModel):
    session_id: str
    source_ref: str
    screenshot: str
    captured_at: datetime
    text: str = ""
    ocr_regions: List[CaptureRegionTestItem] = Field(default_factory=list)
    card_regions: List[CardRecognitionRegionResult] = Field(default_factory=list)
    parse_result: Optional["SituationParseResponse"] = None
    situation: Optional["PokerSituation"] = None
    advisor_response: Optional["DecisionAdvisorResponse"] = None
    decision_status: Literal["captured", "parsed", "needs_review", "recommended", "failed"] = "captured"
    missing_fields: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    artifacts: List[Dict[str, Any]] = Field(default_factory=list)
    inbox_id: Optional[int] = None


class CaptureSessionRead(BaseModel):
    session_id: str
    status: str
    started_at: datetime
    stopped_at: Optional[datetime] = None
    last_tick_at: Optional[datetime] = None
    tick_count: int = 0
    interval_ms: int
    auto_ocr: bool
    auto_recognize_cards: bool
    auto_send_inbox: bool
    source: str
    config: CaptureConfig
    last_tick: Optional[CaptureSessionTickResult] = None
    last_error: Optional[str] = None


class CaptureSessionListResponse(BaseModel):
    sessions: List[CaptureSessionRead]
    total_count: int


class CaptureTickSummary(BaseModel):
    source_ref: str
    session_id: str
    source: str = "screen_capture_local"
    screenshot: str = ""
    captured_at: datetime
    decision_status: str
    best_action_label: Optional[str] = None
    missing_fields: List[str] = Field(default_factory=list)
    warnings_count: int = 0
    review_status: str = "new"
    review_reason: str = "new"
    inbox_id: Optional[int] = None


class CaptureTickHistoryResponse(BaseModel):
    items: List[CaptureTickSummary] = Field(default_factory=list)
    total_count: int = 0
    status_counts: Dict[str, int] = Field(default_factory=dict)
    review_count: int = 0
    warning_count: int = 0


class CaptureTickDetailResponse(BaseModel):
    tick: CaptureSessionTickResult
    review_status: str = "new"
    review_reason: str = "new"
    review_notes: Optional[str] = None
    corrected_text: Optional[str] = None
    corrected_cards: Dict[str, List[str]] = Field(default_factory=dict)
    corrected_situation: Optional[PokerSituation] = None
    correction_source: Optional[str] = None
    expected_best_action: Optional[str] = None
    expected_action_notes: Optional[str] = None
    quality_label: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    reviewed_by: Optional[str] = None


class CaptureTickReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    review_status: Literal[
        "new",
        "needs_region_fix",
        "needs_template_fix",
        "needs_parser_fix",
        "needs_solution",
        "accepted",
        "ignored",
    ]
    notes: Optional[str] = Field(default=None, max_length=2000)
    corrected_text: Optional[str] = Field(default=None, max_length=4000)
    corrected_cards: Dict[str, List[str]] = Field(default_factory=dict)
    corrected_situation: Optional[PokerSituation] = None
    correction_source: Optional[str] = Field(default=None, max_length=80)
    expected_best_action: Optional[str] = Field(default=None, max_length=80)
    expected_action_notes: Optional[str] = Field(default=None, max_length=2000)
    quality_label: Optional[
        Literal["good_capture", "bad_ocr", "bad_cards", "parser_gap", "missing_solution"]
    ] = None
    actor: Optional[str] = Field(default=None, max_length=80)


class CaptureTickReviewResponse(BaseModel):
    source_ref: str
    review_status: str
    review_reason: str
    notes: Optional[str] = None
    corrected_text: Optional[str] = None
    corrected_cards: Dict[str, List[str]] = Field(default_factory=dict)
    corrected_situation: Optional[PokerSituation] = None
    correction_source: Optional[str] = None
    expected_best_action: Optional[str] = None
    expected_action_notes: Optional[str] = None
    quality_label: Optional[str] = None
    reviewed_at: datetime
    reviewed_by: Optional[str] = None


class CaptureCorrectionDiff(BaseModel):
    original_valid: bool = False
    corrected_valid: bool = False
    original_best_action: Optional[str] = None
    corrected_best_action: Optional[str] = None
    missing_fields_removed: List[str] = Field(default_factory=list)
    missing_fields_added: List[str] = Field(default_factory=list)
    confidence_delta: float = 0.0
    recommendation_changed: bool = False
    improvement_score: float = 0.0


class CaptureTickReplayCorrectionResponse(BaseModel):
    source_ref: str
    original_decision_status: str
    corrected_parse_result: Optional[SituationParseResponse] = None
    corrected_situation: Optional[PokerSituation] = None
    corrected_advisor_response: Optional[DecisionAdvisorResponse] = None
    diff: CaptureCorrectionDiff
    warnings: List[str] = Field(default_factory=list)


class CaptureFeedbackTaskCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_type: Optional[Literal["capture_region_fix", "card_template_needed", "parser_rule_needed", "solution_needed", "quality_sample"]] = None
    priority: int = Field(default=50, ge=0, le=100)
    reason: Optional[str] = Field(default=None, max_length=1000)
    suggested_action: Optional[str] = Field(default=None, max_length=2000)
    actor: Optional[str] = Field(default=None, max_length=80)


class CaptureFeedbackTaskRead(BaseModel):
    task_id: int
    source_ref: str
    task_type: str
    status: str = "open"
    priority: int = 50
    reason: str = ""
    suggested_action: str = ""
    payload: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: Optional[datetime] = None
    actor: Optional[str] = None


class CaptureFeedbackTaskListResponse(BaseModel):
    items: List[CaptureFeedbackTaskRead] = Field(default_factory=list)
    total_count: int = 0
    status_counts: Dict[str, int] = Field(default_factory=dict)
    type_counts: Dict[str, int] = Field(default_factory=dict)


class CaptureFeedbackTaskStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["open", "in_progress", "done", "ignored"]
    notes: Optional[str] = Field(default=None, max_length=2000)
    actor: Optional[str] = Field(default=None, max_length=80)


class CaptureRegressionCaseCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_type: Optional[Literal["parser_regression", "card_regression", "advisor_regression", "capture_quality_sample"]] = None
    tags: List[str] = Field(default_factory=list)
    actor: Optional[str] = Field(default=None, max_length=80)


class CaptureRegressionCaseRead(BaseModel):
    case_id: str
    source_ref: str
    case_type: str
    quality_label: Optional[str] = None
    input_text: str = ""
    expected_situation: Optional[PokerSituation] = None
    expected_cards: Dict[str, List[str]] = Field(default_factory=dict)
    expected_best_action: Optional[str] = None
    expected_missing_fields: List[str] = Field(default_factory=list)
    expected_valid: bool = True
    tags: List[str] = Field(default_factory=list)
    created_at: datetime
    created_by: Optional[str] = None


class CaptureRegressionCaseListResponse(BaseModel):
    items: List[CaptureRegressionCaseRead] = Field(default_factory=list)
    total_count: int = 0
    type_counts: Dict[str, int] = Field(default_factory=dict)
    quality_counts: Dict[str, int] = Field(default_factory=dict)


class CaptureRegressionCheck(BaseModel):
    name: str
    passed: bool
    expected: Any = None
    actual: Any = None


class CaptureRegressionCaseRunResponse(BaseModel):
    case_id: str
    passed: bool
    checks: List[CaptureRegressionCheck] = Field(default_factory=list)
    actual_parse_result: Optional[SituationParseResponse] = None
    actual_advisor_response: Optional[DecisionAdvisorResponse] = None
    failures: List[str] = Field(default_factory=list)


class CaptureRegressionBatchRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_type: Optional[str] = None
    quality_label: Optional[str] = None
    tag: Optional[str] = None
    limit: int = Field(default=50, ge=1, le=200)


class CaptureRegressionBatchRunResponse(BaseModel):
    total: int = 0
    passed: int = 0
    failed: int = 0
    pass_rate: float = 0.0
    results: List[CaptureRegressionCaseRunResponse] = Field(default_factory=list)


class CaptureRegressionInventoryResponse(BaseModel):
    total_cases: int = 0
    cases_by_type: Dict[str, int] = Field(default_factory=dict)
    cases_by_quality: Dict[str, int] = Field(default_factory=dict)
    cases_by_tag: Dict[str, int] = Field(default_factory=dict)
    newest_case_at: Optional[datetime] = None
    oldest_case_at: Optional[datetime] = None
    recent_run_count: int = 0
    recent_pass_rate: float = 0.0
    failed_case_ids: List[str] = Field(default_factory=list)
    stale_case_ids: List[str] = Field(default_factory=list)


class CaptureQualityGateCheck(BaseModel):
    name: str
    status: Literal["pass", "warning", "fail"]
    expected: Any = None
    actual: Any = None
    message: str = ""


class CaptureRegressionQualityGateResponse(BaseModel):
    status: Literal["pass", "warning", "fail"]
    score: float = 0.0
    checks: List[CaptureQualityGateCheck] = Field(default_factory=list)
    recommendation: str = ""
    blocking_failures: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class CaptureRegressionFailureItem(BaseModel):
    case_id: str
    case_type: str
    source_ref: str
    failures: List[str] = Field(default_factory=list)
    last_run_at: datetime
    suggested_fix: str = ""


class CaptureRegressionFailuresResponse(BaseModel):
    items: List[CaptureRegressionFailureItem] = Field(default_factory=list)
    total_count: int = 0


class CaptureRegressionExportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_type: Optional[str] = None
    quality_label: Optional[str] = None
    tag: Optional[str] = None
    limit: int = Field(default=50, ge=1, le=200)
    overwrite: bool = False
    target_dir: str = "apps/api/tests/fixtures/capture_regression"


class CaptureRegressionExportResponse(BaseModel):
    exported_count: int = 0
    skipped_count: int = 0
    files: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class CardTemplateRoi(BaseModel):
    model_config = ConfigDict(extra="forbid")

    left: float = Field(ge=0, le=1)
    top: float = Field(ge=0, le=1)
    width: float = Field(gt=0, le=1)
    height: float = Field(gt=0, le=1)

    @model_validator(mode="after")
    def validate_bounds(self) -> "CardTemplateRoi":
        if self.left + self.width > 1 or self.top + self.height > 1:
            raise ValueError("ROI must fit inside the segment")
        return self


class CardTemplateSaveRequest(BaseModel):
    screenshot_filename: str
    config: Optional[CaptureConfig] = None
    region: CaptureRegion
    segment_index: int = Field(ge=0)
    template_type: Literal["rank", "suit"]
    template_key: str
    roi: CardTemplateRoi
    template_dir: Optional[str] = None

    @field_validator("template_key")
    @classmethod
    def validate_template_key(cls, value: str) -> str:
        return value.strip()


class CardTemplateSaveResponse(BaseModel):
    template_type: str
    template_key: str
    path: str
    width: int
    height: int
    segment_index: int
    roi: Dict[str, float]
    warnings: List[str] = Field(default_factory=list)


class CardTemplateRead(BaseModel):
    key: str
    path: str
    width: int
    height: int
    updated_at: float


class CardTemplateListResponse(BaseModel):
    template_dir: str
    ranks: List[CardTemplateRead]
    suits: List[CardTemplateRead]


class Player(BaseModel):
    model_config = ConfigDict(extra="forbid")

    seat: int = Field(ge=0)
    stack: float = Field(ge=0)
    is_active: bool = True
    name: Optional[str] = None
    position: Optional[str] = None


class ActionHistoryItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    player_seat: int = Field(ge=0)
    street: Street
    action_type: ActionType
    amount: float = Field(default=0, ge=0)
    pot_after_action: Optional[float] = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_amount_for_action(self) -> "ActionHistoryItem":
        zero_amount_actions = {ActionType.FOLD, ActionType.CHECK}
        if self.action_type in zero_amount_actions and self.amount != 0:
            raise ValueError(f"{self.action_type.value} must have amount 0")
        money_actions = {
            ActionType.CALL,
            ActionType.BET,
            ActionType.RAISE,
            ActionType.ALL_IN,
            ActionType.POST_BLIND,
            ActionType.POST_ANTE,
        }
        if self.action_type in money_actions and self.amount <= 0:
            raise ValueError(f"{self.action_type.value} must have positive amount")
        return self


class PokerSituation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    hero_cards: List[str] = Field(min_length=2, max_length=2)
    board_cards: List[str] = Field(default_factory=list, max_length=5)
    players: List[Player] = Field(min_length=2)
    hero_seat: int = Field(ge=0)
    acting_seat: Optional[int] = Field(default=None, ge=0)
    button_seat: int = Field(ge=0)
    small_blind: float = Field(gt=0)
    big_blind: float = Field(gt=0)
    ante: float = Field(default=0, ge=0)
    pot_size: float = Field(ge=0)
    current_bet: float = Field(default=0, ge=0)
    solver_tree_root_pot_size: Optional[float] = Field(default=None, ge=0)
    solver_tree_root_effective_stack: Optional[float] = Field(default=None, ge=0)
    street: Street
    action_history: List[ActionHistoryItem] = Field(default_factory=list)
    tournament_context: Optional[Dict] = None

    @field_validator("hero_cards", "board_cards")
    @classmethod
    def validate_cards(cls, cards: List[str]) -> List[str]:
        normalized = [card.strip() for card in cards]
        invalid = [card for card in normalized if CARD_RE.match(card) is None]
        if invalid:
            raise ValueError(f"Invalid card format: {', '.join(invalid)}")
        return normalized

    @model_validator(mode="after")
    def validate_situation(self) -> "PokerSituation":
        all_cards = self.hero_cards + self.board_cards
        if len(set(all_cards)) != len(all_cards):
            raise ValueError("Duplicate cards are not allowed")

        board_count_by_street = {
            Street.PREFLOP: 0,
            Street.FLOP: 3,
            Street.TURN: 4,
            Street.RIVER: 5,
        }
        expected_board_count = board_count_by_street[self.street]
        if len(self.board_cards) != expected_board_count:
            raise ValueError(
                f"{self.street.value} requires {expected_board_count} board cards"
            )

        seats = [player.seat for player in self.players]
        if len(set(seats)) != len(seats):
            raise ValueError("Player seats must be unique")
        if self.hero_seat not in seats:
            raise ValueError("hero_seat must reference an existing player")
        if self.button_seat not in seats:
            raise ValueError("button_seat must reference an existing player")
        if self.acting_seat is not None and self.acting_seat not in seats:
            raise ValueError("acting_seat must reference an existing player")
        if self.big_blind < self.small_blind:
            raise ValueError("big_blind must be greater than or equal to small_blind")

        for item in self.action_history:
            if item.player_seat not in seats:
                raise ValueError("Action history references an unknown player")

        self._validate_action_history_flow()
        return self

    def _validate_action_history_flow(self) -> None:
        committed_by_street: Dict[Street, Dict[int, float]] = {}
        current_wager_by_street: Dict[Street, float] = {}

        for item in self.action_history:
            street_commitments = committed_by_street.setdefault(item.street, {})
            current_wager = current_wager_by_street.setdefault(item.street, 0.0)
            player_commitment = street_commitments.get(item.player_seat, 0.0)

            if item.action_type == ActionType.CHECK and current_wager > player_commitment:
                raise ValueError("check is only legal when there is no bet to call")
            if item.action_type == ActionType.CALL and current_wager <= player_commitment:
                raise ValueError("call is only legal when there is a bet to call")
            if item.action_type == ActionType.BET and current_wager > 0:
                raise ValueError("bet is only legal before a bet exists on the street")
            if item.action_type == ActionType.RAISE and current_wager <= player_commitment:
                raise ValueError("raise is only legal when facing an existing bet")

            if item.action_type in {
                ActionType.CALL,
                ActionType.BET,
                ActionType.RAISE,
                ActionType.ALL_IN,
                ActionType.POST_BLIND,
                ActionType.POST_ANTE,
            }:
                new_commitment = player_commitment + item.amount
                street_commitments[item.player_seat] = new_commitment
                if item.action_type in {
                    ActionType.BET,
                    ActionType.RAISE,
                    ActionType.ALL_IN,
                    ActionType.POST_BLIND,
                }:
                    current_wager_by_street[item.street] = max(current_wager, new_commitment)

    @property
    def player_to_act(self) -> int:
        return self.acting_seat if self.acting_seat is not None else self.hero_seat


class LegalAction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action_type: LegalActionType
    amount: float = 0
    label: str


class DerivedMetrics(BaseModel):
    model_config = ConfigDict(extra="forbid")

    effective_stack: float
    hero_stack_bb: float
    pot_bb: float
    spr: Optional[float]
    amount_to_call: float
    pot_odds: Optional[float]
    min_raise: float


class ActionEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action_type: LegalActionType
    amount: float = 0
    label: str
    ev_bb: float
    profitability_percent: float
    frequency_percent: float
    verdict: Verdict


class DecisionAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: Literal["mock", "cache", "solver", "approx_model"] = "mock"
    recommended_action: ActionEvaluation
    legal_actions: List[LegalAction]
    action_evaluations: List[ActionEvaluation]
    metrics: DerivedMetrics
    confidence: float = Field(ge=0, le=1)
    explanation: str
    metadata: Optional[Dict[str, object]] = None


class SolverSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ip_range: str = DEFAULT_IP_RANGE
    oop_range: str = DEFAULT_OOP_RANGE
    bet_sizes: List[float] = Field(default_factory=lambda: [0.33, 0.75], min_length=1, max_length=6)
    raise_sizes: List[float] = Field(default_factory=lambda: [2.5, 3.0], min_length=1, max_length=6)
    all_in_enabled: bool = True
    allin_threshold: Optional[float] = Field(default=None, ge=0)
    accuracy: float = Field(default=0.01, gt=0, le=1)
    max_iteration: int = Field(default=100, ge=1, le=100000)
    threads: int = Field(default=4, ge=1, le=64)
    dump_rounds: int = Field(default=1, ge=1, le=3)

    @field_validator("ip_range", "oop_range")
    @classmethod
    def validate_range(cls, value: str) -> str:
        return normalize_range_string(value)

    @field_validator("bet_sizes", "raise_sizes")
    @classmethod
    def validate_sizes(cls, values: List[float]) -> List[float]:
        normalized = [round(float(value), 4) for value in values]
        if any(value <= 0 for value in normalized):
            raise ValueError("Bet and raise sizes must be positive")
        if any(value > 20 for value in normalized):
            raise ValueError("Bet and raise sizes are too large")
        return normalized


class SolverAnalysisRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    situation: PokerSituation
    settings: SolverSettings = Field(default_factory=SolverSettings)


class RealAnswerRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    situation: PokerSituation
    settings: SolverSettings = Field(default_factory=SolverSettings)
    solver_kind: str = "fake_external_solver"
    solver_version: Optional[str] = None
    config_name: str = "real-answer"
    auto_queue: bool = True
    allow_mock_fallback: bool = True
    allow_similar: bool = True
    queue_if_similar: bool = False
    min_similarity: float = Field(default=0.65, ge=0, le=1)


class KnowledgeBaseSpotRouteActionRequest(RealAnswerRequest):
    action: Literal["get_real_answer", "queue_exact_solve", "use_similar_with_warning", "create_branch_candidate", "show_unsupported"]


class MvpScopeCheckRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    situation: PokerSituation
    settings: SolverSettings = Field(default_factory=SolverSettings)


class MvpScopeCheckResponse(BaseModel):
    scope_id: str
    title: str
    in_scope: bool
    exact_gto_allowed: bool
    reasons: List[str] = Field(default_factory=list)
    blocking_reasons: List[str] = Field(default_factory=list)
    recommended_next_step: str
    derived: Dict[str, Any] = Field(default_factory=dict)


class MvpReadinessResponse(BaseModel):
    scope_id: str
    title: str
    quality_rules: Dict[str, Any] = Field(default_factory=dict)
    primary_build_id: Optional[str] = None
    active_build_ids: List[str] = Field(default_factory=list)
    coverage: Dict[str, Any] = Field(default_factory=dict)
    known_gaps: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    recommendation: str


class MvpRecommendedConfigResponse(BaseModel):
    config_id: Optional[str] = None
    name: Optional[str] = None
    solver_kind: Optional[str] = None
    solver_version: Optional[str] = None
    is_real: bool = False
    is_demo: bool = False
    needs_config: bool = True
    available_count: int = 0
    recommendation: str
    warnings: List[str] = Field(default_factory=list)


class MvpCoverageCell(BaseModel):
    stack_bucket: str
    board_texture: str
    hero_bucket: str
    action_line: str = "check_to_ip_single_raised_pot"
    status: Optional[str] = None
    spot_count: int = 0
    solution_count: int = 0
    exact_ready_count: int = 0
    priority: int = 0


class MvpCoverageResponse(BaseModel):
    scope_id: str
    total_target_cells: int
    covered_cells: int
    missing_cells: int
    exact_ready_cells: int
    coverage_percent: float
    exact_ready_percent: float
    distributions: Dict[str, Dict[str, int]] = Field(default_factory=dict)
    top_missing_cells: List[MvpCoverageCell] = Field(default_factory=list)
    cells: List[MvpCoverageCell] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class MvpMissingCoveragePreviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    config_id: str
    max_cells: int = Field(default=6, ge=1, le=50)
    boards_per_cell: int = Field(default=2, ge=1, le=20)
    hands_per_cell: int = Field(default=2, ge=1, le=20)


class MvpMissingCoveragePreviewResponse(BaseModel):
    scope_id: str
    selected_cells: List[MvpCoverageCell] = Field(default_factory=list)
    generated_count: int = 0
    existing_spot_count: int = 0
    new_spot_count: int = 0
    generation_request: Dict[str, Any] = Field(default_factory=dict)
    sample_spots: List[Dict[str, Any]] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    recommendation: str


class MvpMissingCoveragePackRequest(MvpMissingCoveragePreviewRequest):
    name: str = "MVP missing coverage pack"


class MvpMissingCoveragePackResponse(BaseModel):
    scope_id: str
    pack: SpotPackRead
    items: List[SpotPackItemRead]
    selected_cells: List[MvpCoverageCell] = Field(default_factory=list)
    generated_count: int = 0
    new_spot_count: int = 0
    existing_spot_count: int = 0
    warnings: List[str] = Field(default_factory=list)
    next_step: str


class MvpMissingCoverageBatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    config_id: str
    name: str = "MVP missing coverage batch"
    max_cells: int = Field(default=6, ge=1, le=50)
    boards_per_cell: int = Field(default=2, ge=1, le=20)
    hands_per_cell: int = Field(default=2, ge=1, le=20)
    skip_existing: bool = True
    dry_run: bool = True


class MvpMissingCoverageBatchResponse(BaseModel):
    scope_id: str
    dry_run: bool
    pack: Optional[SpotPackRead] = None
    batch: Optional[BatchSolveRead] = None
    selected_cells: List[MvpCoverageCell] = Field(default_factory=list)
    generated_count: int = 0
    new_spot_count: int = 0
    existing_spot_count: int = 0
    queued_count: int = 0
    skipped_count: int = 0
    generation_request: Dict[str, Any] = Field(default_factory=dict)
    sample_spots: List[Dict[str, Any]] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    next_step: str


class MvpSolveNextRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    config_id: str
    max_cells: int = Field(default=6, ge=1, le=50)
    boards_per_cell: int = Field(default=2, ge=1, le=20)
    hands_per_cell: int = Field(default=2, ge=1, le=20)
    max_items: int = Field(default=3, ge=1, le=25)
    retry_failed: bool = False
    stop_on_error: bool = False
    skip_existing: bool = True
    dry_run: bool = False


class MvpSolveNextResponse(BaseModel):
    scope_id: str
    dry_run: bool
    created_batch: bool = False
    pack: Optional[SpotPackRead] = None
    batch: Optional[BatchSolveRead] = None
    selected_cells: List[MvpCoverageCell] = Field(default_factory=list)
    generated_count: int = 0
    new_spot_count: int = 0
    existing_spot_count: int = 0
    queued_count: int = 0
    skipped_count: int = 0
    requested_max_items: int
    processed_count: int = 0
    done_delta: int = 0
    failed_delta: int = 0
    queued_delta: int = 0
    skipped_delta: int = 0
    coverage_before: Dict[str, Any] = Field(default_factory=dict)
    coverage_after: Dict[str, Any] = Field(default_factory=dict)
    warnings: List[str] = Field(default_factory=list)
    next_step: str


class MvpBatchRunChunkRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_items: int = Field(default=3, ge=1, le=25)
    retry_failed: bool = False
    stop_on_error: bool = False


class MvpBatchStatusResponse(BaseModel):
    scope_id: str
    batch: BatchSolveRead
    pack: SpotPackRead
    total_count: int
    queued_count: int
    running_count: int
    done_count: int
    failed_count: int
    skipped_count: int
    progress_percent: float
    mvp_coverage_percent: float
    mvp_exact_ready_percent: float
    can_continue: bool
    warnings: List[str] = Field(default_factory=list)
    next_step: str


class MvpBatchRunChunkResponse(BaseModel):
    scope_id: str
    batch: BatchSolveRead
    pack: SpotPackRead
    requested_max_items: int
    processed_count: int
    done_delta: int
    failed_delta: int
    queued_delta: int
    skipped_delta: int
    coverage_before: Dict[str, Any] = Field(default_factory=dict)
    coverage_after: Dict[str, Any] = Field(default_factory=dict)
    warnings: List[str] = Field(default_factory=list)
    next_step: str


class MvpRunUntilLimitRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_chunks: int = Field(default=3, ge=1, le=20)
    max_items_per_chunk: int = Field(default=3, ge=1, le=25)
    retry_failed: bool = False
    stop_on_error: bool = False
    stop_when_queue_empty: bool = True
    dry_run: bool = False


class MvpRunChunkIteration(BaseModel):
    index: int
    batch_id: int
    processed_count: int = 0
    done_delta: int = 0
    failed_delta: int = 0
    queued_delta: int = 0
    skipped_delta: int = 0
    queued_after: int = 0
    failed_after: int = 0
    progress_percent_after: float = 0.0
    stopped_after_iteration: bool = False
    note: Optional[str] = None


class MvpRunUntilLimitResponse(BaseModel):
    scope_id: str
    dry_run: bool
    batch: BatchSolveRead
    pack: SpotPackRead
    requested_max_chunks: int
    requested_max_items_per_chunk: int
    iterations: List[MvpRunChunkIteration] = Field(default_factory=list)
    total_processed_count: int = 0
    total_done_delta: int = 0
    total_failed_delta: int = 0
    total_queued_delta: int = 0
    total_skipped_delta: int = 0
    coverage_before: Dict[str, Any] = Field(default_factory=dict)
    coverage_after: Dict[str, Any] = Field(default_factory=dict)
    stopped_reason: str
    warnings: List[str] = Field(default_factory=list)
    next_step: str


class MvpRunProgressChunk(BaseModel):
    index: int
    processed_count: int = 0
    done_delta: int = 0
    failed_delta: int = 0
    queued_after: int = 0
    failed_after: int = 0
    progress_percent_after: float = 0.0
    note: Optional[str] = None


class MvpRunProgressSnapshot(BaseModel):
    run_id: int
    batch_id: int
    status: str
    current_chunk_index: int = 0
    processed_chunks_count: int = 0
    requested_max_chunks: int = 0
    requested_max_items_per_chunk: int = 0
    total_processed_count: int = 0
    total_done_delta: int = 0
    total_failed_delta: int = 0
    queued_after: int = 0
    failed_after: int = 0
    stopped_reason: Optional[str] = None
    last_note: Optional[str] = None
    last_chunk: Optional[MvpRunProgressChunk] = None
    updated_at: datetime


class MvpRunJobCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    batch_id: int
    max_chunks: int = Field(default=3, ge=1, le=20)
    max_items_per_chunk: int = Field(default=3, ge=1, le=25)
    retry_failed: bool = False
    stop_on_error: bool = False
    stop_when_queue_empty: bool = True
    start_immediately: bool = False


class MvpRunCancelRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    requested_by: str = Field(default="api", min_length=1, max_length=160)
    reason: Optional[str] = Field(default=None, max_length=500)


class MvpRunJobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    batch_id: int
    status: Literal["queued", "running", "done", "failed", "cancelled"]
    max_chunks: int
    max_items_per_chunk: int
    retry_failed: bool
    stop_on_error: bool
    stop_when_queue_empty: bool
    total_processed_count: int = 0
    total_done_delta: int = 0
    total_failed_delta: int = 0
    stopped_reason: Optional[str] = None
    error: Optional[str] = None
    claimed_by: Optional[str] = None
    claimed_at: Optional[datetime] = None
    heartbeat_at: Optional[datetime] = None
    claim_expires_at: Optional[datetime] = None
    attempt_count: int = 0
    is_claim_expired: bool = False
    cancel_requested: bool = False
    cancel_requested_at: Optional[datetime] = None
    cancel_requested_by: Optional[str] = None
    cancel_reason: Optional[str] = None
    progress: Optional[MvpRunProgressSnapshot] = None
    last_progress_at: Optional[datetime] = None
    current_chunk_index: int = 0
    processed_chunks_count: int = 0
    created_at: datetime
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None


class MvpRunJobStatusResponse(BaseModel):
    run: MvpRunJobRead
    result: Optional[MvpRunUntilLimitResponse] = None
    warnings: List[str] = Field(default_factory=list)
    next_step: str


class MvpRunJobListResponse(BaseModel):
    runs: List[MvpRunJobRead] = Field(default_factory=list)
    total_count: int = 0


class MvpRunEventRead(BaseModel):
    id: int
    run_id: int
    batch_id: int
    worker_id: Optional[str] = None
    event_type: str
    message: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    attempt_count: int = 0
    max_attempts: int = 3
    next_retry_at: Optional[datetime] = None
    last_attempt_at: Optional[datetime] = None
    dead_letter_at: Optional[datetime] = None
    created_at: datetime


class MvpRunEventListResponse(BaseModel):
    events: List[MvpRunEventRead] = Field(default_factory=list)
    total_count: int = 0


class MvpRunRecoveryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_age_seconds: int = Field(default=300, ge=30, le=86400)
    dry_run: bool = True
    limit: int = Field(default=50, ge=1, le=500)


class MvpRunRecoveryItem(BaseModel):
    run_id: int
    batch_id: int
    status: str
    claimed_by: Optional[str] = None
    claim_expires_at: Optional[datetime] = None
    heartbeat_at: Optional[datetime] = None
    age_seconds: Optional[float] = None
    reason: str
    action: str


class MvpRunRecoveryResponse(BaseModel):
    dry_run: bool
    selected_count: int = 0
    recovered_count: int = 0
    items: List[MvpRunRecoveryItem] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    next_step: str


class MvpWorkerStatusRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    worker_id: str
    status: Literal["idle", "running", "stopping", "stopped", "failed"]
    last_heartbeat_at: Optional[datetime] = None
    last_run_job_id: Optional[int] = None
    processed_jobs_count: int = 0
    failed_jobs_count: int = 0
    last_error: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    heartbeat_age_seconds: Optional[float] = None
    is_stale: bool = False
    started_at: Optional[datetime] = None
    stopped_at: Optional[datetime] = None
    updated_at: datetime


class MvpWorkerStatusListResponse(BaseModel):
    workers: List[MvpWorkerStatusRead] = Field(default_factory=list)
    total_count: int = 0
    queued_run_jobs_count: int = 0


class MvpWorkerAlert(BaseModel):
    alert_id: str
    severity: Literal["info", "warning", "critical"]
    category: Literal["worker", "run_job", "recovery", "cancel", "queue"]
    title: str
    message: str
    run_id: Optional[int] = None
    worker_id: Optional[str] = None
    action_label: Optional[str] = None
    action_hint: Optional[str] = None
    created_at: datetime
    state_status: Literal["open", "acknowledged", "snoozed", "resolved"] = "open"
    acknowledged_at: Optional[datetime] = None
    acknowledged_by: Optional[str] = None
    snoozed_until: Optional[datetime] = None
    assigned_to: Optional[str] = None
    assigned_at: Optional[datetime] = None
    assigned_by: Optional[str] = None
    note: Optional[str] = None
    is_snoozed: bool = False
    is_acknowledged: bool = False


class MvpWorkerAlertResponse(BaseModel):
    alerts: List[MvpWorkerAlert] = Field(default_factory=list)
    total_count: int = 0
    critical_count: int = 0
    warning_count: int = 0
    info_count: int = 0


class MvpWorkerAlertActionRequest(BaseModel):
    actor: str = "operator"
    note: Optional[str] = None


class MvpWorkerAlertSnoozeRequest(MvpWorkerAlertActionRequest):
    minutes: int = Field(default=15, ge=1, le=1440)


class MvpWorkerAlertStateRead(BaseModel):
    alert_id: str
    status: Literal["open", "acknowledged", "snoozed", "resolved"]
    acknowledged_at: Optional[datetime] = None
    acknowledged_by: Optional[str] = None
    snoozed_until: Optional[datetime] = None
    assigned_to: Optional[str] = None
    assigned_at: Optional[datetime] = None
    assigned_by: Optional[str] = None
    note: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class MvpWorkerAlertAssignRequest(MvpWorkerAlertActionRequest):
    assigned_to: str


class MvpWorkerAlertEventRead(BaseModel):
    id: int
    alert_id: str
    event_type: Literal["acknowledged", "snoozed", "unsnoozed", "resolved", "assigned", "unassigned"]
    actor: str
    note: Optional[str] = None
    previous_status: Optional[str] = None
    next_status: str
    snoozed_until: Optional[datetime] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class MvpWorkerAlertEventListResponse(BaseModel):
    events: List[MvpWorkerAlertEventRead] = Field(default_factory=list)
    total_count: int = 0


class MvpAlertNotificationRead(BaseModel):
    id: int
    alert_id: str
    notification_type: str
    severity: Literal["info", "warning", "critical"]
    recipient: str
    channel: str
    status: Literal["queued", "sent", "failed", "skipped"]
    dedupe_key: str
    message: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    sent_at: Optional[datetime] = None
    failed_at: Optional[datetime] = None
    error: Optional[str] = None


class MvpAlertNotificationListResponse(BaseModel):
    notifications: List[MvpAlertNotificationRead] = Field(default_factory=list)
    total_count: int = 0


class MvpAlertNotificationBuildRequest(BaseModel):
    recipient: str = "dashboard"
    channel: Literal["dashboard", "log", "telegram"] = "dashboard"
    limit: int = Field(default=50, ge=1, le=200)


class MvpAlertNotificationBuildResponse(BaseModel):
    created_count: int = 0
    skipped_count: int = 0
    notifications: List[MvpAlertNotificationRead] = Field(default_factory=list)


class MvpNotificationSchedulerStateRead(BaseModel):
    scheduler_id: str
    status: Literal["idle", "running", "failed", "stopped"]
    last_started_at: Optional[datetime] = None
    last_finished_at: Optional[datetime] = None
    last_heartbeat_at: Optional[datetime] = None
    last_created_count: int = 0
    last_skipped_count: int = 0
    last_error: Optional[str] = None
    interval_seconds: int = 30
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime


class MvpNotificationSchedulerRunRequest(BaseModel):
    scheduler_id: str = "dashboard-scheduler"
    recipient: str = "dashboard"
    channel: Literal["dashboard", "log", "telegram"] = "dashboard"
    limit: int = Field(default=50, ge=1, le=200)
    interval_seconds: int = Field(default=30, ge=1, le=86400)


class MvpNotificationSchedulerRunResponse(BaseModel):
    state: MvpNotificationSchedulerStateRead
    created_count: int = 0
    skipped_count: int = 0
    notifications: List[MvpAlertNotificationRead] = Field(default_factory=list)


class MvpNotificationDeliveryRequest(BaseModel):
    limit: int = Field(default=20, ge=1, le=200)
    channel: Optional[Literal["dashboard", "log", "telegram"]] = None


class MvpNotificationDeliveryItem(BaseModel):
    notification_id: int
    alert_id: str
    channel: str
    status_before: str
    status_after: str
    delivered: bool
    error: Optional[str] = None


class MvpNotificationDeliveryResponse(BaseModel):
    processed_count: int = 0
    sent_count: int = 0
    skipped_count: int = 0
    failed_count: int = 0
    items: List[MvpNotificationDeliveryItem] = Field(default_factory=list)


class MvpNotificationRetryRequest(BaseModel):
    limit: int = Field(default=20, ge=1, le=200)
    channel: Optional[Literal["dashboard", "log", "telegram"]] = None


class MvpNotificationRetryResponse(BaseModel):
    retryable_count: int = 0
    reset_count: int = 0
    delivery_result: MvpNotificationDeliveryResponse


class MvpNotificationChannelConfigRead(BaseModel):
    channel: str
    recipient: str
    enabled: bool
    min_severity: Literal["info", "warning", "critical"]
    max_per_run: int
    max_attempts: int
    backoff_seconds: List[int] = Field(default_factory=list)
    dry_run: bool
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime


class MvpNotificationChannelConfigUpdateRequest(BaseModel):
    enabled: Optional[bool] = None
    min_severity: Optional[Literal["info", "warning", "critical"]] = None
    max_per_run: Optional[int] = Field(default=None, ge=1, le=500)
    max_attempts: Optional[int] = Field(default=None, ge=1, le=20)
    backoff_seconds: Optional[List[int]] = None
    dry_run: Optional[bool] = None
    metadata: Optional[Dict[str, Any]] = None


class MvpNotificationChannelConfigListResponse(BaseModel):
    configs: List[MvpNotificationChannelConfigRead] = Field(default_factory=list)
    total_count: int = 0


class MvpTelegramMessageRefRead(BaseModel):
    id: int
    alert_id: str
    notification_id: Optional[int] = None
    chat_id: str
    message_id: str
    channel: str
    recipient: str
    status: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime
    last_update_at: Optional[datetime] = None
    last_update_error: Optional[str] = None


class MvpTelegramMessageRefListResponse(BaseModel):
    refs: List[MvpTelegramMessageRefRead] = Field(default_factory=list)
    total_count: int = 0


class MvpGateCheck(BaseModel):
    name: str
    status: Literal["pass", "warning", "fail"]
    score_delta: int
    message: str
    actual: Any = None
    expected: Any = None


class MvpGateResponse(BaseModel):
    scope_id: str
    status: Literal["ready", "warning", "blocked"]
    score: int = Field(ge=0, le=100)
    can_use_for_study: bool
    can_label_as_gto_like_mvp: bool
    coverage_percent: float
    exact_ready_percent: float
    checks: List[MvpGateCheck] = Field(default_factory=list)
    blocking_reasons: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    next_actions: List[str] = Field(default_factory=list)
    batch_backlog: Dict[str, Any] = Field(default_factory=dict)


class KnowledgeBaseBranchCandidateCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    situation: Optional[PokerSituation] = None
    candidate_branch: Optional["KnowledgeBaseBranchCandidateDraft"] = None
    source_spot_id: Optional[str] = None
    reason: Optional[str] = None
    priority: int = Field(default=50, ge=0, le=100)
    status: Literal["draft", "planned", "promoted", "rejected"] = "planned"


class KnowledgeBaseBranchCandidateUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Optional[Literal["draft", "planned", "promoted", "rejected"]] = None
    reason: Optional[str] = None
    priority: Optional[int] = Field(default=None, ge=0, le=100)
    promoted_build_id: Optional[str] = None


class KnowledgeBaseBranchCandidatePromotionOverrides(BaseModel):
    model_config = ConfigDict(extra="forbid")

    preset_id: Optional[str] = None
    name: Optional[str] = None
    pot_bb: Optional[float] = Field(default=None, ge=1, le=100)
    board_textures: Optional[List[str]] = None
    hero_buckets: Optional[List[str]] = None
    runout_textures: Optional[List[str]] = None
    max_boards: Optional[int] = Field(default=None, ge=1, le=200)
    hands_per_board: Optional[int] = Field(default=None, ge=1, le=20)
    max_runouts_per_board: Optional[int] = Field(default=None, ge=1, le=20)
    action_line_tags: Optional[List[str]] = None
    range_profile_id: Optional[str] = None


class KnowledgeBaseBranchCandidatePromotionPlanSaveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    preset_id: Optional[str] = None
    overrides: KnowledgeBaseBranchCandidatePromotionOverrides = Field(default_factory=KnowledgeBaseBranchCandidatePromotionOverrides)
    notes: Optional[str] = None


class KnowledgeBaseCandidatePlanQueueRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    config_id: str
    include_promoted: bool = False
    include_rejected: bool = False
    limit: int = Field(default=25, ge=1, le=200)


class KnowledgeBaseCandidatePlanQueueBulkActionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    config_id: str
    action: Literal["preview_ready", "promote_ready", "run_promoted_smoke"]
    limit: int = Field(default=3, ge=1, le=25)
    include_promoted: bool = False
    stop_on_error: bool = True
    audit_token: Optional[str] = None


class KnowledgeBaseCandidatePlanQueueAuditRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    config_id: str
    include_promoted: bool = False
    include_rejected: bool = False
    limit: int = Field(default=25, ge=1, le=200)
    intended_action: Literal["preview_ready", "promote_ready", "run_promoted_smoke"] = "preview_ready"


class KnowledgeBaseBranchCandidatePromotionPreviewRequest(KnowledgeBaseBranchCandidatePromotionOverrides):
    config_id: str


class KnowledgeBaseBranchCandidatePromoteRequest(KnowledgeBaseBranchCandidatePromotionOverrides):
    config_id: str
    auto_run: bool = False
    max_items: int = Field(default=5, ge=1, le=200)


class KnowledgeBaseBranchCandidatePromotionPresetRead(BaseModel):
    preset_id: str
    label: str
    description: str
    overrides: KnowledgeBaseBranchCandidatePromotionOverrides


class KnowledgeBaseBranchCandidatePromotionPresetsResponse(BaseModel):
    presets: List[KnowledgeBaseBranchCandidatePromotionPresetRead] = Field(default_factory=list)


class KnowledgeBaseBranchCandidatePromotionPresetEstimate(BaseModel):
    preset_id: str
    total_spots: int = 0
    can_promote: bool = False
    warnings: List[str] = Field(default_factory=list)


class KnowledgeBaseBranchCandidatePromotionPresetRecommendationResponse(BaseModel):
    candidate: KnowledgeBaseBranchCandidateRead
    saved_preset_id: Optional[str] = None
    saved_overrides: Dict[str, object] = Field(default_factory=dict)
    recommended_preset_id: Optional[str] = None
    allowed_preset_ids: List[str] = Field(default_factory=list)
    blocked_preset_ids: List[str] = Field(default_factory=list)
    reason: str
    warnings: List[str] = Field(default_factory=list)
    estimates: List[KnowledgeBaseBranchCandidatePromotionPresetEstimate] = Field(default_factory=list)
    estimated_spots_by_preset: Dict[str, int] = Field(default_factory=dict)


class RecommendationAction(BaseModel):
    action_type: str
    label: str
    amount: float
    ev_bb: float
    ev_delta_from_best: float
    frequency_percent: float
    profitability_percent: float
    verdict: str
    is_best: bool
    is_plus_ev: bool
    is_minus_ev: bool


class RealRecommendation(BaseModel):
    recommended_action: Optional[RecommendationAction] = None
    best_ev_bb: Optional[float] = None
    best_frequency_percent: Optional[float] = None
    profitability_percent: Optional[float] = None
    confidence: float = 0.0
    source: str
    status: str
    is_exact: bool = False
    is_similar: bool = False
    is_fallback: bool = False
    similarity_score: Optional[float] = None
    warning: Optional[str] = None
    actions: List[RecommendationAction] = Field(default_factory=list)


class RealAnswerResponse(BaseModel):
    status: Literal["ready", "similar", "queued", "unsupported", "fallback", "no_solution", "error"]
    source: Literal["library", "similar_library", "cache", "queued", "mock_fallback", "unsupported", "none", "error"]
    spot_id: Optional[str] = None
    config_id: Optional[str] = None
    solution_id: Optional[str] = None
    job_id: Optional[int] = None
    similarity_score: Optional[float] = None
    matched_spot_id: Optional[str] = None
    matched_solution_id: Optional[str] = None
    match_reasons: List[str] = Field(default_factory=list)
    match_warnings: List[str] = Field(default_factory=list)
    detail: Optional["SolutionDetailResponse"] = None
    analysis: Optional[DecisionAnalysis] = None
    recommendation: Optional[RealRecommendation] = None
    job: Optional["SolveJobRead"] = None
    solver_kind: Optional[str] = None
    is_real_solver: bool = False
    is_demo_solver: bool = False
    quality_status: Optional[str] = None
    ev_source: Optional[str] = None
    branch_key: Optional[str] = None
    branch_build_id: Optional[str] = None
    branch_usage_status: Optional[str] = None
    message: str


class DecisionAdvisorRequest(RealAnswerRequest):
    actor: Optional[str] = Field(default=None, max_length=80)
    request_label: Optional[str] = Field(default=None, max_length=160)
    allow_mock_fallback: bool = False


class DecisionAdvisorResponse(BaseModel):
    decision_id: Optional[int] = None
    status: Literal["ready", "similar", "queued", "unsupported", "fallback", "no_solution", "error"]
    source: Literal["library", "similar_library", "cache", "queued", "mock_fallback", "unsupported", "none", "error"]
    confidence: float = Field(default=0.0, ge=0, le=1)
    confidence_level: Literal["high", "medium", "low", "unavailable"]
    best_action: Optional[RecommendationAction] = None
    actions: List[RecommendationAction] = Field(default_factory=list)
    spot_id: Optional[str] = None
    config_id: Optional[str] = None
    solution_id: Optional[str] = None
    job_id: Optional[int] = None
    matched_spot_id: Optional[str] = None
    matched_solution_id: Optional[str] = None
    similarity_score: Optional[float] = None
    normalized_spot: Dict[str, object] = Field(default_factory=dict)
    warnings: List[str] = Field(default_factory=list)
    explanation: str
    answer: RealAnswerResponse


class DecisionActionOption(BaseModel):
    action_type: str
    label: str
    amount: float
    ev_bb: float
    ev_delta_from_best: float
    frequency_percent: float
    profitability_percent: float
    verdict: str
    category: Literal["best", "plus_ev", "mixed", "minus_ev", "unavailable"]
    summary_ru: str
    is_best: bool = False
    is_plus_ev: bool = False
    is_minus_ev: bool = False


class DecisionResponse(BaseModel):
    status: str
    source: str
    source_label_ru: str
    confidence: float = Field(default=0.0, ge=0, le=1)
    confidence_level: Literal["high", "medium", "low", "unavailable"]
    best_action: Optional[DecisionActionOption] = None
    actions: List[DecisionActionOption] = Field(default_factory=list)
    legal_actions: List[str] = Field(default_factory=list)
    spot_id: Optional[str] = None
    config_id: Optional[str] = None
    solution_id: Optional[str] = None
    job_id: Optional[int] = None
    matched_spot_id: Optional[str] = None
    matched_solution_id: Optional[str] = None
    similarity_score: Optional[float] = None
    normalized_spot: Dict[str, object] = Field(default_factory=dict)
    summary_ru: str
    explanation_ru: str
    warnings: List[str] = Field(default_factory=list)
    next_steps: List[str] = Field(default_factory=list)
    advisor_response: DecisionAdvisorResponse


class DecisionJsonRequest(BaseModel):
    model_config = ConfigDict(extra="allow")

    game: Optional[Dict[str, Any]] = None
    hero: Optional[Dict[str, Any]] = None
    players: Optional[List[Dict[str, Any]]] = None
    board: Optional[List[str]] = None
    pot: Optional[Dict[str, Any]] = None
    blinds: Optional[Dict[str, Any]] = None
    dealer: Optional[Dict[str, Any]] = None
    action_history: List[Dict[str, Any]] = Field(default_factory=list)
    tournament: Optional[Dict[str, Any]] = None
    settings: SolverSettings = Field(default_factory=SolverSettings)
    solver_kind: str = "fake_external_solver"
    solver_version: Optional[str] = None
    config_name: str = "json-decision"
    auto_queue: bool = True
    allow_mock_fallback: bool = False
    allow_similar: bool = True
    queue_if_similar: bool = False
    min_similarity: float = Field(default=0.65, ge=0, le=1)
    actor: Optional[str] = Field(default=None, max_length=80)
    request_label: Optional[str] = Field(default=None, max_length=160)


class DecisionJsonResponse(BaseModel):
    status: str
    source: str = "none"
    confidence: float = Field(default=0.0, ge=0, le=1)
    confidence_level: Literal["high", "medium", "low", "unavailable"] = "unavailable"
    best_action: Optional[DecisionActionOption] = None
    plus_ev_actions: List[DecisionActionOption] = Field(default_factory=list)
    mixed_actions: List[DecisionActionOption] = Field(default_factory=list)
    minus_ev_actions: List[DecisionActionOption] = Field(default_factory=list)
    bad_actions: List[DecisionActionOption] = Field(default_factory=list)
    actions: List[DecisionActionOption] = Field(default_factory=list)
    legal_actions: List[str] = Field(default_factory=list)
    missing_fields: List[str] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    summary_ru: str
    explanation_ru: str = ""
    normalized_spot: Dict[str, object] = Field(default_factory=dict)
    derived_input: Dict[str, Any] = Field(default_factory=dict)
    situation: Optional[PokerSituation] = None
    spot_id: Optional[str] = None
    config_id: Optional[str] = None
    solution_id: Optional[str] = None
    job_id: Optional[int] = None
    matched_spot_id: Optional[str] = None
    matched_solution_id: Optional[str] = None
    similarity_score: Optional[float] = None
    advisor_response: Optional[DecisionAdvisorResponse] = None


class AdviceFixtureSeedRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(min_length=1, max_length=160)
    seed_run_id: Optional[str] = Field(default=None, max_length=160)
    cleanup_tag: str = Field(default="advice_quality_gate", max_length=160)
    overwrite_existing: bool = False
    situation: PokerSituation
    settings: SolverSettings = Field(default_factory=SolverSettings)
    solver_kind: str = "texas_solver"
    solver_version: Optional[str] = None
    config_name: str = "advice_fixture_seed"
    analysis: DecisionAnalysis


class AdviceFixtureSeedResponse(BaseModel):
    case_id: str
    spot_id: str
    config_id: str
    solution_id: str
    status: Literal["seeded", "already_exists"] = "seeded"


class AdviceFixtureCleanupRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(min_length=1, max_length=160)
    seed_run_id: Optional[str] = Field(default=None, max_length=160)
    cleanup_tag: str = Field(default="advice_quality_gate", max_length=160)
    spot_id: Optional[str] = None
    config_id: Optional[str] = None
    solution_id: str
    cleanup_mode: Literal["delete_seeded", "archive_seeded", "noop"] = "delete_seeded"


class AdviceFixtureCleanupResponse(BaseModel):
    case_id: str
    solution_id: str
    cleanup_mode: str
    status: Literal["deleted", "archived", "noop", "skipped", "not_found"]
    deleted: bool = False
    archived: bool = False
    warnings: List[str] = Field(default_factory=list)


class AdviceFixtureAuditEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    event_id: str
    action: str
    case_id: str
    seed_run_id: Optional[str] = None
    cleanup_tag: Optional[str] = None
    spot_id: Optional[str] = None
    config_id: Optional[str] = None
    solution_id: Optional[str] = None
    result_status: str
    success: bool
    reason: Optional[str] = None
    cleanup_mode: Optional[str] = None
    overwrite_existing: bool = False
    debug_token_configured: bool = False
    request_ip: Optional[str] = None
    user_agent: Optional[str] = None
    created_at: datetime


class AdviceFixtureAuditEventListResponse(BaseModel):
    events: List[AdviceFixtureAuditEventRead] = Field(default_factory=list)
    total_count: int = 0


class AdviceFixtureAuditSummaryResponse(BaseModel):
    total_count: int = 0
    action_counts: Dict[str, int] = Field(default_factory=dict)
    status_counts: Dict[str, int] = Field(default_factory=dict)
    success_count: int = 0
    failure_count: int = 0
    case_ids: List[str] = Field(default_factory=list)
    seed_run_ids: List[str] = Field(default_factory=list)
    latest_event_at: Optional[datetime] = None
    events: List[AdviceFixtureAuditEventRead] = Field(default_factory=list)


class DecisionAdvisorHistoryResponse(BaseModel):
    events: List[KnowledgeBaseEventRead] = Field(default_factory=list)
    actor_counts: Dict[str, int] = Field(default_factory=dict)
    status_counts: Dict[str, int] = Field(default_factory=dict)
    source_counts: Dict[str, int] = Field(default_factory=dict)
    total_count: int = 0


class SituationParseDefaults(BaseModel):
    model_config = ConfigDict(extra="forbid")

    hero_position: Optional[str] = None
    villain_position: Optional[str] = None
    hero_stack: Optional[float] = Field(default=None, ge=0)
    villain_stack: Optional[float] = Field(default=None, ge=0)
    pot_size: Optional[float] = Field(default=None, ge=0)
    to_call: Optional[float] = Field(default=None, ge=0)
    street: Optional[Street] = None
    small_blind: float = Field(default=0.5, gt=0)
    big_blind: float = Field(default=1.0, gt=0)
    ante: float = Field(default=0.0, ge=0)
    tournament_stage: Optional[str] = None


class SituationParseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=4000)
    actor: Optional[str] = Field(default=None, max_length=80)
    save_draft: bool = True
    defaults: SituationParseDefaults = Field(default_factory=SituationParseDefaults)


class SituationParseResponse(BaseModel):
    valid: bool
    situation: Optional[PokerSituation] = None
    confidence: float = Field(ge=0, le=1)
    confidence_level: Literal["high", "medium", "low", "invalid"]
    warnings: List[str] = Field(default_factory=list)
    missing_fields: List[str] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)
    parsed_fields: Dict[str, object] = Field(default_factory=dict)
    draft_event_id: Optional[int] = None


class SituationInboxRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str = Field(min_length=1, max_length=80)
    source_ref: Optional[str] = Field(default=None, max_length=160)
    mode: Literal["text", "structured", "hybrid"] = "text"
    text: Optional[str] = Field(default=None, max_length=4000)
    situation: Optional[PokerSituation] = None
    actor: Optional[str] = Field(default=None, max_length=80)
    auto_parse: bool = True
    defaults: SituationParseDefaults = Field(default_factory=SituationParseDefaults)
    external_artifacts: List[Dict[str, object]] = Field(default_factory=list)


class SituationInboxItem(BaseModel):
    inbox_id: int
    status: Literal["received", "parsed", "invalid", "duplicate", "ignored"]
    source: str
    source_ref: Optional[str] = None
    mode: Literal["text", "structured", "hybrid"]
    valid: bool = False
    situation: Optional[PokerSituation] = None
    parse_result: Optional[SituationParseResponse] = None
    warnings: List[str] = Field(default_factory=list)
    external_artifacts: List[Dict[str, object]] = Field(default_factory=list)
    normalized_spot: Dict[str, object] = Field(default_factory=dict)
    spot_id: Optional[str] = None
    created_at: datetime


class SituationInboxResponse(SituationInboxItem):
    pass


class SituationInboxHistoryResponse(BaseModel):
    items: List[SituationInboxItem] = Field(default_factory=list)
    status_counts: Dict[str, int] = Field(default_factory=dict)
    source_counts: Dict[str, int] = Field(default_factory=dict)
    total_count: int = 0


class SolverSettingsValidationResponse(BaseModel):
    valid: bool = True
    settings: SolverSettings


def normalize_range_string(value: str) -> str:
    tokens = [token.strip() for token in value.split(",") if token.strip()]
    if not tokens:
        raise ValueError("Range must contain at least one hand")
    normalized = []
    for token in tokens:
        if "+" in token:
            raise ValueError(f"TexasSolver shorthand is not supported yet: {token}")
        match = RANGE_TOKEN_RE.match(token)
        if match is None:
            raise ValueError(f"Invalid range token: {token}")
        ranks, suitedness, _weight = match.groups()
        if ranks[0] == ranks[1] and suitedness:
            raise ValueError(f"Pocket pair cannot use suitedness: {token}")
        normalized.append(_canonical_range_token(ranks, suitedness, _weight))
    return ",".join(sorted(set(normalized), key=_range_token_sort_key))


def _canonical_range_token(ranks: str, suitedness: Optional[str], weight: Optional[str]) -> str:
    if ranks[0] != ranks[1]:
        ranks = "".join(sorted(ranks, key=lambda rank: RANKS_DESC.index(rank)))
    hand = f"{ranks}{suitedness or ''}"
    if weight is None:
        return hand
    weight_value = float(weight)
    if weight_value >= 1.0:
        return hand
    return f"{hand}:{weight_value:g}"


def _range_token_sort_key(token: str) -> tuple:
    hand = token.split(":", 1)[0]
    ranks = hand[:2]
    suitedness = hand[2:] if len(hand) > 2 else ""
    if ranks[0] == ranks[1]:
        return (0, RANKS_DESC.index(ranks[0]), 0, 0)
    high = RANKS_DESC.index(ranks[0])
    low = RANKS_DESC.index(ranks[1])
    type_order = {"": 0, "s": 1, "o": 2}.get(suitedness, 3)
    return (1, high, low, type_order)


class ValidationResponse(BaseModel):
    valid: bool = True
    situation: PokerSituation


class LegalActionsResponse(BaseModel):
    legal_actions: List[LegalAction]
    metrics: DerivedMetrics


class SolveJobCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    situation: PokerSituation
    solver_name: str = "mock_solver"
    settings: SolverSettings = Field(default_factory=SolverSettings)


class SolveJobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    cache_key: str
    status: Literal["queued", "running", "done", "failed"]
    solver_name: str
    settings: Optional[SolverSettings] = None
    error: Optional[str] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None


class SolverCapability(BaseModel):
    model_config = ConfigDict(extra="forbid")

    can_solve: bool
    reason: Optional[str] = None
    solver_name: str
    supported_scope: Dict[str, object]


class SolverStatus(BaseModel):
    model_config = ConfigDict(extra="forbid")

    real_solver_enabled: bool
    solver_kind: str
    selected_adapter: str
    command_configured: bool
    binary_found: bool
    version: Optional[str] = None
    fallback: str
    workdir: Optional[str] = None
    resource_dir: Optional[str] = None
    input_mode: str = "cli_args"
    output_filename: str = "result.json"
    run_root: str = "solver_runs"


class SolverRuntimeStatus(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["ready", "not_ready"]
    real_solver_enabled: bool
    solver_kind: str
    real_solver_command: Optional[str] = None
    command_configured: bool
    binary_found: bool
    selected_adapter: str
    will_use_real_solver: bool
    fallback_reason: Optional[str] = None
    timeout_seconds: int
    workdir: Optional[str] = None
    resource_dir: Optional[str] = None
    input_mode: str = "cli_args"
    output_filename: str = "result.json"
    run_root: str = "solver_runs"


class SpotDefinitionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    situation: PokerSituation


class SpotDefinitionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    spot_id: str
    game: str
    format: str
    street: str
    position_family: str
    stack_depth_bb: float
    pot_type: str
    board_cards_json: str
    action_line: str
    situation_json: str
    created_at: datetime


class SolverConfigCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    settings: SolverSettings
    name: str = "default"
    solver_kind: str = "texas_solver"
    solver_version: Optional[str] = None


class SolverConfigRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    config_id: str
    name: str
    solver_kind: str
    solver_version: Optional[str] = None
    settings_hash: str
    settings_json: str
    created_at: datetime


class SolutionRecordRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    solution_id: str
    spot_id: str
    config_id: str
    status: Literal["queued", "running", "done", "failed"]
    analysis_json: str
    quality_status: Optional[str] = None
    node_path: Optional[str] = None
    ev_source: Optional[str] = None
    run_dir: Optional[str] = None
    error: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None


class SpotLibrarySaveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    situation: PokerSituation
    settings: SolverSettings = Field(default_factory=SolverSettings)
    analysis: DecisionAnalysis
    solver_kind: str = "texas_solver"
    solver_version: Optional[str] = None
    config_name: str = "manual"


class SpotLibrarySaveResponse(BaseModel):
    spot: SpotDefinitionRead
    config: SolverConfigRead
    solution: SolutionRecordRead


class SolutionLibrarySearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    street: Optional[Literal["flop", "turn", "river"]] = None
    position_family: Optional[Literal["BTN_vs_BB", "SB_vs_BB", "CO_vs_BTN", "BB_vs_UTG"]] = None
    board_tags: List[str] = Field(default_factory=list)
    hero_tags: List[str] = Field(default_factory=list)
    runout_tags: List[str] = Field(default_factory=list)
    action_line_tags: List[str] = Field(default_factory=list)
    node_path: Optional[str] = None
    range_profile_ids: List[str] = Field(default_factory=list)
    solved_status: Literal["all", "solved", "unsolved", "failed"] = "all"
    quality_status: Optional[str] = None
    limit: int = Field(default=50, ge=1, le=200)
    offset: int = Field(default=0, ge=0)


class SolutionLibrarySearchItem(BaseModel):
    spot_id: str
    solution_id: Optional[str] = None
    pack_id: str
    pack_name: str
    config_id: str
    status: Literal["unsolved", "queued", "running", "done", "failed", "skipped", "cancelled"]
    street: str
    position_family: str
    board_cards: List[str]
    hero_cards: List[str]
    tags: Dict[str, object]
    node_path: Optional[str] = None
    range_profile: Optional[str] = None
    range_profile_name: Optional[str] = None
    recommended_action: Optional[str] = None
    recommended_frequency_percent: Optional[float] = None
    best_ev_bb: Optional[float] = None
    top_actions: List[ActionEvaluation] = Field(default_factory=list)
    confidence: Optional[float] = None
    ev_source: Optional[str] = None
    quality_status: Optional[str] = None
    solver_kind: Optional[str] = None
    is_real_solver: bool = False
    is_demo_solver: bool = False
    created_at: datetime
    updated_at: Optional[datetime] = None


class SolutionLibrarySearchResponse(BaseModel):
    total_count: int
    limit: int
    offset: int
    items: List[SolutionLibrarySearchItem]


class SolutionPackContext(BaseModel):
    pack_id: str
    pack_name: str
    tags: Dict[str, object]
    board_cards: List[str]
    hero_cards: List[str]


class SolutionDetailResponse(BaseModel):
    spot: SpotDefinitionRead
    config: SolverConfigRead
    solution: Optional[SolutionRecordRead] = None
    analysis: Optional[DecisionAnalysis] = None
    situation: PokerSituation
    settings: SolverSettings
    pack_context: Optional[SolutionPackContext] = None
    status: Literal["unsolved", "queued", "running", "done", "failed", "skipped", "cancelled"]
    action_evaluations: List[ActionEvaluation] = Field(default_factory=list)
    recommended_action: Optional[ActionEvaluation] = None
    quality_status: Optional[str] = None
    ev_source: Optional[str] = None
    solver_kind: Optional[str] = None
    is_real_solver: bool = False
    is_demo_solver: bool = False
    node_path: Optional[str] = None
    range_profile: Optional[str] = None
    range_profile_name: Optional[str] = None
    run_dir: Optional[str] = None


class SolutionComparisonSide(BaseModel):
    config_id: str
    config_name: str
    status: Literal["unsolved", "queued", "running", "done", "failed", "skipped", "cancelled"]
    recommended_action: Optional[ActionEvaluation] = None
    action_evaluations: List[ActionEvaluation] = Field(default_factory=list)
    quality_status: Optional[str] = None
    ev_source: Optional[str] = None


class ActionDelta(BaseModel):
    action_key: str
    label: str
    base_ev_bb: Optional[float] = None
    compare_ev_bb: Optional[float] = None
    delta_ev_bb: Optional[float] = None
    base_frequency_percent: Optional[float] = None
    compare_frequency_percent: Optional[float] = None
    delta_frequency_percent: Optional[float] = None


class SolutionCompareRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    spot_id: str
    base_config_id: str
    compare_config_id: str


class SolutionCompareResponse(BaseModel):
    spot_id: str
    base: SolutionComparisonSide
    compare: SolutionComparisonSide
    deltas: List[ActionDelta]
    summary: str


class StudyMarkCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    spot_id: str
    config_id: str
    mark_type: Literal["review", "hard", "mistake", "favorite"]
    note: Optional[str] = None


class StudyMarkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    spot_id: str
    config_id: str
    mark_type: Literal["review", "hard", "mistake", "favorite"]
    note: Optional[str] = None
    status: Literal["open", "done", "snoozed", "archived"] = "open"
    last_reviewed_at: Optional[datetime] = None
    review_count: int = 0
    next_review_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class ReviewQueueRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mark_types: List[Literal["review", "hard", "mistake", "favorite"]] = Field(default_factory=lambda: ["review", "hard", "mistake"])
    status: Optional[Literal["open", "done", "snoozed", "archived"]] = "open"
    due_only: bool = False
    limit: int = Field(default=20, ge=1, le=200)
    offset: int = Field(default=0, ge=0)


class ReviewQueueItem(BaseModel):
    mark: StudyMarkRead
    detail: SolutionDetailResponse
    due_now: bool


class ReviewQueueResponse(BaseModel):
    total_count: int
    open_count: int
    due_count: int
    limit: int
    offset: int
    items: List[ReviewQueueItem]


class ReviewActionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["done", "again", "later", "archive"]


class StudyProgressRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    period: Literal["all", "today", "7d", "30d", "custom"] = "all"
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    mark_types: List[Literal["review", "hard", "mistake", "favorite"]] = Field(default_factory=list)
    statuses: List[Literal["open", "done", "snoozed", "archived"]] = Field(default_factory=list)


class LeakBreakdownItem(BaseModel):
    key: str
    label: str
    street: str
    action_line: str
    range_profile: str
    total_marks: int
    open_count: int
    due_count: int
    mistake_count: int
    hard_count: int
    reviewed_count: int
    average_review_count: float


class StudyProgressResponse(BaseModel):
    period_label: str = "all"
    total_marks: int
    open_count: int
    due_count: int
    done_count: int
    snoozed_count: int
    archived_count: int
    reviewed_count: int
    average_review_count: float
    reviewed_in_period: int = 0
    again_count: int = 0
    later_count: int = 0
    done_action_count: int = 0
    archive_action_count: int = 0
    again_rate: float = 0.0
    hard_mistake_share: float = 0.0
    due_open_ratio: float = 0.0
    mark_type_distribution: Dict[str, int] = Field(default_factory=dict)
    status_distribution: Dict[str, int] = Field(default_factory=dict)
    street_distribution: Dict[str, int] = Field(default_factory=dict)
    position_family_distribution: Dict[str, int] = Field(default_factory=dict)
    action_line_distribution: Dict[str, int] = Field(default_factory=dict)
    range_profile_distribution: Dict[str, int] = Field(default_factory=dict)
    board_tag_distribution: Dict[str, int] = Field(default_factory=dict)
    hero_tag_distribution: Dict[str, int] = Field(default_factory=dict)
    daily_review_counts: Dict[str, int] = Field(default_factory=dict)
    leak_breakdown: List[LeakBreakdownItem] = Field(default_factory=list)
    top_due_items: List[ReviewQueueItem] = Field(default_factory=list)


class DrillRecommendationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    period: Literal["all", "today", "7d", "30d", "custom"] = "30d"
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    mark_types: List[Literal["review", "hard", "mistake", "favorite"]] = Field(default_factory=lambda: ["mistake", "hard", "review"])
    streets: List[Literal["flop", "turn", "river"]] = Field(default_factory=list)
    action_lines: List[str] = Field(default_factory=list)
    range_profiles: List[str] = Field(default_factory=list)
    include_done: bool = False
    limit: int = Field(default=20, ge=1, le=100)


class DrillRecommendationItem(BaseModel):
    spot_id: str
    config_id: str
    mark_id: int
    priority_score: float
    reason: str
    street: str
    action_line: str
    range_profile: str
    mark_type: str
    status: str
    review_count: int
    due_now: bool
    last_reviewed_at: Optional[datetime] = None
    detail: SolutionDetailResponse


class DrillRecommendationResponse(BaseModel):
    total_count: int
    period_label: str
    limit: int
    items: List[DrillRecommendationItem]
    reason_summary: Dict[str, int] = Field(default_factory=dict)


class DrillSessionCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    recommendation_request: DrillRecommendationRequest = Field(default_factory=DrillRecommendationRequest)


class DrillSessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: str
    status: str
    source: str
    total_count: int
    current_index: int
    settings_json: str
    created_at: datetime
    completed_at: Optional[datetime] = None


class DrillSessionItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: str
    mark_id: int
    spot_id: str
    config_id: str
    order_index: int
    status: str
    selected_action: Optional[str] = None
    selected_amount: Optional[float] = None
    is_correct: Optional[bool] = None
    score_delta: Optional[float] = None
    answered_at: Optional[datetime] = None
    detail: Optional[SolutionDetailResponse] = None


class DrillSessionSummary(BaseModel):
    total_count: int
    answered_count: int
    pending_count: int
    skipped_count: int
    correct_count: int
    incorrect_count: int
    ungraded_count: int
    accuracy_percent: float


class DrillSessionResponse(BaseModel):
    session: DrillSessionRead
    items: List[DrillSessionItemRead]
    current_item: Optional[DrillSessionItemRead] = None
    summary: DrillSessionSummary


class DrillAnswerRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    selected_action: str
    selected_amount: Optional[float] = None


class DrillAnswerResponse(BaseModel):
    item: DrillSessionItemRead
    session: DrillSessionRead
    is_correct: Optional[bool] = None
    expected_action: Optional[str] = None
    expected_amount: Optional[float] = None
    explanation: str
    summary: DrillSessionSummary


class SpotPackGenerateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = "BTN vs BB flop starter pack"
    description: Optional[str] = None
    position_family: Literal["BTN_vs_BB", "SB_vs_BB", "CO_vs_BTN", "BB_vs_UTG"] = "BTN_vs_BB"
    street: Literal["flop", "turn", "river"] = "flop"
    config_id: str
    stack_bb: float = Field(default=30.0, ge=5, le=300)
    pot_bb: float = Field(default=6.5, ge=1, le=100)
    board_textures: List[str] = Field(default_factory=lambda: ["dry", "wet", "paired"], min_length=1)
    hero_buckets: List[str] = Field(default_factory=lambda: ["top_pair", "flush_draw", "air"], min_length=1)
    runout_textures: List[str] = Field(default_factory=lambda: ["blank", "overcard", "flush_completing"], min_length=1)
    max_boards: int = Field(default=12, ge=1, le=200)
    max_runouts_per_board: int = Field(default=2, ge=1, le=20)
    hands_per_board: int = Field(default=2, ge=1, le=20)
    action_line_template_id: Optional[str] = None
    action_line_tags: List[str] = Field(default_factory=list)
    range_profile_id: Optional[str] = None


class SpotPackRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    pack_id: str
    name: str
    description: Optional[str] = None
    spot_family: str
    street: str
    position_family: str
    config_id: str
    generation_params_json: str
    total_count: int
    created_at: datetime


class SpotPackItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    pack_id: str
    spot_id: str
    board_cards_json: str
    hero_cards_json: str
    tags_json: str
    created_at: datetime


class SpotPackSummary(BaseModel):
    pack: SpotPackRead
    items: List[SpotPackItemRead]


class SpotPackPreviewItem(BaseModel):
    spot_id: str
    board_cards: List[str]
    hero_cards: List[str]
    board_tags: List[str]
    hero_tags: List[str]
    runout_tags: List[str] = Field(default_factory=list)
    action_line_tags: List[str] = Field(default_factory=list)
    node_path: str = ""
    range_profile_id: str = ""
    range_profile_name: str = ""
    range_profile_tags: List[str] = Field(default_factory=list)
    pot_size: float = 0.0
    current_bet: float = 0.0
    acting_position: Optional[str] = None
    situation: PokerSituation


class SpotPackQuality(BaseModel):
    total_spots: int
    unique_boards: int
    unique_hero_hands: int
    board_tag_distribution: Dict[str, int]
    hero_tag_distribution: Dict[str, int]
    runout_tag_distribution: Dict[str, int] = Field(default_factory=dict)
    street_distribution: Dict[str, int] = Field(default_factory=dict)
    action_line_distribution: Dict[str, int] = Field(default_factory=dict)
    node_path_distribution: Dict[str, int] = Field(default_factory=dict)
    range_profile_distribution: Dict[str, int] = Field(default_factory=dict)
    turn_count: int = 0
    river_count: int = 0
    solved_count: int = 0
    batchable_count: int = 0
    warnings: List[str] = Field(default_factory=list)


class SpotPackPreviewResponse(BaseModel):
    items: List[SpotPackPreviewItem]
    quality: SpotPackQuality


class SpotPackTemplateRead(BaseModel):
    template_id: str
    name: str
    description: str
    position_family: str
    street: str
    stack_bb: float
    pot_bb: float
    board_textures: List[str]
    hero_buckets: List[str]
    runout_textures: List[str] = Field(default_factory=list)
    max_boards: int
    max_runouts_per_board: int = 1
    hands_per_board: int


class SpotPackGenerateFromTemplateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    template_id: str
    config_id: str
    name: Optional[str] = None


class ActionLineTemplateRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    template_id: str
    name: str
    street: str
    position_family: str
    pot_size_bb: float
    current_bet_bb: float
    acting_position: str
    tags: List[str]
    node_path: str


class RangeProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    profile_id: str
    name: str
    description: str
    position_family: str
    street: str
    action_line_tags: List[str]
    node_path_patterns: List[str]
    ip_range: str
    oop_range: str
    tags: List[str]


class SpotPackCreateBatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    config_id: Optional[str] = None
    name: Optional[str] = None
    skip_existing: bool = True
    include_board_tags: List[str] = Field(default_factory=list)
    include_hero_tags: List[str] = Field(default_factory=list)
    include_runout_tags: List[str] = Field(default_factory=list)
    include_action_line_tags: List[str] = Field(default_factory=list)
    include_range_profile_ids: List[str] = Field(default_factory=list)
    node_path: Optional[str] = None
    street: Optional[Literal["flop", "turn", "river"]] = None


class BatchSolveCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = "Batch solve"
    spot_ids: List[str] = Field(min_length=1)
    config_id: str
    skip_existing: bool = True


class BatchSolveRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    config_id: str
    status: Literal["queued", "running", "paused", "done", "failed", "warning", "cancelled"]
    total_count: int
    queued_count: int
    running_count: int
    done_count: int
    failed_count: int
    skipped_count: int
    cancelled_count: int = 0
    progress_percent: float = 0.0
    items_per_minute: Optional[float] = None
    estimated_seconds_remaining: Optional[float] = None
    last_processed_spot_id: Optional[str] = None
    last_error: Optional[str] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None


class BatchSolveItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    batch_id: int
    spot_id: str
    solution_id: str
    status: Literal["queued", "running", "done", "failed", "skipped", "cancelled"]
    worker_id: Optional[str] = None
    attempt_count: int = 0
    error: Optional[str] = None
    created_at: datetime
    locked_at: Optional[datetime] = None
    heartbeat_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None


class BatchSolveRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_items: int = Field(default=10, ge=1, le=100)
    retry_failed: bool = False
    stop_on_error: bool = False


class BatchSolveSummary(BaseModel):
    batch: BatchSolveRead
    items: List[BatchSolveItemRead]


class KnowledgeBaseScopeRead(BaseModel):
    scope_id: str
    name: str
    description: str
    spot_pack_request: Dict[str, object]


class KnowledgeBaseBuildCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scope_id: str
    config_id: str
    name: str = "Knowledge base build"
    allow_broken_primary: bool = False


class KnowledgeBaseExpansionPreviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scope_id: str
    config_id: str
    name: Optional[str] = None


class KnowledgeBaseExpansionPreviewResponse(BaseModel):
    scope_id: str
    config_id: str
    total_spots: int
    unique_spot_count: int
    duplicate_in_preview_count: int
    existing_spot_count: int
    new_spot_count: int
    solved_count: int
    queued_count: int
    running_count: int
    failed_count: int
    skipped_count: int
    archived_overlap_count: int
    board_texture_distribution: Dict[str, int] = Field(default_factory=dict)
    hero_bucket_distribution: Dict[str, int] = Field(default_factory=dict)
    sample_new_spot_ids: List[str] = Field(default_factory=list)
    sample_existing_spot_ids: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    recommendation: str


class KnowledgeBaseBuildRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    build_id: str
    scope_id: str
    name: str
    status: str
    pack_id: Optional[str] = None
    batch_id: Optional[int] = None
    config_id: str
    planned_count: int
    solved_count: int
    failed_count: int
    coverage_json: str
    is_archived: int = 0
    archived_at: Optional[datetime] = None
    is_primary: int = 0
    primary_at: Optional[datetime] = None
    activated_from_build_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class KnowledgeBaseBuildSummary(BaseModel):
    build: KnowledgeBaseBuildRead
    pack: Optional[SpotPackRead] = None
    batch: Optional[BatchSolveRead] = None
    coverage: Dict[str, object] = Field(default_factory=dict)


class KnowledgeBaseBuildCompareResponse(BaseModel):
    build_id: str
    other_build_id: str
    recommendation: Literal["primary_superset", "primary_equivalent", "primary_missing_coverage", "pause_and_debug"]
    build_planned_count: int
    other_planned_count: int
    build_validated_count: int
    other_validated_count: int
    build_ev_backed_count: int
    other_ev_backed_count: int
    build_failed_count: int
    other_failed_count: int
    shared_spot_count: int
    build_only_spot_count: int
    other_only_spot_count: int
    shared_exact_solution_count: int
    board_texture_delta: Dict[str, int] = Field(default_factory=dict)
    hero_bucket_delta: Dict[str, int] = Field(default_factory=dict)
    action_line_delta: Dict[str, int] = Field(default_factory=dict)
    range_profile_delta: Dict[str, int] = Field(default_factory=dict)
    warnings: List[str] = Field(default_factory=list)


class KnowledgeBaseAuditCheck(BaseModel):
    name: str
    status: Literal["ok", "warning", "broken"]
    message: str


class KnowledgeBaseRealAnswerSample(BaseModel):
    spot_id: str
    build_id: str
    status: str
    source: str
    solver_kind: Optional[str] = None
    quality_status: Optional[str] = None
    ev_source: Optional[str] = None
    has_recommendation: bool = False


class KnowledgeBasePrimaryAuditResponse(BaseModel):
    status: Literal["healthy", "warning", "broken"]
    primary_build_id: Optional[str] = None
    previous_primary_build_ids: List[str] = Field(default_factory=list)
    checks: List[KnowledgeBaseAuditCheck] = Field(default_factory=list)
    recommendation: str
    compare_to_previous: Optional[KnowledgeBaseBuildCompareResponse] = None
    sample_real_answer_results: List[KnowledgeBaseRealAnswerSample] = Field(default_factory=list)


class KnowledgeBaseRollbackRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str = "Manual rollback to previous primary"


class KnowledgeBaseEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_type: str
    build_id: Optional[str] = None
    related_build_id: Optional[str] = None
    status: str
    message: str
    metadata_json: str
    created_at: datetime


class KnowledgeBaseManualActionEventRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["candidate_promote", "candidate_build_run", "build_run"]
    candidate_id: Optional[str] = None
    build_id: Optional[str] = None
    from_approval: Optional[str] = None
    from_candidate: Optional[str] = None
    mode: Optional[str] = None
    max_items: Optional[int] = Field(default=None, ge=1, le=200)
    require_text: Optional[str] = None
    actor: Optional[str] = Field(default=None, max_length=80)
    checks: List[Dict[str, object]] = Field(default_factory=list)
    message: Optional[str] = None


class KnowledgeBaseManualActionEventResponse(BaseModel):
    event: KnowledgeBaseEventRead


class KnowledgeBaseManualActionEventHistoryResponse(BaseModel):
    events: List[KnowledgeBaseEventRead] = Field(default_factory=list)
    actor_counts: Dict[str, int] = Field(default_factory=dict)
    action_counts: Dict[str, int] = Field(default_factory=dict)
    total_count: int = 0


class KnowledgeBaseCoverageGapsResponse(BaseModel):
    primary_build_id: Optional[str] = None
    audit_status: Literal["healthy", "warning", "broken"]
    gate_status: Literal["allowed", "warning", "blocked"]
    covered_scope_ids: List[str] = Field(default_factory=list)
    missing_scope_ids: List[str] = Field(default_factory=list)
    board_texture_coverage: Dict[str, int] = Field(default_factory=dict)
    hero_bucket_coverage: Dict[str, int] = Field(default_factory=dict)
    action_line_coverage: Dict[str, int] = Field(default_factory=dict)
    range_profile_coverage: Dict[str, int] = Field(default_factory=dict)
    street_coverage: Dict[str, int] = Field(default_factory=dict)
    stack_depth_coverage: Dict[str, int] = Field(default_factory=dict)
    position_family_coverage: Dict[str, int] = Field(default_factory=dict)
    warnings: List[str] = Field(default_factory=list)


class KnowledgeBaseNextExpansionRecommendation(BaseModel):
    scope_id: str
    name: str
    priority: int
    reason: str
    risk: Literal["low", "medium", "high"]
    estimated_spots: int
    estimated_new_spots: int
    estimated_existing_spots: int
    estimated_solved_spots: int
    estimated_seconds: Optional[float] = None
    recommendation: str
    warnings: List[str] = Field(default_factory=list)


class KnowledgeBaseNextExpansionsResponse(BaseModel):
    primary_build_id: Optional[str] = None
    audit_status: Literal["healthy", "warning", "broken"]
    gate_status: Literal["allowed", "warning", "blocked"]
    reason: str
    config_id: Optional[str] = None
    recommendations: List[KnowledgeBaseNextExpansionRecommendation] = Field(default_factory=list)


class KnowledgeBaseBranchRead(BaseModel):
    branch_key: str
    build_id: str
    usage_status: str
    position_family: str
    street: str
    stack_depth: str
    action_line: str
    range_profile: Optional[str] = None
    planned_count: int
    solved_count: int
    validated_count: int
    ev_backed_count: int
    is_primary: bool = False
    is_ready: bool = False
    is_archived: bool = False


class KnowledgeBaseBranchesResponse(BaseModel):
    branches: List[KnowledgeBaseBranchRead] = Field(default_factory=list)


class KnowledgeBaseBranchMatchPreviewResponse(BaseModel):
    spot_id: Optional[str] = None
    status: Literal["exact_match", "similar_branch_available", "unsupported_spot", "missing_branch", "queued_or_unsolved"]
    matched_branch: Optional[KnowledgeBaseBranchRead] = None
    candidate_branches: List[KnowledgeBaseBranchRead] = Field(default_factory=list)
    missing_reason: Optional[str] = None
    recommended_next_action: Literal["use_real_answer", "queue_exact_solve", "create_branch_candidate", "use_similar_with_warning", "unsupported"]


class KnowledgeBaseBranchCandidateDraft(BaseModel):
    position_family: str
    street: str
    stack_depth: str
    action_line: str
    recommended_scope_name: str


class KnowledgeBaseBranchCandidateRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_id: str
    status: str
    source_spot_id: Optional[str] = None
    position_family: str
    street: str
    stack_depth: str
    action_line: str
    recommended_scope_name: str
    reason: Optional[str] = None
    priority: int
    promoted_build_id: Optional[str] = None
    promotion_preset_id: Optional[str] = None
    promotion_overrides: Dict[str, object] = Field(default_factory=dict)
    promotion_notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class KnowledgeBaseBranchCandidateCreateResponse(BaseModel):
    candidate: KnowledgeBaseBranchCandidateRead
    created: bool = False
    message: str


class KnowledgeBaseBranchCandidateListResponse(BaseModel):
    candidates: List[KnowledgeBaseBranchCandidateRead] = Field(default_factory=list)


class KnowledgeBaseBranchCandidatePromotionPreviewResponse(BaseModel):
    candidate: KnowledgeBaseBranchCandidateRead
    spot_pack_request: Optional[SpotPackGenerateRequest] = None
    preview: Optional[SpotPackPreviewResponse] = None
    can_promote: bool
    warnings: List[str] = Field(default_factory=list)


class KnowledgeBaseBranchCandidatePromotionResponse(BaseModel):
    candidate: KnowledgeBaseBranchCandidateRead
    build: KnowledgeBaseBuildSummary
    preview: KnowledgeBaseBranchCandidatePromotionPreviewResponse
    created: bool = False
    message: str


class KnowledgeBaseCandidatePlanQueueItem(BaseModel):
    candidate: KnowledgeBaseBranchCandidateRead
    readiness: Literal["ready", "blocked", "needs_plan", "already_promoted"]
    recommended_action: Literal["promote", "run_build", "save_plan", "inspect"]
    estimated_spots: int = 0
    can_promote: bool = False
    warnings: List[str] = Field(default_factory=list)
    reason: str


class KnowledgeBaseCandidatePlanQueueResponse(BaseModel):
    items: List[KnowledgeBaseCandidatePlanQueueItem] = Field(default_factory=list)
    ready_count: int = 0
    blocked_count: int = 0
    needs_plan_count: int = 0
    already_promoted_count: int = 0
    warnings: List[str] = Field(default_factory=list)


class KnowledgeBaseCandidatePlanQueueBulkActionItem(BaseModel):
    candidate: KnowledgeBaseBranchCandidateRead
    action: str
    status: Literal["planned", "done", "skipped", "failed"]
    build_id: Optional[str] = None
    message: str
    warnings: List[str] = Field(default_factory=list)


class KnowledgeBaseCandidatePlanQueueBulkActionResponse(BaseModel):
    action: str
    dry_run: bool
    requested_limit: int
    processed_count: int = 0
    done_count: int = 0
    skipped_count: int = 0
    failed_count: int = 0
    items: List[KnowledgeBaseCandidatePlanQueueBulkActionItem] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class KnowledgeBaseCandidatePlanQueueAuditCheck(BaseModel):
    name: str
    status: Literal["ok", "warning", "blocked"]
    message: str
    affected_candidate_ids: List[str] = Field(default_factory=list)


class KnowledgeBaseCandidatePlanQueueAuditResponse(BaseModel):
    status: Literal["ok", "warning", "blocked"]
    intended_action: str
    can_run_bulk: bool
    recommendation: str
    queue: KnowledgeBaseCandidatePlanQueueResponse
    checks: List[KnowledgeBaseCandidatePlanQueueAuditCheck] = Field(default_factory=list)
    audit_token: Optional[str] = None
    audit_token_expires_at: Optional[datetime] = None


class KnowledgeBaseCandidatePlanQueueAuditApprovalRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    token: str
    config_id: str
    intended_action: str
    include_promoted: bool
    include_rejected: bool
    limit: int
    status: str
    can_run_bulk: bool
    queue_fingerprint: str
    candidate_ids: List[str] = Field(default_factory=list)
    check_statuses: Dict[str, object] = Field(default_factory=dict)
    is_expired: bool = False
    is_used: bool = False
    is_active: bool = False
    used_at: Optional[datetime] = None
    expires_at: datetime
    created_at: datetime


class KnowledgeBaseCandidatePlanQueueAuditApprovalHistoryResponse(BaseModel):
    approvals: List[KnowledgeBaseCandidatePlanQueueAuditApprovalRead] = Field(default_factory=list)
    active_count: int = 0
    used_count: int = 0
    expired_count: int = 0


class KnowledgeBaseCandidatePlanQueueAuditApprovalDetailResponse(BaseModel):
    approval: KnowledgeBaseCandidatePlanQueueAuditApprovalRead
    related_events: List[KnowledgeBaseEventRead] = Field(default_factory=list)
    bulk_events: List[KnowledgeBaseEventRead] = Field(default_factory=list)
    candidate_ids: List[str] = Field(default_factory=list)
    build_ids: List[str] = Field(default_factory=list)
    messages: List[str] = Field(default_factory=list)
    queue_diff: List["KnowledgeBaseCandidatePlanQueueAuditApprovalDiffItem"] = Field(default_factory=list)
    queue_changed: bool = False
    current_queue_fingerprint: Optional[str] = None


class KnowledgeBaseCandidatePlanQueueAuditApprovalDiffItem(BaseModel):
    candidate_id: str
    change_type: Literal["unchanged", "added", "removed", "readiness_changed", "updated", "build_changed"]
    before: Dict[str, object] = Field(default_factory=dict)
    after: Dict[str, object] = Field(default_factory=dict)
    message: str


class KnowledgeBaseBranchCandidateBuildRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: Literal["smoke", "chunk", "full"] = "smoke"
    max_items: Optional[int] = Field(default=None, ge=1, le=200)


class KnowledgeBaseBranchCandidateRetryFailedRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_after_retry: bool = False
    max_items: int = Field(default=5, ge=1, le=200)


class KnowledgeBaseBranchCandidateFailureItem(BaseModel):
    batch_item_id: int
    spot_id: str
    solution_id: str
    status: str
    attempt_count: int = 0
    error: Optional[str] = None
    board_cards: List[str] = Field(default_factory=list)
    hero_cards: List[str] = Field(default_factory=list)
    tags: Dict[str, object] = Field(default_factory=dict)


class KnowledgeBaseBranchCandidateFailuresResponse(BaseModel):
    candidate: KnowledgeBaseBranchCandidateRead
    build: KnowledgeBaseBuildSummary
    failed_items: List[KnowledgeBaseBranchCandidateFailureItem] = Field(default_factory=list)
    failed_count: int = 0
    recommendation: Literal["retry_failed", "inspect_solver_config", "rebuild_candidate", "no_failures"]
    message: str


class KnowledgeBaseSpotRouteDecisionResponse(BaseModel):
    spot_id: Optional[str] = None
    route: Literal[
        "use_exact_answer",
        "use_active_branch_answer",
        "queue_exact_solve",
        "use_similar_with_warning",
        "create_branch_candidate",
        "unsupported",
    ]
    confidence: Literal["high", "medium", "low", "none"]
    primary_action: Literal["get_real_answer", "queue_exact_solve", "create_branch_candidate", "show_unsupported"]
    secondary_actions: List[str] = Field(default_factory=list)
    reason: str
    can_answer_now: bool = False
    should_queue: bool = False
    should_create_branch: bool = False
    preview: KnowledgeBaseBranchMatchPreviewResponse
    branch: Optional[KnowledgeBaseBranchRead] = None
    candidate_branch: Optional[KnowledgeBaseBranchCandidateDraft] = None
    job_id: Optional[int] = None
    job: Optional[SolveJobRead] = None


class KnowledgeBaseSpotRouteActionResponse(BaseModel):
    action: str
    status: Literal["done", "blocked", "queued", "error"]
    message: str
    decision: KnowledgeBaseSpotRouteDecisionResponse
    answer: Optional[RealAnswerResponse] = None
    job: Optional[SolveJobRead] = None
    candidate_branch: Optional[KnowledgeBaseBranchCandidateDraft] = None
    saved_candidate: Optional[KnowledgeBaseBranchCandidateRead] = None


class KnowledgeBaseInventoryBuild(BaseModel):
    build_id: str
    name: str
    status: str
    usage_status: str
    is_archived: bool = False
    archived_at: Optional[datetime] = None
    is_primary: bool = False
    primary_at: Optional[datetime] = None
    activated_from_build_id: Optional[str] = None
    scope_id: str
    config_id: str
    solver_kind: Optional[str] = None
    pack_id: Optional[str] = None
    batch_id: Optional[int] = None
    planned_count: int
    solved_count: int
    failed_count: int
    solved_percent: float
    quality_status_distribution: Dict[str, int] = Field(default_factory=dict)
    solver_kind_distribution: Dict[str, int] = Field(default_factory=dict)
    solver_source_distribution: Dict[str, int] = Field(default_factory=dict)
    ev_source_distribution: Dict[str, int] = Field(default_factory=dict)
    duplicate_spot_count: int = 0
    recommendation: str


class KnowledgeBaseInventoryResponse(BaseModel):
    builds: List[KnowledgeBaseInventoryBuild]
    solution_counts: Dict[str, int] = Field(default_factory=dict)
    build_status_counts: Dict[str, int] = Field(default_factory=dict)
    primary_build_id: Optional[str] = None
    primary_candidate_ids: List[str] = Field(default_factory=list)
    previous_primary_build_ids: List[str] = Field(default_factory=list)
    active_build_ids: List[str] = Field(default_factory=list)
    archived_build_ids: List[str] = Field(default_factory=list)
    recommended_archive_build_ids: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class KnowledgeBaseBuildArchiveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    force: bool = False


class KnowledgeBaseBuildActivateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    deactivate_previous: bool = True
    archive_previous: bool = False
    force_cross_branch_activation: bool = False


class KnowledgeBaseActivationDecisionResponse(BaseModel):
    build_id: str
    current_primary_build_id: Optional[str] = None
    decision: Literal["activate_as_primary", "keep_as_active_branch", "pause_and_debug", "not_ready"]
    can_activate: bool = False
    should_replace_primary: bool = False
    reason: str
    compare_to_primary: Optional[KnowledgeBaseBuildCompareResponse] = None
    warnings: List[str] = Field(default_factory=list)


class KnowledgeBaseReadinessResponse(BaseModel):
    build_id: str
    status: str
    usage_status: str
    recommendation: Literal["continue", "pause_and_debug", "archive_candidate", "ready_for_activation"]
    next_action: str
    can_continue: bool = False
    can_activate: bool = False
    blocking_reasons: List[str] = Field(default_factory=list)
    planned_count: int
    solved_count: int
    failed_count: int
    queued_count: int = 0
    running_count: int = 0
    skipped_count: int = 0
    remaining_count: int = 0
    completed_count: int = 0
    solved_percent: float = 0.0
    validated_count: int = 0
    ev_backed_count: int = 0
    unknown_count: int = 0
    warning_count: int = 0
    failed_item_count: int = 0
    quality_status_distribution: Dict[str, int] = Field(default_factory=dict)
    ev_source_distribution: Dict[str, int] = Field(default_factory=dict)
    estimated_seconds_remaining: Optional[float] = None
    message: str
    warnings: List[str] = Field(default_factory=list)


class KnowledgeBaseBranchCandidateBuildStatusResponse(BaseModel):
    candidate: KnowledgeBaseBranchCandidateRead
    build: Optional[KnowledgeBaseBuildSummary] = None
    readiness: Optional[KnowledgeBaseReadinessResponse] = None
    activation_decision: Optional[KnowledgeBaseActivationDecisionResponse] = None
    events: List[KnowledgeBaseEventRead] = Field(default_factory=list)
    next_action: Literal[
        "promote_first",
        "run_smoke",
        "run_next_chunk",
        "inspect_failures",
        "check_readiness",
        "request_activation_decision",
        "ready_for_activation",
        "done",
    ]
    message: str


class KnowledgeBaseBuildRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_items: int = Field(default=5, ge=1, le=200)
    retry_failed: bool = False
    stop_on_error: bool = False
