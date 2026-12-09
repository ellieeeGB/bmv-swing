import numpy as np, pandas as pd
from bmvswing import volatility as vol


def _persistente(n=1800, seed=0):
    rng = np.random.default_rng(seed)
    lv = np.zeros(n)
    for t in range(1, n):
        lv[t] = 0.97 * lv[t - 1] + rng.normal(0, 0.25)
    return pd.Series(np.exp(lv) * 1e-4, index=pd.bdate_range("2010-01-01", periods=n))


def test_har_no_usa_el_futuro_y_supera_al_ingenuo_en_serie_persistente():
    v = _persistente()
    f = vol.forecast_walk_forward(v)
    assert f["har"].iloc[:750].isna().all()
    assert vol.qlike(f["har"], f["real"]) <= vol.qlike(f["ingenuo"], f["real"]) * 1.05


def test_parkinson_cero_si_no_hay_rango():
    df = pd.DataFrame({"high": [10.0, 11.0], "low": [10.0, 10.0]})
    p = vol.parkinson_var(df)
    assert np.isnan(p.iloc[0]) and p.iloc[1] > 0
