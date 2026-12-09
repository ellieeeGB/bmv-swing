"""Control de riesgo por volatilidad (vol targeting) sobre una serie de retornos ya neta de costos internos.

exposición_t = min(max_exposure, vol_objetivo / vol_realizada_20d), calculada con datos hasta t-1 y revisada cada
`every` días (poco recambio). El resto va en efectivo (sin rendimiento: SUPUESTO conservador). Cada cambio de exposición
paga `one_way_bps` sobre el monto movido. Respaldo: Moreira & Muir (2017); Harvey et al. (2018) "The impact of volatility targeting".
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def vol_target(ret: pd.Series, target_vol: float, window: int = 20, every: int = 21, max_exposure: float = 1.0,
               one_way_bps: float = 15.0, equity0: float = 5000.0) -> dict:
    vol = ret.rolling(window, min_periods=window).std().shift(1) * np.sqrt(252)
    expo = (target_vol / vol).clip(upper=max_exposure)
    held = expo.copy()
    last = np.nan
    vals = []
    for i, (d, e) in enumerate(expo.items()):
        if np.isnan(last) or i % every == 0:
            last = e if not np.isnan(e) else (last if not np.isnan(last) else 0.0)
        vals.append(last)
    held = pd.Series(vals, index=ret.index).fillna(0.0)
    turn = held.diff().abs().fillna(held.abs())
    net = held * ret - turn * one_way_bps / 1e4
    eq = equity0 * (1 + net).cumprod()
    return {"equity": eq, "exposure": held, "turnover_annual": float(turn.sum() / (len(ret) / 252))}
