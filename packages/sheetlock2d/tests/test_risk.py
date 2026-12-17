"""Risk certificate ascending ranking, deterministic ties, abstention, and AUROC tests."""
from __future__ import annotations

import math

import numpy as np

from sheetlock2d.risk import (
    compute_auroc,
    compute_disagreement_risk,
    decide_abstention,
    rank_patches_safest_first,
)


def test_ascending_ranking_deterministic_ties_and_invalid_handling():
    items = [
        {"id": "p_nan", "risk_score": float("nan")},
        {"id": "p_b", "risk_score": 1.2},
        {"id": "p_a", "risk_score": 1.2},
        {"id": "p_safe", "risk_score": 0.4},
        {"id": "p_inf", "risk_score": float("inf")},
    ]
    ranked = rank_patches_safest_first(items)
    assert [r["id"] for r in ranked] == ["p_safe", "p_a", "p_b", "p_inf", "p_nan"]


def test_abstention_and_auroc():
    assert decide_abstention(0.8, 1.2) is True
    assert decide_abstention(1.2, 1.2) is True
    assert decide_abstention(1.21, 1.2) is False
    assert decide_abstention(float("nan"), 1.2) is False
    assert decide_abstention(float("inf"), None) is False

    w_g = np.zeros((10, 10), dtype=np.float32)
    w_d = np.full((10, 10), 2.5, dtype=np.float32)
    score, dis = compute_disagreement_risk(w_g, w_d, use_single_feature=True)
    assert math.isclose(score, 2.5, rel_tol=1e-5)
    assert math.isclose(dis, 2.5, rel_tol=1e-5)

    # Perfect separation -> AUROC 1.0
    assert math.isclose(compute_auroc([False, False, True, True], [0.2, 0.5, 2.0, 3.5]), 1.0)
