"""Un paso diario de paper trading (SIN dinero). Uso: python3 scripts/paper_step.py [--live-dir data/live] [--state state/paper_state.json]
1) rellena órdenes pendientes al último cierre (T+1); 2) si toca rebalanceo (>=28 días naturales) calcula pesos (top N por
liquidez previa, igual peso, veto por noticias si hay datos); 3) pasa las órdenes por los controles; 4) guarda estado y reporte."""
import argparse, json, sys, datetime as dt
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from bmvswing import data, news, paper  # noqa: E402
from bmvswing.config import load_config  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("--live-dir", default="data/live"); ap.add_argument("--state", default="state/paper_state.json")
ap.add_argument("--n-top", type=int, default=8)   # con 5,000 MXN: ~600 MXN por posición (ver DECISIONES D16); args = ap.parse_args()
cfg = load_config(); c = cfg["costs"]
frames = {}
for p in sorted((ROOT / args.live_dir).glob("*.csv")):
    df = pd.read_csv(p, index_col=0, parse_dates=True)
    if len(df) > 250 and not data.stale_reason(df): frames[p.stem] = df   # excluye series estancadas (p. ej. AMXB)
if not frames: sys.exit("No hay datos en data/live: corre scripts/update_live_data.py en tu laptop")
last_bar = max(f.index[-1] for f in frames.values()); now = pd.Timestamp(dt.date.today())
prices = {t: float(f["close"].iloc[-1]) for t, f in frames.items() if f.index[-1] == last_bar}
sp = ROOT / args.state; sp.parent.mkdir(exist_ok=True)
S = json.loads(sp.read_text()) if sp.exists() else paper.new_state(float(cfg["capital_mxn"]))
fills = paper.fill_pending(S, prices, c, c.get("capital_gains_tax", 0.0)) if S["pending"] else []
liq = pd.Series({t: float((f["close"] * f["volume"]).tail(250).median()) for t, f in frames.items()})
veto = set()
fp = ROOT / "data/news/features.csv"
if fp.exists():
    F = pd.read_csv(fp, parse_dates=["sesion"])
    for tk, g in F.groupby("ticker"):
        z = news.tone_zscore(g.set_index("sesion")["tono"])
        if len(z.dropna()) and z.dropna().iloc[-1] < -2 and g["n"].iloc[-1] >= 3: veto.add(tk)
days = (now - pd.Timestamp(S["last_rebalance"])).days if S.get("last_rebalance") else 10**6
orders, why = [], []
if days >= 28:
    w = paper.target_weights(liq, args.n_top, veto)
    raw = paper.orders_from_targets(S, prices, w)
    orders, why = paper.accept_orders(S, raw, prices, last_bar, now, floor=float(cfg["kill_switch_equity_mxn"]), max_order_value=0.5 * paper.equity(S, prices))
    S["last_rebalance"] = str(now.date())
eq = paper.equity(S, prices)
rep = {"fecha": str(now.date()), "ultima_barra": str(last_bar.date()), "equity": round(eq, 2), "efectivo": round(S["cash"], 2),
       "posiciones": S["shares"], "rellenos": fills, "ordenes_nuevas": orders, "bloqueadas": why, "vetos_noticias": sorted(veto)}
sp.write_text(json.dumps(S, indent=1)); (ROOT / "reports/paper").mkdir(parents=True, exist_ok=True)
(ROOT / "reports/paper" / f"{now.date()}.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False))
print(json.dumps(rep, indent=1, ensure_ascii=False))
