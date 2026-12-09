"""E13: canasta (universo punto-en-el-tiempo top 15, rebalanceo 21 d, 40 bps por lado) con pesos igual vs inversa de la
volatilidad pronosticada (HAR) vs inversa de volatilidad ingenua. 2 pruebas nuevas (HAR e ingenua; igual peso es la base)."""
import sys, warnings
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from bmvswing import backtest as bt, basket, data, volatility as vol, validation as val
from bmvswing.config import load_config
cfg = load_config(); c = cfg["costs"]; bps = c["commission_rate"] * (1 + c["iva_on_commission"]) * 1e4 + c["spread_bps"] / 2 + c["slippage_bps"]
rets, frames, har, naive = {}, {}, {}, {}
for p in sorted((ROOT / "data/raw").glob("*.csv")):
    if p.stem == "ranking": continue
    df = data.train_slice(data.load(ROOT / "data/raw", p.stem), cfg)
    if data.stale_reason(df): continue
    rets[p.stem] = data.daily_returns(df); frames[p.stem] = df
    f = vol.forecast_walk_forward(vol.parkinson_var(df)); har[p.stem] = f["har"]; naive[p.stem] = f["ingenuo"]
R = pd.DataFrame(rets).sort_index(); E = data.rolling_liquidity_mask(frames, 15).reindex(R.index).fillna(False)
H, N = pd.DataFrame(har).reindex(R.index), pd.DataFrame(naive).reindex(R.index)
# el pronóstico HAR existe desde el día 750: se compara TODO desde la misma fecha
start = H.dropna(how="all").index[0]
def weights(score):
    w = (1 / np.sqrt(score)).where(E & score.notna()); return w.div(w.sum(axis=1), axis=0)
ew = E.astype(float).where(E); ew = ew.div(ew.sum(axis=1), axis=0)
res, rr = {}, {}
for name, T in (("igual peso", ew), ("inv-vol HAR", weights(H)), ("inv-vol ingenua", weights(N))):
    o = basket.run_basket(R.loc[start:], T.loc[start:], every=21, one_way_bps=bps, equity0=5000)
    res[name] = {**bt.metrics(o["equity"]), "rot_anual": o["turnover_annual"]}; rr[name] = o["equity"].pct_change().dropna().to_numpy()
pd.set_option("display.float_format", lambda x: f"{x:,.3f}"); pd.set_option("display.width", 200)
print(f"Desde {start.date()} hasta {R.index[-1].date()}, costo {bps:.0f} bps por lado\n"); print(pd.DataFrame(res).T)
