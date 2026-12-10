# Bitácora del proyecto bmv-swing

Registro cronológico de qué se hizo, qué salió, qué falló y cómo se arregló. Cada cambio o hallazgo entra aquí el mismo día.
Las pruebas de estrategia se registran además en `EXPERIMENTOS.md` (necesario para corregir por pruebas múltiples).

## 9 dic 2026

### Arranque
- Se leyeron los libros y se investigó (notas 01-13 en `trading/fundamentos`). Tras tus respuestas (swing, BMV, 5,000 MXN con pérdida máxima 2,000, caja ciega de 2 años, tres entradas obligatorias) se creó el repo limpio y `docs/PLAN.md` v2.
- Código base: `config.yaml`, `costs.py` (costos e impuestos), `risk.py` (tamaño, kill-switch), `splits.py` (walk-forward con embargo y caja ciega de una sola apertura).
- Interpretación de tu límite: pérdida máxima 2,000 MXN, así que kill-switch en 3,000. Pendiente de que confirmes si querías decir piso de 2,000.
- Error y arreglo: una prueba de la caja ciega esperaba 10 filas y daba 8 (las fechas no coincidían); se corrigió el rango de fechas de la prueba.

### Conector de IBKR (probado)
- Encuentra emisoras BMV (WALMEX, GFNORTEO, GMEXICOB). Precios diarios con 20 min de retraso. Historia máxima: 5 años (desde 2021-12).
- La cuenta conectada muestra 100 MXN, no 5,000. No se envió ninguna orden.

### Investigación de modelo y noticias
- Modelos: no hay un campeón demostrado. Decisión por etapas: línea base de tendencia + volatilidad, luego regresión logística y LightGBM con pocas variables, sin deep learning por ahora. Fuentes de comparativas mixtas; se decide con datos propios.
- Noticias: GDELT cubre desde 2015 pero el alcance de su API de búsqueda se contradice entre fuentes. Riesgo de look-ahead al usar LLM modernos para clasificar noticias pasadas (también contamina la caja ciega 2025-26). Decisión: backtest con clasificador congelado o tono de GDELT; el LLM solo en vivo y en paper trading.

### Fuente de precios
- marketstack (clave de Elliot): los primeros 403 fueron porque mi script no enviaba User-Agent y además ocultaba el cuerpo del error (arreglado). Con el plan gratuito solo hay 12 meses de precios; splits desde 2004, dividendos solo del último año. Para WALMEX el 2026-12-08 apertura, máximo, mínimo y cierre coinciden con IBKR; el volumen no (11.2 M contra 9.4 M). El precio ajustado de GFNORTEO no coincide con el cierre en la barra más reciente: no se confía en las columnas `adj_*`. Plan de pago útil: Basic (~9-10 USD/mes, 10 años). No se compró.
- Yahoo (yfinance): historia desde 2000 (WALMEX desde 2003) para 5 emisoras probadas. Decisión: Yahoo como fuente principal y gratuita; IBKR como contraste.
- Corrección mía: dije que bajaría precios "sin ajustar", pero el `Close` de Yahoo ya viene ajustado por splits (no por dividendos). Se guardan los dividendos aparte y el retorno total se calcula en `data.daily_returns`.

### Descarga congelada del universo
- 31 candidatas; 25 congeladas con `MANIFEST.json` y huella sha256. Fallaron ALFAA.MX y ELEKTRA.MX (Yahoo: "possibly delisted"). No elegidas por liquidez: GCC, BOLSAA, CUERVO, LIVEPOLC-1.
- Emisoras con historia corta: KOFUBL desde 2019, BBAJIO desde 2017, Q desde 2015, RA desde 2011.
- Limitaciones anotadas: sesgo de supervivencia (faltan las que dejaron de cotizar) y la liquidez se midió en los últimos 250 días, lo que mira al futuro respecto a 2010.

### Validación contra IBKR
- GMEXICOB: diferencia mediana 0.172%, máxima 0.631%, 4 de 86 fechas fuera de 0.5%. WALMEX: mediana 0.125%, máxima 0.680%, 1 de 86 fuera.
- Fechas fuera de tolerancia: 2022-10-31, 2024-04-19, 2026-09-07 (ambas emisoras), 2026-11-26. Dos coinciden con feriados de EE. UU. (hipótesis, no comprobada).
- Grupo México aparece en Yahoo con "splits" pequeños (~1.005). Sus precios coinciden con los de IBKR, que ya los ajusta: Yahoo los trata igual. Veredicto: Yahoo sirve para investigar.

### Líneas base (solo 2010-2024, costos e impuestos, capital 5,000 MXN)
- IPC comprar y mantener (precio): 7,252; 2.5% anual; Sharpe 0.239; caída máxima -36.3%.
- NAFTRAC comprar y mantener (con dividendos): 9,021; 4.1%; Sharpe 0.335; -32.5%.
- IPC tendencia 200 días: 3,682; -2.0%; Sharpe -0.150; -45.6%; 54 operaciones.
- Sensibilidad de la tendencia: sin costos 5,940 (1.2%, Sharpe 0.166); costos optimistas supuestos 4,735 (-0.4%); costos de config 3,682. Placebo: 63% de entradas al azar con la misma exposición igualan o superan a la tendencia.
- Canasta de 25 emisoras igual peso: 33,752; 13.6%; Sharpe 0.928. No comparable: sesgo de supervivencia, incluye dividendos, rebalanceo diario sin costos.
- Conclusión: la tendencia de 200 días en el IPC no ganaba ni sin costos; los costos hacen el resto. NAFTRAC con dividendos es la vara a superar.

### Paseo aleatorio y calidad de datos
- IPC: razón de varianzas 0.986 a 5 días (z -0.27) y 0.899 a 20 (z -0.90): casi paseo aleatorio.
- Emisoras: mediana 0.877 a 5 días y 0.817 a 20; 13 de 25 con |z| > 1.96 a 5 días; autocorrelación semanal sin traslape mediana -0.078, significativa en 14 de 25.
- Descartado como causa: picos de un día que se revierten (15 en total), valores extremos (al recortarlos suben de 13 a 16 las significativas), rebote oferta-demanda (la señal sobrevive con retornos semanales).
- Problema encontrado: AMXB.MX antes de 2024 es casi ilíquida (43% de días con el mismo cierre, 27% con volumen cero; volumen mediano 0 en 2019, 2020 y 2023, 69 M en 2024). Entró al universo porque la liquidez se midió solo con el último año. `AMXL.MX` no existe en Yahoo, así que no se pudo reparar. Arreglo: regla automática `data.stale_reason` que excluye series con más de 10% de cierres repetidos o más de 5% de volumen cero; AMXB queda excluida. `scripts/fix_amx_splice.py` queda sin uso hasta conseguir otra fuente.
- Sin AMXB: 12 de 24 con |z5| > 1.96 (11 negativas y Alsea positiva); 13 de 24 en autocorrelación semanal.
- Pendiente de revisar a mano: AMXB -17.6% el 2023-09-01.

### Lo que sigue
- Prueba de reversión larga con costos y placebo (`src/bmvswing/reversal.py`, `scripts/run_reversal.py`).
- Pendiente de ti: comisión real de tu casa de bolsa en la BMV (por operación, mínimo, fracciones).

### Documentación y prueba de reversión (más tarde, 9 dic)
- Elliot preguntó si se estaba documentando: hasta ese momento el plan tenía dos actualizaciones, pero no había bitácora de resultados ni errores, ni pipeline detallado. Se crearon `BITACORA.md`, `EXPERIMENTOS.md` y `PIPELINE.md` (etapas, entradas, salidas, compuertas, estado). Regla desde ahora: cada cambio entra a la bitácora y cada prueba a experimentos el mismo día.
- Construido `src/bmvswing/reversal.py` (compra las k peores de los últimos L días, mantiene h días, rezago de 1 día, costos e impuestos, banda de 10% para no operar lo ya comprado, modo `random` como placebo) y `scripts/run_reversal.py` (6 combinaciones L x h, todas visibles, 3 niveles de costos, placebo sin costos, estabilidad en 3 periodos). 22 pruebas pasan, incluida una que verifica que el rebote del día siguiente a la señal no se captura.
- Corrida de humo con datos sintéticos aleatorios (no es evidencia): sin habilidad frente al placebo y costos de config destruyen el capital (cientos de operaciones). Sirve para confirmar que el motor se comporta como debe. La corrida real está pendiente de Elliot.

## 2026-12-09 - Reglas y auditoria #1
- Elliot fijo reglas: investigar antes de decidir; auditar periodicamente; revisar si el pipeline es correcto. Guardadas en REGLAS.md.
- Creados DECISIONES.md (con registro retroactivo: investigado vs SUPUESTO) y AUDITORIAS.md.
- Investigacion nueva: AFML (triple barrera, meta-etiquetado, purged CV), DSR/PBO, liquidacion BMV T+1 (desde 27-may-2024), IBKR-BMV, reversion en emergentes, practicas de produccion (frescura de datos, conciliacion, kill switch).
- Limpieza: fix_amx_splice.py, probe_marketstack.py, probe_yfinance.py movidos a _to_delete/ (el shell no puede borrar). data/raw_extra agregado a .gitignore.
- Verificado: no existe .blind_test_lock.json; la caja ciega sigue cerrada.

## 2026-12-09 - Primer corrida real de reversión (E08) y hallazgo de costos
- Commit inicial local c3b37d8; remoto origin apunta a github.com/ellieeeGB/bmv-swing; el push debe hacerlo Elliot desde su terminal (el entorno bloquea git push).
- Implementados validation.py (PSR, DSR, PBO por CSCV, min backtest length) con 4 pruebas. Hallazgo: en ruido puro CSCV da PBO >= 0.5 (la suma total es fija), la prueba original asumia ~0.5 y estaba mal.
- config.yaml actualizado con la comisión publicada de IBKR México (0.1%, mínimo MXN 60).
- run_reversal.py: error propio, "cero" heredó el mínimo de 60 (NaN y ruina); corregido y repetido. Resultado en EXPERIMENTOS E08.
- Conclusión: ventaja bruta a 5 días, destruida por costos a 5,000 MXN. Siguiente: reducir rotación / cotizar otra casa de bolsa / probar capital mayor.
- Elliot usa GBM. config.yaml ahora usa costos GBM (0.25%, sin mínimo); IBKR queda como escenario. Resultado: la reversión pierde con costos GBM (E08b). Siguiente: reducir rotación o cambiar de familia de señal; investigar antes (R1).
- E09-E11: momentum, diagnóstico de reversión por quintiles y control de volatilidad. Ninguna estrategia activa de precio supera a la canasta neto de costos. Se adopta la canasta como línea base (D12). Nuevos módulos: overlay.py, rolling_liquidity_mask, mode "winners"/skip/eligible en reversal.py. 31 pruebas.
- Diseño de noticias y capa de decisión (NOTICIAS_Y_DECISION.md); módulos news.py y monitor.py con 5 pruebas nuevas (36 en total). Auditoría #3 pendiente: después de 5 pasos más.
- Ingesta de noticias: news_sources.py (URL, análisis y descarga con límite de 5 s), sentiment.py (léxico congelado lex-v1, línea base débil), scripts/fetch_news.py (EJECUTAR EN LA LAPTOP: el entorno de Claude no alcanza gdeltproject.org ni huggingface.co, verificado con curl), scripts/build_news_features.py, config/news_aliases.yaml (supuesto de nombres). Probado de punta a punta con datos sintéticos. 38 pruebas.
- E12 (HAR gana 24/24), E13 (inv-vol sin ventaja), auditoría #3. 41 pruebas. Módulos volatility.py y basket.py.
- paper.py y scripts de paper trading (45 pruebas), N=8 por factibilidad (D16/E14), requirements con scipy (faltaba: validation.py lo necesita).
- bq_gkg_history.py (SQL de GKG con dry-run y topes, nunca toca 2025+), fuente RSS de noticias y backoff 429, referencia "canasta ideal" y history.csv en el paper, dividendos en el paper, E15 (acciones enteras y T+1), corrección de paper_step, auditoría #4. 48 pruebas.
- Investigación R1 con 4 frentes (GBM, deslistadas, costo BigQuery, validación de noticias): D20-D23 y reporte docs/INVESTIGACION_R1_2026-12-09.md. Sin cambios de código.

- 2026-12-10: CSV GKG v2 cargado (`load_gkg_csv.py`), E16 HAR vs HAR-X: resultado nulo (D24). 118 ensayos.
- 2026-12-10: D25 HAR en límites de riesgo (sombra), 49 pruebas.
