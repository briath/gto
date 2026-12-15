from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from app.core.normalization import normalize_situation
from app.core.spot_library import build_spot_payload
from app.models.schemas import ActionType, PokerSituation, SolverSettings, Street


MVP_SCOPE_ID = "mvp_btn_bb_srp_flop_30_40bb_v1"
MVP_TITLE = "BTN vs BB SRP flop 30/40bb chipEV MVP"
MVP_ACCEPTED_STACK_BUCKETS = [30, 40]
MVP_MIN_EFFECTIVE_STACK_BB = 25.0
MVP_MAX_EFFECTIVE_STACK_BB = 45.0

MVP_QUALITY_RULES: Dict[str, Any] = {
    "answer_source": "library",
    "solver_kind": "real solver only",
    "quality_status": "validated",
    "ev_source": "texas_solver_action_evs",
    "street": "flop",
    "position_family": "btn_vs_bb",
    "pot_type": "srp",
    "stack_buckets": MVP_ACCEPTED_STACK_BUCKETS,
    "exact_spot_required": True,
    "mock_fallback_is_exact": False,
    "similar_library_is_exact": False,
}

MVP_KNOWN_GAPS = [
    "Нет полного покрытия всех флопов и всех hero-комбинаций.",
    "Префлоп, turn, river, ICM, PKO, bubble, ITM и final table не входят в MVP.",
    "Realtime capture/OCR может подать неполные данные; MVP проверяет только уже собранную PokerSituation.",
    "Похожие решения и mock fallback годятся для обучения/отладки, но не считаются точным GTO-ответом.",
]


@dataclass(frozen=True)
class MvpScopeEvaluation:
    scope_id: str
    title: str
    in_scope: bool
    exact_gto_allowed: bool
    reasons: List[str]
    blocking_reasons: List[str]
    recommended_next_step: str
    derived: Dict[str, Any]


def evaluate_mvp_situation(
    situation: PokerSituation,
    settings: Optional[SolverSettings] = None,
) -> MvpScopeEvaluation:
    normalized = normalize_situation(situation, settings)
    spot_payload = build_spot_payload(situation)
    derived = _derived_context(situation, normalized, spot_payload)

    reasons: List[str] = []
    blockers: List[str] = []

    if situation.street == Street.FLOP and len(situation.board_cards) == 3:
        reasons.append("Street is flop with exactly 3 board cards.")
    else:
        blockers.append("MVP supports only flop spots with exactly 3 board cards.")

    if normalized.active_player_count == 2:
        reasons.append("Spot is heads-up.")
    else:
        blockers.append("MVP supports heads-up spots only.")

    if derived["position_family"] == "btn_vs_bb":
        reasons.append("Position family is BTN vs BB.")
    else:
        blockers.append(f"MVP supports BTN vs BB only, got {derived['position_family']}.")

    if derived["hero_position"] == "BTN" and derived["acting_position"] == "BTN":
        reasons.append("Hero/acting player is BTN.")
    else:
        blockers.append("MVP expects BTN to be the acting hero.")

    if derived["pot_type"] == "srp":
        reasons.append("Pot type is single-raised-pot shaped.")
    else:
        blockers.append(f"MVP expects SRP pot type, got {derived['pot_type']}.")

    if _is_check_to_btn(situation):
        reasons.append("Current flop line is check-to-BTN.")
    else:
        blockers.append("MVP expects the BB to check to BTN on the flop with no current bet.")

    stack_bb = float(derived["effective_stack_bb"])
    if MVP_MIN_EFFECTIVE_STACK_BB <= stack_bb <= MVP_MAX_EFFECTIVE_STACK_BB:
        reasons.append(f"Effective stack {stack_bb:g}bb maps into 30/40bb MVP buckets.")
    else:
        blockers.append(
            f"MVP supports effective stacks from {MVP_MIN_EFFECTIVE_STACK_BB:g}bb "
            f"to {MVP_MAX_EFFECTIVE_STACK_BB:g}bb, got {stack_bb:g}bb."
        )

    in_scope = not blockers
    return MvpScopeEvaluation(
        scope_id=MVP_SCOPE_ID,
        title=MVP_TITLE,
        in_scope=in_scope,
        exact_gto_allowed=in_scope,
        reasons=reasons,
        blocking_reasons=blockers,
        recommended_next_step=_next_step(in_scope),
        derived=derived,
    )


def is_mvp_situation(situation: PokerSituation, settings: Optional[SolverSettings] = None) -> bool:
    return evaluate_mvp_situation(situation, settings).in_scope


def mvp_scope_reasons(situation: PokerSituation, settings: Optional[SolverSettings] = None) -> List[str]:
    evaluation = evaluate_mvp_situation(situation, settings)
    return evaluation.reasons + evaluation.blocking_reasons


def _derived_context(situation: PokerSituation, normalized, spot_payload: Dict[str, Any]) -> Dict[str, Any]:
    effective_stack_bb = float(normalized.effective_stack_bucket)
    return {
        "game": spot_payload["game"],
        "format": spot_payload["format"],
        "street": normalized.street,
        "position_family": spot_payload["position_family"],
        "hero_position": normalized.hero_position,
        "acting_position": normalized.acting_position,
        "button_position": normalized.button_position,
        "active_player_count": normalized.active_player_count,
        "effective_stack_bb": effective_stack_bb,
        "stack_bucket": _mvp_stack_bucket(effective_stack_bb),
        "pot_type": spot_payload["pot_type"],
        "action_line": spot_payload["action_line"],
        "current_bet_bb": normalized.current_bet_bucket,
        "board_cards": situation.board_cards,
        "hero_cards": situation.hero_cards,
    }


def _mvp_stack_bucket(effective_stack_bb: float) -> Optional[int]:
    if effective_stack_bb < MVP_MIN_EFFECTIVE_STACK_BB or effective_stack_bb > MVP_MAX_EFFECTIVE_STACK_BB:
        return None
    return 30 if effective_stack_bb < 35 else 40


def _is_check_to_btn(situation: PokerSituation) -> bool:
    if situation.current_bet != 0:
        return False
    active_by_position = {
        (player.position or "").upper(): player
        for player in situation.players
        if player.is_active
    }
    bb = active_by_position.get("BB")
    if bb is None:
        return False
    flop_actions = [item for item in situation.action_history if item.street == Street.FLOP]
    if not flop_actions:
        return False
    last_action = flop_actions[-1]
    return last_action.player_seat == bb.seat and last_action.action_type == ActionType.CHECK


def _next_step(in_scope: bool) -> str:
    if in_scope:
        return "Use /decision/advice and trust exact library answers only when source=library and quality is EV-backed/validated."
    return "Create or select another MVP branch before treating this spot as exact GTO."
