"""Descarga noticias de GDELT DOC 2.0 para cada emisora y para el mercado. EJECUTAR EN TU LAPTOP (desde el entorno de
Claude no hay salida a gdeltproject.org). Guarda JSON crudo SIN sobrescribir en data/news/raw/AAAA-MM-DD/.
Uso: python3 scripts/fetch_news.py [--timespan 1d] [--dry-run]
Para el histórico 2015+ usar BigQuery (ver docs/NOTICIAS_Y_DECISION.md); este script es para el flujo en vivo."""
import argparse, json, sys, time, datetime as dt
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bmvswing import news_sources as ns  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("--timespan", default="1d"); ap.add_argument("--dry-run", action="store_true")
ap.add_argument("--source", choices=["gdelt", "rss"], default="rss", help="rss = Google News (recomendado si GDELT da 429)")
args = ap.parse_args()
aliases = yaml.safe_load((ROOT / "config/news_aliases.yaml").read_text(encoding="utf-8"))
out = ROOT / "data/news/raw" / dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d_%H%M")
if args.source == "rss":
    n_ok = n_err = 0
    for tk, qs in aliases.items():
        for qi, q in enumerate(qs):
            url = ns.build_rss_url(q, "2d" if args.timespan == "1d" else args.timespan)
            if args.dry_run:
                print(url); continue
            try:
                for intento in range(4):  # 429: esperar y reintentar (20, 40, 80 s)
                    try:
                        txt = ns.fetch_text(url, min_gap_s=4.0); break
                    except Exception as e:
                        if "429" in str(e) and intento < 3:
                            time.sleep(20 * 2 ** intento); continue
                        raise
                ns.parse_rss(txt, tk)  # valida que sea XML correcto
                out.mkdir(parents=True, exist_ok=True)
                (out / f"{tk}__{qi}__rss.xml").write_text(txt, encoding="utf-8"); n_ok += 1
            except Exception as e:
                print(f"FALLO {tk}: {e}"); n_err += 1
    print(f"Listo: {n_ok} respuestas RSS guardadas en {out}, {n_err} fallos"); sys.exit(0)
n_ok = n_err = 0
consec = 0  # fallos seguidos: si GDELT nos bloquea, parar limpio en vez de insistir
for tk, qs in aliases.items():
    for qi, q in enumerate(qs):
        for mode in ("artlist", "timelinetone"):
            url = ns.build_url(q, mode, args.timespan)
            if args.dry_run:
                print(url); continue
            f = out / f"{tk}__{qi}__{mode}.json"
            try:
                js = ns.fetch(url)
                if "error" in js: raise RuntimeError(js["error"])
                out.mkdir(parents=True, exist_ok=True)
                f.write_text(json.dumps(js, ensure_ascii=False), encoding="utf-8"); n_ok += 1; consec = 0
            except Exception as e:  # una falla no detiene el resto
                print(f"FALLO {tk} {mode}: {e}"); n_err += 1; consec += 1
                if consec >= 5:
                    print("GDELT sigue limitando (5 fallos seguidos). Parando; reintenta en ~1 hora. Lo ya guardado se conserva.")
                    print(f"Listo: {n_ok} respuestas guardadas en {out}, {n_err} fallos"); sys.exit(0)
print(f"Listo: {n_ok} respuestas guardadas en {out}, {n_err} fallos")
