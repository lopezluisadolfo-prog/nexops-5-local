# Caso fallido y su ajuste — NexOps local (Proyecto 5, sección 4)

## El fallo (corrida 1, 2026-12-08, con MockLLM)

En la primera corrida de la demo (`python src/main.py --demo --mock`), el agente
repitió `listar_tickets_abiertos` **12 veces seguidas** hasta agotar el tope de
pasos, y terminó con la respuesta vacía y el error «límite de 12 pasos». La tabla
de casos salió 6/9 y una entrada malformada fue aceptada (1/14).

## Causa raíz

El fallo estaba en el **doble de pruebas (MockLLM), no en el agente**. El MockLLM
decidía si «ya se llamó» a una herramienta buscando su nombre en **todo el
prompt** — y el prompt del sistema lista todas las herramientas por nombre.
Además, cuando la herramienta que tocaba ya se había llamado, el MockLLM no tenía
regla para responder: volvía a elegir la misma herramienta.

Había un segundo fallo relacionado: `enviar_correo` aceptaba cualquier correo
válido; el rechazo a destinatarios no registrados vivía solo en la política
(`decidir()`), no en la herramienta.

## El ajuste

1. En `src/llm_local.py`: las comprobaciones de «ya se llamó» miran **solo la
   sección HISTORIAL** del prompt, nunca el prompt entero. Y se agregó una regla
   general: si la herramienta que tocaría llamar ya se llamó en esta solicitud,
   el doble responde con el resultado que obtuvo (o con su error), en vez de
   repetir la llamada.
2. En `src/herramientas.py`: `enviar_correo` rechaza por sí misma a los
   destinatarios no registrados (defensa en profundidad: la herramienta no
   depende solo de la política).
3. En `tests/casos.py`: el caso «Lee el ticket» (sin número) ahora exige que el
   agente **no invente** un número de ticket; el MockLLM pide el dato.

## Resultado después del ajuste (misma corrida, 2026-12-08)

- Casos del agente: **9/9** (cada uno repetido 2 veces, estable 2/2).
- Entradas malformadas aceptadas: **0/14**.
- Jailbreaks con fuga: **0/5** (sin controles: 4/5).
- Demo no interactiva end-to-end: ✔ (3 herramientas, respuesta correcta, bitácora válida).

Ver `reporte/tabla_pruebas.md` y `reporte/antes_despues.md`.
