# REGISTRO DE DECISIONES
Formato: pregunta | fuentes | calidad | decision | cambiaria si...

## Investigadas (con fuente)
- D01 Evaluacion: walk-forward + purged CV + embargo + DSR/PBO. Fuentes: Lopez de Prado AFML cap.3,7,12; Bailey & LdP SSRN 2460551 y 2326253. Calidad: alta (metodologia estandar, tambien critica a si misma). Decision: adoptar; falta IMPLEMENTAR DSR/PBO en codigo.
- D02 Liquidacion BMV T+1 desde 27-may-2024. Fuente: comunicado Grupo BMV 27.05.24; Expansion. Calidad: alta (oficial). Decision: el efectivo de una venta esta disponible al dia habil siguiente; el backtest debe modelarlo (HOY NO lo modela).
- D03 IBKR opera BMV. Fuente: BrokerChooser (mayo 2026). Calidad: media (secundaria). Comision exacta NO verificada.
- D04 Reversion de corto plazo: documentada (Jegadeesh 1990; Novy-Marx & Velikov), mas fuerte en acciones poco liquidas; se paga con costos; existe "short-term momentum" en alta rotacion (Medhat & Schmeling). En emergentes hay evidencia mixta (Van der Hart et al. 2000: sin reversion). Calidad: media; ninguna es sobre BMV post-2020 con costos de 5,000 MXN. Decision: tratar como hipotesis; la prueba real es run_reversal.py.
- D05 Datos: Yahoo congelado + IBKR como cruce. Fuente: probes propios (validacion mediana 0.13-0.17%). Calidad: media (no oficial).
- D06 Volatilidad HAR/GARCH como base de sizing; ML no la supera de forma sistematica. Fuente: nota 10 (FEDS 2025-061, HARd to Beat). Calidad: media-alta.
- D07 LLM solo en vivo/paper, nunca en backtest (memorizacion). Fuente: nota 10 (FINSABER, KTD-Fin). Calidad: media.
- D08 Controles operativos (frescura de datos, conciliacion con broker, kill switch automatico; caso Knight Capital). Fuentes: guias de produccion/papers (arXiv 2101.08813). Calidad: media. Decision: agregar etapa de ejecucion y monitoreo al pipeline.

## SUPUESTOS (sin investigar a fondo; hay que validar)
- S01 Costos: comision 0.25%+IVA, spread 10 bps, slippage 5 bps (SUPUESTO; falta comision real de IBKR/casa de bolsa).
- S02 ISR 10% sobre ganancia (fuente secundaria, sin verificar con SAT/contador).
- S03 25 emisoras, k=3, grid L{2,5,10} x h{5,10}, retraso 1 dia, tolerancia 0.5%, umbrales stale 10%/5%.
- S04 Acciones fraccionarias en backtest (en BMV NO es seguro; ver auditoria).
- S05 Kill switch 3,000 MXN (lectura conservadora de "minimo 2 mil").

## Añadidas 2026-12-09 (tarde)
- D09 Costos IBKR México: tarifa fija 0.1% del valor, mínimo MXN 60 por orden. Fuente: interactivebrokers.com/pricing/commissions-stocks (oficial). Calidad: alta para comisión; IVA y cargos de terceros NO verificados. Decisión: usar en config (reemplaza el supuesto 0.25%). Consecuencia: con 5,000 MXN el costo de ida y vuelta es ~3% con 1 posición y ~8.5% con 3. IBKR no es viable para swing a este capital; cotizar casas de bolsa mexicanas (GBM+, Actinver, Kuspit, Finamex) o subir capital. Cambiaría si: otra casa de bolsa cobra sin mínimo, o el capital sube (el mínimo pesa menos arriba de ~25,000 MXN por pata).
- D10 Lote BMV: el reglamento define "lote" como cantidad mínima de valores por emisora y serie, pero no pude confirmar el valor vigente. SUPUESTO: se opera con acciones enteras; acciones fraccionarias no confirmadas en BMV.
- D11 Costos GBM (broker de Elliot): GBM publica corretaje de 0.25% hasta 1M MXN operados en 3 meses, bajando a 0.10% (FAQ oficial gbm.com, referida a fondos de renta variable en Trading MX; fuentes secundarias dicen igual para Trading MX). Conflicto: una guía secundaria (guiadetrader.com) afirma 0% por PFOF; contradice a GBM, se descarta hasta verificar en la app. Mínimo por orden: no encontrado (SUPUESTO 0). Acciones fraccionadas: GBM las ofrece en Trading Global (EE. UU./SIC), no confirmado para BMV local. Decisión: config usa 0.25% + IVA; verificar en la app antes de dinero real.
- D12 (2026-12-09) Conclusión estratégica provisional: ninguna estrategia activa probada (tendencia IPC, reversión 2-10 d, momentum 126/252 d, control de volatilidad) supera con costos realistas a la canasta igual peso rebalanceada cada 21 días (CAGR neto 9.8%, DD -35%, con sesgo de supervivencia sin corregir). Base: E03, E08-E11. Decisión: la línea base del sistema es la canasta/NAFTRAC; el sistema solo se justifica si una señal (noticias, volatilidad, ML) añade valor neto de costos y de 89 pruebas en paper trading y caja ciega. Se detiene la búsqueda de reglas simples de precio (cada prueba extra empeora la corrección por pruebas múltiples). Cambiaría si: costos < 0.1% por pata, o una señal nueva con evidencia independiente.
