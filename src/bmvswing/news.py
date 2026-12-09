"""Señal de noticias: funciones puras (sin red) para agregar tono por día sin mirar el futuro.

Esquema de un artículo (dict o fila): ts_utc (publicación), source, url, title, tone (float, ya clasificado con un
modelo CONGELADO), entities (lista de tickers/nombres). Regla punto-en-el-tiempo: un artículo publicado después del
cierre de la BMV (15:00 hora CDMX) solo puede usarse en la sesión SIGUIENTE; y la decisión de t usa solo datos <= cierre de t.
"""
from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd

CLOSE_HOUR_MX = 15  # la BMV cierra ~15:00 hora de CDMX


def dedup(df: pd.DataFrame, title_col: str = "title", window_hours: int = 48) -> pd.DataFrame:
    """Quita republicaciones: mismo título normalizado dentro de `window_hours` (conserva la primera)."""
    d = df.copy()
    d["_k"] = d[title_col].str.lower().str.replace(r"\W+", " ", regex=True).str.strip().map(lambda s: hashlib.md5(s.encode()).hexdigest())
    d = d.sort_values("ts_utc")
    keep = []
    last: dict[str, pd.Timestamp] = {}
    for i, (k, ts) in zip(d.index, zip(d["_k"], d["ts_utc"])):
        if k in last and (ts - last[k]) < pd.Timedelta(hours=window_hours):
            continue
        last[k] = ts
        keep.append(i)
    return d.loc[keep].drop(columns="_k")


def session_date(ts_utc: pd.Series, tz: str = "America/Mexico_City") -> pd.Series:
    """Sesión de la BMV a la que puede afectar el artículo: misma fecha si salió antes del cierre; si no, el día siguiente."""
    loc = pd.to_datetime(ts_utc, utc=True).dt.tz_convert(tz)
    d = loc.dt.normalize().dt.tz_localize(None)
    return d.where(loc.dt.hour < CLOSE_HOUR_MX, d + pd.Timedelta(days=1))


def daily_tone(df: pd.DataFrame, min_articles: int = 3) -> pd.DataFrame:
    """Tono medio y volumen por sesión (NaN si hay menos de `min_articles`)."""
    d = df.assign(sesion=session_date(df["ts_utc"]))
    g = d.groupby("sesion")["tone"].agg(["mean", "count"]).rename(columns={"mean": "tono", "count": "n"})
    g.loc[g["n"] < min_articles, "tono"] = np.nan
    return g


def tone_zscore(tone: pd.Series, window: int = 60, min_periods: int = 30) -> pd.Series:
    """z-score del tono contra su propia historia PREVIA (desplazada 1 día: sin mirar el futuro ni el propio día)."""
    mu = tone.rolling(window, min_periods=min_periods).mean().shift(1)
    sd = tone.rolling(window, min_periods=min_periods).std().shift(1)
    return (tone - mu) / sd
