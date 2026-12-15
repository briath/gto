from app.core.hand_bucket_generator import generate_hero_hands_for_board
from app.core.range_profiles import get_range_profile
from app.core.range_utils import hand_class, hand_in_range
from app.core.spot_pack_generator import generate_spot_pack
from app.models.schemas import SpotPackGenerateRequest


def test_hand_class_and_range_membership_handles_suited_offsuit_and_pairs():
    assert hand_class(["As", "Qs"]) == "AQs"
    assert hand_class(["As", "Qh"]) == "AQo"
    assert hand_class(["2s", "2h"]) == "22"
    assert hand_in_range(["As", "Qs"], "AA,AQs,KQo")
    assert hand_in_range(["Kh", "Qc"], "AA,AQs,KQo")
    assert not hand_in_range(["3c", "2s"], "AA,AQs,KQo")


def test_hero_generation_filters_by_allowed_range():
    hands = generate_hero_hands_for_board(
        ["2h", "2d", "2c"],
        ["top_pair", "set", "full_house_or_trips", "air"],
        8,
        allowed_range="AA,AQs,KQo",
    )

    assert hands
    assert all(hand_in_range(cards, "AA,AQs,KQo") for cards, _tags in hands)


def test_spot_pack_with_range_profile_generates_hero_hands_inside_ip_range():
    profile = get_range_profile("btn_vs_bb_srp_flop_default")
    generated = generate_spot_pack(
        SpotPackGenerateRequest(
            name="phase37 range aware",
            config_id="test_config",
            position_family="BTN_vs_BB",
            street="flop",
            stack_bb=30,
            pot_bb=6.5,
            board_textures=["paired", "low"],
            hero_buckets=["top_pair", "set", "full_house_or_trips", "air"],
            runout_textures=["blank"],
            max_boards=4,
            hands_per_board=2,
            action_line_template_id="flop_probe_check_to_ip",
            range_profile_id=profile.profile_id,
        )
    )

    assert generated
    assert all(hand_in_range(item.situation.hero_cards, profile.ip_range) for item in generated)
