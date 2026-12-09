import datetime as dt
import pandas as pd
import pytest
from bmvswing import data


def _raw(n=6, tz=True):
    idx = pd.bdate_range("2026-12-01", periods=n, tz="America/Mexico_City" if tz else None)
    return pd.DataFrame({"Open": 10.0, "High": 11.0, "Low": 9.0, "Close": [10, 10, 10, 9.5, 9.5, 9.5][:n],
                         "Volume": 1000.0, "Dividends": [0, 0, 0, 0.5, 0, 0][:n], "Stock Splits": 0.0}, index=idx)


def test_clean_drops_today_and_tz():
    h = _raw()
    last = h.index[-1].date()
    df = data.clean_history(h, last)
    assert df.index.tz is None and df.index[-1] < pd.Timestamp(last) and len(df) == len(h) - 1


def test_total_return_adds_dividend():
    df = data.clean_history(_raw(), dt.date(2027, 1, 1))
    r = data.daily_returns(df)
    # día ex-dividendo: precio 10 -> 9.5 con dividendo 0.5 => retorno total 0
    assert r.iloc[2] == pytest.approx(0.0)
    assert r.iloc[0] == pytest.approx(0.0)


def test_freeze_detects_tampering(tmp_path):
    df = data.clean_history(_raw(), dt.date(2027, 1, 1))
    data.freeze({"AAA.MX": df}, tmp_path, "test", dt.date(2027, 1, 1))
    data.verify(tmp_path)
    p = tmp_path / "AAA.MX.csv"
    p.write_text(p.read_text().replace("10.0", "10.1", 1))
    with pytest.raises(ValueError):
        data.verify(tmp_path)


def test_select_liquid_ranks_and_filters():
    a = data.clean_history(_raw(), dt.date(2027, 1, 1))
    b = a.copy(); b["volume"] = 5000.0
    c = a.iloc[:2].copy()
    assert data.select_liquid({"A": a, "B": b, "C": c}, n=2, min_rows=3) == ["B", "A"]


def _series(start, n, price, vol):
    idx = pd.bdate_range(start, periods=n)
    return pd.DataFrame({"open": price, "high": price, "low": price, "close": price, "volume": vol,
                         "dividend": 0.0, "split": 0.0}, index=idx)


def test_splice_joins_and_refuses_bad_inputs():
    old = _series("2020-01-01", 400, 20.0, 5e6)
    new = pd.concat([_series("2021-07-05", 300, 20.2, 0.0).iloc[:100], _series("2021-11-22", 300, 20.2, 8e6)])
    new = new[~new.index.duplicated()]
    out, sw = data.splice(old, new)
    assert out.index.is_monotonic_increasing and not out.index.duplicated().any()
    assert out.index[0] == old.index[0] and sw >= pd.Timestamp("2021-07-05")
    with pytest.raises(ValueError):  # salto de precio en la unión
        data.splice(old, new.assign(close=40.0))
    with pytest.raises(ValueError):  # la serie anterior no era líquida
        data.splice(old.assign(volume=0.0), new)


def test_amend_updates_manifest_and_hash(tmp_path):
    df = data.clean_history(_raw(), dt.date(2027, 1, 1))
    data.freeze({"AAA.MX": df}, tmp_path, "test", dt.date(2027, 1, 1))
    data.amend(tmp_path, "AAA.MX", df.iloc[:-1], "prueba", dt.date(2027, 1, 2))
    data.verify(tmp_path)
    import json
    assert json.loads((tmp_path / "MANIFEST.json").read_text())["amendments"][0]["reason"] == "prueba"


def test_stale_reason_flags_illiquid_only():
    ok = _series("2020-01-01", 300, 10.0, 1e6)
    ok["close"] = 10.0 + 0.01 * pd.Series(range(300), index=ok.index)  # nunca repite cierre
    assert data.stale_reason(ok) is None
    stale = ok.copy()
    stale["close"] = 10.0  # todos los cierres iguales
    assert "mismo cierre" in data.stale_reason(stale)
    assert "volumen cero" in data.stale_reason(ok.assign(volume=0.0))


def test_mascara_liquidez_no_mira_el_futuro():
    import numpy as np, pandas as pd
    from bmvswing.data import rolling_liquidity_mask
    idx = pd.bdate_range("2020-01-01", periods=400)
    a = pd.DataFrame({"close": 10.0, "volume": 1e6}, index=idx)
    b = pd.DataFrame({"close": 10.0, "volume": 1e3}, index=idx)
    b.iloc[300:, 1] = 1e9          # B se vuelve líquida solo al final
    m = rolling_liquidity_mask({"A": a, "B": b}, n_top=1, window=100, min_periods=50)
    assert bool(m["A"].iloc[200]) and not bool(m["B"].iloc[200])
    assert not bool(m["B"].iloc[300])   # el cambio aun no entra a la mediana previa
