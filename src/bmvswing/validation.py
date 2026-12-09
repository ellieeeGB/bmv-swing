"""Validación estadística honesta: Sharpe probabilístico (PSR), Sharpe deflactado (DSR) y PBO.

Fuentes: Bailey & López de Prado (2014) "The Deflated Sharpe Ratio" (SSRN 2460551);
Bailey, Borwein, López de Prado & Zhu (2017) "The Probability of Backtest Overfitting" (SSRN 2326253).
Los Sharpe aquí son POR PERIODO (no anualizados), como pide la fórmula.
"""
from __future__ import annotations

from itertools import combinations
from math import comb

import numpy as np
from scipy.stats import norm

EULER_GAMMA = 0.5772156649015329


def sharpe(r: np.ndarray) -> float:
    r = np.asarray(r, float)
    sd = r.std(ddof=1)
    return float(r.mean() / sd) if sd > 0 else float("nan")


def _moments(r: np.ndarray) -> tuple[float, float]:
    r = np.asarray(r, float)
    z = (r - r.mean()) / r.std(ddof=0)
    return float((z**3).mean()), float((z**4).mean())  # asimetría, curtosis (no exceso)


def psr(r: np.ndarray, sr_benchmark: float = 0.0) -> float:
    """Prob. de que el Sharpe verdadero supere `sr_benchmark`, con asimetría y curtosis."""
    r = np.asarray(r, float)
    t = len(r)
    sr = sharpe(r)
    g3, g4 = _moments(r)
    den = np.sqrt(1 - g3 * sr + (g4 - 1) / 4 * sr**2)
    return float(norm.cdf((sr - sr_benchmark) * np.sqrt(t - 1) / den))


def expected_max_sharpe(n_trials: int, var_sr: float) -> float:
    """Sharpe máximo esperado por puro azar entre `n_trials` pruebas independientes con varianza `var_sr`."""
    if n_trials < 2:
        return 0.0
    return float(np.sqrt(var_sr) * ((1 - EULER_GAMMA) * norm.ppf(1 - 1 / n_trials)
                                    + EULER_GAMMA * norm.ppf(1 - 1 / (n_trials * np.e))))


def dsr(r: np.ndarray, n_trials: int, var_sr_trials: float) -> float:
    """PSR contra el Sharpe esperado del mejor de `n_trials` intentos. >0.95 = evidencia razonable."""
    return psr(r, expected_max_sharpe(n_trials, var_sr_trials))


def min_backtest_length(n_trials: int, target_sr_annual: float = 1.0) -> float:
    """Años mínimos para que un Sharpe anual `target` no sea explicable por azar entre n_trials (aprox. BLdP 2014)."""
    e = expected_max_sharpe(n_trials, 1.0)
    return float((e / target_sr_annual) ** 2)


def pbo(returns: np.ndarray, n_blocks: int = 8, max_combos: int = 2000, seed: int = 0) -> dict:
    """Probability of Backtest Overfitting por CSCV. `returns`: matriz T x N (N variantes de estrategia).

    PBO = P(la mejor variante en muestra queda por debajo de la mediana fuera de muestra).
    """
    m = np.asarray(returns, float)
    t, n = m.shape
    if n < 2 or n_blocks % 2 or t < n_blocks * 2:
        raise ValueError("Se necesitan >=2 variantes, n_blocks par y suficientes filas")
    blocks = np.array_split(np.arange(t), n_blocks)
    idx = list(combinations(range(n_blocks), n_blocks // 2))
    if len(idx) > max_combos:
        rng = np.random.default_rng(seed)
        idx = [idx[i] for i in rng.choice(len(idx), max_combos, replace=False)]
    logits = []
    for tr in idx:
        te = [b for b in range(n_blocks) if b not in tr]
        r_is = m[np.concatenate([blocks[b] for b in tr])]
        r_oos = m[np.concatenate([blocks[b] for b in te])]
        sr_is = r_is.mean(0) / np.where(r_is.std(0, ddof=1) > 0, r_is.std(0, ddof=1), np.nan)
        sr_oos = r_oos.mean(0) / np.where(r_oos.std(0, ddof=1) > 0, r_oos.std(0, ddof=1), np.nan)
        best = int(np.nanargmax(sr_is))
        rank = (np.sum(sr_oos < sr_oos[best]) + 1) / (n + 1)   # rango relativo en (0,1)
        logits.append(np.log(rank / (1 - rank)))
    logits = np.array(logits)
    return {"pbo": float((logits <= 0).mean()), "n_combos": len(logits), "logits": logits}
