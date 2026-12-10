import numpy as np, pandas as pd
from bmvswing import news, monitor


def _arts():
    ts = pd.to_datetime(["2026-03-02 15:00", "2026-03-02 15:10", "2026-03-02 22:30", "2026-03-03 16:00"], utc=True)
    return pd.DataFrame({"ts_utc": ts, "title": ["Walmex sube", "Walmex sube!", "Otra nota", "Más"], "tone": [1.0, 1.0, -2.0, 0.5]})


def test_dedup_quita_republicaciones():
    assert len(news.dedup(_arts())) == 3


def test_despues_del_cierre_va_a_la_sesion_siguiente():
    # 22:30 UTC = 16:30 CDMX (después de 15:00) -> sesión del 3; 15:00 UTC = 09:00 CDMX -> sesión del 2
    s = news.session_date(_arts()["ts_utc"])
    assert list(s.dt.day) == [2, 2, 3, 3]


def test_tono_diario_exige_minimo_de_articulos():
    d = news.daily_tone(_arts(), min_articles=3)
    assert d["tono"].isna().all()


def test_zscore_no_mira_el_dia_actual():
    s = pd.Series(np.r_[np.zeros(60), 10.0, np.zeros(5)] + np.random.default_rng(0).normal(0, 0.01, 66))
    z = news.tone_zscore(s)
    assert z.iloc[60] > 5            # el pico se mide contra el pasado
    assert abs(z.iloc[61]) < 5       # al día siguiente el pico ya pasó


def test_controles_bloquean_orden():
    t = pd.Timestamp("2026-12-09")
    ok = monitor.pre_trade_checks(last_bar=pd.Timestamp("2026-12-08"), now=t, equity=5000, peak=5200, floor=3000, diffs=[],
                                  order_value=1500, max_order_value=2000, already_sent=False)
    assert ok == []
    bad = monitor.pre_trade_checks(last_bar=pd.Timestamp("2026-11-20"), now=t, equity=2900, peak=5200, floor=3000,
                                   diffs=monitor.reconcile({"A": 1}, {"A": 2}, 10, 10), order_value=9000, max_order_value=2000, already_sent=True)
    assert len(bad) == 5


def test_sentimiento_lexico_v1():
    from bmvswing import sentiment
    assert sentiment.tone("Walmex sube y reporta ganancias récord") > 0
    assert sentiment.tone("Cemex pierde por desplome y multa") < 0
    assert sentiment.tone("Reunión de consejo") == 0.0
    assert sentiment.VERSION == "lex-v1"


def test_parse_artlist_y_timeline():
    from bmvswing import news_sources as ns
    js = {"articles": [{"url": "u", "title": "T", "seendate": "20261209T153000Z", "domain": "d.mx", "language": "Spanish", "sourcecountry": "Mexico"},
                       {"url": "x", "title": "malo", "seendate": "basura"}]}
    df = ns.parse_artlist(js, "WALMEX.MX")
    assert len(df) == 1 and df.loc[0, "ticker"] == "WALMEX.MX" and str(df.loc[0, "ts_utc"].tz) == "UTC"
    s = ns.parse_timeline({"timeline": [{"series": "Average Tone", "data": [{"date": "20261208T000000Z", "value": -1.5}, {"date": "20261209T000000Z", "value": 0.5}]}]})
    assert list(s.values) == [-1.5, 0.5]
    assert "query=" in ns.build_url('"Banorte"', "timelinetone")


def test_gkg_sql_builder():
    from bmvswing import news_sources as ns
    al = {"CEMEXCPO.MX": ['"Cemex"'], "GCC.MX": ['"GCC" cemento'], "OMAB.MX": ['"OMA" "Centro Norte"'], "WALMEX.MX": ['"Walmart de México"', '"Walmex"']}
    assert ns.alias_phrases(al["GCC.MX"], "GCC.MX") == []                       # ambigua: se descarta
    assert ns.alias_phrases(al["OMAB.MX"], "OMAB.MX") == ["grupo aeroportuario del centro norte"]
    assert ns.alias_phrases(["\"Grupo México\""], "GMEXICOB.MX") == ["grupo mexico"]            # GDELT guarda sin acentos
    sql = ns.build_gkg_sql(al, "2024-01-01", "2024-02-01")
    assert "'CEMEXCPO.MX'" in sql and "'WALMEX.MX'" in sql and "'GCC.MX'" not in sql
    assert "hour" in sql.lower() and ">= 15" in sql                                # regla de sesión tras el cierre
    assert "V2Themes" not in sql and "DocumentIdentifier" not in sql              # solo columnas necesarias (costo)
    assert "20240101000000" in sql and "20240201000000" in sql
