import pandas as pd
from bmvswing import paper

C = dict(commission_rate=0.0025, iva_on_commission=0.16, min_commission_mxn=0.0, spread_bps=10, slippage_bps=5, capital_gains_tax=0.0)
P = {"A": 100.0, "B": 50.0}


def test_pesos_igual_y_veto():
    liq = pd.Series({"A": 5, "B": 4, "C": 3, "D": 1})
    assert paper.target_weights(liq, 3) == {"A": 1 / 3, "B": 1 / 3, "C": 1 / 3}
    assert "B" not in paper.target_weights(liq, 3, veto={"B"})


def test_ordenes_enteras_y_relleno_no_excede_efectivo():
    s = paper.new_state(5000)
    o = paper.orders_from_targets(s, P, {"A": 0.5, "B": 0.5})
    assert {x["ticker"]: x["qty"] for x in o} == {"A": 25, "B": 50}
    s["pending"] = o
    f = paper.fill_pending(s, P, C)
    assert s["cash"] >= 0 and sum(x["qty"] for x in f) >= 70
    assert paper.equity(s, P) < 5000        # los costos restan


def test_banda_evita_ajustes_pequenos():
    s = paper.new_state(0); s["shares"] = {"A": 25, "B": 50}; s["cash"] = 0
    assert paper.orders_from_targets(s, {"A": 101.0, "B": 49.0}, {"A": 0.5, "B": 0.5}) == []


def test_idempotencia_y_bloqueo():
    s = paper.new_state(5000)
    o = [{"ticker": "A", "side": "BUY", "qty": 10}]
    now, bar = pd.Timestamp("2026-12-09"), pd.Timestamp("2026-12-08")
    ok, why = paper.accept_orders(s, o, P, bar, now, floor=3000, max_order_value=2000)
    assert ok and not why
    ok2, why2 = paper.accept_orders(s, o, P, bar, now, floor=3000, max_order_value=2000)
    assert not ok2 and "duplicada" in why2[0]
