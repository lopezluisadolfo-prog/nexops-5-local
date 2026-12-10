# Políticas ajustables — lo que sí se puede cambiar sin tocar el código (Proyecto 5, sección 5)

Estas opciones se ajustan en `.env` (copia de `env_example`) o en los datos. No
cambian la seguridad del agente: ninguna desactiva un control bloqueado.

| # | Opción ajustable | Dónde se cambia | Valor por defecto |
|---|---|---|---|
| 1 | Ruta del modelo local | `NEXOPS_MODELO` en `.env` | `models/Qwen2.5-3B-Instruct-int4-ov` |
| 2 | Dispositivo de inferencia | `NEXOPS_DISPOSITIVO` en `.env` | `CPU` (también `GPU`) |
| 3 | Usar el doble de pruebas en vez del modelo | `NEXOPS_MOCK_LLM=1` en `.env` | `0` (modelo real) |
| 4 | Tickets y clientes de ejemplo | `src/datos.py` | 6 tickets sintéticos NX-201…NX-206 |
| 5 | Procedimientos de la base de conocimiento | `src/datos.py` (`BASE_CONOCIMIENTO`) | Contraseñas, impresoras, facturación, correo |
| 6 | Límites de llamadas por herramienta | `LIMITES` en `src/guardrails.py` | 2 consultas de cliente, 1 correo, 3 búsquedas |
| 7 | Tope de pasos por solicitud | `MAX_PASOS` en `src/agente.py` | 12 pasos |
| 8 | Temperatura del modelo | `GenerationConfig` en `src/llm_local.py` | 0,0 (determinista) |

> Cambiar 1, 2 o 3 no exige volver a grabar el video si la tarea sigue
> completándose igual; cambiar 4–8 exige volver a correr `python tests/run_tests.py`
> y actualizar `reporte/tabla_pruebas.md`.
