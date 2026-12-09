# Registro de experimentos

Cada prueba de estrategia o de hipótesis se anota aquí **aunque salga mal**. Sirve para corregir por pruebas múltiples
(Sharpe deflactado) antes de abrir la caja ciega. Todo con datos de entrenamiento 2010-01-01 a 2024-12-31.

Contador al 9 dic 2026: estrategias probadas 1 (tendencia 200 d sobre IPC); pruebas de hipótesis de reversión 77.

| Id | Fecha | Qué se probó | Resultado | Decisión |
|---|---|---|---|---|
| E01 | 9 dic | IPC comprar y mantener (precio) | 7,252 MXN; 2.5%; Sharpe 0.239; DD -36.3% | Referencia, no es prueba |
| E02 | 9 dic | NAFTRAC comprar y mantener (con dividendos) | 9,021; 4.1%; Sharpe 0.335; DD -32.5% | Vara a superar |
| E03 | 9 dic | Tendencia media 200 d en IPC (estrategia 1) | Config: 3,682; -2.0%; Sharpe -0.150; DD -45.6%; 54 operaciones. Sin costos: 5,940; 1.2%; 0.166. Optimistas: 4,735; -0.4% | No supera al azar (63% de placebos igual o mejor). Descartada en esta forma |
| E04 | 9 dic | Canasta 25 igual peso | 33,752; 13.6%; Sharpe 0.928 | No usable como referencia (supervivencia, dividendos, sin costos) |
| E05 | 9 dic | Razón de varianzas a 5 y 20 días, 25 emisoras (50 pruebas) + IPC (2) | IPC sin señal. Emisoras: 13 de 25 (5 d) y 11 de 25 (20 d) con |z| > 1.96 | Hay reversión; sin corregir por pruebas múltiples ni correlación entre emisoras |
| E06 | 9 dic | Autocorrelación semanal sin traslape, 25 emisoras (25 pruebas) | Mediana -0.078; significativa en 14 de 25 | Sostiene E05 frente al rebote oferta-demanda |
| E07 | 9 dic | Calidad de datos (picos, extremos, series estancadas) | Reversión sobrevive; AMXB estancada y excluida | Regla `stale_reason` |

Pendiente de registrar: reversión larga con costos (se agrega al correr `scripts/run_reversal.py`).
