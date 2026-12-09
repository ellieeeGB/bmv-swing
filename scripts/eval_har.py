"""E12: ¿HAR pronostica mejor la volatilidad a 5 días que la volatilidad móvil ingenua? 24 emisoras, SOLO entrenamiento,
walk-forward (min 750 días, reajuste cada 63). Métrica QLIKE (menor es mejor). Es evaluación de un pronóstico, no una
estrategia de retorno."""
import sys, warnings
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from bmvswing import data, volatility as vol
from bmvswing.config import load_config
cfg = load_config(); rows = []
for p in sorted((ROOT / "data/raw").glob("*.csv")):
    if p.stem == "ranking": continue
    df = data.train_slice(data.load(ROOT / "data/raw", p.stem), cfg)
    if data.stale_reason(df): continue
    v = vol.parkinson_var(df)
    f = vol.forecast_walk_forward(v)
    rows.append({"ticker": p.stem, "qlike_har": vol.qlike(f["har"], f["real"]), "qlike_ingenuo": vol.qlike(f["ingenuo"], f["real"])})
t = pd.DataFrame(rows); t["har_mejor"] = t["qlike_har"] < t["qlike_ingenuo"]
pd.set_option("display.float_format", lambda x: f"{x:,.4f}")
print(t.to_string(index=False))
print(f"\nHAR mejor en {int(t.har_mejor.sum())} de {len(t)}; QLIKE medio HAR {t.qlike_har.mean():.4f} vs ingenuo {t.qlike_ingenuo.mean():.4f}")
t.to_csv(ROOT / "reports" / "har_resultados.csv", index=False)
