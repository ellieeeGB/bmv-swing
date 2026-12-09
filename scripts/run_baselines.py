"""Fase 2: líneas base SOLO con datos de entrenamiento (2010-01-01 a 2024-12-31). No toca la caja ciega.
Uso, después de download_universe.py y download_extras.py:   python3 scripts/run_baselines.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bmvswing import backtest as bt, data  # noqa: E402
from bmvswing.config import load_config  # noqa: E402

cfg = load_config()
c, cap = cfg["costs"], float(cfg["capital_mxn"])

ipc_full = data.load(ROOT / "data/raw_extra", "^MXX")
ipc = data.train_slice(ipc_full, cfg)            # se recorta de inmediato: nada posterior se analiza
del ipc_full
r_ipc = data.daily_returns(ipc)
naf = data.train_slice(data.load(ROOT / "data/raw_extra", "NAFTRAC.MX"), cfg)  # ETF del IPC, con dividendos
r_naf = data.daily_returns(naf)

tickers = [p.stem for p in (ROOT / "data/raw").glob("*.csv") if p.stem != "ranking"]
rets = {}
for tk in tickers:
    df = data.train_slice(data.load(ROOT / "data/raw", tk), cfg)
    why = data.stale_reason(df)
    if why:
        print(f"EXCLUIDA {tk}: {why}")
        continue
    if len(df) > 250:
        rets[tk] = data.daily_returns(df)
basket = pd.DataFrame(rets).mean(axis=1, skipna=True).dropna()

rows, curves = [], {}


def add(name, ret, pos):
    out = bt.run_long_flat(ret, pos, c, cap)
    m = bt.metrics(out["equity"])
    m.update(estrategia=name, operaciones=out["trades"], exposicion=out["exposure"])
    rows.append(m)
    return out


one = pd.Series(1, index=r_ipc.index)
add("IPC comprar y mantener (precio, sin dividendos)", r_ipc, one)
add("NAFTRAC comprar y mantener (con dividendos, desde 2010)", r_naf, pd.Series(1, index=r_naf.index))
sma = ipc["close"].rolling(200).mean()
trend = (ipc["close"] > sma).astype(int)
out_t = add("IPC tendencia media 200 d", r_ipc, trend)
add("Canasta igual peso, comprar y mantener (sesgo de supervivencia)", basket,
    pd.Series(1, index=basket.index))

tab = pd.DataFrame(rows).set_index("estrategia")[["final", "cagr", "vol", "sharpe", "max_dd", "operaciones", "exposicion"]]
pd.set_option("display.float_format", lambda x: f"{x:,.3f}")
print(f"Ventana {cfg['splits']['train_start']} -> {cfg['splits']['train_end']}, capital {cap:,.0f} MXN, con costos e impuestos\n")
print(tab.to_string())

# sensibilidad a costos de la tendencia 200 d: separa la señal de los costos
print("\nSensibilidad a costos (tendencia 200 d sobre IPC; operaciones =", out_t["trades"], ")")
variants = {
    "sin costos ni impuesto": dict(c, commission_rate=0.0, spread_bps=0, slippage_bps=0, capital_gains_tax=0.0),
    "costos optimistas (comisión 0.10%, spread 4 bps, desliz. 2 bps; SUPUESTO)": dict(c, commission_rate=0.0010, spread_bps=4, slippage_bps=2),
    "costos de config (0.25% + IVA, spread 10, desliz. 5)": c,
}
for name, cc in variants.items():
    o = bt.run_long_flat(r_ipc, trend, cc, cap)
    m = bt.metrics(o["equity"])
    print(f"  {name:75s} final {m['final']:9,.0f}  cagr {m['cagr']:6.3f}  sharpe {m['sharpe']:6.3f}")

# prueba nula: ¿la tendencia 200 d bate a entradas al azar con la misma exposición y duración?
nt = max(out_t["trades"], 1)
mean_hold = max(out_t["exposure"] * len(r_ipc) / nt, 2.0)
sims = bt.placebo(r_ipc, out_t["exposure"], mean_hold, c, cap, n_sims=300, seed=0)
sh = np.array([s["sharpe"] for s in sims])
s_real = bt.metrics(out_t["equity"])["sharpe"]
print(f"\nPlacebo (300 entradas al azar, misma exposición): Sharpe mediano {np.median(sh):.3f}, "
      f"p95 {np.percentile(sh, 95):.3f}; tendencia 200 d: {s_real:.3f}; "
      f"fracción de placebos con Sharpe >= tendencia: {(sh >= s_real).mean():.2f}")

# prueba de paseo aleatorio: razón de varianzas (1 = paseo aleatorio) y autocorrelación lag 1
print("\nRazón de varianzas y autocorrelación (retornos diarios, entrenamiento):")
vr = {"IPC": r_ipc}
vr.update({k: v for k, v in list(rets.items())})
res = []
for k, v in vr.items():
    a = v.to_numpy()
    res.append({"serie": k, "VR(5)": bt.variance_ratio(a, 5), "z(5)": bt.variance_ratio_z(a, 5),
                "VR(20)": bt.variance_ratio(a, 20), "z(20)": bt.variance_ratio_z(a, 20), "autocorr1": float(v.autocorr(1))})
rv = pd.DataFrame(res).set_index("serie")
print(rv.loc[["IPC"]].to_string())
print("Emisoras: mediana VR(5) %.3f, VR(20) %.3f, autocorr1 %.3f" % (rv.iloc[1:]["VR(5)"].median(), rv.iloc[1:]["VR(20)"].median(), rv.iloc[1:]["autocorr1"].median()))
e = rv.iloc[1:]
print("Emisoras con |z(5)| > 1.96: %d de %d; con |z(20)| > 1.96: %d de %d (z robusto; 25 pruebas, sin corregir)" % (
    (e["z(5)"].abs() > 1.96).sum(), len(e), (e["z(20)"].abs() > 1.96).sum(), len(e)))
print("\n(referencias descriptivas, sin pruebas de significancia en costos: son referencias descriptivas; la tendencia se evaluará con walk-forward)")
