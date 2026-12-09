"""Reversión de corto plazo, solo largo, con costos e impuestos.

Cada `hold` días se compran las `k` emisoras con peor retorno de los últimos `lookback` días (entre las elegibles) y
se mantienen hasta el siguiente rebalanceo. La señal se calcula al cierre de t y se ejecuta al cierre de t+`delay`
(rezago de 1 día por defecto: no se captura el rebote del propio cierre que generó la señal).
Supuestos: acciones fraccionarias; las ya compradas que siguen elegidas no se tocan si su peso está dentro de 10%
de lo objetivo; el impuesto se cobra sobre la ganancia positiva realizada de cada venta (pérdidas no compensan).
`mode="random"` elige emisoras al azar con la misma mecánica: es el placebo que separa "saber elegir" de "estar invertido".
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .costs import one_way_cost

BAND = 0.10


def run_reversal(rets: pd.DataFrame, c: dict, lookback: int, hold: int, k: int = 3, delay: int = 1,
                 equity0: float = 5000.0, min_history: int = 60, mode: str = "losers", seed: int = 0, skip: int = 0,
                 eligible: pd.DataFrame | None = None) -> dict:
    """`mode`: "losers" (reversión), "winners" (momentum) o "random" (placebo). `skip`: días recientes que se ignoran
    en la señal (momentum 12-1 usa lookback=252, skip=21)."""
    R = rets.to_numpy(dtype=float)
    n, m = R.shape
    valid = ~np.isnan(R)
    score = np.log1p(np.where(valid, R, np.nan))
    score = pd.DataFrame(score).rolling(lookback, min_periods=lookback).sum().shift(skip).to_numpy()
    elig = pd.DataFrame(valid.astype(float)).rolling(min_history, min_periods=min_history).sum().to_numpy() == min_history
    ok_row = elig & ~np.isnan(score)
    if eligible is not None:   # universo punto-en-el-tiempo (ver data.rolling_liquidity_mask)
        ok_row = ok_row & eligible.reindex(index=rets.index, columns=rets.columns).fillna(False).to_numpy(dtype=bool)
    cnt = ok_row.sum(axis=1)
    start = next((i for i in range(n) if cnt[i] >= k), None)
    if start is None:
        raise ValueError("nunca hay suficientes emisoras elegibles")
    trade_day = {i + delay: i for i in range(start, n, hold) if i + delay < n}

    rng = np.random.default_rng(seed)
    tax = c.get("capital_gains_tax", 0.0)
    values, basis, cash = np.zeros(m), np.zeros(m), equity0
    eq = np.empty(n)
    trades, turnover = 0, 0.0
    for t in range(n):
        values *= 1.0 + np.where(valid[t], R[t], 0.0)
        i = trade_day.get(t)
        if i is not None:
            idx = np.flatnonzero(ok_row[i])
            if len(idx) >= k:
                if mode == "losers":
                    pick = idx[np.argsort(score[i, idx], kind="stable")[:k]]
                elif mode == "winners":
                    pick = idx[np.argsort(-score[i, idx], kind="stable")[:k]]
                elif mode == "random":
                    pick = rng.choice(idx, size=k, replace=False)
                else:
                    raise ValueError(mode)
                total = values.sum() + cash
                target = np.zeros(m)
                target[pick] = total / k
                for j in pick:  # banda: lo ya comprado y cercano al objetivo no se toca
                    if values[j] > 0 and abs(target[j] - values[j]) < BAND * target[j]:
                        target[j] = values[j]
                costs_total = tax_total = 0.0
                for j in np.flatnonzero(np.abs(target - values) > 1e-9):
                    diff = target[j] - values[j]
                    notional = abs(diff)
                    costs_total += one_way_cost(notional, c)
                    trades += 1
                    turnover += notional
                    if diff < 0:
                        frac = notional / values[j]
                        realized = notional - basis[j] * frac
                        if realized > 0:
                            tax_total += tax * realized
                        basis[j] *= 1.0 - frac
                    else:
                        basis[j] += notional
                    cash -= diff
                    values[j] = target[j]
                cash -= costs_total + tax_total
                if cash < 0:  # costos mayores al efectivo: se reduce la cartera proporcionalmente
                    s = values.sum()
                    f = (s + cash) / s
                    values *= f
                    basis *= f
                    cash = 0.0
        eq[t] = values.sum() + cash
    final = cash  # liquidación al final para comparar con una estrategia que ya cerró
    for j in np.flatnonzero(values > 0):
        final += values[j] - one_way_cost(values[j], c) - tax * max(values[j] - basis[j], 0.0)
    eq[-1] = final
    # Ruina: una vez que el capital llega a 0 o menos, no se recupera ni queda negativo.
    below = np.flatnonzero(eq <= 0)
    if below.size:
        eq[below[0]:] = 0.0
    return {"equity": pd.Series(eq, index=rets.index), "trades": trades, "turnover": turnover}
