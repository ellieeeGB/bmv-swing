"""Canasta con pesos ponderados y rebalanceo periódico; costo proporcional a la rotación (sin impuesto: aproximación).
`weights_fn(i)` devuelve pesos objetivo (suman 1) usando solo información hasta el cierre de i; se ejecutan en i+1."""
from __future__ import annotations

import numpy as np
import pandas as pd


def run_basket(rets: pd.DataFrame, target: pd.DataFrame, every: int = 21, one_way_bps: float = 40.0, equity0: float = 5000.0) -> dict:
    """`target`: pesos objetivo por día (misma forma que rets; filas que suman 1 o NaN). Rebalancea cada `every` días
    con los pesos del día anterior (sin mirar el futuro)."""
    R = rets.fillna(0.0).to_numpy(); T = target.shift(1).to_numpy()
    n, m = R.shape
    w = np.zeros(m); eq = equity0; out = np.empty(n); turn = 0.0
    for t in range(n):
        if t % every == 0 and not np.isnan(T[t]).all():
            tw = np.nan_to_num(T[t]); s = tw.sum()
            if s > 0:
                tw = tw / s
                tv = np.abs(tw - w).sum()
                eq *= 1 - tv * one_way_bps / 1e4; turn += tv; w = tw
        g = (w * R[t]).sum()
        eq *= 1 + g
        if 1 + g > 0:
            w = w * (1 + R[t]) / (1 + g)
        out[t] = eq
    return {"equity": pd.Series(out, index=rets.index), "turnover_annual": turn / (n / 252)}
