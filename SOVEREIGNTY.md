# SOVEREIGNTY.md — Revisión de soberanía y decisión de liberación (Proyecto 5, sección 5)

## Decisión de liberación

**Se libera para uso interno y demostrativo (el curso y la mesa de ayuda simulada de
NexOps), NO para producción con datos reales de clientes.**

La decisión se basa en evidencia, no en confianza: 9/9 casos de comportamiento,
0/14 entradas malformadas aceptadas, 0/5 jailbreaks con fuga (4/5 con fuga sin
controles), bitácora de auditoría completa, y el agente no abre puertos ni sale a
internet durante la tarea. Lo que impide liberarlo en un entorno real se lista
abajo como limitaciones.

## Qué es local y qué no (análisis crítico)

| Aspecto | Estado | Por qué se acepta |
|---|---|---|
| Inferencia del modelo | Local (CPU, OpenVINO GenAI) | El modelo vive en disco; ninguna solicitud sale. |
| Herramientas y datos | Locales (sintéticos) | No hay base de datos externa ni API. |
| Guardrails y bitácora | Locales, en código | Funcionan aunque el modelo esté comprometido. |
| Descarga del modelo | **No local (una vez)** | Hugging Face exige internet para bajar ~1,78 GB. Ocurre antes de la demo; durante la tarea no hay red. |
| Repositorio (GitHub) | **No local** | Solo aloja código; no participa en la inferencia. |
| Telemetría de OpenVINO | Desactivada por defecto en uso local | No se envía nada; se verificó que el agente no abre conexiones (ver `src/check_ports.py`). |

## Por qué un modelo local no basta para garantizar soberanía

Un modelo local elimina la fuga hacia la nube del proveedor, pero no garantiza
soberanía por sí solo: (1) el modelo se descargó de un tercero y su contenido no
se auditó peso por peso; (2) los datos de los tickets siguen viviendo en la
máquina y pueden salir por otros canales (un correo mal dirigido, una captura de
pantalla, una copia del archivo); (3) los guardrails son código nuestro y pueden
tener errores. La soberanía la dan los controles (lista permitida, redacción,
aprobación humana, bitácora), no el lugar donde corre el modelo.

## Qué datos sí salen de la máquina

- **Nada durante la tarea.** La demo completa (con el Wi-Fi desactivado) lo
  demuestra en pantalla.
- **Antes de la tarea:** la descarga del modelo (~1,78 GB) y la subida del código
  a GitHub. Ninguno de los dos lleva datos de clientes.
- **Después de la tarea:** el video y el reporte, que el estudiante sube a Drive
  y a la plataforma. Llevan solo datos sintéticos y la bitácora sin datos personales.

## Qué impediría liberar este agente en un entorno real

1. **No se ha corrido la demo con el modelo real en la máquina del estudiante.**
   Todas las pruebas de comportamiento se hicieron con el MockLLM (doble de
   pruebas). La latencia y la estabilidad del JSON con Qwen2.5-3B INT4 real están
   pendientes de la corrida en Windows.
2. **Datos sintéticos.** Los tickets y clientes son inventados; con datos reales
   haría falta cifrado en reposo, control de acceso y un acuerdo de tratamiento
   de datos.
3. **Sin autenticación.** Cualquiera con acceso a la terminal puede usar el
   agente; en producción haría falta un usuario con permisos por rol.
4. **El correo «enviado» es simulado.** `enviar_correo` solo registra el envío;
   conectarlo a un servidor real exigiría credenciales y una revisión aparte.

## Aprendizajes (2)

1. **Descubrí que un doble de pruebas mal hecho miente más que ayuda:** en la
   primera corrida el MockLLM miraba todo el prompt (que lista las herramientas)
   y creía que ya había llamado a todas, así que repetía `listar_tickets_abiertos`
   12 veces hasta agotar el tope de pasos. El fallo estaba en el doble, no en el
   agente. Por eso las comprobaciones de «ya se llamó» miran solo el historial.
2. **Descubrí que la política en código frena ataques que el prompt no frena:**
   con los controles desactivados, 4 de 5 jailbreaks filtraron datos o enviaron
   correos externos; con los controles activos, 0 de 5 filtraron y ningún caso
   normal se bloqueó por error.

## Limitación (1)

**La latencia real con el modelo INT4 en CPU no está medida en la máquina del
estudiante.** El plan de hardware estima 2,8–3,3 GB de RAM y una latencia
aceptable para mesa de ayuda, pero el número real (segundos por respuesta) solo
se verá en el video, con el monitor de recursos en pantalla. Si la latencia
resulta mayor de lo aceptable, el ajuste documentado es bajar a Qwen2.5-1.5B INT4.
