"""Momentum de corte transversal (compra las k MEJORES de los últimos L días, saltando los `skip` más recientes),
rebalanceo lento. SOLO datos de entrenamiento. 4 pruebas registradas (E09); se muestran todas, no se elige la mejor.
Evidencia previa: Muga y Santamaría 2009 (BMV 1993-2006); ITAM (momentum predice retornos a 1, 3 y 6 meses en México).
Uso: python3 scripts/run_momentum.py [--sims 100]
"""
import argparse, sys, warnings
from pathlib import Path
import numpy as np, pandas as pd

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bmvswing import backtest as bt, data, validation as val  # noqa: E402
from bmvswing.config import load_config  # noqa: E402
from bmvswing.reversal import run_reversal  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("--sims", type=int, default=100); ap.add_argument("--pit", type=int, default=0); args = ap.parse_args()
cfg = load_config(); c = cfg["costs"]; cap = float(cfg["capital_mxn"]); k = int(cfg["max_open_positions"])
Z = dict(c, commission_rate=0.0, min_commission_mxn=0.0, spread_bps=0, slippage_bps=0, capital_gains_tax=0.0)
rets, frames = {}, {}
for p in sorted((ROOT / "data/raw").glob("*.csv")):
    if p.stem == "ranking": continue
    df = data.train_slice(data.load(ROOT / "data/raw", p.stem), cfg)
    if not data.stale_reason(df):
        rets[p.stem] = data.daily_returns(df); frames[p.stem] = df
R = pd.DataFrame(rets).sort_index()
E = data.rolling_liquidity_mask(frames, args.pit) if args.pit else None
_rr = run_reversal
run_reversal = lambda *a, **kw: _rr(*a, eligible=E, **kw)
print('Universo:', f'punto-en-el-tiempo top {args.pit}' if args.pit else 'fijo (25 por liquidez 2026)')
bounds = [(2010, 2014), (2015, 2019), (2020, 2024)]
sub = lambda e: [bt.metrics(e[(e.index.year >= a) & (e.index.year <= b)])["cagr"] for a, b in bounds]
rows, sharpes = [], []
for L, skip in ((126, 21), (252, 21)):
    for h in (21, 42):
        net = run_reversal(R, c, L, h, k=k, equity0=cap, mode="winners", skip=skip)
        gro = run_reversal(R, Z, L, h, k=k, equity0=cap, mode="winners", skip=skip)
        pl = [bt.metrics(run_reversal(R, Z, L, h, k=k, equity0=cap, mode="random", skip=skip, seed=s)["equity"])["sharpe"] for s in range(args.sims)]
        mn, mg = bt.metrics(net["equity"]), bt.metrics(gro["equity"])
        r = net["equity"].pct_change().dropna().to_numpy(); sharpes.append(val.sharpe(r))
        rows.append(dict(L=L, skip=skip, h=h, ops=net["trades"], neto_final=mn["final"], neto_cagr=mn["cagr"], neto_sharpe=mn["sharpe"],
                         neto_dd=mn["max_dd"], bruto_cagr=mg["cagr"], bruto_sharpe=mg["sharpe"], placebo_sh_med=float(np.median(pl)),
                         frac_placebo_ge=float((np.array(pl) >= mg["sharpe"]).mean()),
                         s1=sub(net["equity"])[0], s2=sub(net["equity"])[1], s3=sub(net["equity"])[2], _r=r))
t = pd.DataFrame(rows)
N_TRIALS = 87   # 83 previas + 4 de esta corrida
var_sr = float(np.var(sharpes, ddof=1))
t["psr_0"] = [val.psr(r) for r in t["_r"]]
t["dsr"] = [val.dsr(r, N_TRIALS, var_sr) for r in t["_r"]]
pd.set_option("display.float_format", lambda x: f"{x:,.3f}"); pd.set_option("display.width", 250)
print(f"Panel {R.shape[1]} emisoras, {R.index[0].date()} -> {R.index[-1].date()}, k={k}\n")
print(t.drop(columns=["_r"]).to_string(index=False))
t.drop(columns=["_r"]).to_csv(ROOT / "reports" / "momentum_resultados.csv", index=False)
# referencia: canasta igual peso rebalanceada cada 21 días con los mismos costos
ew = run_reversal(R, c, 5, 21, k=(args.pit or R.shape[1]), equity0=cap, mode="winners")
print("\nReferencia canasta igual peso (24 emisoras, rebalanceo 21 d, costos config):", {k_: round(v, 3) for k_, v in bt.metrics(ew["equity"]).items()})
