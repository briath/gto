from app.core.parallel_colab_plan import estimate_lane_items


def test_short_colab_retry_wave_uses_observed_conservative_rate():
    assert estimate_lane_items(hours=2, workers=2, seconds_per_item=150, utilization=0.85) == 81
