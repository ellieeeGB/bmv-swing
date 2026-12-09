"""Divisiones temporales y caja ciega.

- Entrenamiento/validación: walk-forward con ventana expansiva y embargo (evita fuga entre ventanas).
- Caja ciega (2025-2026): se abre UNA sola vez. Después de abrirla ya no sirve para ajustar nada;
  si se vuelve a mirar para decidir cambios, queda contaminada y hay que validar con datos nuevos (paper trading).
"""
import json
from pathlib import Path
import pandas as pd

def walk_forward_folds(index, train_end, n_folds=5, min_train_frac=0.5, embargo_days=20):
    """Devuelve lista de (train_idx, valid_idx) usando solo fechas <= train_end."""
    idx = pd.DatetimeIndex(index)
    idx = idx[idx <= pd.Timestamp(train_end)].sort_values()
    n = len(idx)
    start = int(n * min_train_frac)
    edges = [start + round(i * (n - start) / n_folds) for i in range(n_folds + 1)]
    folds = []
    for a, b in zip(edges[:-1], edges[1:]):
        valid = idx[a:b]
        if len(valid) == 0:
            continue
        train_cut = valid[0] - pd.Timedelta(days=embargo_days)
        train = idx[idx < train_cut]
        folds.append((train, valid))
    return folds

class BlindTestGuard:
    """Registra la apertura de la caja ciega; una segunda apertura falla."""
    def __init__(self, lock_path=".blind_test_lock.json"):
        self.path = Path(lock_path)

    def is_open(self):
        return self.path.exists()

    def open_once(self, note=""):
        if self.path.exists():
            raise RuntimeError(
                "La caja ciega ya se abrió. Sus datos están contaminados para tuning; usa paper trading como nueva prueba."
            )
        self.path.write_text(json.dumps({"opened_at": pd.Timestamp.now().isoformat(), "note": note}))

def blind_test_slice(df, start, end, guard):
    """Entrega los datos de la caja ciega solo si la guardia no se había abierto."""
    guard.open_once(note="blind test slice requested")
    return df.loc[pd.Timestamp(start):pd.Timestamp(end)]
