"""E11: canasta igual peso (universo punto-en-el-tiempo top 15, rebalanceo 21 d, costos config) con y sin control de
volatilidad (objetivo 10% y 15% anual). 2 pruebas nuevas. SOLO entrenamiento."""
import sys, warnings
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from bmvswing import backtest as bt, data
from bmvswing.config import load_config
from bmvswing.overlay import vol_target
from bmvswing.reversal import run_reversal
cfg = load_config(); c = cfg["costs"]; cap = float(cfg["capital_mxn"]); rets, frames = {}, {}
for p in sorted((ROOT / "data/raw").glob("*.csv")):
    if p.stem == "ranking": continue
    df = data.train_slice(data.load(ROOT / "data/raw", p.stem), cfg)
    if not data.stale_reason(df): rets[p.stem] = data.daily_returns(df); frames[p.stem] = df
R = pd.DataFrame(rets).sort_index(); E = data.rolling_liquidity_mask(frames, 15)
base = run_reversal(R, c, 5, 21, k=15, equity0=cap, mode="winners", eligible=E)["equity"]
rb = base.pct_change().dropna()
out = {"canasta (sin control)": bt.metrics(base)}
for tv in (0.10, 0.15):
    o = vol_target(rb, tv, one_way_bps=(c["spread_bps"] / 2 + c["slippage_bps"]) + 25 * 1.16, equity0=cap)
    m = bt.metrics(o["equity"]); m["rot_anual"] = o["turnover_annual"]; m["expo_media"] = float(o["exposure"].mean()); out[f"vol objetivo {int(tv*100)}%"] = m
pd.set_option("display.float_format", lambda x: f"{x:,.3f}"); pd.set_option("display.width", 200)
print(pd.DataFrame(out).T)
