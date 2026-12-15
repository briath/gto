import inspect

from app.core import mass_fill_control


def test_runtime_health_coverage_and_quality_use_bulk_queries():
    coverage = inspect.getsource(mass_fill_control._build_pack_coverage)
    quality = inspect.getsource(mass_fill_control._build_pack_solution_quality)

    assert "select(SpotDefinition.street" in coverage
    assert "get_spot_definition" not in coverage
    assert "select(SolutionRecord.quality_status)" in quality
    assert "get_solution_record" not in quality
