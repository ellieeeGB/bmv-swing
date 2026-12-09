"""Paper trading (sin dinero): estado, pesos objetivo, órdenes con acciones ENTERAS y relleno simulado al cierre del día
siguiente (como el motor de backtest: señal al cierre de t, ejecución en t+1). Todo es puro: el script solo guarda/lee JSON.
Cada orden pasa por monitor.pre_trade_checks antes de aceptarse."""
from __future__ import annotations

import math

import pandas as pd

from .costs import one_way_cost
from .monitor import pre_trade_checks


def new_state(cash: float) -> dict:
    return {"cash": float(cash), "shares": {}, "pending": [], "peak": float(cash), "sent": [], "log": []}


def equity(state: dict, prices: dict[str, float]) -> float:
    return state["cash"] + sum(q * prices.get(t, 0.0) for t, q in state["shares"].items())


def target_weights(liquidity: pd.Series, n_top: int, veto: set[str] | None = None) -> dict[str, float]:
    """Igual peso entre las `n_top` más líquidas (liquidez PREVIA), quitando las vetadas por noticias."""
    top = [t for t in liquidity.dropna().sort_values(ascending=False).index[:n_top] if t not in (veto or set())]
    return {t: 1 / len(top) for t in top} if top else {}


def orders_from_targets(state: dict, prices: dict[str, float], weights: dict[str, float], band: float = 0.15,
                        min_order_mxn: float = 300.0) -> list[dict]:
    """Órdenes (acciones enteras) para acercarse a los pesos. No se opera si la desviación < `band` del objetivo o la
    orden vale menos de `min_order_mxn` (evita pagar costos por ajustes pequeños). Primero ventas, luego compras."""
    eq = equity(state, prices)
    out = []
    for t in sorted(set(state["shares"]) | set(weights)):
        px = prices.get(t)
        if not px:
            continue
        cur = state["shares"].get(t, 0)
        tgt = math.floor(weights.get(t, 0.0) * eq / px)
        diff = tgt - cur
        if diff == 0 or abs(diff) * px < min_order_mxn:
            continue
        if cur > 0 and t in weights and abs(diff * px) < band * weights[t] * eq:
            continue
        out.append({"ticker": t, "side": "BUY" if diff > 0 else "SELL", "qty": abs(diff)})
    return sorted(out, key=lambda o: o["side"] != "SELL")


def fill_pending(state: dict, fill_prices: dict[str, float], costs: dict, tax: float = 0.0) -> list[dict]:
    """Rellena las órdenes pendientes al cierre dado. Compra solo si alcanza el efectivo (reduce cantidad)."""
    fills = []
    for o in state["pending"]:
        px = fill_prices.get(o["ticker"])
        if not px:
            continue
        q = o["qty"]
        if o["side"] == "BUY":
            while q > 0 and q * px + one_way_cost(q * px, costs) > state["cash"]:
                q -= 1
            if q == 0:
                continue
            state["cash"] -= q * px + one_way_cost(q * px, costs)
            state["shares"][o["ticker"]] = state["shares"].get(o["ticker"], 0) + q
        else:
            q = min(q, state["shares"].get(o["ticker"], 0))
            if q == 0:
                continue
            state["cash"] += q * px - one_way_cost(q * px, costs)
            state["shares"][o["ticker"]] -= q
            if state["shares"][o["ticker"]] == 0:
                del state["shares"][o["ticker"]]
        fills.append({**o, "qty": q, "price": px})
    state["pending"] = []
    return fills


def accept_orders(state: dict, orders: list[dict], prices: dict[str, float], last_bar: pd.Timestamp, now: pd.Timestamp,
                  floor: float, max_order_value: float, diffs: list[str] | None = None) -> tuple[list[dict], list[str]]:
    """Filtra con los controles previos a la orden. Devuelve (aceptadas, razones de bloqueo)."""
    eq = equity(state, prices); state["peak"] = max(state["peak"], eq)
    ok, why = [], []
    for o in orders:
        key = f"{last_bar.date()}:{o['ticker']}:{o['side']}"
        r = pre_trade_checks(last_bar=last_bar, now=now, equity=eq, peak=state["peak"], floor=floor, diffs=diffs or [],
                             order_value=o["qty"] * prices[o["ticker"]], max_order_value=max_order_value, already_sent=key in state["sent"])
        if r:
            why.append(f"{key}: " + "; ".join(r))
        else:
            ok.append(o); state["sent"].append(key)
    state["pending"] = ok
    return ok, why


# --- Referencia "canasta ideal": mismo universo y pesos, acciones FRACCIONARIAS, sin T+1, mismos costos (por lado). ---
# Criterio de salida del paper trading (D16): la cartera real (acciones enteras, T+1) debe igualar o superar a esta
# referencia neta de costos, o la diferencia debe explicarse (redondeo a acciones enteras, efectivo ocioso).
def bench_equity(B: dict, prices: dict[str, float]) -> float:
    return B["cash"] + sum(q * prices.get(t, 0.0) for t, q in B["units"].items())


def bench_rebalance(B: dict, prices: dict[str, float], weights: dict[str, float], costs: dict) -> None:
    """Lleva la referencia a los pesos objetivo (fraccionario). Ventas primero; el costo se paga por lado sobre lo operado."""
    eq = bench_equity(B, prices)
    diffs = {t: weights.get(t, 0.0) * eq / prices[t] - B["units"].get(t, 0.0)
             for t in set(B["units"]) | set(weights) if prices.get(t)}
    for t in sorted(diffs, key=lambda x: diffs[x] > 0):          # ventas primero
        notional = abs(diffs[t]) * prices[t]
        if notional < 0.005 * eq and B["units"]:   # no opera ajustes <0.5% del capital (equivale a la banda/mínimo del real)
            continue
        fee = one_way_cost(notional, costs)
        B["cash"] += -(notional + fee) if diffs[t] > 0 else (notional - fee)
        B["units"][t] = B["units"].get(t, 0.0) + diffs[t]
        if B["units"][t] < 1e-12:
            B["units"].pop(t)


def bench_new(cash: float, prices: dict[str, float], weights: dict[str, float], costs: dict) -> dict:
    B = {"cash": float(cash), "units": {}}
    bench_rebalance(B, prices, weights, costs)
    return B


def apply_dividends(holder: dict, key: str, divs: dict[str, float]) -> float:
    """Acredita al efectivo los dividendos en efectivo (MXN por acción) de las posiciones actuales. `holder` = estado (key='shares')
    o referencia (key='units'). Aproximación: usa las posiciones al momento de procesar (el paso se corre cada día hábil).
    No descuenta impuesto sobre dividendos (SUPUESTO; ver DECISIONES)."""
    tot = sum(q * divs.get(t, 0.0) for t, q in holder[key].items())
    holder["cash"] += tot
    return tot
