from app.core.approx_model_scope import check_approx_btn_vs_bb_flop_scope
from app.core.kb_seed_pack import generate_seed_situations, load_seed_config


def test_approx_scope_accepts_exact_training_shape():
    situation = generate_seed_situations(load_seed_config("config/kb_seed/btn_vs_bb_flop_seed.json"), limit=1)[0].situation

    report = check_approx_btn_vs_bb_flop_scope(situation)

    assert report["eligible"] is True


def test_approx_scope_rejects_outstanding_bet():
    situation = generate_seed_situations(load_seed_config("config/kb_seed/btn_vs_bb_flop_seed.json"), limit=1)[0].situation
    situation = situation.model_copy(update={"current_bet": 2.0})

    report = check_approx_btn_vs_bb_flop_scope(situation)

    assert report["eligible"] is False
    assert any("outstanding bet" in blocker for blocker in report["blockers"])
