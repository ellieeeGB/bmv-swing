# AUDITORIAS

## Auditoria #1 - 2026-12-09 (primera, tras rondas de datos y baselines)
Veredicto resumido (detalle en la respuesta a Elliot):
- CORRECTO en fondo: congelado de datos, caja ciega, costos explicitos, placebo, VR, registro de experimentos.
- INCOMPLETO: falta especificacion de etiquetado/objetivo, capa de decision (3 variables), pipeline de noticias,
  ejecucion/conciliacion/monitoreo, DSR/PBO, modelo T+1 y lotes, limite de correlacion entre posiciones.
- Limpieza: ver lista en _to_delete/ (fix_amx_splice.py, probe_marketstack.py, probe_yfinance.py).
- Parametros sin investigar: ver DECISIONES.md seccion SUPUESTOS.
Proxima auditoria: tras 5 pasos mas o al cerrar etapa 5 (lo que ocurra primero).
