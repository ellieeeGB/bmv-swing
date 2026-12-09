"""Pronóstico de volatilidad: HAR (Corsi 2009) sobre volatilidad diaria por rango (Parkinson), con evaluación walk-forward.
Razón (nota 10): la volatilidad SÍ es predecible, a diferencia del precio. Se compara contra la volatilidad móvil ingenua."""
from __future__ import annotations

import numpy as np
import pandas as pd


def parkinson_var(df: pd.DataFrame) -> pd.Series:
    """Varianza diaria por rango alto-bajo (Parkinson 1980); NaN si el rango es cero (día sin operar)."""
    hl = np.log(df["high"] / df["low"])
    v = hl**2 / (4 * np.log(2))
    return v.where(hl > 0)


def har_features(v: pd.Series) -> pd.DataFrame:
    """Predictores HAR en t: varianza de 1 día, media de 5 y de 22 días (datos hasta t)."""
    return pd.DataFrame({"d": v, "w": v.rolling(5, min_periods=3).mean(), "m": v.rolling(22, min_periods=15).mean()})


def forecast_walk_forward(v: pd.Series, horizon: int = 5, min_train: int = 750, refit_every: int = 63) -> pd.DataFrame:
    """Para cada t, pronostica la varianza media de t+1..t+horizon con MCO entrenado solo con objetivos YA observados
    (t' + horizon <= t). Devuelve har, ingenuo (media 22 d) y real."""
    X = har_features(v)
    y = v[::-1].rolling(horizon, min_periods=horizon - 1).mean()[::-1].shift(-1)   # media de t+1..t+h
    out = pd.DataFrame(index=v.index, columns=["har", "ingenuo", "real"], dtype=float)
    out["ingenuo"] = X["m"]; out["real"] = y
    beta = None
    for i in range(min_train, len(v)):
        if beta is None or (i - min_train) % refit_every == 0:
            j = i - horizon                                    # último t' cuyo objetivo ya se conoce en i
            tr = pd.concat([X.iloc[:j + 1], y.iloc[:j + 1]], axis=1).dropna()
            if len(tr) < 200:
                continue
            A = np.c_[np.ones(len(tr)), tr.iloc[:, :3].to_numpy()]
            beta = np.linalg.lstsq(A, tr.iloc[:, 3].to_numpy(), rcond=None)[0]
        x = X.iloc[i].to_numpy()
        if beta is not None and not np.isnan(x).any():
            out.iloc[i, 0] = max(float(beta[0] + x @ beta[1:]), 1e-10)
    return out


def qlike(forecast: pd.Series, real: pd.Series) -> float:
    d = pd.concat([forecast, real], axis=1).dropna()
    d = d[(d.iloc[:, 0] > 0) & (d.iloc[:, 1] > 0)]
    r = d.iloc[:, 1] / d.iloc[:, 0]
    return float((r - np.log(r) - 1).mean())
