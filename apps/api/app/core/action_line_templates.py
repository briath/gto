from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass(frozen=True)
class ActionLineTemplate:
    template_id: str
    name: str
    street: str
    position_family: str
    pot_size_bb: float
    current_bet_bb: float
    acting_position: str
    action_history: List[Dict[str, object]]
    tags: List[str]
    node_path: str


ACTION_LINE_TEMPLATES: List[ActionLineTemplate] = [
    ActionLineTemplate(
        template_id="flop_probe_check_to_ip",
        name="Flop check to IP",
        street="flop",
        position_family="BTN_vs_BB",
        pot_size_bb=6.5,
        current_bet_bb=0.0,
        acting_position="BTN",
        action_history=[{"position": "BB", "street": "flop", "action_type": "check", "amount": 0}],
        tags=["flop", "check_to_ip", "single_raised_pot"],
        node_path="BTN_open_BB_call__flop_check_to_BTN",
    ),
    ActionLineTemplate(
        template_id="flop_cbet_33_ip",
        name="Flop c-bet 33% by IP",
        street="flop",
        position_family="BTN_vs_BB",
        pot_size_bb=8.65,
        current_bet_bb=2.15,
        acting_position="BB",
        action_history=[
            {"position": "BB", "street": "flop", "action_type": "check", "amount": 0},
            {"position": "BTN", "street": "flop", "action_type": "bet", "amount": 2.15},
        ],
        tags=["flop_cbet", "cbet_33", "oop_response"],
        node_path="BTN_open_BB_call__flop_check__BTN_cbet33__BB_decision",
    ),
    ActionLineTemplate(
        template_id="flop_cbet_75_ip",
        name="Flop c-bet 75% by IP",
        street="flop",
        position_family="BTN_vs_BB",
        pot_size_bb=11.38,
        current_bet_bb=4.88,
        acting_position="BB",
        action_history=[
            {"position": "BB", "street": "flop", "action_type": "check", "amount": 0},
            {"position": "BTN", "street": "flop", "action_type": "bet", "amount": 4.88},
        ],
        tags=["flop_cbet", "cbet_75", "oop_response"],
        node_path="BTN_open_BB_call__flop_check__BTN_cbet75__BB_decision",
    ),
    ActionLineTemplate(
        template_id="turn_barrel_after_flop_call",
        name="Turn barrel after flop c-bet call",
        street="turn",
        position_family="BTN_vs_BB",
        pot_size_bb=12.8,
        current_bet_bb=0.0,
        acting_position="BTN",
        action_history=[
            {"position": "BB", "street": "flop", "action_type": "check", "amount": 0},
            {"position": "BTN", "street": "flop", "action_type": "bet", "amount": 2.15},
            {"position": "BB", "street": "flop", "action_type": "call", "amount": 2.15},
            {"position": "BB", "street": "turn", "action_type": "check", "amount": 0},
        ],
        tags=["turn_barrel", "flop_cbet_called", "check_to_ip"],
        node_path="BTN_open_BB_call__flop_cbet33_call__turn_check_to_BTN",
    ),
    ActionLineTemplate(
        template_id="turn_probe_after_flop_checkback",
        name="Turn probe after flop check-back",
        street="turn",
        position_family="BTN_vs_BB",
        pot_size_bb=9.75,
        current_bet_bb=3.25,
        acting_position="BTN",
        action_history=[
            {"position": "BB", "street": "flop", "action_type": "check", "amount": 0},
            {"position": "BTN", "street": "flop", "action_type": "check", "amount": 0},
            {"position": "BB", "street": "turn", "action_type": "bet", "amount": 3.25},
        ],
        tags=["turn_probe", "flop_checkback", "ip_response"],
        node_path="BTN_open_BB_call__flop_check_check__turn_BB_probe33__BTN_decision",
    ),
    ActionLineTemplate(
        template_id="river_barrel_after_turn_call",
        name="River barrel after turn call",
        street="river",
        position_family="BTN_vs_BB",
        pot_size_bb=28.8,
        current_bet_bb=0.0,
        acting_position="BTN",
        action_history=[
            {"position": "BB", "street": "flop", "action_type": "check", "amount": 0},
            {"position": "BTN", "street": "flop", "action_type": "bet", "amount": 2.15},
            {"position": "BB", "street": "flop", "action_type": "call", "amount": 2.15},
            {"position": "BB", "street": "turn", "action_type": "check", "amount": 0},
            {"position": "BTN", "street": "turn", "action_type": "bet", "amount": 8.0},
            {"position": "BB", "street": "turn", "action_type": "call", "amount": 8.0},
            {"position": "BB", "street": "river", "action_type": "check", "amount": 0},
        ],
        tags=["river_barrel", "turn_barrel_called", "check_to_ip"],
        node_path="BTN_open_BB_call__flop_cbet33_call__turn_barrel_call__river_check_to_BTN",
    ),
    ActionLineTemplate(
        template_id="river_probe_after_turn_checkback",
        name="River probe after turn check-back",
        street="river",
        position_family="BTN_vs_BB",
        pot_size_bb=18.0,
        current_bet_bb=6.0,
        acting_position="BTN",
        action_history=[
            {"position": "BB", "street": "flop", "action_type": "check", "amount": 0},
            {"position": "BTN", "street": "flop", "action_type": "check", "amount": 0},
            {"position": "BB", "street": "turn", "action_type": "check", "amount": 0},
            {"position": "BTN", "street": "turn", "action_type": "check", "amount": 0},
            {"position": "BB", "street": "river", "action_type": "bet", "amount": 6.0},
        ],
        tags=["river_probe", "turn_checkback", "ip_response"],
        node_path="BTN_open_BB_call__flop_check_check__turn_check_check__river_BB_probe33__BTN_decision",
    ),
]


def list_action_line_templates(street: Optional[str] = None, position_family: Optional[str] = None) -> List[ActionLineTemplate]:
    templates = ACTION_LINE_TEMPLATES
    if street:
        templates = [item for item in templates if item.street == street]
    if position_family:
        templates = [item for item in templates if item.position_family == position_family]
    return templates


def get_action_line_template(template_id: Optional[str]) -> Optional[ActionLineTemplate]:
    if not template_id:
        return None
    for template in ACTION_LINE_TEMPLATES:
        if template.template_id == template_id:
            return template
    raise ValueError(f"Action-line template not found: {template_id}")
