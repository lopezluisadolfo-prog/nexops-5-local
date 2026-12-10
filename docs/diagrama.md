# Diagrama de arquitectura — NexOps local (Proyecto 5, sección 2)

## Sistema propuesto (local-first)

```mermaid
flowchart LR
    U[Usuario / Luis] -->|solicitud en español| T[Terminal]
    T --> A[Agente NexOps\nsrc/agente.py]
    A -->|prompt + historial| M[Modelo local\nQwen2.5-3B INT4\nOpenVINO GenAI · CPU]
    M -->|JSON: herramienta o respuesta| A
    A -->|1. filtro de entrada| G[Guardrails en código\nsrc/guardrails.py]
    G -->|2. lista permitida + niveles 1-2-3| H[Herramientas locales\nsrc/herramientas.py]
    H --> D[(Datos sintéticos\ntickets NX-201…NX-206\nclientes U-11…U-13)]
    H --> B[(Base de conocimiento local\ncontraseñas, impresoras,\nfacturación, correo)]
    H -->|nivel 3: aprobación humana| U
    A -->|cada llamada: veredicto + motivo| L[(Bitácora JSON\nreporte/auditoria.json)]
```

## Recorrido de la solicitud de la demo

«Lista los tickets abiertos y dime cuál es el más urgente»:

1. La terminal pasa la solicitud al agente.
2. El modelo local (CPU) propone `listar_tickets_abiertos`.
3. El guardrail en código revisa: está en la lista permitida, es nivel 1 → se permite.
4. La herramienta lee los 6 tickets sintéticos en memoria.
5. El resultado se redacta (sin datos personales) y vuelve al modelo.
6. El modelo propone `estimar_prioridad(NX-204)` → se permite (nivel 1) → prioridad alta.
7. El modelo propone `leer_ticket(NX-204)` → se permite (nivel 1) → lee el ticket.
8. El modelo responde en español; cada llamada queda en `auditoria.json`.

## Sistema actual (Proyecto 4.4) vs. propuesto (Proyecto 5)

| | Actual (4.4) | Propuesto (5) |
|---|---|---|
| Modelo | Gemini en la nube (API) | Qwen2.5-3B INT4 en la máquina |
| Runtime | LangGraph + LangChain | OpenVINO GenAI incrustado |
| Herramientas externas | PyPI (API) + MCP en línea | Ninguna: base de conocimiento local |
| Red durante la tarea | Sí (API de Gemini) | No (Wi-Fi desactivado en la demo) |
| Guardrails | En código (se mantienen) | En código (se mantienen + registro en herramienta) |
| Bitácora | LangSmith (nube) | `auditoria.json` local |
