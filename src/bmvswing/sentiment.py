"""Clasificador de tono CONGELADO v1 (léxico en español para titulares financieros). Determinista y versionado.
Es una línea base débil, no el modelo final: se reemplaza por FinBERT multilingüe congelado cuando se pueda descargar
(desde la laptop; el entorno de Claude no llega a huggingface.co). Cambiar el léxico = nueva versión (nunca editar v1)."""
from __future__ import annotations

import re
import unicodedata

VERSION = "lex-v1"
POS = {"sube", "suben", "alza", "gana", "ganan", "ganancia", "ganancias", "crece", "crecen", "crecimiento", "récord", "record",
       "máximo", "maximos", "máximos", "supera", "superan", "mejora", "mejoran", "utilidad", "utilidades", "dividendo", "recompra",
       "aprueba", "optimismo", "rebote", "repunta", "avanza", "expansión", "contrato", "adquiere", "upgrade", "recomienda"}
NEG = {"cae", "caen", "baja", "bajan", "caída", "pierde", "pierden", "pérdida", "pérdidas", "desploma", "desplome", "crisis", "multa",
       "demanda", "fraude", "investigación", "investiga", "recorte", "recortan", "despidos", "quiebra", "deuda", "suspende", "huelga",
       "arancel", "aranceles", "riesgo", "incertidumbre", "retrocede", "cancela", "incumple", "downgrade", "sanción", "sanciona"}


def _norm(w: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", w.lower()) if unicodedata.category(c) != "Mn")


_P = {_norm(w) for w in POS}
_N = {_norm(w) for w in NEG}


def tone(title: str) -> float:
    """(#positivas - #negativas) / (#positivas + #negativas), en [-1, 1]; 0 si no hay palabras del léxico."""
    toks = re.findall(r"[a-záéíóúñü]+", title.lower())
    p = sum(_norm(t) in _P for t in toks)
    n = sum(_norm(t) in _N for t in toks)
    return 0.0 if p + n == 0 else (p - n) / (p + n)
