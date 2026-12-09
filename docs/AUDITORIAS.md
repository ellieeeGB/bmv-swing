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
