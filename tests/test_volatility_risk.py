import numpy as np, pandas as pd
from bmvswing import volatility as V


def _fr(seed):
    r = np.random.default_rng(seed); n = 900
    c = 100 * np.exp(np.cumsum(r.normal(0, 0.015, n)))
    return pd.DataFrame({"close": c, "high": c * (1 + abs(r.normal(0, .01, n))), "low": c * (1 - abs(r.normal(0, .01, n)))},
                        index=pd.bdate_range("2020-01-01", periods=n))


def test_portfolio_risk_scale_bounds():
    fr = {"A": _fr(1), "B": _fr(2), "C": _fr(3)}
    out = V.portfolio_risk(fr, {"A": 1, "B": 1, "C": 1}, target_vol=0.05)
    assert 0 < out["escala"] < 1 and out["vol_har_anual"] > 0.05
    assert V.portfolio_risk(fr, {"A": 1, "B": 1, "C": 1}, target_vol=5.0)["escala"] == 1.0
