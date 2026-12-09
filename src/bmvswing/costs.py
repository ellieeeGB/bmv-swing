"""Modelo de costos. Con capital chico los costos dominan: se aplican en TODO backtest."""

def one_way_cost(notional, c):
    """Costo de una pata (compra o venta) en MXN."""
    commission = max(notional * c["commission_rate"], c.get("min_commission_mxn", 0.0))
    commission_total = commission * (1 + c["iva_on_commission"])
    market = notional * (c["spread_bps"] / 2 + c["slippage_bps"]) / 1e4
    return commission_total + market

def round_trip_cost(notional, c):
    return 2 * one_way_cost(notional, c)

def breakeven_return(notional, c):
    """Retorno bruto mínimo (fracción) para empatar tras costos de ida y vuelta."""
    return round_trip_cost(notional, c) / notional

def net_pnl(entry, exit_, shares, c):
    """P&L neto: ganancia bruta - costos - impuesto sobre ganancia positiva."""
    gross = (exit_ - entry) * shares
    costs = one_way_cost(entry * shares, c) + one_way_cost(exit_ * shares, c)
    pre_tax = gross - costs
    tax = max(pre_tax, 0.0) * c["capital_gains_tax"]
    return pre_tax - tax
