<p align="center">
<picture>
<source media="(prefers-color-scheme: dark)" srcset="docs/portada/banner-oscuro.svg">
<img src="docs/portada/banner-claro.svg" width="100%" alt="BMV Swing">
</picture>
</p>

Sistema de swing trading (días a semanas) para la Bolsa Mexicana de Valores. Capital inicial: 5,000 MXN.
Plan completo: `docs/PLAN.md`. Configuración: `config/config.yaml`.

Reglas de oro
1. Tres entradas obligatorias: histórico, noticias en tiempo real y predicciones del modelo.
2. Entrenar con datos hasta 2024-12-31; la caja ciega 2025-01-01 → 2026-12-09 se abre una sola vez.
3. Ningún dinero real antes de pasar paper trading.
4. Todo backtest incluye costos e impuestos (`src/bmvswing/costs.py`).
5. Kill-switch: el sistema se apaga si el capital baja de 3,000 MXN.

Pruebas: `pip install -r requirements.txt && pytest`


## Uso diario en tu laptop (paper trading, SIN dinero)
1. `python3 scripts/update_live_data.py` (descarga barras recientes a `data/live/`).
2. (opcional) `python3 scripts/fetch_news.py` (Google News RSS por defecto; `--source gdelt` si GDELT te deja) y luego `python3 scripts/build_news_features.py`.
3. `python3 scripts/paper_step.py` (rellena órdenes del día anterior, propone rebalanceo si toca y guarda `state/paper_state.json` y `reports/paper/AAAA-MM-DD.json`; además `reports/paper/history.csv` compara tu equity con la canasta ideal). Respalda `state/paper_state.json`: no va en git.

## Histórico de noticias (una sola vez, con tu cuenta de Google Cloud)
`python3 scripts/bq_gkg_history.py --project TU_PROYECTO --dry-run` estima el costo sin gastar; luego sin `--dry-run` con `--max-gb-total` (ver cabecera del script). Nunca descarga 2025+ (caja ciega).
Docs clave: `docs/REGLAS.md`, `docs/DECISIONES.md`, `docs/EXPERIMENTOS.md`, `docs/AUDITORIAS.md`, `docs/PIPELINE.md`, `docs/NOTICIAS_Y_DECISION.md`.
Pruebas: `PYTHONPATH=src python -m pytest -q`.
