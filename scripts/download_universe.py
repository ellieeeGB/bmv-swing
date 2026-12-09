"""Descarga única y congelada del universo. Se corre en tu computadora (necesita internet).
Uso:  pip install yfinance pandas pyyaml   y luego   python3 scripts/download_universe.py
Escribe data/raw/<TICKER>.csv + data/raw/MANIFEST.json + data/raw/ranking.csv. No sobrescribe un congelado
existente: borra data/raw a propósito si quieres una descarga nueva (y entonces cuenta como otra versión de datos).
"""
import datetime as dt
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import yaml
import yfinance as yf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bmvswing import data  # noqa: E402

OUT = ROOT / "data" / "raw"
if (OUT / "MANIFEST.json").exists():
    sys.exit(f"Ya hay un congelado en {OUT}. Bórralo a propósito si quieres rehacerlo.")

cfg = yaml.safe_load((ROOT / "config" / "universe.yaml").read_text())
today = dt.datetime.now(ZoneInfo("America/Mexico_City")).date()

frames, failed = {}, {}
for tk in cfg["candidates"]:
    try:
        h = yf.Ticker(tk).history(period="max", interval="1d", auto_adjust=False, actions=True)
        if h.empty:
            failed[tk] = "sin datos"
            continue
        frames[tk] = data.clean_history(h, today)
    except Exception as e:  # noqa: BLE001
        failed[tk] = str(e)[:120]

picked = data.select_liquid(frames, cfg["n_selected"], cfg["min_rows_for_selection"])
manifest = data.freeze({k: frames[k] for k in picked}, OUT, "Yahoo Finance (yfinance)", today)

rank = pd.DataFrame(
    [{"ticker": k, "filas": len(v), "primer_dia": v.index[0].date(), "monto_mediano_mxn": data.median_traded_value(v),
      "elegida": k in picked} for k, v in frames.items()]
).sort_values("monto_mediano_mxn", ascending=False)
rank.to_csv(OUT / "ranking.csv", index=False)
print(rank.to_string(index=False))
print("\nFallidas:", failed or "ninguna")
print(f"Congeladas {len(picked)} emisoras en {OUT} (barras hasta {today - dt.timedelta(days=1)} como máximo).")
