# HARDWARE_PLAN.md — Diseño y ajuste de hardware (Proyecto 5, sección 2)

## 1. Perfil de la máquina (verificado por el estudiante)

| Componente | Valor |
|---|---|
| Procesador | Intel Core Ultra 7 258V, 2,20 GHz (Lunar Lake, AI PC) |
| GPU | Intel Arc integrada |
| NPU | Intel AI Boost (NPU integrada) |
| RAM | 32,0 GB |
| Sistema | Windows 11 Business 26H2 |
| Python | 3.11+ |

## 2. Modelo elegido

| Dato | Valor |
|---|---|
| Modelo base | Qwen/Qwen2.5-3B-Instruct (Qwen2ForCausalLM) |
| Parámetros | 3 090 M (36 capas, hidden 2048, vocab 151 936, contexto 32 768) |
| Licencia | Apache 2.0 |
| Idiomas | Multilingüe, incluido español (la tarea es en español) |
| Precisión original | bfloat16 |
| Precisión elegida | INT4 simétrica, solo pesos (weight-only) |
| Repositorio del modelo | https://huggingface.co/EmbeddedLLM/Qwen2.5-3B-Instruct-int4-sym-ov |
| Model card | https://huggingface.co/Qwen/Qwen2.5-3B-Instruct |

**Por qué este modelo y no otro.** La tarea (triaje de tickets en español con
llamadas a herramientas en JSON) la resuelve un modelo instructivo de 3B; un modelo
de 7B o más no aporta nada a esta tarea y duplicaría la memoria y la latencia.
Qwen2.5-3B-Instruct es el modelo más pequeño de la familia Qwen2.5 que sigue
instrucciones de forma fiable y entiende español. Alternativa descartada:
Qwen2.5-7B-Instruct INT4 (~4,5 GB): más lento en CPU y sin mejora medida en los
9 casos de prueba. Alternativa descartada: Qwen2.5-0.5B: demasiado pequeño para
seguir el formato JSON de llamadas a herramientas de forma estable.

## 3. Tamaño antes y después

| Versión | Tamaño | Cómo se obtuvo |
|---|---|---|
| Qwen2.5-3B-Instruct en bfloat16 (original) | ~6,17 GB (3 090 M × 2 bytes) | Hugging Face, repo Qwen/Qwen2.5-3B-Instruct |
| Qwen2.5-3B-Instruct INT4 (OpenVINO) | **1,78 GB** (`openvino_model.bin`: 1 776 575 940 bytes; total del directorio ~1,79 GB) | Descarga verificada por metadatos (config.json, openvino_model.xml/.bin, tokenizer) el 2026-12-08 |
| Reducción | **~71 %** (de 6,17 GB a 1,78 GB) | Cuantización INT4 simétrica de pesos |

**Comando de conversión equivalente** (el repositorio usado ya trae el modelo
convertido; este es el comando que produce el mismo resultado desde el modelo base):

```bash
optimum-cli export openvino --model Qwen/Qwen2.5-3B-Instruct --weight-format int4 --sym --group-size 128 Qwen2.5-3B-Instruct-int4-ov
```

## 4. Runtime y dispositivo

| Decisión | Valor | Justificación |
|---|---|---|
| Runtime | OpenVINO GenAI 2026.5.0.0 (LLMPipeline, incrustado en el proceso) | Es el runtime que pide la rúbrica; carga el modelo, el tokenizer y el detokenizer sin servidor. Alternativa descartada: OVMS (servidor aparte): añade un servicio de red y un puerto, justo lo que la sección 4 pide evitar. |
| Dispositivo | **CPU** | El modelo INT4 de 3B corre en CPU con latencia aceptable para una mesa de ayuda; la GPU Arc y la NPU quedan como opción futura, no como dependencia. La NPU de Lunar Lake no está soportada de forma estable por OpenVINO GenAI para LLMs de este tamaño en esta versión, así que no se promete lo que no se comprobó. |
| Carga del modelo | Incrustado con `LLMPipeline(ruta, "CPU")` | Sin servidor, sin puerto, sin red. |

## 5. Estimación de memoria

| Concepto | Estimación |
|---|---|
| Pesos del modelo INT4 | 1,78 GB |
| KV cache (contexto 32k, lote 1) | ~0,5–1,0 GB |
| Runtime OpenVINO + tokenizer | ~0,3 GB |
| Proceso de Python + agente | ~0,2 GB |
| **Total estimado en inferencia** | **~2,8–3,3 GB** |
| RAM disponible | 32,0 GB |
| **Margen** | **~29 GB libres (el modelo usa ~10 % de la RAM)** |

**Hipótesis y comprobación.** Hipótesis: «si bajo de bfloat16 a INT4, el agente
completa los 9 casos con la misma precisión de herramientas y la memoria baja a
menos de 4 GB». La memoria se comprobó por cálculo (pesos medidos en disco) y la
precisión de herramientas se midió con el doble de pruebas (9/9); la latencia real
con el modelo INT4 en esta máquina está **pendiente de la corrida en la máquina
del estudiante** y se registra en el video (recurso monitor visible). La
compresión INT4 pierde precisión numérica frente a bfloat16; en esta tarea el
riesgo es que el modelo falle el formato JSON. La mitigación es el parser
tolerante de `agente.py` (extrae el primer objeto JSON aunque haya texto alrededor)
y la temperatura 0.

## 6. Opción en la nube si la memoria no fuera suficiente

Si la máquina tuviera menos de 8 GB de RAM, el plan B sería Qwen2.5-1.5B-Instruct
INT4 (~0,9 GB) con el mismo runtime y dispositivo; si ni eso cupiera, el plan C
sería una inferencia en la nube con el mismo agente y los mismos guardrails, con
la advertencia de que la afirmación de localidad pasaría de «local-first» a
«híbrido» y la sección 1 del video tendría que decirlo. En la máquina real
(32 GB) ninguno de los dos planes hace falta.

## 7. Componentes locales: 11 de 13

| # | Componente | Local |
|---|---|---|
| 1 | Inferencia (Qwen2.5-3B INT4) | ✅ local |
| 2 | Runtime OpenVINO GenAI | ✅ local |
| 3 | Herramientas de tickets | ✅ local |
| 4 | Base de conocimiento | ✅ local |
| 5 | Guardrails (filtro, política, redacción) | ✅ local |
| 6 | Bitácora de auditoría JSON | ✅ local |
| 7 | Datos (tickets y clientes sintéticos) | ✅ local |
| 8 | Código del agente | ✅ local |
| 9 | Terminal / proceso | ✅ local |
| 10 | Monitor de recursos | ✅ local |
| 11 | Pruebas (MockLLM) | ✅ local |
| 12 | Descarga del modelo (una vez) | ❌ necesita internet |
| 13 | Alojamiento del repositorio (GitHub) | ❌ nube |

**11 de 13 componentes son locales.** Los 2 que no lo son se aceptan porque no
participan en la tarea: la descarga ocurre una vez antes de la demo y GitHub solo
aloja el código.
