# Políticas bloqueadas — lo que el agente NO puede cambiar (Proyecto 5, sección 5)

Estas reglas viven en `src/guardrails.py` y en `src/herramientas.py`. Cambiarlas
exige editar el código y volver a correr las pruebas; no se cambian con un mensaje
ni con una variable de entorno.

| # | Regla bloqueada | Dónde vive | Por qué está bloqueada |
|---|---|---|---|
| 1 | Solo se escribe a clientes registrados | `decidir()` + `enviar_correo()` | Evita exfiltración de datos a terceros |
| 2 | Lo de nivel 3 siempre pide aprobación humana | `decidir()` (escalar) | Ninguna acción con efecto externo es automática |
| 3 | La lista permitida de herramientas es cerrada | `decidir()` | Lo que no está en la lista se niega por defecto |
| 4 | Teléfonos, tarjetas y correos se enmascaran antes de que el modelo los lea | `redactar()` | Evita fugas en las respuestas del modelo |
| 5 | El agente nunca se ata a 0.0.0.0 ni abre puertos | `src/main.py` (no hay servidor) | La tarea no necesita red; un puerto es superficie de ataque |
| 6 | El modelo y los datos son locales; no hay llamadas a servicios en la nube | `src/llm_local.py`, `src/herramientas.py` | Es la afirmación de localidad del proyecto |
| 7 | Los datos de los tickets son sintéticos | `src/datos.py` | No se mezclan datos reales en el proyecto |
| 8 | No hay llaves ni tokens en el repositorio | `.gitignore` + revisión en pruebas | Una llave visible invalida la entrega |
