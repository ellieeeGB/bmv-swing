# Modelo y noticias: decisiones y su respaldo (9 dic 2026)

Complementa PLAN.md. Marcado: [verificado] = visto hoy; [evidencia débil] = fuentes mixtas; [supuesto] = por confirmar.

## A. Conector IBKR (probado hoy)
- [verificado] Encuentra emisoras BMV (exchange MEXI): WALMEX, GFNORTEO. Precio diario OHLCV funciona.
- [verificado] Profundidad máxima del periodo: 5 años (WALMEX: 2021-12-13 a 2026-12-09, 1264 barras). Datos con 20 min de retraso.
- [verificado] La cuenta conectada muestra 100 MXN, no 5,000. El kill-switch de 3,000 no aplica a esa cuenta.
- Consecuencia: con solo IBKR, entrenamiento = 2021-12 a 2024-12 (~3 años) y caja ciega 2025-2026. Es poco. Hace falta otra fuente con historia larga (2010+) para entrenar; fuente por elegir y verificar. No he enviado ninguna orden.

## B. Qué modelo (decisión por etapas, no un campeón)
1. Línea base obligatoria: tendencia/momentum con control de volatilidad + HAR/GARCH para tamaño y stops.
2. Modelo de predicción: regresión logística regularizada y gradient boosting (LightGBM) con pocas variables (retornos 1/5/20 d, volatilidad, distancia a medias, volumen relativo, macro). Salida = probabilidad calibrada de superar el costo de equilibrio a h días. Se entrena en panel de ~25 emisoras para tener más datos.
3. Deep learning (LSTM/Transformer): no por ahora.
- Por qué: busqué comparativas. Los resultados son mixtos y dependen del mercado y periodo (en unas gana LSTM, en otras Transformer o XGBoost; varios trabajos reportan precisión predictiva limitada en todos). Una fuente de práctica (blog sobre cripto) y la lógica de datos escasos favorecen boosting con pocas variables, pero eso es evidencia débil, no una prueba. Con ~3-5 años diarios por emisora, un modelo grande memoriza ruido. Se decide con nuestros datos: todos los candidatos compiten bajo walk-forward y se paga el costo de cada prueba (deflated Sharpe).
- Ningún artículo encontrado cubre la BMV con costos reales; las cifras de Sharpe altas de papers no se toman como expectativa.

## C. Cómo funcionan las noticias
Dos canales separados:
1. En vivo (lo que operará): ingesta periódica de fuentes (avisos y eventos relevantes de la BMV, Banxico, INEGI, medios financieros por RSS, y GDELT para volumen y tono). Cada nota se guarda con hora de captura, se deduplica, se asigna a emisora/tema, se clasifica (evento, sentimiento, severidad) y alimenta (a) features y (b) veto por calendario de eventos.
2. Para probar en el pasado (backtest): [verificado] GDELT cubre desde feb 2015 con actualización cada 15 min y tono por artículo; es point-in-time razonable. La documentación que encontré sobre el alcance de la API de búsqueda es contradictoria (ventana de 3 meses vs. desde 2017), así que el histórico se obtiene por archivos/BigQuery, a verificar.
- Riesgo grave [verificado en literatura 2025-26]: un LLM entrenado después de los eventos "ya sabe" cómo se movieron las acciones; eso infla los backtests (look-ahead por memorización). Un LLM actual también contamina la caja ciega 2025-26. Por eso, para el backtest se usa un clasificador congelado y anterior al periodo (por ejemplo un modelo tipo FinBERT) o el tono de GDELT; el LLM solo se usa en vivo y en paper trading, donde no hay futuro que recordar.
- Hay estudios sobre noticias mexicanas (América Móvil, sentimiento vs. precio) con correlaciones, pero son de baja calidad para trading: correlación no es señal operable tras costos.
- Prueba de ablación obligatoria: con y sin noticias; si no mejora fuera de muestra, solo queda como veto.

## D. Pendiente de investigar a fondo
- Fuente de historia larga de precios BMV con dividendos y splits.
- Acceso real a GDELT histórico filtrado a México y cobertura de medios mexicanos en él.
- Comisiones y mínimos de IBKR en la BMV y si hay fracciones.

## Actualización 9 dic 2026
- Sección A: la limitación de 5 años de IBKR deja de ser un problema para entrenar porque Yahoo cubre desde 2000. IBKR se usa solo como contraste.
- Sección D: la fuente de precios quedó resuelta (Yahoo, congelada y validada contra IBKR). Siguen abiertos GDELT histórico y comisiones de IBKR en la BMV.
