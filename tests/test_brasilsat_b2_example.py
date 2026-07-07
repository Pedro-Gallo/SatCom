import numpy as np

from examples.link_budget_brasilsat_b2 import (
    brasilsat_b2_example_row,
    calculate_brasilsat_b2_example,
)


def test_brasilsat_b2_example_matches_slide_case():
    result = calculate_brasilsat_b2_example()

    assert np.isclose(result.uplink_frequency_hz, 14e9, atol=1e-12)
    assert np.isclose(result.downlink_frequency_hz, 12e9, atol=1e-12)
    assert np.isclose(result.bandwidth_hz, 2.5e6, atol=1e-12)
    assert np.isclose(result.bit_rate_bps, 8.448e6, atol=1e-12)
    assert np.isclose(result.uplink_distance_m, 36_460.8e3, atol=1e-12)
    assert np.isclose(result.downlink_distance_m, 38_000e3, atol=1e-12)

    assert np.isclose(result.link.uplink.cn_db, 40.313, atol=0.01)
    assert np.isclose(result.link.downlink.cn_db, 31.907, atol=0.01)
    assert np.isclose(result.link.total_cn_db, 31.321, atol=0.01)
    assert np.isclose(result.eb_n0_db, 26.032, atol=0.01)


def test_brasilsat_b2_example_row_exports_slide_values():
    row = brasilsat_b2_example_row(calculate_brasilsat_b2_example())

    assert row["example"] == "brasilsat_b2"
    assert np.isclose(row["uplink_cn_db"], 40.313, atol=0.01)
    assert np.isclose(row["downlink_cn_db"], 31.907, atol=0.01)
    assert np.isclose(row["total_cn_db"], 31.321, atol=0.01)
    assert np.isclose(row["eb_n0_db"], 26.032, atol=0.01)
