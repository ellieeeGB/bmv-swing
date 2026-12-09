# AUDITORIAS

## Auditoria #1 - 2026-12-09 (primera, tras rondas de datos y baselines)
Veredicto resumido (detalle en la respuesta a Elliot):
- CORRECTO en fondo: congelado de datos, caja ciega, costos explicitos, placebo, VR, registro de experimentos.
- INCOMPLETO: falta especificacion de etiquetado/objetivo, capa de decision (3 variables), pipeline de noticias,
  ejecucion/conciliacion/monitoreo, DSR/PBO, modelo T+1 y lotes, limite de correlacion entre posiciones.
- Limpieza: ver lista en _to_delete/ (fix_amx_splice.py, probe_marketstack.py, probe_yfinance.py).
- Parametros sin investigar: ver DECISIONES.md seccion SUPUESTOS.
Proxima auditoria: tras 5 pasos mas o al cerrar etapa 5 (lo que ocurra primero).

## Auditoria #2 - 2026-12-09 (tras DSR/PBO, costos, reversión, GBM, momentum)
Hallazgos y correcciones aplicadas (sin esperar aprobación, por instrucción de Elliot):
1. ERROR propio: al cambiar la comisión, el escenario "cero" heredó el mínimo de 60 MXN y dio NaN/ruina. Corregido y repetido.
2. ERROR de motor: capital negativo tras ruina. Corregido (se fija en 0) con prueba.
3. SESGO: el universo se eligió con liquidez de 2026 (mira el futuro). Corregido con `rolling_liquidity_mask` (top N por liquidez previa) y flag `--pit`; el resultado de momentum empeoró, confirmando el sesgo. La supervivencia sigue sin corregirse (solo hay emisoras que cotizan hoy).
4. PRUEBA mal planteada: asumí que PBO en ruido ~0.5; con CSCV es >= 0.5. Corregida.
5. Parámetros de costos: ya con fuente (IBKR publicado) o etiquetados SUPUESTO (GBM sin mínimo, IVA).
6. Limpieza: scripts inútiles en _to_delete/ (ignorado por git). Sin código muerto adicional.
Qué funcionó: reversión bruta a 5 días (placebo 0.00 en dos universos). Qué no: reversión neta (rotación), momentum (no supera al azar).
Encaja con PIPELINE: etapas 5 (evaluación) avanzadas; faltan 3b, 6b, 7b, 9b, 10b. Próxima auditoría: tras 5 pasos más.

## Auditoria #3 - 2026-12-09 (tras E10-E13, noticias, monitor)
- Prueba débil encontrada y corregida: una aserción con "or" que nunca fallaba (test canasta); ahora exacta.
- Parámetros nuevos con fuente: tono = léxico v1 (SUPUESTO declarado y versionado), alias de noticias (SUPUESTO), umbrales de monitor (-25%, 4 días; SUPUESTO razonable de guías operativas).
- Evidencia resumida: ninguna regla activa de precio ni ponderación vence a la canasta neto de costos (91 pruebas); la volatilidad sí es predecible (HAR).
- Brechas reales abiertas: (1) sin histórico de noticias (requiere BigQuery del usuario) -> la señal de noticias NO se puede validar todavía, solo en paper trading; (2) sesgo de supervivencia; (3) etiquetado/objetivo (3b) no aplica mientras no haya modelo de predicción de precio; (4) T+1 y lotes sin modelar (impacto bajo con rebalanceo mensual); (5) la caja ciega sigue cerrada.
- Limpieza: sin código muerto; _to_delete/ ignorado por git.
Próxima auditoría: tras 5 pasos más.

## Auditoria #4 - 2026-12-09 (tras ingesta BigQuery, seguimiento paper, E15, correcciones)
- Errores reales encontrados y corregidos: (1) paper_step.py tenía `args = ap.parse_args()` dentro de un comentario (no corría); (2) fetch_news.py sin reintentos ni pausa suficiente provocó 429 de GDELT; (3) el paper trading y el primer E15 ignoraban dividendos (subestimaba ~3 pts de CAGR); (4) la referencia ideal rebalanceaba por ajustes triviales pagando costos: ahora no opera ajustes <0.5%.
- Riesgo de datos: el histórico de noticias mezclaría entidades homónimas (Liverpool FC, GCC del Golfo): nombres ambiguos descartados y fuentes limitadas a medios mexicanos.
- Higiene: state/ y archivos diarios de reports/paper/ y data/news/raw|gkg, data/live son datos operativos: fuera de git (el historial reports/paper/history.csv sí se versiona). Pruebas: 48, todas pasan.
- Conteo de pruebas de hipótesis: 96 (E15 sumó 3). Sin código muerto nuevo.
- Brechas abiertas (sin cambio): histórico de noticias no descargado (requiere el proyecto de Google Cloud del usuario); sesgo de supervivencia sin corregir (no hay datos de emisoras deslistadas); caja ciega cerrada; GBM mínimo por orden/IVA/lote sin verificar; FinBERT no disponible desde el entorno.
- Encaja con PIPELINE: etapas 6b (noticias) con ingesta en vivo y plan histórico listo; 9b (paper) con referencia y seguimiento. Próxima auditoría: tras 5 pasos más o antes de abrir la caja ciega.
