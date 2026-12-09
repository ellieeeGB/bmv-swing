"""Acceso a GDELT DOC 2.0 (URLs, análisis de respuestas, descarga). La red SOLO se usa en `fetch`; el resto es puro y probado.
Rate limit: ~1 consulta cada 5 s (guía de GDELT). Las respuestas crudas se guardan sin editar (data/news/raw)."""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request

import pandas as pd

BASE = "https://api.gdeltproject.org/api/v2/doc/doc"
_last = [0.0]


def build_url(query: str, mode: str = "artlist", timespan: str = "1d", maxrecords: int = 250, extra: str = "sourcelang:spanish") -> str:
    q = f"{query} {extra}".strip()
    p = {"query": q, "mode": mode, "format": "json", "timespan": timespan}
    if mode == "artlist":
        p.update(maxrecords=maxrecords, sort="datedesc")
    return BASE + "?" + urllib.parse.urlencode(p)


def fetch(url: str, min_gap_s: float = 8.0, timeout: int = 30, retries: int = 4) -> dict:
    """GET con espera entre consultas y reintentos con backoff ante 429/5xx (GDELT limita agresivamente)."""
    import urllib.error
    req = urllib.request.Request(url, headers={"User-Agent": "bmv-swing/0.1 (investigacion personal)"})
    for attempt in range(retries + 1):
        wait = min_gap_s - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read().decode("utf-8", "replace")
            _last[0] = time.time()
            return json.loads(body) if body.strip().startswith(("{", "[")) else {"error": body[:200]}
        except urllib.error.HTTPError as e:
            _last[0] = time.time()
            if e.code in (429, 500, 502, 503, 504) and attempt < retries:
                time.sleep(min(30 * 2 ** attempt, 300))  # 30, 60, 120, 240 s
                continue
            raise
        except (urllib.error.URLError, TimeoutError):
            _last[0] = time.time()
            if attempt < retries:
                time.sleep(10 * (attempt + 1)); continue
            raise


def parse_artlist(js: dict, ticker: str | None = None) -> pd.DataFrame:
    rows = [{"ts_utc": pd.to_datetime(a.get("seendate"), format="%Y%m%dT%H%M%SZ", utc=True, errors="coerce"),
             "source": a.get("domain"), "url": a.get("url"), "title": a.get("title", ""), "lang": a.get("language"),
             "country": a.get("sourcecountry"), "ticker": ticker} for a in js.get("articles", [])]
    df = pd.DataFrame(rows, columns=["ts_utc", "source", "url", "title", "lang", "country", "ticker"])
    return df.dropna(subset=["ts_utc"]).reset_index(drop=True)


def parse_timeline(js: dict) -> pd.Series:
    """timelinetone / timelinevolraw -> serie diaria (índice = fecha UTC)."""
    tl = js.get("timeline", [])
    if not tl:
        return pd.Series(dtype=float)
    d = tl[0].get("data", [])
    s = pd.Series({pd.to_datetime(x["date"], format="%Y%m%dT%H%M%SZ", utc=True): x["value"] for x in d}, dtype=float)
    return s.sort_index()


# --- Fuente alterna: Google News RSS (sin llave, sin el límite agresivo de GDELT; solo titulares recientes) ---
RSS_BASE = "https://news.google.com/rss/search"


def build_rss_url(query: str, when: str = "2d") -> str:
    p = {"q": f"{query} when:{when}", "hl": "es-419", "gl": "MX", "ceid": "MX:es-419"}
    return RSS_BASE + "?" + urllib.parse.urlencode(p)


def fetch_text(url: str, min_gap_s: float = 4.0, timeout: int = 30, retries: int = 3) -> str:
    import urllib.error
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (bmv-swing investigacion personal)"})
    for attempt in range(retries + 1):
        wait = min_gap_s - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read().decode("utf-8", "replace")
            _last[0] = time.time()
            return body
        except urllib.error.HTTPError as e:
            _last[0] = time.time()
            if e.code in (429, 500, 502, 503) and attempt < retries:
                time.sleep(20 * 2 ** attempt); continue  # 20, 40, 80 s
            raise


def parse_rss(xml_text: str, ticker: str | None = None) -> pd.DataFrame:
    import xml.etree.ElementTree as ET
    rows = []
    for it in ET.fromstring(xml_text).iter("item"):
        src = it.find("source")
        rows.append({"ts_utc": pd.to_datetime(it.findtext("pubDate"), utc=True, errors="coerce"),
                     "source": (src.text if src is not None else None), "url": it.findtext("link"),
                     "title": it.findtext("title") or "", "lang": "Spanish", "country": "Mexico", "ticker": ticker})
    df = pd.DataFrame(rows, columns=["ts_utc", "source", "url", "title", "lang", "country", "ticker"])
    return df.dropna(subset=["ts_utc"]).reset_index(drop=True)
