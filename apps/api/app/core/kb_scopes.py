from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from app.models.schemas import SpotPackGenerateRequest


@dataclass(frozen=True)
class KnowledgeBaseScope:
    scope_id: str
    name: str
    description: str
    spot_pack_request: dict
    roadmap_priority: int = 50
    roadmap_reason: str = "General coverage expansion."
    roadmap_risk: str = "medium"


KB_SCOPES: List[KnowledgeBaseScope] = [
    KnowledgeBaseScope(
        scope_id="kb_btn_bb_srp_flop_30bb_v1",
        name="BTN vs BB SRP flop 30bb",
        description="Starter KB scope for BTN vs BB single-raised-pot flop, 30bb chipEV.",
        spot_pack_request={
            "name": "KB BTN vs BB SRP flop 30bb",
            "description": "Knowledge base starter pack: BTN vs BB SRP flop, 30bb.",
            "position_family": "BTN_vs_BB",
            "street": "flop",
            "stack_bb": 30.0,
            "pot_bb": 6.5,
            "board_textures": ["dry", "wet", "paired", "two_tone", "broadway", "low", "connected"],
            "hero_buckets": ["top_pair", "second_pair", "overpair", "set", "flush_draw", "straight_draw", "overcards", "ace_high", "air"],
            "runout_textures": ["blank"],
            "max_boards": 12,
            "max_runouts_per_board": 1,
            "hands_per_board": 2,
            "action_line_template_id": "flop_probe_check_to_ip",
            "action_line_tags": [],
            "range_profile_id": "btn_vs_bb_srp_flop_default",
        },
        roadmap_priority=10,
        roadmap_reason="Starter scope already used as the seed library.",
        roadmap_risk="low",
    ),
    KnowledgeBaseScope(
        scope_id="kb_btn_bb_srp_flop_30bb_expansion_v1",
        name="BTN vs BB SRP flop 30bb expansion",
        description="Expansion candidate for BTN vs BB SRP flop, 30bb chipEV, broader board/hero coverage.",
        spot_pack_request={
            "name": "KB BTN vs BB SRP flop 30bb expansion",
            "description": "Knowledge base expansion pack: BTN vs BB SRP flop, 30bb.",
            "position_family": "BTN_vs_BB",
            "street": "flop",
            "stack_bb": 30.0,
            "pot_bb": 6.5,
            "board_textures": ["dry", "wet", "paired", "two_tone", "monotone", "broadway", "low", "connected", "rainbow"],
            "hero_buckets": [
                "top_pair",
                "second_pair",
                "third_pair",
                "overpair",
                "set",
                "flush_draw",
                "nut_flush_draw",
                "straight_draw",
                "gutshot",
                "open_ended_straight_draw",
                "overcards",
                "ace_high",
                "air",
            ],
            "runout_textures": ["blank"],
            "max_boards": 18,
            "max_runouts_per_board": 1,
            "hands_per_board": 3,
            "action_line_template_id": "flop_probe_check_to_ip",
            "action_line_tags": [],
            "range_profile_id": "btn_vs_bb_srp_flop_default",
        },
        roadmap_priority=95,
        roadmap_reason="Broader version of the current primary BTN vs BB 30bb flop scope.",
        roadmap_risk="low",
    ),
    KnowledgeBaseScope(
        scope_id="kb_btn_bb_srp_flop_40bb_v1",
        name="BTN vs BB SRP flop 40bb",
        description="Same BTN vs BB SRP flop family at 40bb stack depth.",
        spot_pack_request={
            "name": "KB BTN vs BB SRP flop 40bb",
            "description": "Knowledge base pack: BTN vs BB SRP flop, 40bb.",
            "position_family": "BTN_vs_BB",
            "street": "flop",
            "stack_bb": 40.0,
            "pot_bb": 6.5,
            "board_textures": ["dry", "wet", "paired", "two_tone", "monotone", "broadway", "low", "connected", "rainbow"],
            "hero_buckets": ["top_pair", "second_pair", "third_pair", "overpair", "set", "flush_draw", "nut_flush_draw", "straight_draw", "gutshot", "overcards", "ace_high", "air"],
            "runout_textures": ["blank"],
            "max_boards": 16,
            "max_runouts_per_board": 1,
            "hands_per_board": 3,
            "action_line_template_id": "flop_probe_check_to_ip",
            "action_line_tags": [],
            "range_profile_id": "btn_vs_bb_srp_flop_default",
        },
        roadmap_priority=90,
        roadmap_reason="Same family as primary, new common tournament stack depth.",
        roadmap_risk="low",
    ),
    KnowledgeBaseScope(
        scope_id="kb_btn_bb_srp_flop_20bb_v1",
        name="BTN vs BB SRP flop 20bb",
        description="Same BTN vs BB SRP flop family at shallow 20bb stack depth.",
        spot_pack_request={
            "name": "KB BTN vs BB SRP flop 20bb",
            "description": "Knowledge base pack: BTN vs BB SRP flop, 20bb.",
            "position_family": "BTN_vs_BB",
            "street": "flop",
            "stack_bb": 20.0,
            "pot_bb": 6.5,
            "board_textures": ["dry", "wet", "paired", "two_tone", "monotone", "broadway", "low", "connected", "rainbow"],
            "hero_buckets": ["top_pair", "second_pair", "overpair", "set", "flush_draw", "straight_draw", "gutshot", "overcards", "ace_high", "air"],
            "runout_textures": ["blank"],
            "max_boards": 14,
            "max_runouts_per_board": 1,
            "hands_per_board": 3,
            "action_line_template_id": "flop_probe_check_to_ip",
            "action_line_tags": [],
            "range_profile_id": "btn_vs_bb_srp_flop_default",
        },
        roadmap_priority=86,
        roadmap_reason="Shallow-stack tournament branch close to current primary assumptions.",
        roadmap_risk="low",
    ),
    KnowledgeBaseScope(
        scope_id="kb_btn_bb_srp_flop_cbet33_v1",
        name="BTN vs BB SRP flop c-bet 33 response",
        description="BB response node after BTN c-bets 33 percent on the flop.",
        spot_pack_request={
            "name": "KB BTN vs BB SRP flop cbet33",
            "description": "Knowledge base pack: BTN vs BB SRP flop c-bet 33 response.",
            "position_family": "BTN_vs_BB",
            "street": "flop",
            "stack_bb": 30.0,
            "pot_bb": 8.65,
            "board_textures": ["dry", "wet", "paired", "two_tone", "broadway", "low", "connected"],
            "hero_buckets": ["top_pair", "second_pair", "overpair", "set", "flush_draw", "straight_draw", "overcards", "ace_high", "air"],
            "runout_textures": ["blank"],
            "max_boards": 12,
            "max_runouts_per_board": 1,
            "hands_per_board": 2,
            "action_line_template_id": "flop_cbet_33_ip",
            "action_line_tags": [],
            "range_profile_id": "btn_vs_bb_srp_flop_cbet_33",
        },
        roadmap_priority=82,
        roadmap_reason="Adds the first response branch after the current check-to-IP root.",
        roadmap_risk="medium",
    ),
    KnowledgeBaseScope(
        scope_id="kb_btn_bb_srp_turn_barrel_subset_v1",
        name="BTN vs BB SRP turn barrel subset",
        description="Small turn subset after flop c-bet call.",
        spot_pack_request={
            "name": "KB BTN vs BB SRP turn barrel subset",
            "description": "Knowledge base pack: BTN vs BB SRP turn after flop c-bet call.",
            "position_family": "BTN_vs_BB",
            "street": "turn",
            "stack_bb": 30.0,
            "pot_bb": 12.8,
            "board_textures": ["dry", "wet", "paired", "two_tone", "broadway", "connected"],
            "hero_buckets": ["top_pair", "second_pair", "overpair", "set", "flush_draw", "straight_draw", "overcards", "air"],
            "runout_textures": ["blank", "overcard", "flush_completing"],
            "max_boards": 8,
            "max_runouts_per_board": 2,
            "hands_per_board": 2,
            "action_line_template_id": "turn_barrel_after_flop_call",
            "action_line_tags": [],
            "range_profile_id": "btn_vs_bb_srp_turn_after_cbet_call",
        },
        roadmap_priority=72,
        roadmap_reason="Begins later-street coverage after the most common flop c-bet line.",
        roadmap_risk="high",
    ),
    KnowledgeBaseScope(
        scope_id="kb_btn_bb_srp_river_barrel_subset_v1",
        name="BTN vs BB SRP river barrel subset",
        description="Small river subset after flop c-bet and turn barrel get called.",
        spot_pack_request={
            "name": "KB BTN vs BB SRP river barrel subset",
            "description": "Knowledge base pack: BTN vs BB SRP river after turn barrel call.",
            "position_family": "BTN_vs_BB",
            "street": "river",
            "stack_bb": 30.0,
            "pot_bb": 28.8,
            "board_textures": ["dry", "wet", "paired", "two_tone", "broadway", "connected"],
            "hero_buckets": ["top_pair", "second_pair", "overpair", "set", "flush_draw", "straight_draw", "air"],
            "runout_textures": ["blank", "overcard"],
            "max_boards": 5,
            "max_runouts_per_board": 2,
            "hands_per_board": 2,
            "action_line_template_id": "river_barrel_after_turn_call",
            "action_line_tags": [],
            "range_profile_id": "btn_vs_bb_srp_river_after_turn_barrel_call",
        },
        roadmap_priority=58,
        roadmap_reason="Exploratory river coverage; useful after turn smoke proves stable.",
        roadmap_risk="high",
    ),
]


def list_kb_scopes() -> List[KnowledgeBaseScope]:
    return KB_SCOPES


def get_kb_scope(scope_id: str) -> Optional[KnowledgeBaseScope]:
    return next((scope for scope in KB_SCOPES if scope.scope_id == scope_id), None)


def build_scope_spot_pack_request(scope: KnowledgeBaseScope, config_id: str, name: Optional[str] = None) -> SpotPackGenerateRequest:
    payload = dict(scope.spot_pack_request)
    payload["config_id"] = config_id
    if name:
        payload["name"] = name
    return SpotPackGenerateRequest.model_validate(payload)
