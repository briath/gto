from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from typing import Any, List

from app.core.state import (
    calculate_amount_to_call,
    calculate_effective_stack,
    get_derived_metrics,
    get_legal_actions,
)
from app.models.schemas import (
    ActionEvaluation,
    DecisionAnalysis,
    LegalAction,
    LegalActionType,
    PokerSituation,
    SolverSettings,
    Verdict,
)
from app.solvers.models import SolverBetTree, SolverCapability, SolverInput, SolverPlayer


class SolverExecutionError(RuntimeError):
    pass


class ExternalSolverAdapter:
    name = "fake_external_solver"

    def __init__(self, command: List[str] = None, timeout_seconds: int = None) -> None:
        self.command = command or _default_solver_command()
        self.timeout_seconds = timeout_seconds or int(os.getenv("SOLVER_TIMEOUT_SECONDS", "30"))

    def explain_capability(self, situation: PokerSituation) -> SolverCapability:
        active_players = [player for player in situation.players if player.is_active]
        supported_scope = {
            "heads_up_only": True,
            "flop_only": False,
            "turn_experimental": True,
            "river_experimental": True,
            "chip_ev_only": True,
            "multiway": False,
            "icm": False,
        }
        if len(active_players) != 2:
            return SolverCapability(
                can_solve=False,
                reason="Solver MVP поддерживает только heads-up споты.",
                solver_name=self.name,
                supported_scope=supported_scope,
            )
        if situation.street.value == "preflop":
            return SolverCapability(
                can_solve=False,
                reason="Solver MVP пока поддерживает только флоп.",
                solver_name=self.name,
                supported_scope=supported_scope,
            )
        expected_board_cards = {"flop": 3, "turn": 4, "river": 5}[situation.street.value]
        if len(situation.board_cards) != expected_board_cards:
            return SolverCapability(
                can_solve=False,
                reason="Для флоп-расчета нужны ровно 3 карты на столе.",
                solver_name=self.name,
                supported_scope=supported_scope,
            )
        if len(situation.hero_cards) != 2:
            return SolverCapability(
                can_solve=False,
                reason="У героя должно быть ровно 2 карты.",
                solver_name=self.name,
                supported_scope=supported_scope,
            )
        if situation.tournament_context:
            return SolverCapability(
                can_solve=False,
                reason="ICM/турнирный контекст пока не поддерживается solver MVP.",
                solver_name=self.name,
                supported_scope=supported_scope,
            )
        return SolverCapability(
            can_solve=True,
            reason=None,
            solver_name=self.name,
            supported_scope=supported_scope,
        )

    def can_solve(self, situation: PokerSituation) -> bool:
        return self.explain_capability(situation).can_solve

    def build_input(self, situation: PokerSituation, settings: SolverSettings = None) -> SolverInput:
        capability = self.explain_capability(situation)
        if not capability.can_solve:
            raise SolverExecutionError(capability.reason or "Solver cannot solve this situation.")
        settings = settings or SolverSettings()
        dump_rounds = max(settings.dump_rounds, _required_dump_rounds(situation.street.value))

        active_players = [player for player in situation.players if player.is_active]
        players = [
            SolverPlayer(
                seat=player.seat,
                position=player.position or f"seat-{player.seat}",
                stack=player.stack,
                role="hero" if player.seat == situation.hero_seat else "villain",
            )
            for player in active_players
        ]
        return SolverInput(
            street=situation.street.value,
            board_cards=situation.board_cards[:3],
            hero_cards=situation.hero_cards,
            pot_size=situation.solver_tree_root_pot_size or situation.pot_size,
            effective_stack=situation.solver_tree_root_effective_stack or calculate_effective_stack(situation),
            current_bet=situation.current_bet,
            amount_to_call=calculate_amount_to_call(situation),
            players=players,
            ranges={
                "ip_range": settings.ip_range,
                "oop_range": settings.oop_range,
            },
            bet_tree=SolverBetTree(
                bet_sizes=settings.bet_sizes,
                raise_sizes=settings.raise_sizes,
                all_in_enabled=settings.all_in_enabled,
                allin_threshold=settings.allin_threshold,
            ),
            accuracy=settings.accuracy,
            max_iteration=settings.max_iteration,
            threads=settings.threads,
            dump_rounds=dump_rounds,
        )

    def run(self, solver_input: SolverInput) -> Any:
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as handle:
            json.dump(solver_input.model_dump(mode="json"), handle, ensure_ascii=False)
            input_path = handle.name

        try:
            process = subprocess.run(
                self.command + [input_path],
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
            )
        except subprocess.TimeoutExpired as exc:
            raise SolverExecutionError("Solver process timed out.") from exc
        finally:
            try:
                os.remove(input_path)
            except OSError:
                pass

        if process.returncode != 0:
            raise SolverExecutionError(process.stderr.strip() or "Solver process failed.")

        try:
            return json.loads(process.stdout)
        except json.JSONDecodeError as exc:
            raise SolverExecutionError("Solver returned invalid JSON.") from exc

    def parse_output(self, raw_output: Any, situation: PokerSituation) -> DecisionAnalysis:
        actions = raw_output.get("actions") if isinstance(raw_output, dict) else None
        if not isinstance(actions, list) or not actions:
            raise SolverExecutionError("Solver output does not contain actions.")

        legal_actions = get_legal_actions(situation)
        evaluations = [
            _raw_action_to_evaluation(raw_action, situation)
            for raw_action in actions
        ]
        evaluations.sort(key=lambda item: item.ev_bb, reverse=True)

        return DecisionAnalysis(
            source="solver",
            recommended_action=evaluations[0],
            legal_actions=legal_actions,
            action_evaluations=evaluations,
            metrics=get_derived_metrics(situation),
            confidence=0.72,
            explanation=(
                "Результат получен от внешнего solver adapter. Сейчас это fake solver "
                "для проверки пайплайна; настоящий solver будет подключен следующим шагом."
            ),
            metadata={
                "solver_name": self.name,
                "solver_kind": "fake",
                "real_solver": False,
            },
        )

    def solve(self, situation: PokerSituation, settings: SolverSettings = None) -> DecisionAnalysis:
        solver_input = self.build_input(situation, settings)
        raw_output = self.run(solver_input)
        return self.parse_output(raw_output, situation)


def _raw_action_to_evaluation(raw_action: Any, situation: PokerSituation) -> ActionEvaluation:
    action_type = _map_action_type(str(raw_action["action"]))
    amount = float(raw_action.get("amount", 0.0))
    ev_bb = float(raw_action["ev_bb"])
    pot_bb = max(situation.pot_size / situation.big_blind, 1.0)
    return ActionEvaluation(
        action_type=action_type,
        amount=amount,
        label=_action_label(action_type, amount, situation),
        ev_bb=round(ev_bb, 4),
        profitability_percent=round((ev_bb / pot_bb) * 100.0, 2),
        frequency_percent=float(raw_action["frequency"]),
        verdict=_verdict(ev_bb),
    )


def _map_action_type(action: str) -> LegalActionType:
    if action in {"fold", "check", "call", "bet", "raise", "all_in"}:
        return LegalActionType(action)
    raise SolverExecutionError(f"Unknown solver action: {action}")


def _action_label(action_type: LegalActionType, amount: float, situation: PokerSituation) -> str:
    if action_type == LegalActionType.FOLD:
        return "Fold"
    if action_type == LegalActionType.CHECK:
        return "Check"
    if action_type == LegalActionType.CALL:
        return f"Call {amount:g}"
    if action_type == LegalActionType.RAISE:
        return f"Raise {amount:g}"
    if action_type == LegalActionType.ALL_IN:
        return f"All-in {amount:g}"
    if action_type == LegalActionType.BET:
        percent = round((amount / max(situation.pot_size, 1.0)) * 100)
        return f"Bet {percent}% pot"
    return action_type.value


def _verdict(ev_bb: float) -> Verdict:
    if ev_bb >= 0.18:
        return Verdict.BEST
    if ev_bb >= 0.05:
        return Verdict.PLUS_EV
    if ev_bb >= -0.05:
        return Verdict.MIXED
    if ev_bb >= -0.35:
        return Verdict.MINUS_EV
    return Verdict.BAD


def _default_solver_command() -> List[str]:
    configured = os.getenv("SOLVER_COMMAND")
    if configured:
        return configured.split()
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    script = os.path.join(root, "solver_bins", "fake_solver.py")
    return [sys.executable, script]


def _required_dump_rounds(street: str) -> int:
    if street == "river":
        return 3
    if street == "turn":
        return 2
    return 1
