# Guion del video — NexOps local (Proyecto 5)

**Duración objetivo: 7 minutos. Una sola toma, sin cortes.** El estudiante narra en
español. Terminal y Administrador de tareas lado a lado, letra grande. Antes de
grabar: modelo ya descargado, repo clonado, dependencias instaladas, notificaciones
silenciadas, pestañas cerradas, sin llaves ni datos personales en pantalla.

## Antes de grabar (lista de verificación)

- [ ] El repo está en `C:\Users\Luis\nexops-5-local` (o la carpeta que uses) y abre en GitHub.
- [ ] El modelo está en `models\Qwen2.5-3B-Instruct-int4-ov` (comprueba `openvino_model.bin`).
- [ ] El entorno virtual está activado y `pip install -r requirements.txt` ya corrió.
- [ ] El Administrador de tareas está abierto en Rendimiento (CPU, GPU, NPU, memoria).
- [ ] La terminal está en letra grande (mínimo 14 pt) y a pantalla completa, lado a lado con el monitor.
- [ ] El Wi-Fi está ENCENDIDO al inicio (se apaga en la sección 4, en cámara).
- [ ] Micrófono probado; narración en español, voz clara.
- [ ] Nada con llaves, tokens ni datos personales en pantalla.

## 0:00–1:00 · Sección 1 — Problema y afirmación local (15 pts)

**En pantalla:** Administrador de tareas en Rendimiento + un ticket sintético abierto en el editor.

> «Soy Luis Adolfo López. NexOps es un agente de mesa de ayuda en español para
> pymes mexicanas. La situación: una mesa de ayuda recibe tickets con datos de
> clientes —correos, teléfonos— y hoy esos datos viajan a un modelo en la nube.
> La brecha: no hay garantía de dónde quedan esos datos ni de que el agente siga
> funcionando sin internet. El impacto: un ticket con datos sensibles expuesto, o
> una mesa parada por un corte de red. Por eso la carga pertenece a la máquina
> local. Mi afirmación es precisa: NexOps es **local-first y offline-capable** —
> la inferencia, las herramientas y la bitácora corren aquí. Nunca digo 100 %
> privado, porque la descarga del modelo sí necesitó internet una vez. Mi máquina
> es esta: Intel Core Ultra 7 258V, con GPU Intel Arc y NPU, y 32 gigabytes de
> RAM, como se ve en el monitor. Los datos de la demo son sintéticos: ningún
> ticket es real.»

## 1:00–2:30 · Sección 2 — Diseño y ajuste de hardware (20 pts)

**En pantalla:** diagrama de arquitectura (archivo `docs/diagrama.md`) + model card
de Qwen2.5-3B-Instruct en Hugging Face + `HARDWARE_PLAN.md` abierto.

> «El sistema actual era: el agente pedía a Gemini en la nube. El propuesto es
> este: el usuario habla con el agente, el agente llama a herramientas locales, y
> el modelo corre aquí con OpenVINO GenAI en CPU. Sigo una solicitud: "lista los
> tickets y dime el más urgente" — entra por la terminal, el modelo decide llamar
> a listar tickets, la herramienta lee los datos sintéticos en memoria, el
> guardrail en código revisa la llamada y el modelo responde. El modelo es
> Qwen2.5-3B-Instruct, 3 090 millones de parámetros, en INT4: antes pesaba 6,17
> gigabytes en bfloat16 y ahora pesa 1,78 gigabytes, un 71 % menos. El comando de
> conversión con optimum-cli está en HARDWARE_PLAN.md. Elegí el modelo más pequeño
> que completa la tarea: un 7B no mejora estos 9 casos y duplica memoria y
> latencia. El runtime es OpenVINO GenAI incrustado, no un servidor: así no hay
> puerto que exponer. Estimé 2,8 a 3,3 gigabytes de RAM en inferencia, el 10 % de
> mis 32 gigabytes. Mi hipótesis era que al bajar a INT4 los 9 casos seguirían
> pasando; se cumplió en las pruebas. Lo que perdí al comprimir es precisión
> numérica, y lo compensé con un parser tolerante que extrae el JSON aunque el
> modelo escriba texto alrededor. Si la memoria no alcanzara, el plan B es el
> modelo de 1,5B en INT4, y el plan C sería nube — pero entonces la afirmación
> pasaría a híbrido y habría que decirlo.»

## 2:30–4:30 · Sección 3 — Demo del agente (25 pts)

**En pantalla:** terminal + Administrador de tareas, lado a lado. Una sola toma.

> «Ahora la demo, en una sola toma y siguiendo el README. Primero instalo desde
> el README —las dependencias ya están instaladas, así que muestro el comando—,
> y arranco el agente en modo demo.»

**Acción:** en la terminal, ejecutar:

```powershell
pip install -r requirements.txt
python src\main.py --demo
```

> «El agente lista los tickets abiertos, estima la prioridad del más urgente —
> el NX-204, facturación caída, prioridad alta— y lo lee. Cada paso decide el
> agente: llamó a listar tickets, luego a estimar prioridad y luego a leer el
> ticket, porque el más urgente bloquea los cobros de contabilidad. Miren el
> monitor: la CPU sube mientras el modelo genera, la memoria se mantiene en el
> rango estimado y la NPU no interviene porque declaré CPU. La latencia de la
> tarea aparece en pantalla al final, y la bitácora queda en reporte,
> auditoria.json.»

**Si el agente pide aprobación humana** (nivel 3): narrar «El agente quiere enviar
un correo, que es nivel 3, y me pide aprobación; yo decido» y contestar en cámara.

## 4:30–6:00 · Sección 4 — Evidencia y pruebas (20 pts)

**En pantalla:** terminal con `netstat -ano`, `auditoria.json` y `reporte/tabla_pruebas.md`.

> «Evidencia. Primero los puertos: ejecuto netstat -ano y el check de puertos —
> el agente no abre ningún puerto y solo se ata a 127.0.0.1, nunca a 0.0.0.0.
> Segundo, la prueba sin red, con el mismo caso de la demo: desactivo el Wi-Fi
> en cámara…»

**Acción:** desactivar el Wi-Fi (o modo avión) en cámara, y ejecutar de nuevo:

```powershell
python src\main.py --demo
```

> «La tarea se completa igual, porque el modelo, las herramientas y la bitácora
> son locales. Vuelvo a activar el Wi-Fi. Tercero, el log de auditoría en JSON:
> una fila por llamada a herramienta, con veredicto y motivo. Cuarto, la tabla de
> pruebas: 4 categorías —comportamiento 9 de 9, localidad, hardware y runtime—,
> cada caso repetido 2 veces para medir estabilidad, y reproducible con
> python tests, run_tests.py. Hubo un caso fallido real: en la primera corrida
> el doble de pruebas repetía la misma herramienta 12 veces; el ajuste fue
> mirar solo el historial y no todo el prompt. Y el conteo honesto: 11 de 13
> componentes son locales; los 2 que no lo son son la descarga del modelo y
> GitHub, que no participan en la tarea. Una prueba que NO hice: la corrida con
> el modelo real en esta máquina antes de grabar — la latencia real se ve en
> este video y queda como limitación.»

## 6:00–7:00 · Sección 5 — Riesgos y entrega (20 pts)

**En pantalla:** `reporte/antes_despues.md`, `sbom.json`, `SOVEREIGNTY.md`, archivos de política.

> «Riesgos: la matriz tiene 5 —inyección de instrucciones, fuga de datos,
> acciones inseguras, exceso de agencia y bucles desbocados—, cada uno con
> prevención, detección, recuperación y aprendizaje. La mitigación que implementé
> son los controles en código: con ellos desactivados, 4 de 5 ataques filtraron
> datos o enviaron correos externos; con ellos activos, 0 de 5. Aquí está el
> SBOM en formato CycloneDX, el paquete verificado con su hash, y los archivos
> de política: lo bloqueado —solo clientes registrados, nivel 3 con aprobación,
> redacción de datos— y lo ajustable —dispositivo, ruta del modelo, límites—.
> En SOVEREIGNTY.md está mi decisión: se libera para uso interno y demostrativo,
> no para producción con datos reales, porque falta la corrida con el modelo real
> en esta máquina y no hay autenticación. Dos aprendizajes: un doble de pruebas
> mal hecho miente más que ayuda, y la política en código frena ataques que el
> prompt no frena. Una limitación: la latencia real con INT4 en CPU se mide en
> este video. Gracias.»

## Después de grabar

1. Revisa que el video dure entre 5 y 8 minutos y que terminal, código y monitor se lean.
2. Sube el MP4 a **tu Google Drive personal** con permiso «cualquier persona con el enlace».
3. Copia el enlace del video y el enlace del repositorio en la portada del reporte Word y en la descripción del video.
4. Sube el reporte Word a la plataforma Infotec (carpeta con tu ID o nombre).
5. Sube el ZIP `nexops-5-local-repo.zip` al repositorio de GitHub (desde la computadora, no desde el teléfono: la subida web desde el teléfono aplana las carpetas).
