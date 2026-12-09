"""Tamaño de posición y kill-switch."""
import math

def position_size(equity, entry, stop, risk_frac, max_position_pct, fractional=True):
    """Acciones tales que perder hasta el stop cuesta risk_frac*equity, con tope por posición."""
    if entry <= 0 or stop <= 0 or stop >= entry:
        return 0.0
    risk_per_share = entry - stop
    shares = (equity * risk_frac) / risk_per_share
    shares = min(shares, (equity * max_position_pct) / entry)
    return shares if fractional else float(math.floor(shares))

def kill_switch(equity, floor):
    """True si el sistema debe apagarse."""
    return equity <= floor

def drawdown(equity_curve):
    """Máximo drawdown (fracción negativa) de una curva de capital."""
    peak = float("-inf")
    worst = 0.0
    for v in equity_curve:
        peak = max(peak, v)
        worst = min(worst, v / peak - 1.0)
    return worst
