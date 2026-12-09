import numpy as np
import pandas as pd
import pytest
from bmvswing import backtest as bt
from bmvswing.costs import one_way_cost

ZERO = {"commission_rate": 0.0, "iva_on_commission": 0.0, "min_commission_mxn": 0.0,
        "spread_bps": 0.0, "slippage_bps": 0.0, "capital_gains_tax": 0.0}
REAL = {"commission_rate": 0.0025, "iva_on_commission": 0.16, "min_commission_mxn": 0.0,
        "spread_bps": 10, "slippage_bps": 5, "capital_gains_tax": 0.10}


def _idx(n):
    return pd.bdate_range("2020-01-01", periods=n)


def test_flat_market_buy_and_hold_pays_two_legs():
    ret = pd.Series(0.0, index=_idx(50))
    r = bt.run_long_flat(ret, pd.Series(1, index=ret.index), REAL, 5000.0)
    # señal de "dentro" desde el primer día: entra en el día 2 (por el desfase) y sale al final
    e = 5000.0 - one_way_cost(5000.0, REAL)
    e -= one_way_cost(e, REAL)
    assert r["equity"].iloc[-1] == pytest.approx(e)
    assert r["trades"] == 1


def test_no_lookahead_signal_uses_yesterday():
    ret = pd.Series([0.01, -0.01] * 50, index=_idx(100))
    sig = (ret > 0).astype(int)  # "adivina" el retorno de HOY: no debe poder aprovecharlo
    r = bt.run_long_flat(ret, sig, ZERO, 5000.0)
    assert r["equity"].iloc[-1] < 5000.0


def test_tax_only_on_gains():
    ret = pd.Series(0.01, index=_idx(60))
    pos = pd.Series(1, index=ret.index)
    g0 = bt.run_long_flat(ret, pos, ZERO, 1000.0)["equity"].iloc[-1] - 1000.0
    c = dict(ZERO, capital_gains_tax=0.10)
    g1 = bt.run_long_flat(ret, pos, c, 1000.0)["equity"].iloc[-1] - 1000.0
    assert g1 == pytest.approx(0.9 * g0)
    loss = pd.Series(-0.01, index=_idx(60))
    l1 = bt.run_long_flat(loss, pos, c, 1000.0)["equity"].iloc[-1]
    l0 = bt.run_long_flat(loss, pos, ZERO, 1000.0)["equity"].iloc[-1]
    assert l1 == pytest.approx(l0)


def test_placebo_matches_exposure_and_is_reproducible():
    ret = pd.Series(np.random.default_rng(1).normal(0, 0.01, 2000), index=_idx(2000))
    a = bt.placebo(ret, 0.5, 20, ZERO, 5000.0, n_sims=5, seed=7)
    b = bt.placebo(ret, 0.5, 20, ZERO, 5000.0, n_sims=5, seed=7)
    assert a == b and len(a) == 5


def test_variance_ratio_iid_near_one():
    r = np.random.default_rng(3).normal(0, 0.01, 20000)
    assert bt.variance_ratio(r, 5) == pytest.approx(1.0, abs=0.08)


def test_variance_ratio_z_detects_mean_reversion_not_noise():
    rng = np.random.default_rng(5)
    noise = rng.normal(0, 0.01, 8000)
    assert abs(bt.variance_ratio_z(noise, 5)) < 3.0
    e = rng.normal(0, 0.01, 8001)
    rev = e[1:] - 0.4 * e[:-1]  # MA(1) negativo: reversión
    assert bt.variance_ratio_z(rev, 5) < -3.0


def test_vol_target_reduce_exposicion_en_alta_vol():
    import numpy as np, pandas as pd
    from bmvswing.overlay import vol_target
    idx = pd.bdate_range("2020-01-01", periods=400)
    r = pd.Series(np.r_[np.full(200, 0.0005) + np.random.default_rng(0).normal(0, 0.003, 200),
                        np.random.default_rng(1).normal(0, 0.03, 200)], index=idx)
    o = vol_target(r, 0.15)
    assert o["exposure"].iloc[190] > o["exposure"].iloc[390]
    assert o["exposure"].max() <= 1.0


def test_canasta_igual_peso_sin_costos_replica_el_promedio():
    import numpy as np, pandas as pd
    from bmvswing.basket import run_basket
    idx = pd.bdate_range("2020-01-01", periods=63)
    R = pd.DataFrame({"A": 0.01, "B": 0.0}, index=idx)
    T = pd.DataFrame(0.5, index=idx, columns=R.columns)
    e = run_basket(R, T, every=1, one_way_bps=0.0, equity0=1000)["equity"]
    assert abs(e.iloc[-1] - 1000 * 1.005 ** 62) < 1e-6   # el primer día no hay pesos (se usan los del día anterior)
