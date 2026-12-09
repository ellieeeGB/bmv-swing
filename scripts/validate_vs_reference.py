"""Compara los cierres congelados (Yahoo) contra la referencia de IBKR (data/reference/ibkr_closes.csv).
Uso, después de download_universe.py:  python3 scripts/validate_vs_reference.py
IBKR ajusta el histórico por acciones por dividendo, así que una diferencia que aparece solo ANTES de
una fecha de 'split' pequeño indica que Yahoo no ajustó igual (hay que corregirlo antes de usar la serie).
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bmvswing import data  # noqa: E402

TOL = 0.005  # 0.5 %
ref = pd.read_csv(ROOT / "data/reference/ibkr_closes.csv", parse_dates=["date"])
data.verify(ROOT / "data/raw")

for tk, g in ref.groupby("ticker"):
    y = data.load(ROOT / "data/raw", tk)["close"]
    g = g.set_index("date")["close"]
    j = pd.concat([g.rename("ibkr"), y.rename("yahoo")], axis=1, join="inner")
    miss = len(g) - len(j)
    j["dif_pct"] = (j["yahoo"] / j["ibkr"] - 1) * 100
    bad = j[j["dif_pct"].abs() > TOL * 100]
    print(f"\n== {tk}: {len(j)} fechas comparadas ({miss} sin dato en Yahoo)")
    print(f"   dif. mediana abs: {j['dif_pct'].abs().median():.3f}%  máxima: {j['dif_pct'].abs().max():.3f}%")
    print(f"   fuera de tolerancia (>{TOL*100:.1f}%): {len(bad)}")
    if len(bad):
        print(bad.round(3).head(25).to_string())
        print(f"   primera/última fecha con diferencia: {bad.index.min().date()} / {bad.index.max().date()}")
