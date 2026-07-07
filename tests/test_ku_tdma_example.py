import numpy as np

from examples.link_budget_ku_tdma import (
    calculate_ku_tdma_example,
    ku_tdma_example_row,
)


def test_ku_tdma_example_matches_slide_case():
    result = calculate_ku_tdma_example()

    assert np.isclose(result.uplink_frequency_hz, 14.25e9, atol=1e-12)
    assert np.isclose(result.downlink_frequency_hz, 11.95e9, atol=1e-12)
    assert np.isclose(result.gross_bit_rate_bps, 60e6, atol=1e-12)
    assert np.isclose(result.bandwidth_hz, 36e6, atol=1e-12)
    assert np.isclose(result.distance_m, 37_500e3, atol=1e-12)
    assert np.isclose(result.input_backoff_db, 0.0, atol=1e-12)
    assert np.isclose(result.output_backoff_db, 0.0, atol=1e-12)

    assert np.isclose(result.uplink_ground_gain_dbi, 57.37, atol=0.01)
    assert np.isclose(result.downlink_ground_gain_dbi, 55.85, atol=0.01)

    assert np.isclose(result.link.uplink.cn_db, 26.41, atol=0.01)
    assert np.isclose(result.link.downlink.cn_db, 24.36, atol=0.01)
    assert np.isclose(result.link.total_cn_db, 22.26, atol=0.01)


def test_ku_tdma_example_applies_backoff_when_given():
    result = calculate_ku_tdma_example(input_backoff_db=2.0)

    assert np.isclose(result.output_backoff_db, 0.2, atol=1e-12)
    assert np.isclose(result.link.downlink.eirp_dbw, 43.8, atol=1e-12)


def test_ku_tdma_example_row_exports_slide_values():
    result = calculate_ku_tdma_example()
    row = ku_tdma_example_row(result)

    assert row["example"] == "ku_tdma"
    assert np.isclose(row["uplink_cn_db"], 26.41, atol=0.01)
    assert np.isclose(row["downlink_cn_db"], 24.36, atol=0.01)
    assert np.isclose(row["total_cn_db"], 22.26, atol=0.01)
