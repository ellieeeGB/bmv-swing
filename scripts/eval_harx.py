"""E16: HAR vs HAR-X (tono GKG semanal) en la ventana de ENTRENAMIENTO (<=2024-12-31). No toca la caja ciega.
Prueba: QLIKE walk-forward + Diebold-Mariano (Newey-West, lag h-1). Criterio D23: t>3 y consistencia entre emisoras."""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bmvswing import data as D
from bmvswing.volatility import parkinson_var, har_features

H, MIN_TRAIN, REFIT, END = 5, 500, 63, "2024-12-31"
g = pd.read_csv(ROOT / "data/news/features_gkg.csv", parse_dates=["sesion"])
g = g[g.sesion <= END]

def tone_feature(idx, sub):
    """Tono semanal (5 sesiones) ponderado por n, solo con info <= t; estandarizado con media/desv. expandidas pasadas."""
    s = sub.groupby("sesion").apply(lambda d: pd.Series({"tn": (d.tono * d.n).sum(), "n": d.n.sum()}), include_groups=False)
    s = s.reindex(idx).fillna(0.0)
    num, den = s.tn.rolling(5, min_periods=1).sum(), s.n.rolling(5, min_periods=1).sum()
    z = (num / den.where(den > 0)).astype(float)
    mu, sd = z.expanding(60).mean().shift(1), z.expanding(60).std().shift(1)
    return ((z - mu) / sd).fillna(0.0).clip(-4, 4)          # 0 = sin noticias / neutro

def walk(X, y, cols, start):
    out = pd.Series(np.nan, index=X.index); beta = None
    pos = X.index.get_indexer([start], method="bfill")[0] + MIN_TRAIN
    for i in range(pos, len(X)):
        if beta is None or (i - pos) % REFIT == 0:
            j = i - H
            tr = pd.concat([X.iloc[:j + 1][cols], y.iloc[:j + 1]], axis=1).dropna()
            tr = tr[tr.index >= start]
            if len(tr) < 200: continue
            A = np.c_[np.ones(len(tr)), tr.iloc[:, :-1].to_numpy()]
            beta = np.linalg.lstsq(A, tr.iloc[:, -1].to_numpy(), rcond=None)[0]
        x = X.iloc[i][cols].to_numpy(dtype=float)
        if beta is not None and not np.isnan(x).any():
            out.iloc[i] = max(float(beta[0] + x @ beta[1:]), 1e-10)
    return out

def ql(f, r):
    q = r / f
    return q - np.log(q) - 1

def dm(d, lag=H - 1):
    d = d.dropna().to_numpy(); n = len(d); m = d.mean(); e = d - m
    v = e @ e / n
    for k in range(1, lag + 1):
        v += 2 * (1 - k / (lag + 1)) * (e[k:] @ e[:-k]) / n
    return m / np.sqrt(v / n), n

def prep(df):
    v = parkinson_var(df).dropna()
    v = v[v > 0]
    X = har_features(v)
    y = v[::-1].rolling(H, min_periods=H - 1).mean()[::-1].shift(-1)
    return X, y

start = pd.Timestamp("2015-03-01")
tick = sorted(g.ticker.unique())
mk = {}; rows = []
raw = {t: D.load(ROOT / "data/raw", t.replace(".MX", "")) if False else None for t in []}
for t in tick:
    p = ROOT / "data/raw" / f"{t}.csv"
    if not p.exists(): continue
    df = pd.read_csv(p, parse_dates=["date"]).set_index("date"); df = df[df.index <= END]
    mk[t] = df

def run(name, X, y, z):
    X = X.copy(); X["z"] = z.reindex(X.index).fillna(0.0); X["az"] = X["z"].abs()
    base = walk(X, y, ["d", "w", "m"], start)
    hx = walk(X, y, ["d", "w", "m", "z", "az"], start)
    d = (ql(base, y) - ql(hx, y)).dropna()          # >0: HAR-X mejor
    t, n = dm(d)
    return dict(serie=name, n=n, qlike_har=ql(base, y).dropna().mean(), qlike_harx=ql(hx, y).dropna().mean(), dm_t=t)

for t, df in mk.items():
    X, y = prep(df)
    rows.append(run(t, X, y, tone_feature(X.index, g[g.ticker == t])))
# mercado: tono agregado de todas las emisoras vs. varianza media del canasto (sin MERCADO)
vs = pd.concat({t: parkinson_var(df) for t, df in mk.items()}, axis=1)
vs = vs[vs.index >= "2014-01-01"]
mkt = vs.where(vs > 0).mean(axis=1, skipna=True).dropna()
Xm = har_features(mkt); ym = mkt[::-1].rolling(H, min_periods=H - 1).mean()[::-1].shift(-1)
rows.append(run("MERCADO(canasto)", Xm, ym, tone_feature(Xm.index, g)))
res = pd.DataFrame(rows)
liquid = ["CEMEXCPO.MX", "BIMBOA.MX", "WALMEX.MX", "GFNORTEO.MX", "PE&OLES.MX"]
pd.set_option("display.width", 160)
print(res.round(4).to_string(index=False))
print("\ntrials nuevos:", len(res), "| emisoras con t>3:", int((res.dm_t > 3).sum()), "| con t<-3:", int((res.dm_t < -3).sum()))
res.to_csv(ROOT / "reports/e16_harx.csv", index=False)
