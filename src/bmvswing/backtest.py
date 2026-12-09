"""Motor de backtest sencillo (una posición larga/fuera) con costos e impuestos.

Supuestos: acciones fraccionarias, el 100% del capital entra y sale; la señal observada al cierre de t
se ejecuta con el retorno de t+1 (sin mirar el futuro); costos de cada pata con `costs.one_way_cost`;
retención de impuesto sobre la ganancia positiva de cada operación al cerrarla.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .costs import one_way_cost


def _simulate(ret: np.ndarray, hold: np.ndarray, c: dict, equity0: float):
    n = len(ret)
    eq = np.empty(n)
    equity, invested, entry_value, trades = equity0, False, 0.0, 0
    tax = c.get("capital_gains_tax", 0.0)
    for t in range(n):
        if hold[t] and not invested:
            equity -= one_way_cost(equity, c)
            entry_value, invested = equity, True
        if invested:
            equity *= 1.0 + ret[t]
            if t == n - 1 or not hold[t + 1]:
                equity -= one_way_cost(equity, c)
                gain = equity - entry_value
                if gain > 0:
                    equity -= tax * gain
                invested = False
                trades += 1
        eq[t] = equity
    return eq, trades


def run_long_flat(ret: pd.Series, position: pd.Series, c: dict, equity0: float = 5000.0) -> dict:
    """`position` (0/1) es la decisión al cierre de t; se mantiene durante t+1."""
    ret = ret.dropna()
    pos = position.reindex(ret.index).shift(1).fillna(0).astype(bool).to_numpy()
    eq, trades = _simulate(ret.to_numpy(), pos, c, equity0)
    return {"equity": pd.Series(eq, index=ret.index), "trades": trades, "exposure": float(pos.mean())}


def metrics(equity: pd.Series) -> dict:
    r = equity.pct_change().dropna()
    years = len(r) / 252
    sd = r.std()
    return {
        "final": float(equity.iloc[-1]),
        "cagr": float((equity.iloc[-1] / equity.iloc[0]) ** (1 / years) - 1) if years > 0 else float("nan"),
        "vol": float(sd * np.sqrt(252)),
        "sharpe": float(r.mean() / sd * np.sqrt(252)) if sd > 0 else float("nan"),  # sin tasa libre de riesgo
        "max_dd": float((equity / equity.cummax() - 1).min()),
    }


def placebo(ret: pd.Series, exposure: float, mean_hold: float, c: dict, equity0: float = 5000.0,
            n_sims: int = 300, seed: int = 0) -> list[dict]:
    """Estrategias de entrada aleatoria con la misma exposición y duración media: distribución nula."""
    ret = ret.dropna()
    r = ret.to_numpy()
    n = len(r)
    p_exit = 1.0 / mean_hold
    p_enter = exposure * p_exit / (1.0 - exposure)
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n_sims):
        u = rng.random(n)
        hold = np.zeros(n, dtype=bool)
        state = False
        for t in range(n):
            state = (u[t] < p_enter) if not state else (u[t] >= p_exit)
            hold[t] = state
        eq, _ = _simulate(r, hold, c, equity0)
        out.append(metrics(pd.Series(eq, index=ret.index)))
    return out


def variance_ratio(r: np.ndarray, q: int) -> float:
    """Razón de varianzas de Lo-MacKinlay (sin prueba de significancia): ~1 si es paseo aleatorio."""
    r = np.asarray(r, dtype=float)
    s = np.convolve(r, np.ones(q), "valid")
    return float(np.var(s, ddof=1) / (q * np.var(r, ddof=1)))


def variance_ratio_z(r: np.ndarray, q: int) -> float:
    """Estadístico z robusto a heterocedasticidad de Lo-MacKinlay (~N(0,1) bajo paseo aleatorio)."""
    r = np.asarray(r, dtype=float)
    T = len(r)
    x = r - r.mean()
    denom = (x ** 2).sum() ** 2
    theta = 0.0
    for k in range(1, q):
        delta = T * (x[k:] ** 2 * x[:-k] ** 2).sum() / denom
        theta += (2.0 * (q - k) / q) ** 2 * delta
    return float(np.sqrt(T) * (variance_ratio(r, q) - 1.0) / np.sqrt(theta))
