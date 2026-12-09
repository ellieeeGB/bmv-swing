"""Histórico de tono de noticias desde GDELT GKG 2.1 en BigQuery (EJECUTAR EN TU LAPTOP con tu cuenta de Google Cloud).
Requisitos: pip install google-cloud-bigquery pandas db-dtypes ; gcloud auth application-default login ; un proyecto con BigQuery activado.
Seguridad de costo: cada mes se estima con dry-run y NO se ejecuta si supera --max-gb-mes; el total se limita con --max-gb-total
(la capa gratuita de BigQuery son 1 TB/mes de consulta). Reanudable: los meses ya descargados (data/news/gkg/AAAA-MM.csv) se saltan.
Uso: python3 scripts/bq_gkg_history.py --project MI_PROYECTO --dry-run              # solo estima costo, no gasta nada
     python3 scripts/bq_gkg_history.py --project MI_PROYECTO --start 2015-03 --end 2024-12 --max-gb-total 800
     python3 scripts/bq_gkg_history.py --print-sql --start 2024-01 --end 2024-02      # imprime el SQL sin conectarse
Los datos son versión 'gkg-v2tone' (tono GDELT, escala ~[-10,10]); el z-score lo vuelve comparable con lex-v1.
Importante (E-registro): usar este histórico para validar la señal de noticias cuenta como NUEVAS pruebas de hipótesis."""
import argparse, sys
from pathlib import Path
import pandas as pd, yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bmvswing import news_sources as ns  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--project"); ap.add_argument("--start", default="2015-03"); ap.add_argument("--end", default="2024-12")
ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--print-sql", action="store_true")
ap.add_argument("--max-gb-mes", type=float, default=120.0); ap.add_argument("--max-gb-total", type=float, default=800.0)
args = ap.parse_args()
# La caja ciega (2025-01-01 en adelante) NO se toca aquí: el histórico de noticias para entrenar/validar termina en 2024-12.
if args.end > "2024-12":
    sys.exit("--end no puede pasar de 2024-12: 2025+ es la caja ciega (docs/REGLAS.md).")
aliases = yaml.safe_load((ROOT / "config/news_aliases.yaml").read_text(encoding="utf-8"))
aliases = {k: v for k, v in aliases.items() if k != "MERCADO"}   # MERCADO no es una organización; ver docs
months = pd.period_range(args.start, args.end, freq="M")


def rng(m):
    return str(m.start_time.date()), str((m + 1).start_time.date())


if args.print_sql:
    print(ns.build_gkg_sql(aliases, *rng(months[0]))); sys.exit(0)
if not args.project:
    sys.exit("Falta --project (tu proyecto de Google Cloud con BigQuery activado)")
from google.cloud import bigquery  # noqa: E402

cli = bigquery.Client(project=args.project)
out = ROOT / "data/news/gkg"; out.mkdir(parents=True, exist_ok=True)
total_gb = 0.0
for m in months:
    f = out / f"{m}.csv"
    if f.exists() and not args.dry_run:
        continue
    sql = ns.build_gkg_sql(aliases, *rng(m))
    est = cli.query(sql, job_config=bigquery.QueryJobConfig(dry_run=True, use_query_cache=False)).total_bytes_processed / 1e9
    print(f"{m}: ~{est:,.1f} GB", flush=True)
    if args.dry_run:
        total_gb += est; continue
    if est > args.max_gb_mes or total_gb + est > args.max_gb_total:
        sys.exit(f"Paro de seguridad: {m} costaría {est:.1f} GB (acumulado {total_gb:.1f}). Sube los límites solo si lo decides.")
    cfg = bigquery.QueryJobConfig(maximum_bytes_billed=int(est * 1.1e9) + 10**8)
    df = cli.query(sql, job_config=cfg).to_dataframe()
    df.to_csv(f, index=False); total_gb += est
    print(f"   guardado {f.name}: {len(df)} filas", flush=True)
print(f"Total estimado/consumido: {total_gb:,.1f} GB (capa gratuita: 1,000 GB/mes)")
if not args.dry_run:
    parts = [pd.read_csv(p) for p in sorted(out.glob("*.csv"))]
    if parts:
        F = pd.concat(parts, ignore_index=True).rename(columns={"ticker": "ticker"})
        F["tone_version"] = "gkg-v2tone"
        F.to_csv(ROOT / "data/news/features_gkg.csv", index=False)
        print(f"features_gkg.csv: {len(F)} filas, {F['ticker'].nunique()} emisoras")
