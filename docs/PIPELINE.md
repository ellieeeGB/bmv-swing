# Pipeline bmv-swing (estado al 9 dic 2026)

Este documento describe el flujo completo, qué parte existe y qué parte falta. Se actualiza cada vez que cambia algo
(`BITACORA.md` cuenta el porqué; `EXPERIMENTOS.md` cuenta qué se probó). Nada de esto garantiza ganancias.

## 1. Reglas fijas
1. Tres entradas obligatorias en la decisión: histórico, noticias en tiempo real y predicciones del modelo.
2. Todo análisis usa 2010-01-01 a 2024-12-31 (`data.train_slice`). La caja ciega 2025-01-01 a 2026-12-09 se abre una sola vez.
3. Todo backtest incluye costos e impuestos (`costs.py`). La señal de hoy opera con el retorno de mañana o más tarde.
4. Datos congelados con huella sha256; si un archivo cambia, el código se detiene. Cambios a datos congelados quedan en `MANIFEST.json`.
5. Cada prueba se anota en `EXPERIMENTOS.md`. Sin dinero real antes de paper trading. Kill-switch en 3,000 MXN de capital.

## 2. Flujo
```
Yahoo / IBKR / noticias ──> descarga congelada ──> limpieza y calidad ──> features ──┐
                                (data/raw, MANIFEST)   (stale_reason, validación)     │
 historial de precios ───────────────────────────────────────────────────────────────┤
 noticias en vivo (clasificadas, con hora) ──────────────────────────────────────────┼─> capa de decisión
 predicciones del modelo (probabilidad calibrada) ───────────────────────────────────┘        │
                                                                                    riesgo y tamaño
                                                                       (volatilidad, stops, kill-switch)
                                                                                              │
                                                       órdenes sugeridas ──> tú confirmas ──> registro
```

## 3. Etapas

| # | Etapa | Entrada → salida | Código | Compuerta | Estado |
|---|---|---|---|---|---|
| 0 | Configuración y reglas | `config/config.yaml`, `universe.yaml` | `config.py` | — | Hecho |
| 1 | Precios del universo | Yahoo → `data/raw/*.csv` + `MANIFEST.json` | `scripts/download_universe.py`, `data.py` | Descarga única congelada | Hecho (25 emisoras) |
| 1b | Contexto | IPC, NAFTRAC, USD/MXN, VIX, S&P → `data/raw_extra/` | `scripts/download_extras.py` | Igual | Hecho |
| 2 | Calidad y validación | datos → informe | `data.stale_reason`, `check_data_quality.py`, `validate_vs_reference.py` | Mediana de diferencia vs IBKR ≤ 0.5%; sin series estancadas | Hecho (AMXB excluida) |
| 3 | Líneas base | retornos → tabla | `backtest.py`, `run_baselines.py` | Vara: NAFTRAC con dividendos | Hecho |
| 4 | Volatilidad y riesgo | retornos → pronóstico de volatilidad, tamaño | `risk.py` (tamaño, kill-switch) | Baja el drawdown frente a tamaño fijo | Parcial: falta HAR/GARCH |
| 5 | Señales históricas | panel de retornos → señal | `reversal.py`, `run_reversal.py` | Gana al placebo tras costos, estable por periodos | En curso (reversión) |
| 6 | Noticias | fuentes → eventos con hora, sentimiento, severidad | — | Ablación con y sin noticias | Pendiente (diseño en `MODELO_Y_NOTICIAS.md`) |
| 7 | Modelo de predicción | features → probabilidad calibrada | — | Mejora robusta sobre la etapa 5 en walk-forward | Pendiente |
| 8 | Capa de decisión | 3 entradas + riesgo → órdenes | — | Coherencia en validación | Pendiente |
| 9 | Caja ciega | modelo congelado → informe | `splits.BlindTestGuard` | Una sola apertura | Lista, sin abrir |
| 10 | Paper trading | señales en vivo sin dinero | — | 8-12 semanas dentro de lo esperado | Pendiente |
| 11 | Dinero real | fracción de los 5,000 MXN | — | Tras paso 10, kill-switch activo | Pendiente |

## 4. Cómo correr lo que existe (desde la raíz, en orden)
1. `pip install -r requirements.txt`
2. `python3 scripts/download_universe.py` y `python3 scripts/download_extras.py` (una vez; no sobrescriben).
3. `python3 scripts/validate_vs_reference.py` (contraste con IBKR) y `python3 scripts/check_data_quality.py`.
4. `python3 scripts/run_baselines.py`.
5. `python3 scripts/run_reversal.py` (cuando esté listo).
6. Pruebas: `pytest`.

## 5. Mapa de archivos
- `config/config.yaml` (capital, riesgo, costos, fechas), `config/universe.yaml` (candidatas).
- `src/bmvswing/`: `config`, `costs`, `risk`, `splits`, `data`, `backtest`, `reversal` (en curso).
- `scripts/`: descarga, validación, calidad, líneas base, sondeos (`probe_marketstack`, `probe_yfinance`), `fix_amx_splice` (sin uso: AMXL.MX no existe en Yahoo).
- `data/raw`, `data/raw_extra` (congelados, no se versionan), `data/reference/ibkr_closes.csv` (contraste).
- `docs/`: `PLAN`, `PIPELINE`, `BITACORA`, `EXPERIMENTOS`, `MODELO_Y_NOTICIAS`. `.env` guarda claves y no se versiona.

## 6. Supuestos abiertos
- Comisión y mínimo reales de tu casa de bolsa en la BMV; si hay acciones fraccionarias (se supone que sí).
- Retención de 10% de ISR sobre ganancia (verificar con contador o SAT).
- Sesgo de supervivencia en el universo y liquidez medida con datos de 2026.
- La cuenta de IBKR conectada muestra 100 MXN.
- Noticias: acceso y cobertura real del histórico de GDELT sin verificar.

## Adiciones tras auditoria #1 (2026-12-09) - etapas NUEVAS pendientes
- 3b Especificacion del objetivo/etiquetado (triple barrera o retorno a h dias; AFML cap.3) y pesos por solapamiento.
- 5b Implementar DSR y PBO (hoy solo se cuenta ensayos).
- 5c Modelo de liquidacion T+1 y de lotes/fracciones BMV en el backtest.
- 6b Capa de decision: como se combinan historia, noticias y prediccion (reglas, pesos, veto). Sin especificar.
- 7b Pipeline de noticias: esquemas, fuentes, latencia, desduplicacion, backtest con clasificador congelado.
- 9b Ejecucion: ordenes IBKR, conciliacion posiciones/efectivo, idempotencia, frescura de datos.
- 10b Monitoreo y kill switch automatico, paper trading con criterio de salida definido.
- Transversal: limite de correlacion entre posiciones; universo con liquidez rodante.

## Estado tras auditoría #2 (2026-12-09)
- Etapa 5 (evaluación): DSR/PBO implementados; universo punto-en-el-tiempo; 89 pruebas registradas. Resultado: sin ventaja activa neta de costos en precio.
- Reorientación: la línea base es la canasta igual peso (D12). Las etapas pendientes 6b (capa de decisión), 7b (noticias), 9b-10b (ejecución, monitoreo) siguen, pero ahora con una pregunta clara: ¿las noticias/volatilidad/ML añaden algo SOBRE la canasta, neto de costos?
- Siguiente: diseño y diagnóstico de la señal de noticias (GDELT/clasificador congelado) como variable incremental; volatilidad HAR/GARCH para dimensionar; paper trading con GBM.

- 6b/7b/9b/10b: especificados en docs/NOTICIAS_Y_DECISION.md; implementados como funciones puras con pruebas: news.py (dedup, sesión punto-en-el-tiempo, tono diario, z-score) y monitor.py (datos viejos, kill switch, conciliación, controles previos a la orden). Falta: ingesta real (red) y clasificador congelado.

- Paper trading implementado (paper.py + scripts/update_live_data.py, paper_step.py): estado, pesos, órdenes con acciones enteras, relleno T+1, controles previos a la orden. Falta: correrlo 3 meses reales (criterio de salida: igualar o superar a la canasta ideal neto de costos y cero bloqueos inexplicados) y cargar noticias reales.
