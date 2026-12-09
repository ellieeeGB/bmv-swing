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

| E08 | 9 dic | Reversión larga, 6 combinaciones L{2,5,10} x h{5,10}, k=3, 24 emisoras, entrenamiento 2010-2024, retraso 1 día (6 pruebas, ninguna descartada) | SIN costos: CAGR 12-25%, Sharpe 0.73-1.08. Con h=5 supera al placebo (fracción de placebos >= : 0.00-0.01); con h=10 no (0.25-0.32). CON costos IBKR publicados (0.1%, mín. MXN 60, IVA, 10+5 bps): RUINA en las 6 (capital llega a 0). Con costos optimistas SIN mínimo (0.1%, 4+2 bps): CAGR -0.1% a 7% | Hay ventaja bruta a 5 días, pero 82-135 operaciones en 15 años con costos la consumen. NO viable tal cual a 5,000 MXN. Contador: 1 estrategia + 6 variantes; 83 pruebas de hipótesis |

Notas de E08: (a) la primera corrida salió mal porque el escenario "cero" heredó el mínimo de MXN 60 al cambiar config; se corrigió y se repitió todo (no se contó dos veces). (b) El motor permite capital negativo al arruinarse; "ruina" debe leerse como capital 0, y los DD < -100% son artefacto. Pendiente corregir. (c) Sesgos abiertos: supervivencia, emisoras correlacionadas, universo elegido con liquidez de 2026. El resultado bruto NO es evidencia suficiente: falta DSR sobre las 83 pruebas.

E08b (misma corrida, otra hipótesis de costos; NO es prueba nueva): con costos tipo GBM (0.25% + IVA, sin mínimo, spread 10 + slippage 5 bps; ida y vuelta ~0.78%): CAGR neto -3% a -18% en las 6 combinaciones (1,858 a 3,885 operaciones en 15 años; capital final 257 a 3,104 MXN de 5,000). Con costos optimistas (4+2 bps, sin mínimo): -0.6% a -13.7%. Conclusión: la reversión de 2 a 10 días tal como está construida pierde dinero con costos reales de GBM porque rota demasiado (~800 operaciones por emisora-año equivalente). La ventaja bruta es real pero no cobrable.

| E09 | 9 dic | Momentum transversal: L{126,252} (saltando 21 d) x h{21,42}, k=3, GBM costos (4 pruebas) | Universo fijo (25 por liquidez 2026): neto CAGR 7.8-9.9%, Sharpe 0.47-0.54, DD -46% a -68%; bruto 11-15%. Placebo (elegir al azar): fracción de placebos >= 0.25-0.40, o sea NO supera al azar. Universo punto-en-el-tiempo (top 15 por liquidez previa): neto 2.7-6.1%, fracción de placebos >= 0.39-0.82, DSR 0.56-0.77 | Sin evidencia de habilidad. La diferencia entre universos muestra que buena parte del retorno era sesgo de selección/supervivencia. Contador: 87 pruebas |
| E08c | 9 dic | Reversión con universo punto-en-el-tiempo (misma hipótesis, no prueba nueva) | Bruto h=5 sigue superando al placebo (fracción 0.00; CAGR bruto 22-26%); neto GBM -17% a -5% anual | La señal bruta a 5 días resiste la corrección de universo; el costo la destruye |
| E10 | 9 dic | Diagnóstico (no estrategia): exceso del retorno a 5 días por quintil de retorno pasado de 5 días, universo punto-en-el-tiempo top 15, 728 cortes sin traslape | Peores (Q1): +0.144% por 5 días (t=2.05); mejores (Q5): -0.167% (t=-2.50); el resto ~0. Costo ida y vuelta GBM: 0.78% | La ventaja del rebote es ~5 veces menor que el costo. Ningún umbral de entrada la salva con estos costos. Reversión larga DESCARTADA |
| E11 | 9 dic | Canasta igual peso top 15 (rebalanceo 21 d, costos config) con control de volatilidad objetivo 10% y 15% (2 pruebas) | Sin control: CAGR 9.8%, Sharpe 0.67, DD -34.9%. Vol 10%: 4.7%, DD -28.0%. Vol 15%: 6.9%, DD -35.1% | El control reduce retorno y casi no reduce el DD (efectivo sin rendimiento y costos). Descartado en esta forma. Contador: 89 pruebas |
| E12 | 9 dic | Pronóstico de volatilidad a 5 días: HAR (Parkinson, walk-forward, min 750 d, reajuste 63 d) vs volatilidad móvil ingenua, 24 emisoras, entrenamiento. Evaluación de pronóstico, no de retorno | QLIKE medio 0.179 (HAR) vs 0.233 (ingenua); HAR mejor en 24 de 24 | La volatilidad SÍ es predecible (coincide con la nota 10). Componente de "predicción" defendible |
| E13 | 9 dic | Canasta top 15 punto-en-el-tiempo, rebalanceo 21 d, 39 bps/lado, desde 2013: igual peso vs inv-vol HAR vs inv-vol ingenua (2 pruebas) | CAGR 7.0% / 6.8% / 6.6%; Sharpe 0.503 / 0.501 / 0.492; DD -35.0% / -35.0% / -34.6%; rotación anual 0.95 / 1.55 / 2.08 | Mejor pronóstico de volatilidad NO se traduce en mejor canasta. Sin ventaja sobre igual peso; se queda igual peso. Contador: 91 pruebas |
