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
