"""Revisa si la "reversión" (razón de varianzas < 1) viene de datos sucios o es real.
Usa SOLO la ventana de entrenamiento. Uso:  python3 scripts/check_data_quality.py
Descarta tres explicaciones: (1) picos de un día que se revierten (errores de datos), (2) valores extremos
que dominan la varianza, (3) rebote oferta-demanda de corto plazo (se mide con retornos semanales no solapados).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bmvswing import backtest as bt, data  # noqa: E402
from bmvswing.config import load_config  # noqa: E402

cfg = load_config()
rows, moves, excluded = [], [], {}
for p in sorted((ROOT / "data/raw").glob("*.csv")):
    tk = p.stem
    if tk == "ranking":
        continue
    df = data.train_slice(data.load(ROOT / "data/raw", tk), cfg)
    if len(df) < 250:
        continue
    why = data.stale_reason(df)
    if why:
        excluded[tk] = why
        continue
    r = data.daily_returns(df)
    a = r.to_numpy()
    nxt = np.r_[a[1:], np.nan]
    spike = (np.abs(a) > 0.08) & (np.sign(nxt) != np.sign(a)) & (np.abs(a + nxt) < 0.3 * np.abs(a))
    lo, hi = np.quantile(a, [0.01, 0.99])
    w = np.clip(a, lo, hi)
    n5 = len(a) // 5
    blk = (1 + a[: n5 * 5].reshape(n5, 5)).prod(axis=1) - 1
    ac = float(pd.Series(blk).autocorr(1))
    rows.append({
        "serie": tk, "n": len(a), "mov>10%": int((np.abs(a) > 0.10).sum()), "picos_que_revierten": int(spike.sum()),
        "cierres_iguales%": 100 * float((df["close"].diff() == 0).mean()), "vol_cero%": 100 * float((df["volume"] == 0).mean()),
        "z5": bt.variance_ratio_z(a, 5), "z5_winsor": bt.variance_ratio_z(w, 5),
        "VR5_winsor": bt.variance_ratio(w, 5), "autocorr_sem": ac, "z_autocorr_sem": ac * np.sqrt(len(blk)),
    })
    top = r.abs().nlargest(2)
    moves += [(tk, str(d.date()), float(r[d])) for d in top.index]

t = pd.DataFrame(rows).set_index("serie")
pd.set_option("display.float_format", lambda x: f"{x:,.3f}")
print(t.to_string())
n = len(t)
print(f"\nEmisoras analizadas: {n}")
for k, why in excluded.items():
    print(f"EXCLUIDA por datos estancados: {k} ({why})")
print(f"|z5| > 1.96 con datos tal cual: {(t['z5'].abs() > 1.96).sum()} | con valores extremos recortados (1%-99%): {(t['z5_winsor'].abs() > 1.96).sum()}")
print(f"Autocorrelación semanal (no solapada) mediana: {t['autocorr_sem'].median():.3f}; |z| > 1.96 en {(t['z_autocorr_sem'].abs() > 1.96).sum()} de {n}")
print(f"Picos que se revierten al día siguiente (total): {int(t['picos_que_revierten'].sum())}")
print("\nMayores movimientos diarios (revisa a mano los más raros):")
for tk, d, v in sorted(moves, key=lambda x: -abs(x[2]))[:12]:
    print(f"  {tk:14s} {d}  {v:+.1%}")
