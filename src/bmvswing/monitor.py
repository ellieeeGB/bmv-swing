"""Controles operativos (funciones puras): frescura de datos, kill switch y conciliación con el broker.

Origen: guías de producción (datos viejos tratados como actuales, cuentas desconciliadas tras una caída, caso Knight
Capital: sin freno automático). Toda orden pasa por `pre_trade_checks`; si algo falla, NO se opera.
"""
from __future__ import annotations

import pandas as pd


def stale_data(last_bar: pd.Timestamp, now: pd.Timestamp, max_age_days: int = 4) -> bool:
    """True si la última barra es más vieja que `max_age_days` días naturales (cubre fines de semana largos)."""
    return (now.normalize() - last_bar.normalize()).days > max_age_days


def kill_switch(equity: float, peak: float, floor: float, max_dd: float = 0.25) -> str | None:
    """Motivo para detener TODO, o None. Piso absoluto (MXN) o caída desde el máximo."""
    if equity <= floor:
        return f"capital {equity:,.0f} <= piso {floor:,.0f}"
    if peak > 0 and equity / peak - 1 <= -max_dd:
        return f"caída {equity / peak - 1:.1%} desde el máximo"
    return None


def reconcile(expected: dict[str, float], broker: dict[str, float], cash_expected: float, cash_broker: float,
              tol_shares: float = 1e-6, tol_cash: float = 1.0) -> list[str]:
    """Diferencias entre lo que cree el sistema y lo que reporta el broker. Lista vacía = conciliado."""
    out = []
    for t in sorted(set(expected) | set(broker)):
        a, b = expected.get(t, 0.0), broker.get(t, 0.0)
        if abs(a - b) > tol_shares:
            out.append(f"{t}: sistema {a} vs broker {b}")
    if abs(cash_expected - cash_broker) > tol_cash:
        out.append(f"efectivo: sistema {cash_expected:,.2f} vs broker {cash_broker:,.2f}")
    return out


def pre_trade_checks(*, last_bar: pd.Timestamp, now: pd.Timestamp, equity: float, peak: float, floor: float,
                     diffs: list[str], order_value: float, max_order_value: float, already_sent: bool) -> list[str]:
    """Razones para BLOQUEAR una orden (vacío = puede salir). `already_sent` evita órdenes duplicadas (idempotencia)."""
    why = []
    if stale_data(last_bar, now): why.append("datos desactualizados")
    ks = kill_switch(equity, peak, floor)
    if ks: why.append("kill switch: " + ks)
    if diffs: why.append("sin conciliar: " + "; ".join(diffs))
    if order_value > max_order_value: why.append(f"orden {order_value:,.0f} > máximo {max_order_value:,.0f}")
    if already_sent: why.append("orden duplicada")
    return why
