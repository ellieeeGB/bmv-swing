"""Convierte el CSV bajado de BigQuery (docs/bq_gkg_historico.sql) en data/news/features_gkg.csv.
Uso: python3 scripts/load_gkg_csv.py RUTA_DEL_CSV   (columnas: sesion, ticker, tono, n)"""
import sys
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
if len(sys.argv) != 2: sys.exit(__doc__)
F = pd.read_csv(sys.argv[1], parse_dates=["sesion"])
assert {"sesion", "ticker", "tono", "n"} <= set(F.columns), "faltan columnas"
if F["sesion"].max() >= pd.Timestamp("2025-01-01"): sys.exit("El CSV trae fechas 2025+ (caja ciega): no se carga.")
F["tone_version"] = "gkg-v2tone"
F.sort_values(["ticker", "sesion"]).to_csv(ROOT / "data/news/features_gkg.csv", index=False)
print(f"{len(F)} filas, {F['ticker'].nunique()} emisoras, {F['sesion'].min().date()} a {F['sesion'].max().date()}")
