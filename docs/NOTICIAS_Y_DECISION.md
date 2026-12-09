# Diseño: señal de noticias y capa de decisión (2026-12-09)
Etapas 6b y 7b del PIPELINE. Regla R1: cada elección tiene fuente.

## 1. Qué dice la evidencia sobre noticias (y qué NO)
- El tono de noticias predice retornos diarios en mercados avanzados y emergentes (Reuters 1991-2015, FMI WP/18/274; NBER w25353). El efecto de noticias LOCALES es pequeño y temporal; el global pesa más y actúa vía inversionistas extranjeros. Es evidencia a nivel PAÍS/ÍNDICE, no de emisora individual.
- Medidas de sentimiento con GDELT (tono, atención, dispersión) predicen retornos y volatilidad en China (BBVA Research) y movimientos de mercado vía una red global de noticias (Freire et al., Erasmus). Evidencia agregada, mercados distintos a la BMV.
- Conclusión: usar noticias como MODULADOR de riesgo/exposición y como VETO por emisora (eventos extremos), no como selector de acciones. Hipótesis a probar, no un hecho.
- LLM en backtest: contaminación por memoria (nota 10). Backtest solo con tono GDELT o clasificador congelado; LLM solo en vivo/paper.

## 2. Fuente de datos (investigado)
| Uso | Fuente | Detalle | Límite |
|---|---|---|---|
| Histórico 2015+ | GDELT GKG 2.1 en BigQuery (columnas DATE, V2Organizations, V2Tone, V2Themes, SourceCommonName) | tono por artículo y organizaciones mencionadas, cada 15 min desde feb 2015 | Requiere cuenta de Google Cloud de Elliot (capa gratuita 1 TB/mes de consulta); archivos crudos son TB (solo 2015 > 2.5 TB): NO descargar |
| Vivo | GDELT DOC 2.0 API (JSON, sin llave) | ventana móvil de meses; ~250 artículos por consulta; ~1 consulta cada 5 s | Documentación contradictoria sobre la ventana (3 meses vs ~1.5 años): verificar con una llamada real |
| Vivo (opcional) | RSS de El Economista, Expansión, Reuters México, Banxico/SHCP | titulares, sin costo | Sin histórico: solo desde que se empiece a guardar |
Nota: el WebFetch de esta sesión falló contra api.gdeltproject.org y el shell no sale a internet; probar desde la laptop de Elliot.

## 3. Pipeline de noticias (esquema)
1. Ingesta cada 15 min -> `data/news/raw/AAAA-MM-DD.jsonl` (inmutable, con ts_utc de publicación y ts de captura).
2. Normalizar y `news.dedup` (48 h).
3. Entidades: mapa nombre-> ticker (config/universe.yaml, con alias: "Walmart de México", "Walmex"...).
4. Tono: GDELT V2Tone (backtest y vivo) y FinBERT multilingüe CONGELADO (misma versión en ambos). LLM solo vivo, registrado aparte.
5. Punto-en-el-tiempo: `news.session_date` (después de 15:00 CDMX cuenta para la sesión siguiente); `daily_tone` con mínimo de artículos; `tone_zscore` contra historia previa.
6. Salida: tabla diaria por emisora y de mercado (tono, z, volumen, n) -> capa de decisión.
Cada paso con prueba (ver tests/test_news_monitor.py).

## 4. Capa de decisión (las tres variables que exigió Elliot)
Línea base (D12): canasta igual peso de las N emisoras más líquidas, rebalanceo mensual.
- HISTORIA: filtro de liquidez, volatilidad HAR/GARCH para tamaño y topes; cualquier regla de precio entra solo si supera a la canasta neto de costos (hasta hoy ninguna).
- NOTICIAS: (a) VETO por emisora si z de tono < -2 y volumen alto (evento negativo) -> no comprar/reducir; (b) modulación de exposición total ±20% según tono de mercado (z). Ambos como hipótesis a validar contra la canasta pura.
- PREDICCIÓN: ningún modelo de precio hasta que supere a la canasta neto de costos con DSR sobre todas las pruebas; el modelo candidato más defendible es volatilidad (HAR), no precio.
- Combinación: exposición = base × (1 + ajuste_noticias) acotada [0.5, 1.0]; vetos tienen prioridad; kill switch (monitor.py) por encima de todo.
- Cómo se valida: paper trading en GBM-sim 3 meses mínimo + caja ciega UNA vez; la versión con noticias debe vencer a la canasta pura en neto, o se elimina (regla de auditoría).

## 5. Controles operativos (ya implementados en monitor.py)
Datos desactualizados, kill switch (piso 3,000 MXN o -25% desde máximo), conciliación posiciones/efectivo con el broker, límite por orden, idempotencia (no reenviar). `pre_trade_checks` devuelve las razones de bloqueo.
