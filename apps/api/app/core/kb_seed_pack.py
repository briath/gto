from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.solver_quality import attach_quality_metadata
from app.core.batch_runner import run_batch_solve
from app.core.board_generator import classify_board_texture, generate_flop_boards
from app.core.hand_bucket_generator import generate_hero_hands_for_board
from app.core.spot_pack_generator import GeneratedSpot
from app.db.repositories import (
    create_batch_solve_job,
    create_knowledge_base_build,
    create_or_get_solver_config_version,
    create_or_get_spot_pack,
    create_or_get_spot_definition,
    create_or_update_solution_record,
    get_batch_solve_job,
    get_knowledge_base_build,
    get_solver_config_version,
    get_solution_record,
    get_spot_definition,
    list_knowledge_base_builds,
    list_spot_pack_items,
)
from app.db.models import SolutionRecord, SpotPackItem
from app.models.schemas import ActionHistoryItem, ActionType, BatchSolveRunRequest, Player, PokerSituation, SolverSettings, SpotPackGenerateRequest, Street
from app.solvers.external_solver import ExternalSolverAdapter
from app.core.spot_library import build_solution_id, is_real_solver_kind
from app.solvers.registry import get_solver_runtime_status
from app.core.spot_library import build_spot_id


@dataclass
class SeedSpot:
    index: int
    situation: PokerSituation
    tags: Dict[str, Any]


@dataclass
class SeedRunResult:
    mode: str
    scope_id: str
    generated_count: int = 0
    created_spots_count: int = 0
    created_solutions_count: int = 0
    solved_count: int = 0
    skipped_existing_count: int = 0
    failed_count: int = 0
    build_id: Optional[str] = None
    pack_id: Optional[str] = None
    batch_id: Optional[int] = None
    config_id: Optional[str] = None
    solver_kind: Optional[str] = None
    queued_count: int = 0
    skipped_count: int = 0
    done_count: int = 0
    metadata: Optional[Dict[str, Any]] = None
    spot_ids: List[str] = None
    solution_ids: List[str] = None
    errors: List[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "mode": self.mode,
            "scope_id": self.scope_id,
            "generated_count": self.generated_count,
            "created_spots_count": self.created_spots_count,
            "created_solutions_count": self.created_solutions_count,
            "solved_count": self.solved_count,
            "skipped_existing_count": self.skipped_existing_count,
            "failed_count": self.failed_count,
            "build_id": self.build_id,
            "pack_id": self.pack_id,
            "batch_id": self.batch_id,
            "config_id": self.config_id,
            "solver_kind": self.solver_kind,
            "queued_count": self.queued_count,
            "skipped_count": self.skipped_count,
            "done_count": self.done_count,
            "metadata": self.metadata or {},
            "spot_ids": self.spot_ids or [],
            "solution_ids": self.solution_ids or [],
            "errors": self.errors or [],
        }


def load_seed_config(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as handle:
        config = json.load(handle)
    required = ["scope_id", "name", "street", "stack_depths_bb", "pot_bb"]
    missing = [key for key in required if key not in config]
    if missing:
        raise ValueError(f"Seed config missing fields: {', '.join(missing)}")
    has_static_cards = bool(config.get("board_sets")) and bool(config.get("hero_hands"))
    has_generated_cards = bool(config.get("generated_board_textures")) and bool(config.get("hero_buckets"))
    if not has_static_cards and not has_generated_cards:
        raise ValueError("Seed config must define board_sets + hero_hands or generated_board_textures + hero_buckets")
    return config


def generate_seed_situations(config: Dict[str, Any], limit: Optional[int] = None) -> List[SeedSpot]:
    spots: List[SeedSpot] = []
    index = 0
    if config.get("generated_board_textures") and config.get("hero_buckets"):
        boards = _generate_seed_boards(config)
        allowed_range = _seed_allowed_hero_range(config)
        for stack_depth in config["stack_depths_bb"]:
            for board in boards:
                hero_hands = generate_hero_hands_for_board(
                    list(board),
                    config["hero_buckets"],
                    int(config.get("hands_per_board", 4)),
                    allowed_range=allowed_range,
                )
                for hero_hand, hero_tags in hero_hands:
                    index += 1
                    spots.append(
                        SeedSpot(
                            index=index,
                            situation=build_seed_situation(config, float(stack_depth), list(board), list(hero_hand)),
                            tags={
                                "scope_id": config["scope_id"],
                                "seed_name": config["name"],
                                "position_family": config.get("position_family", "BTN_vs_BB"),
                                "street": config.get("street", "flop"),
                                "stack_depth_bb": float(stack_depth),
                                "hero_tags": hero_tags,
                            },
                        )
                    )
                    if limit and len(spots) >= limit:
                        return spots
        return spots

    for stack_depth in config["stack_depths_bb"]:
        for board in config["board_sets"]:
            for hero_hand in config["hero_hands"]:
                if set(board).intersection(hero_hand):
                    continue
                index += 1
                spots.append(
                    SeedSpot(
                        index=index,
                        situation=build_seed_situation(config, float(stack_depth), list(board), list(hero_hand)),
                        tags={
                            "scope_id": config["scope_id"],
                            "seed_name": config["name"],
                            "position_family": config.get("position_family", "BTN_vs_BB"),
                            "street": config.get("street", "flop"),
                            "stack_depth_bb": float(stack_depth),
                        },
                    )
                )
                if limit and len(spots) >= limit:
                    return spots
    return spots


def estimate_seed_situation_count(config: Dict[str, Any]) -> int:
    stack_count = len(config["stack_depths_bb"])
    if config.get("generated_board_textures") and config.get("hero_buckets"):
        return stack_count * int(config.get("max_boards", 50)) * int(config.get("hands_per_board", 4))
    return sum(
        1
        for _stack_depth in config["stack_depths_bb"]
        for board in config["board_sets"]
        for hero_hand in config["hero_hands"]
        if not set(board).intersection(hero_hand)
    )


def _generate_seed_boards(config: Dict[str, Any]) -> List[List[str]]:
    max_boards = int(config.get("max_boards", 50))
    offset = int(config.get("board_selection_offset", 0))
    candidates = generate_flop_boards(config["generated_board_textures"], int(config.get("board_candidate_limit", 1755)))
    exclude = set(config.get("exclude_board_textures", []))
    if exclude:
        candidates = [board for board in candidates if not exclude.intersection(classify_board_texture(board))]
    if config.get("board_selection") == "even" and len(candidates) > max_boards:
        step = max(1, len(candidates) // max_boards)
        return candidates[offset::step][:max_boards]
    return candidates[offset : offset + max_boards]


def _seed_allowed_hero_range(config: Dict[str, Any]) -> Optional[str]:
    source = config.get("allowed_hero_range_source") or config.get("allowed_ip_range_source")
    if source == "default_solver_ip":
        return SolverSettings().ip_range
    if source == "default_solver_oop":
        return SolverSettings().oop_range
    return config.get("allowed_hero_range") or config.get("allowed_ip_range")


def build_seed_situation(config: Dict[str, Any], stack_depth_bb: float, board: List[str], hero_hand: List[str]) -> PokerSituation:
    root_pot_bb = float(config.get("pot_bb", 5.5))
    open_bb = float(config.get("preflop_open_bb", 2.5))
    call_bb = float(config.get("bb_call_bb", open_bb))
    hero_stack_offset = float(config.get("hero_stack_offset_bb", 0.0))
    hero_position = str(config.get("hero_position", "BTN")).upper()
    flop_oop_action = str(config.get("flop_oop_action", "check")).lower()
    flop_ip_action = str(config.get("flop_ip_action", "none")).lower()
    flop_oop_amount = 0.0
    flop_ip_amount = 0.0
    if flop_oop_action == "bet":
        fraction = float(config.get("flop_oop_bet_fraction", 0.33))
        if fraction <= 0:
            raise ValueError("flop_oop_bet_fraction must be positive")
        flop_oop_amount = round(root_pot_bb * fraction, 4)
    elif flop_oop_action != "check":
        raise ValueError("flop_oop_action must be check or bet")
    if flop_ip_action == "bet":
        if flop_oop_action != "check":
            raise ValueError("flop_ip_action bet requires flop_oop_action check")
        fraction = float(config.get("flop_ip_bet_fraction", 0.33))
        if fraction <= 0:
            raise ValueError("flop_ip_bet_fraction must be positive")
        flop_ip_amount = round(root_pot_bb * fraction, 4)
    elif flop_ip_action != "none":
        raise ValueError("flop_ip_action must be none or bet")
    if hero_position not in {"BTN", "BB"}:
        raise ValueError("hero_position must be BTN or BB")
    if hero_position == "BB" and not flop_ip_amount:
        raise ValueError("hero_position BB requires a flop_ip_action bet decision branch")
    if hero_position == "BTN" and flop_ip_amount:
        raise ValueError("hero_position BTN cannot answer after its own flop_ip_action")

    current_pot_bb = round(root_pot_bb + flop_oop_amount + flop_ip_amount, 4)
    bb_stack = round(stack_depth_bb - flop_oop_amount, 4)
    btn_stack = round(stack_depth_bb + hero_stack_offset - flop_ip_amount, 4)
    if bb_stack <= 0:
        raise ValueError("flop_oop_bet_fraction leaves the BB player without a positive stack")
    if btn_stack <= 0:
        raise ValueError("flop_ip_bet_fraction leaves the BTN player without a positive stack")
    hero_seat = 2 if hero_position == "BB" else 3
    flop_history = [
        ActionHistoryItem(
            player_seat=2,
            street=Street.FLOP,
            action_type=ActionType.BET if flop_oop_amount else ActionType.CHECK,
            amount=flop_oop_amount,
        )
    ]
    if flop_ip_amount:
        flop_history.append(ActionHistoryItem(player_seat=3, street=Street.FLOP, action_type=ActionType.BET, amount=flop_ip_amount))
    return PokerSituation(
        hero_cards=hero_hand,
        board_cards=board,
        players=[
            Player(seat=2, position="BB", stack=bb_stack, is_active=True, name="Hero" if hero_seat == 2 else None),
            Player(seat=3, position="BTN", stack=btn_stack, is_active=True, name="Hero" if hero_seat == 3 else None),
        ],
        hero_seat=hero_seat,
        acting_seat=hero_seat,
        button_seat=3,
        small_blind=0.5,
        big_blind=1.0,
        ante=0.0,
        pot_size=current_pot_bb,
        current_bet=flop_oop_amount or flop_ip_amount,
        solver_tree_root_pot_size=root_pot_bb if flop_oop_amount or flop_ip_amount else None,
        solver_tree_root_effective_stack=stack_depth_bb if flop_oop_amount or flop_ip_amount else None,
        street=Street.FLOP,
        action_history=[
            ActionHistoryItem(player_seat=3, street=Street.PREFLOP, action_type=ActionType.BET, amount=open_bb),
            ActionHistoryItem(player_seat=2, street=Street.PREFLOP, action_type=ActionType.CALL, amount=call_bb),
            *flop_history,
        ],
        tournament_context=None,
    )


def run_seed_pack(
    db: Session,
    config: Dict[str, Any],
    *,
    mode: str = "preview",
    limit: Optional[int] = None,
    overwrite: bool = False,
    run_items: int = 0,
    force_new_build: bool = False,
    config_id: Optional[str] = None,
    solver_kind: Optional[str] = None,
    solver_version: Optional[str] = None,
    strict_real: bool = False,
    retry_failed: bool = False,
) -> SeedRunResult:
    mode = mode.lower()
    if mode not in {"preview", "inventory", "save", "solve", "build", "run-build", "all"}:
        raise ValueError("mode must be one of preview, inventory, save, solve, build, run-build, all")
    spots = generate_seed_situations(config, limit=limit)
    result = SeedRunResult(mode=mode, scope_id=config["scope_id"], generated_count=len(spots), spot_ids=[], solution_ids=[], errors=[])
    if mode == "preview":
        result.spot_ids = [build_spot_id(spot.situation) for spot in spots[: min(len(spots), 5)]]
        return result
    if mode == "inventory":
        return build_seed_inventory(db, config, generated_count=len(spots))

    effective_config = dict(config)
    if solver_kind:
        effective_config["solver_kind"] = solver_kind
    if solver_version:
        effective_config["solver_version"] = solver_version

    solver_config, settings = _resolve_seed_solver_config(
        db,
        effective_config,
        config_id=config_id,
        solver_kind=solver_kind,
        solver_version=solver_version,
    )
    result.config_id = solver_config.config_id
    result.solver_kind = solver_config.solver_kind
    adapter = ExternalSolverAdapter()

    if mode in {"build", "run-build"}:
        return create_seed_build(
            db,
            effective_config,
            spots,
            solver_config.config_id,
            mode=mode,
            run_items=run_items,
            force_new_build=force_new_build,
            solver_kind=solver_config.solver_kind,
            strict_real=strict_real,
            retry_failed=retry_failed,
        )

    if mode in {"solve", "all"} and is_real_solver_kind(solver_config.solver_kind):
        raise ValueError("Direct seed solve cannot use a real solver config. Use mode=run-build for real solver execution.")

    for seed_spot in spots:
        try:
            spot_id = build_spot_id(seed_spot.situation)
            spot_existed = get_spot_definition(db, spot_id) is not None
            spot = create_or_get_spot_definition(db, seed_spot.situation)
            if not spot_existed:
                result.created_spots_count += 1
            result.spot_ids.append(spot.spot_id)
            solution_id = build_solution_id(spot.spot_id, solver_config.config_id)
            existing = get_solution_record(db, solution_id)
            if existing is not None and existing.status == "done" and not overwrite:
                result.skipped_existing_count += 1
                result.solution_ids.append(existing.solution_id)
                continue
            if mode in {"solve", "all"}:
                analysis = attach_quality_metadata(adapter.solve(seed_spot.situation, settings), seed_spot.situation)
                metadata = dict(analysis.metadata or {})
                metadata.update(
                    {
                        "seed_scope_id": config["scope_id"],
                        "seed_name": config["name"],
                        "seed_index": seed_spot.index,
                        "solver_kind": solver_config.solver_kind,
                        "ev_source": "demo",
                    }
                )
                analysis = analysis.model_copy(update={"metadata": metadata})
                solution = create_or_update_solution_record(db, spot.spot_id, solver_config.config_id, analysis, status="done")
                result.created_solutions_count += 1 if existing is None else 0
                result.solved_count += 1
                result.solution_ids.append(solution.solution_id)
            else:
                result.skipped_existing_count += 1 if existing is not None else 0
        except Exception as exc:
            result.failed_count += 1
            result.errors.append(f"{seed_spot.index}: {exc}")
    return result


def build_seed_inventory(db: Session, config: Dict[str, Any], generated_count: Optional[int] = None) -> SeedRunResult:
    result = SeedRunResult(mode="inventory", scope_id=config["scope_id"], generated_count=generated_count or estimate_seed_situation_count(config), spot_ids=[], solution_ids=[], errors=[])
    builds = []
    for build in list_knowledge_base_builds(db):
        if build.is_archived:
            continue
        try:
            coverage = json.loads(build.coverage_json or "{}")
        except json.JSONDecodeError:
            coverage = {}
        if coverage.get("seed_scope_id") != config["scope_id"] and build.scope_id != config["scope_id"]:
            continue
        batch = get_batch_solve_job(db, build.batch_id) if build.batch_id is not None else None
        solver_config = get_solver_config_version(db, build.config_id)
        solution_rows = (
            db.execute(
                select(SolutionRecord.spot_id, SolutionRecord.status, SolutionRecord.quality_status, SolutionRecord.ev_source)
                .join(SpotPackItem, SpotPackItem.spot_id == SolutionRecord.spot_id)
                .where(SpotPackItem.pack_id == build.pack_id, SolutionRecord.config_id == build.config_id)
            ).all()
            if build.pack_id
            else []
        )
        validated_count = 0
        ev_backed_count = 0
        real_count = 0
        demo_count = 0
        failed_solution_count = 0
        sample_failed_spot_ids: List[str] = []
        for spot_id, status, quality_status, ev_source in solution_rows:
            if status == "failed":
                failed_solution_count += 1
                sample_failed_spot_ids.append(spot_id)
            if status != "done":
                continue
            if quality_status == "validated":
                validated_count += 1
            if ev_source == "texas_solver_action_evs":
                ev_backed_count += 1
            if solver_config and is_real_solver_kind(solver_config.solver_kind):
                real_count += 1
            if ev_source == "demo" or (solver_config and not is_real_solver_kind(solver_config.solver_kind)):
                demo_count += 1
        builds.append(
            {
                "build_id": build.build_id,
                "pack_id": build.pack_id,
                "batch_id": build.batch_id,
                "config_id": build.config_id,
                "solver_kind": solver_config.solver_kind if solver_config else None,
                "planned_count": build.planned_count,
                "queued_count": batch.queued_count if batch else 0,
                "done_count": batch.done_count if batch else 0,
                "failed_count": batch.failed_count if batch else 0,
                "skipped_count": batch.skipped_count if batch else 0,
                "validated_count": validated_count,
                "ev_backed_count": ev_backed_count,
                "real_count": real_count,
                "demo_count": demo_count,
                "failed_solution_count": failed_solution_count,
                "last_error": batch.last_error if batch else None,
                "sample_failed_spot_ids": sample_failed_spot_ids[:5],
            }
        )
    result.errors = []
    result.spot_ids = []
    result.solution_ids = []
    result.build_id = builds[0]["build_id"] if builds else None
    result.pack_id = builds[0]["pack_id"] if builds else None
    result.batch_id = builds[0]["batch_id"] if builds else None
    result.config_id = builds[0]["config_id"] if builds else None
    result.solver_kind = builds[0]["solver_kind"] if builds else None
    result.queued_count = sum(int(item["queued_count"]) for item in builds)
    result.done_count = sum(int(item["done_count"]) for item in builds)
    result.failed_count = sum(int(item["failed_count"]) for item in builds)
    result.skipped_count = sum(int(item["skipped_count"]) for item in builds)
    result.created_spots_count = sum(int(item["planned_count"]) for item in builds)
    result.created_solutions_count = sum(int(item["validated_count"]) for item in builds)
    result.solved_count = sum(int(item["ev_backed_count"]) for item in builds)
    result.skipped_existing_count = sum(int(item["real_count"]) for item in builds)
    result.metadata = {"builds": builds}
    return result


def _resolve_seed_solver_config(
    db: Session,
    config: Dict[str, Any],
    *,
    config_id: Optional[str] = None,
    solver_kind: Optional[str] = None,
    solver_version: Optional[str] = None,
):
    if config_id:
        existing = get_solver_config_version(db, config_id)
        if existing is None:
            raise ValueError(f"Solver config not found: {config_id}")
        return existing, SolverSettings.model_validate_json(existing.settings_json)

    settings = SolverSettings()
    selected_solver_kind = str(solver_kind or config.get("solver_kind") or "fake_external_solver")
    selected_solver_version = solver_version if solver_version is not None else config.get("solver_version")
    solver_config = create_or_get_solver_config_version(
        db,
        settings,
        str(config.get("config_name") or config["name"]),
        selected_solver_kind,
        selected_solver_version,
    )
    return solver_config, settings


def create_seed_build(
    db: Session,
    config: Dict[str, Any],
    seed_spots: List[SeedSpot],
    config_id: str,
    *,
    mode: str = "build",
    run_items: int = 0,
    force_new_build: bool = False,
    solver_kind: Optional[str] = None,
    strict_real: bool = False,
    retry_failed: bool = False,
) -> SeedRunResult:
    result = SeedRunResult(mode=mode, scope_id=config["scope_id"], generated_count=len(seed_spots), spot_ids=[], solution_ids=[], errors=[])
    result.config_id = config_id
    result.solver_kind = solver_kind or str(config.get("solver_kind") or "")
    if not seed_spots:
        return result

    build_id = build_seed_build_id(config, config_id, len(seed_spots))
    if force_new_build:
        build_id = f"{build_id}_{uuid.uuid4().hex[:6]}"
    existing_build = get_knowledge_base_build(db, build_id)
    if existing_build is not None and not force_new_build:
        batch = get_batch_solve_job(db, existing_build.batch_id) if existing_build.batch_id is not None else None
        result.build_id = existing_build.build_id
        result.pack_id = existing_build.pack_id
        result.batch_id = existing_build.batch_id
        result.queued_count = batch.queued_count if batch is not None else 0
        result.skipped_count = batch.skipped_count if batch is not None else 0
        result.done_count = batch.done_count if batch is not None else 0
        result.skipped_existing_count = result.generated_count
        if mode == "run-build" and batch is not None and run_items > 0:
            _assert_seed_real_runtime_ready(result.solver_kind, strict_real)
            updated = run_batch_solve(db, batch.id, BatchSolveRunRequest(max_items=run_items, retry_failed=retry_failed), worker_id="seed-build-runner")
            result.queued_count = updated.queued_count
            result.skipped_count = updated.skipped_count
            result.done_count = updated.done_count
            result.solved_count = updated.done_count
            result.failed_count = updated.failed_count
            _assert_seed_real_quality(db, result, existing_build.pack_id, existing_build.config_id, strict_real)
        return result

    params = _build_seed_spot_pack_request(config, config_id, build_id)
    generated = [_seed_to_generated_spot(config, seed_spot) for seed_spot in seed_spots]
    pack = create_or_get_spot_pack(db, params, generated)
    items = list_spot_pack_items(db, pack.pack_id)
    batch = create_batch_solve_job(db, f"{config['name']} batch", [item.spot_id for item in items], pack.config_id, skip_existing=True)
    coverage = _seed_build_coverage(config, pack.pack_id, batch.id, items, batch)
    build = create_knowledge_base_build(
        db,
        build_id,
        config["scope_id"],
        config["name"],
        pack.config_id,
        pack.pack_id,
        batch.id,
        len(items),
        json.dumps(coverage, sort_keys=True, separators=(",", ":")),
    )
    result.build_id = build.build_id
    result.pack_id = pack.pack_id
    result.batch_id = batch.id
    result.spot_ids = [item.spot_id for item in items]
    result.queued_count = batch.queued_count
    result.skipped_count = batch.skipped_count
    result.done_count = batch.done_count

    if mode == "run-build" and run_items > 0:
        _assert_seed_real_runtime_ready(result.solver_kind, strict_real)
        updated = run_batch_solve(db, batch.id, BatchSolveRunRequest(max_items=run_items, retry_failed=retry_failed), worker_id="seed-build-runner")
        result.queued_count = updated.queued_count
        result.skipped_count = updated.skipped_count
        result.done_count = updated.done_count
        result.solved_count = updated.done_count
        result.failed_count = updated.failed_count
        _assert_seed_real_quality(db, result, pack.pack_id, pack.config_id, strict_real)
    return result


def _assert_seed_real_runtime_ready(solver_kind: Optional[str], strict_real: bool) -> None:
    if not strict_real or not is_real_solver_kind(solver_kind):
        return
    status = get_solver_runtime_status()
    if not status["will_use_real_solver"]:
        reason = status.get("fallback_reason") or "Real solver runtime is not ready."
        raise ValueError(f"Strict real seed run blocked: {reason}")


def _assert_seed_real_quality(db: Session, result: SeedRunResult, pack_id: Optional[str], config_id: str, strict_real: bool) -> None:
    if not strict_real or not is_real_solver_kind(result.solver_kind) or not pack_id:
        return
    bad: List[str] = []
    warnings: List[str] = []
    checked = 0
    for item in list_spot_pack_items(db, pack_id):
        solution = get_solution_record(db, build_solution_id(item.spot_id, config_id))
        if solution is None or solution.status != "done":
            continue
        checked += 1
        if solution.ev_source != "texas_solver_action_evs" or solution.quality_status not in {"validated", "warning"}:
            bad.append(f"{solution.solution_id}: {solution.quality_status}/{solution.ev_source}")
        elif solution.quality_status == "warning":
            warnings.append(f"{solution.solution_id}: warning/{solution.ev_source}")
    if bad:
        result.failed_count = max(result.failed_count, len(bad))
        result.errors.extend([f"Strict real quality check failed for {item}" for item in bad[:10]])
    if warnings:
        result.errors.extend([f"Strict real quality warning for {item}" for item in warnings[:10]])
    elif checked == 0 and result.done_count > 0:
        result.failed_count = max(result.failed_count, 1)
        result.errors.append("Strict real quality check found done batch items but no done solution records.")


def build_seed_build_id(config: Dict[str, Any], config_id: str, generated_count: int) -> str:
    payload = {
        "scope_id": config["scope_id"],
        "config_id": config_id,
        "generated_count": generated_count,
        "seed_hash": _seed_config_hash(config),
    }
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    return f"kb_seed_{digest[:16]}"


def _seed_config_hash(config: Dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(config, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def _build_seed_spot_pack_request(config: Dict[str, Any], config_id: str, build_id: str) -> SpotPackGenerateRequest:
    stacks = [float(item) for item in config.get("stack_depths_bb", [30])]
    max_boards = int(config.get("max_boards") or len(config.get("board_sets", [])) or 1)
    hands_per_board = int(config.get("hands_per_board") or len(config.get("hero_hands", [])) or 1)
    return SpotPackGenerateRequest(
        name=f"{config['name']} ({build_id})",
        description=f"Seed pack build from {config['scope_id']}.",
        position_family=config.get("position_family", "BTN_vs_BB"),
        street=config.get("street", "flop"),
        config_id=config_id,
        stack_bb=stacks[0],
        pot_bb=float(config.get("pot_bb", 5.5)),
        board_textures=["seed"],
        hero_buckets=["seed"],
        runout_textures=["seed"],
        max_boards=max(1, min(max_boards, 200)),
        hands_per_board=max(1, min(hands_per_board, 20)),
        action_line_tags=["seed_pack", config["scope_id"]],
    )


def _seed_to_generated_spot(config: Dict[str, Any], seed_spot: SeedSpot) -> GeneratedSpot:
    stack = seed_spot.tags.get("stack_depth_bb")
    return GeneratedSpot(
        situation=seed_spot.situation,
        board_tags=["seed", config["scope_id"], str(config.get("street", "flop"))],
        hero_tags=["seed"],
        runout_tags=[],
        action_line_tags=["seed_pack", str(config.get("flop_oop_action", "check"))],
        node_path=f"{config.get('position_family', 'BTN_vs_BB')}__{config.get('street', 'flop')}__seed__{stack}bb",
        range_profile_id="seed_default",
        range_profile_name=str(config.get("name", "Seed default ranges")),
        range_profile_tags=["seed", str(config.get("solver_kind") or "fake_external_solver")],
    )


def _seed_build_coverage(config: Dict[str, Any], pack_id: str, batch_id: int, items: List[Any], batch: Any) -> Dict[str, Any]:
    return {
        "source": "seed_pack",
        "seed_scope_id": config["scope_id"],
        "seed_name": config["name"],
        "seed_config_hash": _seed_config_hash(config),
        "pack_id": pack_id,
        "batch_id": batch_id,
        "planned_count": len(items),
        "queued_count": batch.queued_count,
        "skipped_count": batch.skipped_count,
        "done_count": batch.done_count,
        "failed_count": batch.failed_count,
        "position_family": config.get("position_family", "BTN_vs_BB"),
        "street": config.get("street", "flop"),
        "stack_depths_bb": config.get("stack_depths_bb", []),
        "board_count": len(config.get("board_sets", [])),
        "hero_hand_count": len(config.get("hero_hands", [])),
    }


def default_seed_config_path() -> str:
    return str(Path(__file__).resolve().parents[4] / "config" / "kb_seed" / "btn_vs_bb_flop_seed.json")
