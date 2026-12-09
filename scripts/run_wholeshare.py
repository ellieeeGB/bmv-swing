"""E15: ¿cuánto cuesta operar con ACCIONES ENTERAS y 5,000 MXN (y con T+1 conservador) frente a la canasta fraccionaria ideal?
Misma regla del paper trading (top N por liquidez previa, igual peso, rebalanceo cada 21 sesiones, banda 15%, mínimo 300 MXN,
relleno al cierre siguiente) sobre el histórico de ENTRENAMIENTO (desde 2013). Variante T+1: las compras se rellenan un día
después de las ventas (peor caso: el producto de la venta aún no liquida). 3 corridas = 3 pruebas nuevas en el registro."""
import sys, warnings
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from bmvswing import backtest as bt, data, paper
from bmvswing.config import load_config
from bmvswing.basket import run_basket
cfg = load_config(); c = cfg["costs"]; cap = float(cfg["capital_mxn"])
frames = {}
for p in sorted((ROOT / "data/raw").glob("*.csv")):
    if p.stem == "ranking": continue
    df = data.train_slice(data.load(ROOT / "data/raw", p.stem), cfg)
    if not data.stale_reason(df): frames[p.stem] = df
close = pd.DataFrame({t: f["close"] for t, f in frames.items()}).sort_index()
div = pd.DataFrame({t: f["dividend"].fillna(0.0) for t, f in frames.items()}).sort_index()
dv = pd.DataFrame({t: f["close"] * f["volume"] for t, f in frames.items()}).sort_index()
liq = dv.rolling(250, min_periods=120).median().shift(1)   # liquidez PREVIA (sin mirar el futuro)
idx = close.index[close.index >= "2013-01-01"]


def simulate(n_top, t1_buys=False, every=21):
    S = paper.new_state(cap); eqs = []; buys_later = []
    for k, d in enumerate(idx):
        px = {t: float(v) for t, v in close.loc[d].dropna().items()}
        paper.apply_dividends(S, "shares", div.loc[d].to_dict())
        if S["pending"]:
            paper.fill_pending(S, px, c, 0.0)
        if buys_later and buys_later[0][0] == k:
            S["pending"] = buys_later.pop(0)[1]; paper.fill_pending(S, px, c, 0.0); S["pending"] = []
        eqs.append(paper.equity(S, px))
        if k % every == 0 and k > 0 and not S["pending"] and not buys_later and k + 2 < len(idx):
            l = liq.loc[d].dropna(); l = l[l.index.isin(px)]
            if len(l) >= n_top:
                w = paper.target_weights(l, n_top)
                orders = paper.orders_from_targets(S, px, w)
                if t1_buys:
                    S["pending"] = [o for o in orders if o["side"] == "SELL"]
                    b = [o for o in orders if o["side"] == "BUY"]
                    if b: buys_later.append((k + 2, b))
                else:
                    S["pending"] = orders
    return pd.Series(eqs, index=idx)


def frac(n_top):
    R = ((close + div) / close.shift(1) - 1.0).loc[idx]
    L = liq.loc[idx]
    T = pd.DataFrame(0.0, index=idx, columns=close.columns)
    for d in idx:
        l = L.loc[d].dropna().sort_values(ascending=False).index[:n_top]
        if len(l) == n_top: T.loc[d, l] = 1 / n_top
    return run_basket(R, T, every=21, one_way_bps=39.0, equity0=cap)["equity"]


out = {}
for name, s in {"fraccionaria N=8 (ideal)": frac(8), "acciones enteras N=8": simulate(8), "enteras N=8 + compras T+1": simulate(8, True)}.items():
    out[name] = bt.metrics(s)
pd.set_option("display.float_format", lambda x: f"{x:,.3f}"); pd.set_option("display.width", 200)
print(pd.DataFrame(out).T)
