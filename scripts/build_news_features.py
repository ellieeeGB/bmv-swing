"""Convierte los JSON crudos en características diarias por emisora (tono congelado lex-v1 + GDELT). data/news/features.csv"""
import json, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bmvswing import news, news_sources as ns, sentiment  # noqa: E402

arts = []
for f in sorted((ROOT / "data/news/raw").glob("*/*__artlist.json")):
    tk = f.name.split("__")[0]
    arts.append(ns.parse_artlist(json.loads(f.read_text(encoding="utf-8")), tk))
for f in sorted((ROOT / "data/news/raw").glob("*/*__rss.xml")):
    arts.append(ns.parse_rss(f.read_text(encoding="utf-8"), f.name.split("__")[0]))
if not arts:
    sys.exit("No hay datos crudos: corre scripts/fetch_news.py primero")
A = pd.concat(arts, ignore_index=True).drop_duplicates(["ticker", "url"])
A = pd.concat([news.dedup(g) for _, g in A.groupby("ticker")], ignore_index=True)
A["tone"] = A["title"].map(sentiment.tone)
rows = []
for tk, g in A.groupby("ticker"):
    d = news.daily_tone(g, min_articles=1)
    d["ticker"] = tk; d["tone_version"] = sentiment.VERSION
    rows.append(d.reset_index())
F = pd.concat(rows, ignore_index=True)
F.to_csv(ROOT / "data/news/features.csv", index=False)
print(F.tail(10)); print(f"{len(A)} artículos únicos, {F['ticker'].nunique()} series -> data/news/features.csv")
