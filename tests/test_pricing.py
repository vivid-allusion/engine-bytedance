"""Seedance 2.5 4k price."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from engine_bytedance.pricing import SEEDANCE_25, estimate_cost  # noqa: E402


def test_4k_costs_more_than_1080p():
    k4 = estimate_cost(SEEDANCE_25, {"duration": 5, "ratio": "16:9", "resolution": "4k"})
    assert abs(k4 - 5 * 3840 * 2160 * 24 / 1024 * 4.70 / 1e6) < 1e-9
    assert k4 > estimate_cost(SEEDANCE_25, {"duration": 5, "ratio": "16:9", "resolution": "1080p"})
