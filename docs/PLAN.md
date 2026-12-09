# Plan v2 · bmv-swing (9 dic 2026)

Teoría de base: carpeta `trading/fundamentos` (notas 01-12). Nada de esto garantiza ganancias.

## 0. Tus parámetros (y cómo los interpreté)
- Horizonte: swing, días a semanas (config: 3-20 días).
- Mercado: BMV. Capital: 5,000 MXN (asumo pesos).
- Límite de pérdida: "para abajo máximo 2 mil". Lo leí de forma conservadora: pérdida máxima 2,000 MXN, así que el kill-switch apaga el sistema si el capital baja de 3,000. Si querías decir piso de 2,000, se cambia en `config.yaml`.
- Repo limpio: este.

## 1. Lo que implica el capital chico (hechos del modelo de costos)
- Con supuestos de config (comisión 0.25% + IVA, spread 10 bps, slippage 5 bps) el costo de ida y vuelta es ~0.8% del monto, y además hay retención de ISR de 10% sobre ganancia (supuesto a verificar). Cada operación necesita rendir más de ~0.8% bruto solo para empatar.
- Con 5,000 MXN y tope de 30% por emisora, cada posición es ~1,500 MXN. Un riesgo de 2% son 100 MXN, pero con stop de 5% el tamaño queda limitado por el tope (~75 MXN en riesgo). Máximo 3 posiciones abiertas.
- Expectativa realista: aunque funcione, un 10% anual son ~500 MXN. El valor de esta etapa es aprender y validar el sistema. Verifica con tu casa de bolsa si cobra comisión mínima por operación: podría hacer inviable el swing con montos de ~1,500 MXN.

## 2. Las tres entradas obligatorias
1. Histórico: precios, volumen, volatilidad (HAR/GARCH), tendencia/momentum, macro (USD/MXN, tasas Banxico y Fed, VIX, cobre).
2. Noticias en tiempo real: ingesta continua, deduplicación, sello de tiempo de publicación y clasificación estructurada (emisora afectada, tipo de evento, sentimiento, severidad, sorpresa vs. esperado) con un LLM. Alimentan (a) features del modelo y (b) un veto de riesgo de evento (Fed, Banxico, CPI, T-MEC, resultados de la emisora).
3. Predicciones: el modelo estima probabilidad calibrada de que el retorno a h días supere el punto de equilibrio de costos, más pronóstico de volatilidad. Dirección y tamaño salen de aquí.

Cómo se combinan (meta-modelo): señal = f(features históricas, features de noticias, predicción del modelo base). La capa de riesgo manda: volatilidad fija stops y tamaño; noticias pueden vetar o reducir; kill-switch por capital.

Honestidad sobre noticias: la evidencia muestra señal débil, que decae (nota 09) y los backtests de LLM sufren look-ahead (nota 10). Además no tenemos archivo histórico de noticias con hora real de publicación para la BMV. Por eso:
- Desde la Fase 1 el sistema empieza a registrar noticias en vivo con su hora real: así construimos nuestro propio archivo point-in-time.
- Se prueban fuentes históricas candidatas (por ejemplo GDELT, hemerotecas, comunicados de Banxico/INEGI); sin verificar acceso ni calidad.
- Mientras el archivo sea corto, el valor de las noticias se mide en simulación en vivo (shadow mode), no en un backtest largo.
- Prueba de ablación obligatoria: modelo con y sin noticias. Si noticias no aportan fuera de muestra, quedan solo como veto de riesgo, no como señal.

## 3. Cómo se mide "cuánto aprendió" (tu prueba de 2 años)
- Entrenamiento y validación: 2010-01-01 → 2024-12-31 con walk-forward (ventana expansiva, embargo de 20 días). Ahí se ajusta todo.
- Caja ciega: 2025-01-01 → 2026-12-09. Se abre UNA vez (`BlindTestGuard`, probado). Se evalúa el modelo congelado, sin reentrenar, y se compara con buy&hold del IPC.
- Qué se reporta: retorno y Sharpe netos, max drawdown, ES 5%, turnover, y la brecha entre el desempeño esperado (walk-forward) y el real en la caja ciega.
- Limitaciones que debes saber: (1) tras abrirla, esos 2 años ya no sirven para ajustar; reajustar mirando el resultado la contamina. (2) Ambos ya conocemos a grandes rasgos cómo le fue a la BMV en 2025-26 (fuerte, con peso mexicano apreciado), así que hay sesgo humano; la mitigación es fijar reglas antes de abrir la caja y registrar cada prueba (para deflated Sharpe). (3) La prueba definitiva es el paper trading hacia adelante, que es verdaderamente ciego.

## 4. Fases y compuertas
- F0 Infraestructura (hecha en parte): repo, config, costos, riesgo, splits, pruebas. Pendiente: CI simple y registro de experimentos.
- F1 Datos + archivo de noticias en vivo (1-2 sem): precios BMV de ~20-30 emisoras líquidas + IPC/NAFTRAC, USD/MXN, tasas, VIX; ingesta de noticias iniciada y guardando hora real. Compuerta: calidad de datos y filtro de liquidez.
- F2 Línea base (1 sem): buy&hold IPC, media 200 d, prueba de paseo aleatorio. Compuerta: tabla de referencia neta de costos.
- F3 Volatilidad y riesgo (1 sem): HAR/GARCH, sizing, stops. Compuerta: baja drawdown vs. sizing fijo.
- F4 Señales históricas (2-3 sem): momentum/tendencia, reversión corta, pocos patrones. Compuerta: gana a la base tras costos con deflated Sharpe aceptable.
- F5 Noticias como features y veto (2-3 sem, depende del archivo): clasificador LLM con datos point-in-time. Compuerta: ablación muestra aporte o se degrada a veto.
- F6 Meta-modelo con predicciones (2-3 sem): gradient boosting con pocas variables y calibración. Compuerta: mejora robusta sobre F4 en validación.
- F7 Caja ciega (1 día): una sola apertura, informe completo. Compuerta: no hundirse frente a buy&hold y comportamiento coherente con lo esperado; si falla, se documenta y no se reajusta sobre ella.
- F8 Paper trading en vivo (8-12 semanas mínimo): señales reales con noticias en tiempo real, sin dinero. Compuerta: dentro de la banda esperada.
- F9 Dinero real, pequeño y gradual: empezar con una fracción de los 5,000 MXN, kill-switch activo, revisar cada mes.

## 5. Arquitectura de tiempo real
- Proceso diario (swing no necesita latencia baja): cierre de mercado → actualizar datos → calcular features → noticias acumuladas → predicción → órdenes sugeridas para el siguiente día (límite/stop).
- Proceso de noticias continuo: ingesta, deduplicación, clasificación, almacenamiento con hora.
- Alertas: eventos de alto impacto y kill-switch. Decisión final de ejecución al inicio: manual (tú confirmas); automatizar después de paper trading.

## 6. Riesgos
- Sobreajuste y múltiples pruebas; fuga de información en noticias; costos mínimos del broker; liquidez en emisoras chicas; cambio de régimen (Fed al alza, T-MEC, aranceles); reglas fiscales; errores de código.

## 7. Próximos pasos (esta semana)
1. Confirmar con tu casa de bolsa: comisión, mínimo por operación, acciones fraccionadas y acceso a SIC.
2. Elegir fuente de precios históricos de la BMV y de noticias (verificar acceso).
3. Implementar F1 (descarga de datos + registro de noticias en vivo).
4. Escribir el protocolo de experimentos (cada prueba cuenta).

---
## Actualización 9 dic 2026 · fuentes de datos y fechas (decidido con Elliot)
- Precios: Yahoo Finance (gratis, no oficial), historia diaria desde 2000 (WALMEX desde 2003). Verificado con 5 emisoras. IBKR queda como referencia de contraste (5 años, con 20 min de retraso). marketstack gratis solo da 12 meses, así que no sirve para entrenar; el plan Basic (~9-10 USD/mes, 10 años) queda como opción de pago si Yahoo falla la validación.
- El "Close" de Yahoo ya viene ajustado por splits pero no por dividendos. Se guardan los dividendos aparte y el retorno total se calcula en `bmvswing.data.daily_returns`.
- Descarga única y congelada con huella sha256 (`scripts/download_universe.py`, `data/raw/MANIFEST.json`). Toda prueba lee la copia congelada; si el archivo cambia, el código se detiene.
- Universo: 31 candidatas; se eligen las 25 con mayor monto operado (mediana de cierre x volumen, últimos 250 días) y al menos 1,500 barras. Sesgo de supervivencia conocido: solo emisoras que existen hoy.
- Fechas: entrenamiento y validación 2010-01-01 → 2024-12-31 (walk-forward con embargo de 20 días); caja ciega 2025-01-01 → 2026-12-09, una sola apertura.
- Caso a vigilar: Grupo México aparece en Yahoo con "splits" pequeños (~1.005), que parecen dividendos en acciones. IBKR ajusta su histórico por ellos. `scripts/validate_vs_reference.py` compara contra cierres de IBKR de WALMEX y GMEXICOB (data/reference) antes de usar la serie.
- Pendiente de la fuente de noticias: sigue por verificar el acceso al histórico de GDELT (ver MODELO_Y_NOTICIAS.md).
