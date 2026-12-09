import numpy as np
from bmvswing.validation import psr, dsr, expected_max_sharpe, pbo, min_backtest_length


def test_psr_ruido_vs_senal():
    rng = np.random.default_rng(1)
    assert psr(rng.normal(0, 0.01, 2000)) < 0.95           # ruido puro: no significativo (semilla fija)
    assert psr(rng.normal(0.002, 0.01, 2000)) > 0.99        # señal fuerte


def test_dsr_penaliza_pruebas():
    rng = np.random.default_rng(2)
    r = rng.normal(0.0006, 0.01, 1500)
    assert dsr(r, 100, 0.0004**2 * 0 + 0.0004) < dsr(r, 2, 0.0004)
    assert expected_max_sharpe(1000, 1.0) > expected_max_sharpe(10, 1.0) > 0


def test_pbo_ruido_cercano_a_mitad_y_senal_baja():
    rng = np.random.default_rng(3)
    noise = rng.normal(0, 0.01, (1600, 20))
    assert pbo(noise)["pbo"] >= 0.5   # en ruido, CSCV da >=0.5 (la media total es fija: mejor IS => peor OOS)
    sig = noise.copy(); sig[:, 0] += 0.003                  # una variante realmente buena
    assert pbo(sig)["pbo"] < 0.1


def test_min_btl_crece_con_pruebas():
    assert min_backtest_length(100) > min_backtest_length(5)
