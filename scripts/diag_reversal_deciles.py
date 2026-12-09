"""Diagnóstico (E10, no es estrategia): retorno futuro a 5 días (entrando en t+2 al cierre, como el motor) por quintil de
retorno pasado de 5 días, universo punto-en-el-tiempo top 15, SOLO entrenamiento. Pregunta: ¿el rebote de las peores es
mayor que el costo de ida y vuelta (~0.8%)? Si no, ningún umbral de entrada lo salva."""
import sys, warnings
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from bmvswing import data
from bmvswing.config import load_config
cfg = load_config(); rets, frames = {}, {}
for p in sorted((ROOT / "data/raw").glob("*.csv")):
    if p.stem == "ranking": continue
    df = data.train_slice(data.load(ROOT / "data/raw", p.stem), cfg)
    if not data.stale_reason(df): rets[p.stem] = data.daily_returns(df); frames[p.stem] = df
R = pd.DataFrame(rets).sort_index(); E = data.rolling_liquidity_mask(frames, 15).reindex(R.index)
lr = np.log1p(R)
past = lr.rolling(5).sum()
fwd = lr[::-1].rolling(5).sum()[::-1].shift(-2)          # suma de t+2 .. t+6
past, fwd = past.where(E), fwd.where(E)
rows = []
for d in range(0, len(R), 5):                              # no solapar señales
    p_, f_ = past.iloc[d].dropna(), fwd.iloc[d].dropna()
    common = p_.index.intersection(f_.index)
    if len(common) < 10: continue
    q = pd.qcut(p_[common].rank(method="first"), 5, labels=False)
    ex = f_[common] - f_[common].mean()
    rows.append(ex.groupby(q).mean())
t = pd.DataFrame(rows)
res = pd.DataFrame({"n": t.count(), "media_%": 100 * t.mean(), "t": t.mean() / (t.std() / np.sqrt(t.count()))})
res.index = ["Q1 peores", "Q2", "Q3", "Q4", "Q5 mejores"]
pd.set_option("display.float_format", lambda x: f"{x:,.3f}")
print("Exceso del retorno futuro a 5 días sobre el promedio del universo, por quintil de retorno pasado de 5 días")
print(res)
print("\nCosto ida y vuelta con config:", 100 * 2 * (0.0025 * 1.16 + (10 / 2 + 5) / 1e4), "%")
