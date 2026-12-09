"""Reversión larga (compra las k peores de los últimos L días, mantiene h días) SOLO con datos de entrenamiento.
Uso:  python3 scripts/run_reversal.py [--sims 100]
Prueba 6 combinaciones (L x h) y las muestra TODAS: no se elige la mejor. Cada combinación cuenta como una prueba
en docs/EXPERIMENTOS.md. Un placebo de selección al azar (mismo motor, sin costos) separa "saber elegir" de "estar invertido".
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bmvswing import backtest as bt, data  # noqa: E402
from bmvswing.config import load_config  # noqa: E402
from bmvswing.reversal import run_reversal  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--sims", type=int, default=100)
ap.add_argument("--pit", type=int, default=0, help="universo punto-en-el-tiempo: top N por liquidez previa (0 = fijo)")
args = ap.parse_args()

cfg = load_config()
c = cfg["costs"]
cap = float(cfg["capital_mxn"])
k = int(cfg["max_open_positions"])
COSTS = {
    "config": c,
    "ibkr": dict(c, commission_rate=0.001, min_commission_mxn=60.0),  # IBKR México publicado
    "optimista": dict(c, min_commission_mxn=0.0, spread_bps=4, slippage_bps=2),  # SUPUESTO, sin verificar
    "cero": dict(c, commission_rate=0.0, min_commission_mxn=0.0, spread_bps=0, slippage_bps=0, capital_gains_tax=0.0),
}

rets, frames = {}, {}
for p in sorted((ROOT / "data/raw").glob("*.csv")):
    tk = p.stem
    if tk == "ranking":
        continue
    df = data.train_slice(data.load(ROOT / "data/raw", tk), cfg)
    why = data.stale_reason(df)
    if why:
        print(f"EXCLUIDA {tk}: {why}")
        continue
    rets[tk] = data.daily_returns(df); frames[tk] = df
R = pd.DataFrame(rets).sort_index()
E = data.rolling_liquidity_mask(frames, args.pit) if args.pit else None
_rr = run_reversal
run_reversal = lambda *a, **kw: _rr(*a, eligible=E, **kw)
print('Universo:', f'punto-en-el-tiempo top {args.pit}' if args.pit else 'fijo (25 por liquidez 2026)')
print(f"Panel: {R.shape[1]} emisoras, {R.index[0].date()} -> {R.index[-1].date()}, k={k}, capital {cap:,.0f} MXN, rezago 1 día\n")

years = sorted(set(R.index.year))
bounds = [(2010, 2014), (2015, 2019), (2020, 2024)]


def sub_cagr(eq):
    out = []
    for a, b in bounds:
        s = eq[(eq.index.year >= a) & (eq.index.year <= b)]
        out.append(bt.metrics(s)["cagr"] if len(s) > 60 else np.nan)
    return out


rows = []
for L in (2, 5, 10):
    for h in (5, 10):
        res = {nm: run_reversal(R, cc, L, h, k=k, equity0=cap) for nm, cc in COSTS.items()}
        m = {nm: bt.metrics(r["equity"]) for nm, r in res.items()}
        pl = [run_reversal(R, COSTS["cero"], L, h, k=k, equity0=cap, mode="random", seed=s)["equity"] for s in range(args.sims)]
        plm = [bt.metrics(e) for e in pl]
        sh = np.array([x["sharpe"] for x in plm])
        pl_sub = np.nanmedian(np.array([sub_cagr(e) for e in pl]), axis=0)
        st_sub = sub_cagr(res["cero"]["equity"])
        rows.append({
            "L": L, "h": h, "operaciones": res["config"]["trades"],
            "neto_config_final": m["config"]["final"], "neto_config_cagr": m["config"]["cagr"], "neto_config_sharpe": m["config"]["sharpe"],
            "neto_config_dd": m["config"]["max_dd"], "neto_optimista_cagr": m["optimista"]["cagr"],
            "bruto_cagr": m["cero"]["cagr"], "bruto_sharpe": m["cero"]["sharpe"],
            "placebo_bruto_sharpe_med": float(np.median(sh)), "frac_placebo_>=": float((sh >= m["cero"]["sharpe"]).mean()),
            "bruto_2010_14": st_sub[0], "bruto_2015_19": st_sub[1], "bruto_2020_24": st_sub[2],
            "placebo_2010_14": pl_sub[0], "placebo_2015_19": pl_sub[1], "placebo_2020_24": pl_sub[2],
        })
        print(f"  listo L={L} h={h}", flush=True)

t = pd.DataFrame(rows)
pd.set_option("display.float_format", lambda x: f"{x:,.3f}")
pd.set_option("display.width", 250)
print("\n== Con costos (config y optimista) ==")
print(t[["L", "h", "operaciones", "neto_config_final", "neto_config_cagr", "neto_config_sharpe", "neto_config_dd", "neto_optimista_cagr"]].to_string(index=False))
print("\n== Sin costos: ¿sabe elegir? (placebo = elegir al azar con el mismo motor) ==")
print(t[["L", "h", "bruto_cagr", "bruto_sharpe", "placebo_bruto_sharpe_med", "frac_placebo_>="]].to_string(index=False))
print("\n== Estabilidad por periodo, CAGR sin costos: estrategia vs placebo mediano ==")
print(t[["L", "h", "bruto_2010_14", "placebo_2010_14", "bruto_2015_19", "placebo_2015_19", "bruto_2020_24", "placebo_2020_24"]].to_string(index=False))
t.to_csv(ROOT / "reports" / "reversal_resultados.csv", index=False)
print("\nGuardado en reports/reversal_resultados.csv. Son 6 pruebas nuevas para EXPERIMENTOS.md; no se elige la mejor.")
