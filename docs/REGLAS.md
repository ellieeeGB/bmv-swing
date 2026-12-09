# REGLAS DEL PROYECTO (vigentes desde 2026-12-09)

Dictadas por Elliot. Obligatorias para cada paso.

## R1. Investigar antes de decidir
Antes de cualquier paso (fuente de datos, modelo, tecnologia, parametro, sistema) se investiga
con fuentes externas y se registra en `docs/DECISIONES.md`: pregunta, opciones, fuentes (URL),
calidad de la evidencia, decision, fecha y que la cambiaria.
- Si no hay evidencia, la decision se marca `SUPUESTO` y se prueba/valida antes de depender de ella.
- Un parametro sin fuente NO puede entrar a config.yaml sin etiqueta `# SUPUESTO`.

## R2. Auditoria periodica
- Cada ~5 pasos completados, al cerrar cada etapa del pipeline, y de forma OBLIGATORIA antes de abrir la caja ciega.
- Contenido: (a) borrar/mover a `_to_delete/` lo que no sirve, (b) documentar que funciono y que no,
  (c) verificar que todo encaja con `docs/PIPELINE.md`, (d) revisar que cada decision tenga fuente,
  (e) contar ensayos en EXPERIMENTOS.md (correccion por pruebas multiples).
- Resultado en `docs/AUDITORIAS.md`.

## R3. Documentacion continua
Todo cambio, resultado, error y arreglo va a BITACORA.md; todo experimento a EXPERIMENTOS.md.

## R4. Honestidad
Nada garantiza resultados. Se reportan resultados negativos. Supuestos propios se declaran como tales.

## R5. Seguridad del dinero
Sin dinero real hasta: paper trading satisfactorio + caja ciega abierta una sola vez + auditoria aprobada
+ confirmacion explicita de Elliot. Claves en .env (nunca commit).
