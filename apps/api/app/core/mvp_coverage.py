from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from typing import Any, Dict, Iterable, List, Optional, Sequence

from app.core.board_generator import classify_board_texture
from app.core.hand_bucket_generator import classify_hero_hand
from app.core.mvp_scope import MVP_ACCEPTED_STACK_BUCKETS, MVP_SCOPE_ID, evaluate_mvp_situation
from app.core.spot_pack_generator import GeneratedSpot, generate_spot_pack
from app.models.schemas import PokerSituation, SpotPackGenerateRequest


MVP_BOARD_TEXTURES = ["dry", "wet", "paired", "broadway", "low", "monotone"]
MVP_HERO_BUCKETS = ["top_pair", "overpair", "second_pair", "flush_draw", "straight_draw", "overcards", "air"]
MVP_ACTION_LINE = "check_to_ip_single_raised_pot"
MVP_ACTION_TEMPLATE_ID = "flop_probe_check_to_ip"


@dataclass(frozen=True)
class MvpCoverageCell:
    stack_bucket: str
    board_texture: str
    hero_bucket: str
    action_line: str = MVP_ACTION_LINE

    @property
    def key(self) -> str:
        return "|".join([self.stack_bucket, self.board_texture, self.hero_bucket, self.action_line])


@dataclass(frozen=True)
class MvpCoverageRow:
    cell: MvpCoverageCell
    status: str
    spot_count: int
    solution_count: int
    exact_ready_count: int
    priority: int


def target_mvp_cells() -> List[MvpCoverageCell]:
    return [
        MvpCoverageCell(stack_bucket=f"{stack}bb", board_texture=board, hero_bucket=hero)
        for stack in MVP_ACCEPTED_STACK_BUCKETS
        for board in MVP_BOARD_TEXTURES
        for hero in MVP_HERO_BUCKETS
    ]


def build_mvp_coverage(
    spots: Sequence[Any],
    solutions: Sequence[Any],
    configs_by_id: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    target_cells = target_mvp_cells()
    target_by_key = {cell.key: cell for cell in target_cells}
    rows_by_key: Dict[str, Dict[str, Any]] = {
        cell.key: {
            "cell": cell,
            "spot_ids": set(),
            "solution_ids": set(),
            "exact_ready_solution_ids": set(),
        }
        for cell in target_cells
    }
    spot_cells: Dict[str, List[MvpCoverageCell]] = {}
    parse_warnings: List[str] = []

    for spot in spots:
        try:
            situation = PokerSituation.model_validate(json.loads(spot.situation_json))
        except (json.JSONDecodeError, ValueError) as exc:
            parse_warnings.append(f"Could not parse spot {getattr(spot, 'spot_id', 'unknown')}: {exc}")
            continue
        cells = _cells_for_situation(situation)
        spot_cells[spot.spot_id] = cells
        for cell in cells:
            if cell.key in rows_by_key:
                rows_by_key[cell.key]["spot_ids"].add(spot.spot_id)

    for solution in solutions:
        cells = spot_cells.get(solution.spot_id, [])
        exact_ready = _solution_is_exact_ready(solution, configs_by_id or {})
        for cell in cells:
            if cell.key not in target_by_key:
                continue
            rows_by_key[cell.key]["solution_ids"].add(solution.solution_id)
            if exact_ready:
                rows_by_key[cell.key]["exact_ready_solution_ids"].add(solution.solution_id)

    rows = [_row_from_bucket(bucket) for bucket in rows_by_key.values()]
    covered_rows = [row for row in rows if row.spot_count > 0]
    exact_ready_rows = [row for row in rows if row.exact_ready_count > 0]
    missing_rows = [row for row in rows if row.spot_count == 0]
    target_count = len(rows)
    return {
        "scope_id": MVP_SCOPE_ID,
        "total_target_cells": target_count,
        "covered_cells": len(covered_rows),
        "missing_cells": len(missing_rows),
        "exact_ready_cells": len(exact_ready_rows),
        "coverage_percent": round((len(covered_rows) / target_count) * 100.0, 2) if target_count else 0.0,
        "exact_ready_percent": round((len(exact_ready_rows) / target_count) * 100.0, 2) if target_count else 0.0,
        "distributions": _coverage_distributions(rows),
        "top_missing_cells": [
            _cell_with_priority(row)
            for row in sorted(missing_rows, key=lambda item: -item.priority)[:20]
        ],
        "cells": [_row_to_dict(row) for row in rows],
        "warnings": parse_warnings,
    }


def generate_missing_mvp_spots(
    missing_cells: Sequence[Dict[str, Any]],
    *,
    config_id: str,
    max_cells: int,
    boards_per_cell: int,
    hands_per_cell: int,
    name: str,
) -> tuple[SpotPackGenerateRequest, List[GeneratedSpot], List[Dict[str, Any]]]:
    selected = _select_single_stack_cells(missing_cells, max_cells)
    if not selected:
        params = _pack_request(config_id, 30.0, [], [], 1, 1, name)
        return params, [], []

    stack_bb = float(str(selected[0]["stack_bucket"]).replace("bb", ""))
    board_textures = sorted({str(item["board_texture"]) for item in selected})
    hero_buckets = sorted({str(item["hero_bucket"]) for item in selected})
    params = _pack_request(config_id, stack_bb, board_textures, hero_buckets, boards_per_cell, hands_per_cell, name)
    generated = [
        item
        for item in generate_spot_pack(params)
        if _generated_matches_selected_cells(item, stack_bb, selected)
    ]
    return params, generated, selected


def _pack_request(
    config_id: str,
    stack_bb: float,
    board_textures: List[str],
    hero_buckets: List[str],
    boards_per_cell: int,
    hands_per_cell: int,
    name: str,
) -> SpotPackGenerateRequest:
    max_boards = max(1, len(board_textures) * max(1, boards_per_cell))
    return SpotPackGenerateRequest(
        name=name,
        description=f"Generated from {MVP_SCOPE_ID} missing coverage cells.",
        position_family="BTN_vs_BB",
        street="flop",
        config_id=config_id,
        stack_bb=stack_bb,
        pot_bb=6.5,
        board_textures=board_textures or ["dry"],
        hero_buckets=hero_buckets or ["air"],
        max_boards=max_boards,
        hands_per_board=max(1, hands_per_cell),
        max_runouts_per_board=1,
        action_line_template_id=MVP_ACTION_TEMPLATE_ID,
        action_line_tags=["check_to_ip", "single_raised_pot"],
    )


def _cells_for_situation(situation: PokerSituation) -> List[MvpCoverageCell]:
    evaluation = evaluate_mvp_situation(situation)
    if not evaluation.in_scope:
        return []
    stack_bucket = f"{evaluation.derived['stack_bucket']}bb"
    try:
        board_tags = classify_board_texture(situation.board_cards)
        hero_tags = classify_hero_hand(situation.hero_cards, situation.board_cards)
    except ValueError:
        return []
    board_tags = [tag for tag in board_tags if tag in MVP_BOARD_TEXTURES]
    hero_tags = [tag for tag in hero_tags if tag in MVP_HERO_BUCKETS]
    return [
        MvpCoverageCell(stack_bucket=stack_bucket, board_texture=board_tag, hero_bucket=hero_tag)
        for board_tag in board_tags
        for hero_tag in hero_tags
    ]


def _solution_is_exact_ready(solution: Any, configs_by_id: Dict[str, Any]) -> bool:
    config = configs_by_id.get(solution.config_id)
    solver_kind = (getattr(config, "solver_kind", "") or "").lower()
    is_real = solver_kind not in {"", "fake", "fake_external_solver", "mock", "mock_solver"}
    return (
        solution.status == "done"
        and solution.quality_status == "validated"
        and solution.ev_source == "texas_solver_action_evs"
        and is_real
    )


def _row_from_bucket(bucket: Dict[str, Any]) -> MvpCoverageRow:
    spot_count = len(bucket["spot_ids"])
    solution_count = len(bucket["solution_ids"])
    exact_ready_count = len(bucket["exact_ready_solution_ids"])
    status = "missing"
    if exact_ready_count:
        status = "exact_ready"
    elif solution_count:
        status = "has_solution"
    elif spot_count:
        status = "has_spot"
    return MvpCoverageRow(
        cell=bucket["cell"],
        status=status,
        spot_count=spot_count,
        solution_count=solution_count,
        exact_ready_count=exact_ready_count,
        priority=_cell_priority(bucket["cell"]),
    )


def _row_to_dict(row: MvpCoverageRow) -> Dict[str, Any]:
    return {
        **asdict(row.cell),
        "status": row.status,
        "spot_count": row.spot_count,
        "solution_count": row.solution_count,
        "exact_ready_count": row.exact_ready_count,
        "priority": row.priority,
    }


def _cell_with_priority(row: MvpCoverageRow) -> Dict[str, Any]:
    payload = asdict(row.cell)
    payload["priority"] = row.priority
    return payload


def _coverage_distributions(rows: Iterable[MvpCoverageRow]) -> Dict[str, Dict[str, int]]:
    result = {
        "stack_bucket": {},
        "board_texture": {},
        "hero_bucket": {},
        "status": {},
    }
    for row in rows:
        if row.spot_count <= 0:
            continue
        _inc(result["stack_bucket"], row.cell.stack_bucket)
        _inc(result["board_texture"], row.cell.board_texture)
        _inc(result["hero_bucket"], row.cell.hero_bucket)
        _inc(result["status"], row.status)
    return result


def _select_single_stack_cells(missing_cells: Sequence[Dict[str, Any]], max_cells: int) -> List[Dict[str, Any]]:
    sorted_cells = sorted(missing_cells, key=lambda item: (-int(item.get("priority", 0)), str(item.get("stack_bucket", ""))))
    first_stack = None
    selected: List[Dict[str, Any]] = []
    for cell in sorted_cells:
        stack = str(cell.get("stack_bucket", ""))
        if first_stack is None:
            first_stack = stack
        if stack != first_stack:
            continue
        selected.append(cell)
        if len(selected) >= max_cells:
            break
    return selected


def _generated_matches_selected_cells(item: GeneratedSpot, stack_bb: float, selected: Sequence[Dict[str, Any]]) -> bool:
    generated_cells = {
        MvpCoverageCell(f"{int(stack_bb)}bb", board_tag, hero_tag).key
        for board_tag in item.board_tags
        for hero_tag in item.hero_tags
        if board_tag in MVP_BOARD_TEXTURES and hero_tag in MVP_HERO_BUCKETS
    }
    selected_keys = {
        MvpCoverageCell(str(cell["stack_bucket"]), str(cell["board_texture"]), str(cell["hero_bucket"])).key
        for cell in selected
    }
    return bool(generated_cells.intersection(selected_keys))


def _cell_priority(cell: MvpCoverageCell) -> int:
    score = 50
    if cell.hero_bucket in {"top_pair", "flush_draw", "straight_draw"}:
        score += 20
    if cell.board_texture in {"wet", "paired", "broadway"}:
        score += 15
    if cell.stack_bucket == "40bb":
        score += 5
    return score


def _inc(target: Dict[str, int], key: str) -> None:
    target[key] = target.get(key, 0) + 1
