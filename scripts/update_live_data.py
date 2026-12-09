"""EJECUTAR EN TU LAPTOP (necesita internet). Descarga ~2 años de barras diarias de Yahoo para el universo congelado y las
guarda en data/live/ (SEPARADO de data/raw, que es inmutable). Columnas iguales a data/raw. Se puede repetir cada día."""
import sys, datetime as dt
from pathlib import Path
import yaml, yfinance as yf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bmvswing import data  # noqa: E402

tickers = [p.stem for p in sorted((ROOT / "data/raw").glob("*.csv")) if p.stem != "ranking"]
out = ROOT / "data/live"; out.mkdir(exist_ok=True)
today = dt.date.today()
for tk in tickers:
    try:
        t = yf.Ticker(tk)
        h = t.history(period="2y", interval="1d", auto_adjust=False, actions=True)
        df = data.clean_history(h, today)
        df.to_csv(out / f"{tk}.csv")
        print("ok", tk, len(df), df.index[-1].date())
    except Exception as e:
        print("FALLO", tk, e)
