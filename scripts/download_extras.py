"""Descarga única y congelada de series de contexto: IPC, NAFTRAC, USD/MXN, VIX y S&P 500 (Yahoo).
Uso:  python3 scripts/download_extras.py      Escribe data/raw_extra/. No sobrescribe un congelado existente.
"""
import datetime as dt
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import yfinance as yf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bmvswing import data  # noqa: E402

OUT = ROOT / "data" / "raw_extra"
if (OUT / "MANIFEST.json").exists():
    sys.exit(f"Ya hay un congelado en {OUT}.")
today = dt.datetime.now(ZoneInfo("America/Mexico_City")).date()
frames, failed = {}, {}
for tk in ["^MXX", "NAFTRAC.MX", "MXN=X", "^VIX", "^GSPC"]:
    try:
        h = yf.Ticker(tk).history(period="max", interval="1d", auto_adjust=False, actions=True)
        if h.empty:
            failed[tk] = "sin datos"
        else:
            frames[tk] = data.clean_history(h, today)
    except Exception as e:  # noqa: BLE001
        failed[tk] = str(e)[:120]
data.freeze(frames, OUT, "Yahoo Finance (yfinance)", today)
for k, v in frames.items():
    print(f"{k:12s} {len(v):6d} filas  {v.index[0].date()} -> {v.index[-1].date()}")
print("Fallidas:", failed or "ninguna")
