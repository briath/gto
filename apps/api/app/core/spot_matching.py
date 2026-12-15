from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from app.core.board_generator import classify_board_texture
from app.core.hand_bucket_generator import classify_hero_hand
from app.core.spot_library import build_spot_payload
from app.models.schemas import PokerSituation, SolverSettings

DEMO_SOLVER_KINDS = {"fake", "fake_external_solver", "mock", "mock_solver"}


@dataclass(frozen=True)
class SpotFeatures:
    street: str
    position_family: str
    stack_depth_bb: float
    pot_bb: float
    board_cards: List[str]
    hero_cards: List[str]
    board_tags: List[str]
    hero_tags: List[str]
    action_line: str
    solver_kind: str
    settings_hash: str


@dataclass(frozen=True)
class SpotMatchResult:
    similarity_score: float
    spot_id: str
    solution_id: str
    config_id: str
    solver_kind: str
    quality_status: Optional[str]
    ev_source: Optional[str]
    is_primary: bool
    reasons: List[str]
    warnings: List[str]


def find_similar_solution(
    target_situation: PokerSituation,
    target_settings_hash: str,
    target_solver_kind: str,
    solutions,
    spots_by_id,
    configs_by_id,
    min_similarity: float = 0.65,
    primary_solution_ids: Optional[set[str]] = None,
) -> Optional[SpotMatchResult]:
    target = _features_for_situation(target_situation, target_solver_kind, target_settings_hash)
    primary_solution_ids = primary_solution_ids or set()
    best: Optional[SpotMatchResult] = None
    for solution in solutions:
        if solution.status != "done":
            continue
        spot = spots_by_id.get(solution.spot_id)
        config = configs_by_id.get(solution.config_id)
        if spot is None or config is None:
            continue
        try:
            candidate_situation = PokerSituation.model_validate_json(spot.situation_json)
        except Exception:
            continue
        candidate = _features_for_situation(candidate_situation, config.solver_kind, config.settings_hash)
        score, reasons, warnings = _score_features(target, candidate)
        if score < min_similarity:
            continue
        result = SpotMatchResult(
            similarity_score=round(score, 4),
            spot_id=solution.spot_id,
            solution_id=solution.solution_id,
            config_id=solution.config_id,
            solver_kind=config.solver_kind,
            quality_status=solution.quality_status,
            ev_source=solution.ev_source,
            is_primary=solution.solution_id in primary_solution_ids,
            reasons=reasons,
            warnings=warnings,
        )
        if best is None or _is_better_match(result, best):
            best = result
    return best


def _is_better_match(candidate: SpotMatchResult, current: SpotMatchResult) -> bool:
    return _match_priority(candidate) < _match_priority(current)


def _match_priority(match: SpotMatchResult) -> tuple:
    return (
        0 if match.is_primary else 1,
        _solver_priority(match.solver_kind),
        _quality_priority(match.quality_status),
        _ev_source_priority(match.ev_source),
        -match.similarity_score,
    )


def _solver_priority(solver_kind: str | None) -> int:
    return 1 if (solver_kind or "").lower() in DEMO_SOLVER_KINDS else 0


def _quality_priority(quality_status: Optional[str]) -> int:
    return {
        "validated": 0,
        "ok": 0,
        "warning": 1,
        None: 2,
        "unknown": 2,
        "unsupported": 3,
        "failed": 4,
    }.get(quality_status, 3)


def _ev_source_priority(ev_source: Optional[str]) -> int:
    if ev_source == "texas_solver_action_evs":
        return 0
    if ev_source and ev_source not in {"not_available", "unknown"}:
        return 1
    if ev_source == "not_available":
        return 2
    return 3


def _features_for_situation(situation: PokerSituation, solver_kind: str, settings_hash: str) -> SpotFeatures:
    payload = build_spot_payload(situation)
    flop_board = situation.board_cards[:3]
    board_tags = _safe_board_tags(flop_board)
    hero_tags = _safe_hero_tags(situation.hero_cards, flop_board)
    return SpotFeatures(
        street=payload["street"],
        position_family=payload["position_family"],
        stack_depth_bb=float(payload["stack_depth_bb"]),
        pot_bb=round(situation.pot_size / situation.big_blind, 2) if situation.big_blind else situation.pot_size,
        board_cards=list(situation.board_cards),
        hero_cards=list(situation.hero_cards),
        board_tags=board_tags,
        hero_tags=hero_tags,
        action_line=payload["action_line"],
        solver_kind=solver_kind,
        settings_hash=settings_hash,
    )


def _score_features(target: SpotFeatures, candidate: SpotFeatures) -> tuple:
    score = 0.0
    max_score = 100.0
    reasons: List[str] = []
    warnings: List[str] = []

    if target.street != candidate.street:
        return 0.0, [], ["different street"]
    score += 25
    reasons.append(f"same street: {target.street}")

    if target.position_family == candidate.position_family:
        score += 20
        reasons.append(f"same position family: {target.position_family}")
    else:
        warnings.append(f"different position family: {target.position_family} vs {candidate.position_family}")

    if target.action_line == candidate.action_line:
        score += 15
        reasons.append("same action line")
    else:
        target_actions = set(target.action_line.split("|"))
        candidate_actions = set(candidate.action_line.split("|"))
        if target_actions and target_actions.intersection(candidate_actions):
            score += 7
            reasons.append("partly compatible action line")
        else:
            warnings.append("different action line")

    board_overlap = _overlap_ratio(target.board_tags, candidate.board_tags)
    if board_overlap > 0:
        score += 15 * board_overlap
        shared = sorted(set(target.board_tags).intersection(candidate.board_tags))
        reasons.append(f"board texture overlap: {', '.join(shared)}")
    else:
        warnings.append("different board texture")

    hero_overlap = _overlap_ratio(target.hero_tags, candidate.hero_tags)
    if hero_overlap > 0:
        score += 10 * hero_overlap
        shared = sorted(set(target.hero_tags).intersection(candidate.hero_tags))
        reasons.append(f"hero bucket overlap: {', '.join(shared)}")
    else:
        warnings.append("different hero bucket")

    stack_distance = abs(target.stack_depth_bb - candidate.stack_depth_bb)
    if stack_distance <= 5:
        score += 10
        reasons.append(f"stack depth close: {target.stack_depth_bb:g}bb vs {candidate.stack_depth_bb:g}bb")
    elif stack_distance <= 15:
        score += 5
        warnings.append(f"stack depth somewhat different: {target.stack_depth_bb:g}bb vs {candidate.stack_depth_bb:g}bb")
    else:
        warnings.append(f"stack depth different: {target.stack_depth_bb:g}bb vs {candidate.stack_depth_bb:g}bb")

    pot_distance = abs(target.pot_bb - candidate.pot_bb)
    if pot_distance <= 2:
        score += 5
        reasons.append(f"pot size close: {target.pot_bb:g}bb vs {candidate.pot_bb:g}bb")
    elif pot_distance <= 6:
        score += 2.5
        warnings.append(f"pot size somewhat different: {target.pot_bb:g}bb vs {candidate.pot_bb:g}bb")
    else:
        warnings.append(f"pot size different: {target.pot_bb:g}bb vs {candidate.pot_bb:g}bb")

    if target.solver_kind == candidate.solver_kind:
        score += 5
        reasons.append(f"same solver kind: {target.solver_kind}")
    else:
        warnings.append(f"different solver kind: {target.solver_kind} vs {candidate.solver_kind}")

    if target.settings_hash == candidate.settings_hash:
        score += 5
        reasons.append("same solver settings hash")
    else:
        warnings.append("different solver settings")

    exact_cards_match = True
    if target.board_cards != candidate.board_cards:
        exact_cards_match = False
        warnings.append("different exact board cards")
    if target.hero_cards != candidate.hero_cards:
        exact_cards_match = False
        warnings.append("different hero cards")
    warnings.append("similar answer is not exact GTO")
    if not exact_cards_match:
        score = min(score, 95.0)
    return score / max_score, reasons, warnings


def _safe_board_tags(board: List[str]) -> List[str]:
    if len(board) != 3:
        return []
    try:
        return classify_board_texture(board)
    except ValueError:
        return []


def _safe_hero_tags(hero_cards: List[str], board: List[str]) -> List[str]:
    if len(board) != 3:
        return []
    try:
        return classify_hero_hand(hero_cards, board)
    except ValueError:
        return []


def _overlap_ratio(left: List[str], right: List[str]) -> float:
    left_set = set(left)
    right_set = set(right)
    if not left_set or not right_set:
        return 0.0
    return len(left_set.intersection(right_set)) / len(left_set.union(right_set))
