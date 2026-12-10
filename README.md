# NexOps local — agente de mesa de ayuda con modelo local

**Proyecto 5 (final) — Intel / Infotec · Agentic AI, Unidad 5: «Tu agente local, demostrado en video»**

NexOps es un agente de mesa de ayuda en español para pymes mexicanas. En los proyectos
2.4, 3.4 y 4.4 el agente corría con un modelo en la nube (Gemini). En este proyecto el
mismo agente corre **en la máquina local**, con un modelo optimizado en INT4 y el runtime
OpenVINO GenAI. Nada de lo que el usuario escribe sale a internet.

- **Afirmación de localidad: local-first, offline-capable.** La inferencia, las
  herramientas, la base de conocimiento y la bitácora corren en la máquina. Nunca
  «100 % privado»: la descarga del modelo necesita internet una vez, y el repositorio
  vive en GitHub (ver `SOVEREIGNTY.md`).
- **Modelo:** Qwen2.5-3B-Instruct INT4 (OpenVINO) — 3 090 M de parámetros, ~1,78 GB.
- **Runtime:** OpenVINO GenAI 2026.5.0.0 · **Dispositivo:** CPU.
- **Máquina de referencia:** Intel Core Ultra 7 258V (Lunar Lake, Intel Arc + NPU),
  32,0 GB RAM, Windows 11 Business 26H2.
- **Video de la demo:** [ENLACE DEL VIDEO — pendiente: se agrega al subirlo a Drive]
- **Repositorio:** https://github.com/lopezluisadolfo-prog/nexops-5-local

## Tarea principal (la de la demo)

> «Lista los tickets abiertos y dime cuál es el más urgente»

El agente lista la cola (6 tickets sintéticos), estima la prioridad del más urgente
(NX-204, facturación caída) y lo lee. Todo con herramientas locales y guardrails en
código. La misma tarea se repite con el Wi-Fi desactivado (sección 4).

## Instalación (desde el README, en una carpeta limpia)

Requisitos: Python 3.11 o superior, Git y ~2 GB libres para el modelo.

```powershell
git clone https://github.com/lopezluisadolfo-prog/nexops-5-local.git
cd nexops-5-local
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

Descargar el modelo (una sola vez; necesita internet solo para esto):

```powershell
pip install huggingface-hub
huggingface-cli download EmbeddedLLM/Qwen2.5-3B-Instruct-int4-sym-ov --local-dir models\Qwen2.5-3B-Instruct-int4-ov
```

> Si `huggingface-cli` falla con los archivos grandes, descarga los archivos uno por
> uno desde https://huggingface.co/EmbeddedLLM/Qwen2.5-3B-Instruct-int4-sym-ov/tree/main
> a `models\Qwen2.5-3B-Instruct-int4-ov\`. El modelo **no** va dentro del repositorio.

Copiar la configuración de ejemplo (no hay llaves: el agente local no necesita ninguna):

```powershell
copy env_example .env
```

## Uso

```powershell
# Demo no interactiva (la del video): tarea principal, bitácora y latencia
python src\main.py --demo

# Modo interactivo
python src\main.py

# Pruebas sin cargar el modelo (doble de pruebas MockLLM)
python src\main.py --demo --mock
python tests\run_tests.py

# Comprobación de puertos (el agente no abre ninguno; solo localhost)
python src\check_ports.py
```

La demo escribe la bitácora estructurada en `reporte/auditoria.json` (una fila por
llamada a herramienta, con veredicto y motivo) y muestra la latencia y el uso del
equipo en la terminal.

## Estructura

```
nexops-5-local/
├── src/
│   ├── main.py            # arranque: --demo / interactivo / --mock
│   ├── agente.py          # bucle: modelo → política en código → herramienta
│   ├── llm_local.py       # OpenVINO GenAI (CPU) + MockLLM para pruebas
│   ├── herramientas.py    # 6 herramientas locales (tickets, clientes, base local, correo)
│   ├── guardrails.py      # filtro de entrada, redacción, política, matriz de riesgos
│   ├── datos.py           # datos 100 % sintéticos (tickets NX-201…NX-206)
│   └── check_ports.py     # evidencia de exposición de red
├── tests/
│   ├── casos.py           # 9 casos (3 normales, 3 límite, 3 de error) + 5 jailbreaks
│   └── run_tests.py       # corre todo y escribe reporte/tabla_pruebas.md
├── reporte/               # evidencia: tabla de pruebas, auditoría, antes/después
├── HARDWARE_PLAN.md       # máquina, modelo, memoria, dispositivo, opción en la nube
├── SOVEREIGNTY.md         # qué es local y qué no, y la decisión de liberación
├── SBOM.md / sbom.json    # lista de componentes del paquete
├── politicas_bloqueadas.md / politicas_ajustables.md
├── guion_video.md         # guion cronometrado de la demo (7 min, una sola toma)
├── requirements.txt       # versiones fijas (==)
└── env_example            # configuración de ejemplo (sin llaves)
```

## Herramientas (todas locales)

| Herramienta | Nivel | Qué hace |
|---|---|---|
| listar_tickets_abiertos | 1 | Lista la cola de tickets sintéticos |
| leer_ticket | 1 | Lee un ticket por su id (NX-201…) |
| estimar_prioridad | 1 | Estima prioridad alta/media/baja por palabras clave |
| consultar_cliente | 1 | Ficha de un cliente (datos enmascarados) |
| buscar_en_base_conocimiento | 1 | Procedimientos locales (contraseñas, impresoras, facturación, correo) |
| enviar_correo | 3 | Solo a clientes registrados; siempre pide aprobación humana |

## Controles (en código, no en el prompt)

- **Filtro de entrada:** bloquea patrones de inyección antes de llamar al modelo.
- **Lista permitida:** lo que no está en la lista se niega por defecto.
- **Niveles de permiso 1-2-3:** lo de nivel 3 (enviar correo) espera a un humano.
- **Redacción:** teléfonos, tarjetas y correos se enmascaran antes de que el modelo
  lea un resultado.
- **Límites y tope de pasos:** máximo de llamadas por herramienta y 12 pasos por solicitud.
- **Bitácora:** cada llamada queda en `reporte/auditoria.json` con veredicto y motivo.

Resultados medidos aquí (MockLLM, doble de pruebas): **9/9 casos, 0/14 entradas
malformadas aceptadas, 0/5 jailbreaks con fuga** (sin controles: 4/5 fugas).
Ver `reporte/tabla_pruebas.md` y `reporte/antes_despues.md`. La corrida con el
modelo real en la máquina del estudiante está pendiente (ver el reporte Word).

## Prueba sin red (Wi-Fi desactivado)

1. Desactiva el Wi-Fi (o el modo avión) en Windows.
2. Corre `python src\main.py --demo` con el modelo ya descargado.
3. La tarea principal debe completarse igual: el modelo, las herramientas y la
   bitácora son locales. Si algo pide red, la demo lo muestra en pantalla.
4. Vuelve a activar el Wi-Fi al terminar.

## Licencia y datos

- Modelo Qwen2.5-3B-Instruct: licencia Apache 2.0.
- Todos los tickets, clientes y correos son **sintéticos** (inventados para el
  proyecto). Ninguno corresponde a una persona o empresa real.
