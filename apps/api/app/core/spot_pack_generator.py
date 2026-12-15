from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Dict, List

from app.core.action_line_templates import get_action_line_template
from app.core.board_generator import classify_board_texture, generate_flop_boards
from app.core.hand_bucket_generator import generate_hero_hands_for_board
from app.core.position_families import build_heads_up_flop_spot, build_heads_up_spot
from app.core.range_profiles import get_range_profile
from app.core.runout_generator import generate_river_boards_from_flop, generate_turn_runouts
from app.models.schemas import PokerSituation, SpotPackGenerateRequest


@dataclass(frozen=True)
class GeneratedSpot:
    situation: PokerSituation
    board_tags: List[str]
    hero_tags: List[str]
    runout_tags: List[str]
    action_line_tags: List[str]
    node_path: str
    range_profile_id: str
    range_profile_name: str
    range_profile_tags: List[str]


def build_pack_id(params: SpotPackGenerateRequest) -> str:
    payload = _canonical_params(params)
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    return f"pack_{digest[:24]}"


def build_generation_params(params: SpotPackGenerateRequest) -> dict:
    return _canonical_params(params)


def generate_spot_pack(params: SpotPackGenerateRequest) -> List[GeneratedSpot]:
    range_profile = get_range_profile(params.range_profile_id)
    if params.range_profile_id and range_profile is None:
        raise ValueError(f"Range profile not found: {params.range_profile_id}")
    boards = generate_flop_boards(params.board_textures, params.max_boards)
    generated: list[GeneratedSpot] = []
    for flop_board in boards:
        spot_boards = _expand_boards_for_street(flop_board, params)
        hero_hands = generate_hero_hands_for_board(
            flop_board,
            params.hero_buckets,
            params.hands_per_board,
            allowed_range=range_profile.ip_range if range_profile else None,
        )
        for board, runout_tags in spot_boards:
            _append_generated_spots(generated, params, flop_board, board, runout_tags, hero_hands)
    return generated


def _append_generated_spots(
    generated: list[GeneratedSpot],
    params: SpotPackGenerateRequest,
    flop_board: List[str],
    board: List[str],
    runout_tags: List[str],
    hero_hands: List[tuple[List[str], List[str]]],
) -> None:
    added = 0
    action_template = get_action_line_template(params.action_line_template_id)
    range_profile = get_range_profile(params.range_profile_id)
    if params.range_profile_id and range_profile is None:
        raise ValueError(f"Range profile not found: {params.range_profile_id}")
    for hero_cards, hero_tags in hero_hands:
        if set(hero_cards).intersection(board):
            continue
        action_history = action_template.action_history if action_template else None
        acting_position = action_template.acting_position if action_template else None
        pot_size = action_template.pot_size_bb if action_template else params.pot_bb
        current_bet = action_template.current_bet_bb if action_template else 0.0
        action_line_tags = action_template.tags if action_template else params.action_line_tags
        node_path = action_template.node_path if action_template else _default_node_path(params.position_family, params.street)
        range_profile_id = range_profile.profile_id if range_profile else ""
        range_profile_name = range_profile.name if range_profile else ""
        range_profile_tags = range_profile.tags if range_profile else []
        generated.append(
            GeneratedSpot(
                situation=build_heads_up_spot(
                    params.position_family,
                    params.street,
                    board,
                    hero_cards,
                    params.stack_bb,
                    pot_size,
                    action_history=action_history,
                    acting_position=acting_position,
                    current_bet=current_bet,
                ),
                board_tags=classify_board_texture(flop_board),
                hero_tags=hero_tags,
                runout_tags=runout_tags,
                action_line_tags=action_line_tags,
                node_path=node_path,
                range_profile_id=range_profile_id,
                range_profile_name=range_profile_name,
                range_profile_tags=range_profile_tags,
            )
        )
        added += 1
        if added >= params.hands_per_board:
            break


def _expand_boards_for_street(flop_board: List[str], params: SpotPackGenerateRequest) -> List[tuple[List[str], List[str]]]:
    if params.street == "flop":
        return [(flop_board, [])]
    if params.street == "turn":
        return generate_turn_runouts(flop_board, params.runout_textures, params.max_runouts_per_board)
    if params.street == "river":
        return generate_river_boards_from_flop(flop_board, params.runout_textures, params.max_runouts_per_board)
    raise ValueError(f"Unsupported street: {params.street}")


def build_btn_vs_bb_flop_spot(board: List[str], hero_cards: List[str], stack_bb: float, pot_bb: float) -> PokerSituation:
    return build_heads_up_flop_spot("BTN_vs_BB", board, hero_cards, stack_bb, pot_bb)


def summarize_generated_spots(generated_spots: List[GeneratedSpot]) -> Dict[str, object]:
    board_distribution: dict[str, int] = {}
    hero_distribution: dict[str, int] = {}
    runout_distribution: dict[str, int] = {}
    street_distribution: dict[str, int] = {}
    action_line_distribution: dict[str, int] = {}
    node_path_distribution: dict[str, int] = {}
    range_profile_distribution: dict[str, int] = {}
    boards = set()
    hero_hands = set()
    warnings: list[str] = []
    for generated in generated_spots:
        boards.add(",".join(generated.situation.board_cards))
        hero_hands.add(",".join(generated.situation.hero_cards))
        for tag in generated.board_tags:
            board_distribution[tag] = board_distribution.get(tag, 0) + 1
        for tag in generated.hero_tags:
            hero_distribution[tag] = hero_distribution.get(tag, 0) + 1
        for tag in generated.runout_tags:
            runout_distribution[tag] = runout_distribution.get(tag, 0) + 1
        street = generated.situation.street.value
        street_distribution[street] = street_distribution.get(street, 0) + 1
        for tag in generated.action_line_tags:
            action_line_distribution[tag] = action_line_distribution.get(tag, 0) + 1
        node_path_distribution[generated.node_path] = node_path_distribution.get(generated.node_path, 0) + 1
        if generated.range_profile_id:
            range_profile_distribution[generated.range_profile_id] = range_profile_distribution.get(generated.range_profile_id, 0) + 1
    if not generated_spots:
        warnings.append("No spots were generated for the selected parameters.")
    if generated_spots and len(hero_hands) < max(2, len(generated_spots) // 4):
        warnings.append("Hero hand variety is low for the selected buckets.")
    return {
        "total_spots": len(generated_spots),
        "unique_boards": len(boards),
        "unique_hero_hands": len(hero_hands),
        "board_tag_distribution": board_distribution,
        "hero_tag_distribution": hero_distribution,
        "runout_tag_distribution": runout_distribution,
        "street_distribution": street_distribution,
        "action_line_distribution": action_line_distribution,
        "node_path_distribution": node_path_distribution,
        "range_profile_distribution": range_profile_distribution,
        "turn_count": street_distribution.get("turn", 0),
        "river_count": street_distribution.get("river", 0),
        "warnings": warnings,
    }


def _canonical_params(params: SpotPackGenerateRequest) -> dict:
    payload = params.model_dump(mode="json")
    payload["board_textures"] = sorted(set(payload["board_textures"]))
    payload["hero_buckets"] = sorted(set(payload["hero_buckets"]))
    payload["runout_textures"] = sorted(set(payload.get("runout_textures", [])))
    payload["action_line_tags"] = sorted(set(payload.get("action_line_tags", [])))
    return payload


def _default_node_path(position_family: str, street: str) -> str:
    return f"{position_family}__{street}__default_check_to_hero"
