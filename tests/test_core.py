import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import pandas as pd, pytest
from bmvswing.config import load_config
from bmvswing.costs import round_trip_cost, breakeven_return, net_pnl
from bmvswing.risk import position_size, kill_switch, drawdown
from bmvswing.splits import walk_forward_folds, BlindTestGuard, blind_test_slice

C = load_config()["costs"]

def test_breakeven_is_positive_and_realistic():
    be = breakeven_return(1500, C)
    assert 0.004 < be < 0.015   # costos GBM: ida y vuelta entre 0.4% y 1.5%


def test_minimo_por_orden_domina_en_posiciones_chicas():
    ibkr = dict(C, commission_rate=0.001, min_commission_mxn=60.0)   # IBKR México publicado
    assert breakeven_return(1500, ibkr) > 0.05 > breakeven_return(1500, C)

def test_net_pnl_flat_trade_loses_costs():
    assert net_pnl(100, 100, 10, C) < 0

def test_position_size_respects_risk_and_cap():
    s = position_size(5000, 100, 95, 0.02, 0.30)
    assert s == pytest.approx(min(100 / 5, 1500 / 100))
    assert position_size(5000, 100, 105, 0.02, 0.30) == 0.0

def test_kill_switch_and_drawdown():
    assert kill_switch(3000, 3000) and not kill_switch(3001, 3000)
    assert drawdown([100, 120, 90, 110]) == pytest.approx(-0.25)

def test_walk_forward_no_leakage_and_no_blind_data():
    idx = pd.bdate_range("2010-01-01", "2026-12-09")
    folds = walk_forward_folds(idx, "2024-12-31", n_folds=5, embargo_days=20)
    assert len(folds) == 5
    for tr, va in folds:
        assert tr.max() < va.min() - pd.Timedelta(days=19)
        assert va.max() <= pd.Timestamp("2024-12-31")

def test_blind_box_opens_once(tmp_path):
    df = pd.DataFrame({"x": range(10)}, index=pd.bdate_range("2025-01-01", periods=10))
    g = BlindTestGuard(tmp_path / "lock.json")
    out = blind_test_slice(df, "2025-01-01", "2025-01-14", g)
    assert len(out) == 10
    with pytest.raises(RuntimeError):
        blind_test_slice(df, "2025-01-01", "2025-01-14", g)
