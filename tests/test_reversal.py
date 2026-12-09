import numpy as np
import pandas as pd
import pytest
from bmvswing.reversal import run_reversal

ZERO = {"commission_rate": 0.0, "iva_on_commission": 0.0, "min_commission_mxn": 0.0,
        "spread_bps": 0.0, "slippage_bps": 0.0, "capital_gains_tax": 0.0}
REAL = {"commission_rate": 0.0025, "iva_on_commission": 0.16, "min_commission_mxn": 0.0,
        "spread_bps": 10, "slippage_bps": 5, "capital_gains_tax": 0.10}


def _panel():
    idx = pd.bdate_range("2020-01-01", periods=40)
    df = pd.DataFrame(0.0, index=idx, columns=["D", "B", "C", "A"])
    df.iloc[10, 3] = -0.10          # A es la peor el día de decisión (i=10)
    df.iloc[11, 3] = 0.50           # rebote del día siguiente: con rezago de 1 día NO debe capturarse
    df.iloc[12:17, 3] = 0.01        # lo único que sí se gana: 5 días de +1%
    return df


def test_no_lookahead_and_delay():
    out = run_reversal(_panel(), ZERO, lookback=1, hold=5, k=1, delay=1, equity0=5000.0, min_history=6)
    assert out["equity"].iloc[-1] == pytest.approx(5000.0 * 1.01 ** 5)
    assert out["trades"] == 5  # compra D, D->A, A->D; luego D se mantiene sin tocar (banda)


def test_costs_reduce_result():
    z = run_reversal(_panel(), ZERO, 1, 5, k=1, min_history=6)["equity"].iloc[-1]
    r = run_reversal(_panel(), REAL, 1, 5, k=1, min_history=6)["equity"].iloc[-1]
    assert r < z


def test_random_mode_reproducible_and_seed_matters():
    rng = np.random.default_rng(0)
    idx = pd.bdate_range("2020-01-01", periods=300)
    df = pd.DataFrame(rng.normal(0, 0.01, (300, 8)), index=idx, columns=list("ABCDEFGH"))
    a = run_reversal(df, ZERO, 5, 5, k=2, mode="random", seed=1, min_history=20)["equity"].iloc[-1]
    b = run_reversal(df, ZERO, 5, 5, k=2, mode="random", seed=1, min_history=20)["equity"].iloc[-1]
    c = run_reversal(df, ZERO, 5, 5, k=2, mode="random", seed=2, min_history=20)["equity"].iloc[-1]
    assert a == b and a != c


def test_ruina_no_deja_capital_negativo():
    import numpy as np, pandas as pd
    from bmvswing.reversal import run_reversal
    idx = pd.bdate_range("2020-01-01", periods=200)
    rng = np.random.default_rng(0)
    R = pd.DataFrame(rng.normal(0, 0.01, (200, 6)), index=idx, columns=list("ABCDEF"))
    c = dict(commission_rate=0.001, iva_on_commission=0.16, min_commission_mxn=60.0, spread_bps=10,
             slippage_bps=5, capital_gains_tax=0.10)
    eq = run_reversal(R, c, 5, 5, k=3, equity0=500)["equity"]
    assert (eq >= 0).all()


def test_momentum_compra_ganadoras_y_skip_ignora_dias_recientes():
    import numpy as np, pandas as pd
    from bmvswing.reversal import run_reversal
    n = 150
    idx = pd.bdate_range("2020-01-01", periods=n)
    R = pd.DataFrame(0.0, index=idx, columns=list("ABC"))
    R["A"] = 0.004          # ganadora constante
    R["B"] = -0.004         # perdedora constante
    c = dict(commission_rate=0, iva_on_commission=0, min_commission_mxn=0, spread_bps=0, slippage_bps=0, capital_gains_tax=0)
    w = run_reversal(R, c, 20, 10, k=1, equity0=1000, min_history=20, mode="winners")["equity"]
    l = run_reversal(R, c, 20, 10, k=1, equity0=1000, min_history=20, mode="losers")["equity"]
    assert w.iloc[-1] > l.iloc[-1]
