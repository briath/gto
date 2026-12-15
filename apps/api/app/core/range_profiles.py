from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional


@dataclass(frozen=True)
class RangeProfile:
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


BTN_OPEN_RANGE = (
    "AA,KK,QQ,JJ,TT,99,88,77,66,55,44,33,22,"
    "AKs,AKo,AQs,AQo,AJs,AJo,ATs,ATo,A9s,A8s,A7s,A6s,A5s,A4s,A3s,A2s,"
    "KQs,KQo,KJs,KJo,KTs,KTo,K9s,K8s,K7s,K6s,K5s,"
    "QJs,QJo,QTs,QTo,Q9s,Q8s,JTs,JTo,J9s,J8s,T9s,T8s,98s,97s,87s,76s,65s,54s"
)

BB_DEFEND_RANGE = (
    "QQ:0.5,JJ:0.75,TT,99,88,77,66,55,44,33,22,"
    "AKo:0.25,AQs,AQo:0.75,AJs,AJo:0.75,ATs,ATo:0.75,A9s,A8s,A7s,A6s,A5s,A4s,A3s,A2s,"
    "KQs,KQo,KJs,KJo:0.5,KTs,KTo:0.5,K9s,K8s,K7s,K6s,K5s,K4s:0.5,K3s:0.5,K2s:0.5,"
    "QJs,QJo:0.5,QTs,QTo:0.5,Q9s,Q8s,Q7s,JTs,JTo:0.5,J9s,J8s,T9s,T8s,T7s,"
    "98s,97s,96s,87s,86s,76s,75s,65s,64s,54s,53s,43s"
)

BTN_CBET_CONTINUE_RANGE = (
    "AA,KK,QQ,JJ,TT,99:0.75,88:0.5,77:0.5,"
    "AKs,AKo,AQs,AQo,AJs,AJo:0.75,ATs,A5s,A4s,A3s,A2s,"
    "KQs,KQo,KJs,KTs,QJs,QTs,JTs,J9s,T9s,T8s,98s,87s,76s,65s,54s"
)

BB_FLOP_CALL_RANGE = (
    "QQ:0.25,JJ:0.5,TT,99,88,77,66,55,44,33,22,"
    "AQs,AQo:0.5,AJs,AJo:0.5,ATs,A9s,A8s,A7s,A6s,A5s,A4s,A3s,A2s,"
    "KQs,KQo:0.5,KJs,KTs,K9s,K8s,QJs,QTs,Q9s,JTs,J9s,T9s,T8s,98s,87s,76s,65s,54s"
)

BTN_CHECKBACK_RANGE = (
    "JJ:0.5,TT,99,88,77,66,55,44,33,22,"
    "AQs,AQo,AJs,AJo,ATs,A9s,A8s,A7s,A6s,A5s,A4s,A3s,A2s,"
    "KQs,KQo,KJs,KTs,K9s,QJs,QTs,Q9s,JTs,J9s,T9s,T8s,98s,87s,76s,65s,54s"
)

BB_PROBE_RANGE = (
    "TT,99,88,77,66,55,44,33,22,"
    "AQs:0.5,AJs,AJo:0.5,ATs,A9s,A8s,A7s,A6s,A5s,A4s,A3s,A2s,"
    "KQs,KJs,KTs,K9s,K8s,QJs,QTs,Q9s,JTs,J9s,T9s,T8s,98s,87s,76s,65s,54s"
)


RANGE_PROFILES: List[RangeProfile] = [
    RangeProfile(
        profile_id="btn_vs_bb_srp_flop_default",
        name="BTN vs BB SRP: flop default",
        description="Single-raised pot BTN open vs BB defend before a flop decision.",
        position_family="BTN_vs_BB",
        street="flop",
        action_line_tags=["check_to_ip"],
        node_path_patterns=["BTN_open_BB_call__flop_check_to_BTN"],
        ip_range=BTN_OPEN_RANGE,
        oop_range=BB_DEFEND_RANGE,
        tags=["srp", "btn_vs_bb", "flop", "default"],
    ),
    RangeProfile(
        profile_id="btn_vs_bb_srp_flop_cbet_33",
        name="BTN vs BB SRP: flop c-bet 33%",
        description="BTN c-bets small after BB checks in a single-raised pot.",
        position_family="BTN_vs_BB",
        street="flop",
        action_line_tags=["flop_cbet", "cbet_33", "bb_response"],
        node_path_patterns=["BTN_open_BB_call__flop_check__BTN_cbet33__BB_decision"],
        ip_range=BTN_CBET_CONTINUE_RANGE,
        oop_range=BB_DEFEND_RANGE,
        tags=["srp", "btn_vs_bb", "flop", "cbet_33"],
    ),
    RangeProfile(
        profile_id="btn_vs_bb_srp_flop_cbet_75",
        name="BTN vs BB SRP: flop c-bet 75%",
        description="BTN uses a larger flop c-bet sizing after BB checks.",
        position_family="BTN_vs_BB",
        street="flop",
        action_line_tags=["flop_cbet", "cbet_75", "bb_response"],
        node_path_patterns=["BTN_open_BB_call__flop_check__BTN_cbet75__BB_decision"],
        ip_range=BTN_CBET_CONTINUE_RANGE,
        oop_range=BB_DEFEND_RANGE,
        tags=["srp", "btn_vs_bb", "flop", "cbet_75"],
    ),
    RangeProfile(
        profile_id="btn_vs_bb_srp_turn_after_cbet_call",
        name="BTN vs BB SRP: turn after flop c-bet call",
        description="Turn barrel node after BTN c-bets flop and BB calls.",
        position_family="BTN_vs_BB",
        street="turn",
        action_line_tags=["turn_barrel", "flop_cbet_called"],
        node_path_patterns=["BTN_open_BB_call__flop_cbet33_call__turn_check_to_BTN"],
        ip_range=BTN_CBET_CONTINUE_RANGE,
        oop_range=BB_FLOP_CALL_RANGE,
        tags=["srp", "btn_vs_bb", "turn", "turn_barrel"],
    ),
    RangeProfile(
        profile_id="btn_vs_bb_srp_turn_after_checkback",
        name="BTN vs BB SRP: turn after flop checkback",
        description="Turn probe node after flop checks through.",
        position_family="BTN_vs_BB",
        street="turn",
        action_line_tags=["turn_probe", "flop_checkback"],
        node_path_patterns=["BTN_open_BB_call__flop_check_check__turn_BB_probe33__BTN_decision"],
        ip_range=BTN_CHECKBACK_RANGE,
        oop_range=BB_PROBE_RANGE,
        tags=["srp", "btn_vs_bb", "turn", "probe"],
    ),
    RangeProfile(
        profile_id="btn_vs_bb_srp_river_after_turn_barrel_call",
        name="BTN vs BB SRP: river after turn barrel call",
        description="River decision after flop c-bet, turn barrel, and BB calls.",
        position_family="BTN_vs_BB",
        street="river",
        action_line_tags=["river_barrel", "turn_barrel_called"],
        node_path_patterns=["BTN_open_BB_call__flop_cbet33_call__turn_barrel_call__river_check_to_BTN"],
        ip_range=BTN_CBET_CONTINUE_RANGE,
        oop_range=BB_FLOP_CALL_RANGE,
        tags=["srp", "btn_vs_bb", "river", "river_barrel"],
    ),
    RangeProfile(
        profile_id="btn_vs_bb_srp_river_after_turn_checkback",
        name="BTN vs BB SRP: river after turn checkback",
        description="River probe node after flop and turn check through.",
        position_family="BTN_vs_BB",
        street="river",
        action_line_tags=["river_probe", "turn_checkback"],
        node_path_patterns=["BTN_open_BB_call__flop_check_check__turn_check_check__river_BB_probe33__BTN_decision"],
        ip_range=BTN_CHECKBACK_RANGE,
        oop_range=BB_PROBE_RANGE,
        tags=["srp", "btn_vs_bb", "river", "probe"],
    ),
]


def list_range_profiles(
    street: Optional[str] = None,
    position_family: Optional[str] = None,
    action_line_tag: Optional[str] = None,
) -> List[RangeProfile]:
    profiles = RANGE_PROFILES
    if street:
        profiles = [profile for profile in profiles if profile.street == street]
    if position_family:
        profiles = [profile for profile in profiles if profile.position_family == position_family]
    if action_line_tag:
        profiles = [profile for profile in profiles if action_line_tag in profile.action_line_tags]
    return profiles


def get_range_profile(profile_id: Optional[str]) -> Optional[RangeProfile]:
    if not profile_id:
        return None
    return next((profile for profile in RANGE_PROFILES if profile.profile_id == profile_id), None)
