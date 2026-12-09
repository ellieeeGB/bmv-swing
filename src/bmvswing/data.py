"""Datos de precios BMV: limpieza, congelado con huella y retornos.

Fuente: Yahoo Finance (no oficial). Su 'Close' ya viene ajustado por splits pero NO por dividendos;
los dividendos se guardan aparte y los retornos totales se calculan aquí, así el histórico
no cambia con cada dividendo nuevo.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

import pandas as pd

COLS = {"Open": "open", "High": "high", "Low": "low", "Close": "close",
        "Volume": "volume", "Dividends": "dividend", "Stock Splits": "split"}


def clean_history(h: pd.DataFrame, today: dt.date) -> pd.DataFrame:
    """Normaliza columnas e índice (fechas sin zona) y descarta la barra de hoy y futuras (incompletas)."""
    df = h.rename(columns=COLS)[list(COLS.values())].copy()
    idx = pd.DatetimeIndex(df.index)
    if idx.tz is not None:
        idx = idx.tz_localize(None)
    df.index = idx.normalize()
    df.index.name = "date"
    df = df[~df.index.duplicated(keep="last")].sort_index()
    df = df[df["close"].notna()]
    return df[df.index < pd.Timestamp(today)]


def daily_returns(df: pd.DataFrame) -> pd.Series:
    """Retorno total diario: (cierre + dividendo del día ex) / cierre previo - 1."""
    prev = df["close"].shift(1)
    return ((df["close"] + df["dividend"].fillna(0.0)) / prev - 1.0).dropna()


def median_traded_value(df: pd.DataFrame, window: int = 250) -> float:
    """Mediana del monto operado (cierre x volumen) en MXN de los últimos `window` días."""
    t = (df["close"] * df["volume"]).tail(window)
    return float(t.median()) if len(t) else 0.0


def select_liquid(frames: dict[str, pd.DataFrame], n: int, min_rows: int) -> list[str]:
    ok = {k: v for k, v in frames.items() if len(v) >= min_rows}
    return sorted(ok, key=lambda k: median_traded_value(ok[k]), reverse=True)[:n]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def freeze(frames: dict[str, pd.DataFrame], out_dir: Path, source: str, today: dt.date) -> dict:
    """Guarda un CSV por emisora y un MANIFEST.json con huella sha256. Las copias congeladas no se editan."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    files = {}
    for tk, df in frames.items():
        p = out_dir / f"{tk}.csv"
        df.to_csv(p)
        files[tk] = {"rows": int(len(df)), "first": str(df.index[0].date()),
                     "last": str(df.index[-1].date()), "sha256": _sha256(p)}
    manifest = {"source": source, "downloaded_on": str(today), "files": files}
    (out_dir / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    return manifest


def verify(out_dir: Path) -> None:
    """Lanza ValueError si algún CSV cambió desde que se congeló."""
    out_dir = Path(out_dir)
    m = json.loads((out_dir / "MANIFEST.json").read_text())
    for tk, info in m["files"].items():
        if _sha256(out_dir / f"{tk}.csv") != info["sha256"]:
            raise ValueError(f"{tk}: el archivo cambió desde el congelado")


def load(out_dir: Path, ticker: str) -> pd.DataFrame:
    verify(out_dir)
    return pd.read_csv(Path(out_dir) / f"{ticker}.csv", index_col="date", parse_dates=True)


def train_slice(df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Recorta a la ventana de entrenamiento/validación. Todo análisis exploratorio pasa por aquí:
    así los datos de la caja ciega (2025-01-01 en adelante) no se tocan por accidente."""
    s = cfg["splits"]
    return df.loc[s["train_start"]: s["train_end"]]


def splice(old: pd.DataFrame, new: pd.DataFrame, min_volume: float = 1e6, window: int = 20,
           max_gap_pct: float = 0.03) -> tuple[pd.DataFrame, pd.Timestamp]:
    """Une la serie líquida anterior (`old`) con la nueva (`new`) a partir del primer día en que `new`
    opera con volumen mediano > min_volume. Se niega a unir si no hay continuidad de precio o si `old`
    tampoco era líquida (para no pegar datos que no corresponden al mismo instrumento)."""
    v = new["volume"].rolling(window).median()
    hit = v[v > min_volume]
    if hit.empty:
        raise ValueError("la serie nueva nunca alcanza el volumen mínimo")
    switch = hit.index[0]
    old_part = old[old.index < switch]
    new_part = new[new.index >= switch]
    if old_part.empty:
        raise ValueError("la serie anterior no tiene datos antes del cambio")
    if old_part["volume"].tail(250).median() <= min_volume:
        raise ValueError("la serie anterior tampoco era líquida antes del cambio")
    gap = float(new_part["close"].iloc[0] / old_part["close"].iloc[-1] - 1.0)
    if abs(gap) > max_gap_pct:
        raise ValueError(f"discontinuidad de precio en la unión: {gap:+.2%}")
    return pd.concat([old_part, new_part]), switch


def amend(out_dir: Path, ticker: str, df: pd.DataFrame, reason: str, today: dt.date) -> None:
    """Reemplaza un archivo congelado dejando constancia (razón y fecha) en el MANIFEST."""
    out_dir = Path(out_dir)
    m = json.loads((out_dir / "MANIFEST.json").read_text())
    p = out_dir / f"{ticker}.csv"
    df.to_csv(p)
    m["files"][ticker] = {"rows": int(len(df)), "first": str(df.index[0].date()),
                          "last": str(df.index[-1].date()), "sha256": _sha256(p)}
    m.setdefault("amendments", []).append({"ticker": ticker, "date": str(today), "reason": reason})
    (out_dir / "MANIFEST.json").write_text(json.dumps(m, indent=2, ensure_ascii=False))


def stale_reason(df: pd.DataFrame, max_flat: float = 0.10, max_zero_volume: float = 0.05) -> str | None:
    """Devuelve la razón si la serie parece estancada o ilíquida (precios repetidos / volumen cero), si no None.
    Una serie así fabrica autocorrelación falsa y no es operable; se excluye, no se repara a ojo."""
    flat = float((df["close"].diff() == 0).mean())
    zero = float((df["volume"] == 0).mean())
    if flat > max_flat:
        return f"{flat:.0%} de días con el mismo cierre"
    if zero > max_zero_volume:
        return f"{zero:.0%} de días con volumen cero"
    return None


def rolling_liquidity_mask(frames: dict[str, pd.DataFrame], n_top: int, window: int = 250,
                           min_periods: int = 120) -> pd.DataFrame:
    """Universo SIN mirar el futuro: cada día, las `n_top` emisoras con mayor valor operado mediano de la ventana
    previa (desplazada 1 día). Corrige la selección por liquidez de 2026. No corrige el sesgo de supervivencia
    (solo hay emisoras que cotizan hoy)."""
    tv = pd.DataFrame({t: (f["close"] * f["volume"]) for t, f in frames.items()}).sort_index()
    med = tv.rolling(window, min_periods=min_periods).median().shift(1)
    rank = med.rank(axis=1, ascending=False, method="first")
    return (rank <= n_top) & med.notna()
