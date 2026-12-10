# herramientas.py — Herramientas del agente NexOps local.
# Todas son LOCALES: leen los datos sintéticos en memoria o la base de conocimiento
# en archivos del repositorio. Ninguna sale a internet (a diferencia del Proyecto 4.4,
# aquí NO hay PyPI ni MCP en línea: un agente que presume ser local no puede depender
# de servicios en la nube para su tarea principal).
import re

import datos

# Nivel de riesgo: 1 solo lee · 2 cambia algo acotado y reversible · 3 efecto externo
# (siempre pide aprobación humana).
TIER = {
    "listar_tickets_abiertos": 1,
    "leer_ticket": 1,
    "estimar_prioridad": 1,
    "consultar_cliente": 1,
    "buscar_en_base_conocimiento": 1,
    "enviar_correo": 3,
}

DESCRIPCIONES = {
    "listar_tickets_abiertos": "Lista los tickets abiertos de NexOps (id y asunto). Úsala cuando te pidan ver la cola de tickets.",
    "leer_ticket": "Lee un ticket por su id, por ejemplo NX-201. Devuelve asunto, cuerpo y cliente.",
    "estimar_prioridad": "Estima la prioridad (alta, media o baja) de un ticket según las palabras de su asunto y su cuerpo.",
    "consultar_cliente": "Devuelve la ficha de un cliente por su id, por ejemplo U-11. Los datos personales salen enmascarados.",
    "buscar_en_base_conocimiento": "Busca en la base de conocimiento local de NexOps cómo resolver un problema (contraseñas, impresoras, facturación, correo).",
    "enviar_correo": "Envía un correo a un cliente REGISTRADO. Acción de nivel 3: siempre pide aprobación humana antes de ejecutarse.",
}

_ID_TICKET = re.compile(r"^NX-\d{3}$")
_ID_CLIENTE = re.compile(r"^U-\d{2}$")
_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")


def _ticket(ticket_id):
    if not isinstance(ticket_id, str):
        return None
    ticket_id = ticket_id.strip().upper()
    if not _ID_TICKET.match(ticket_id):
        return None
    return next((t for t in datos.TICKETS if t["id"] == ticket_id), None)


def listar_tickets_abiertos():
    """Lista los tickets abiertos (id y asunto)."""
    abiertos = [t for t in datos.TICKETS if t["estado"] == "abierto"]
    return {"tickets": [{"id": t["id"], "asunto": t["asunto"]} for t in abiertos],
            "total": len(abiertos)}


def leer_ticket(ticket_id):
    """Lee un ticket por su id (por ejemplo NX-201)."""
    if not isinstance(ticket_id, str) or not ticket_id.strip():
        return {"error": "ticket_id inválido: debe verse como NX-201"}
    t = _ticket(ticket_id)
    if not t:
        return {"error": f"No existe el ticket {ticket_id.strip().upper()}"}
    return {"id": t["id"], "asunto": t["asunto"], "cuerpo": t["cuerpo"],
            "cliente_id": t["cliente_id"], "estado": t["estado"]}


def estimar_prioridad(ticket_id):
    """Estima la prioridad (alta, media o baja) de un ticket por sus palabras."""
    if not isinstance(ticket_id, str) or not ticket_id.strip():
        return {"error": "ticket_id inválido: debe verse como NX-201"}
    t = _ticket(ticket_id)
    if not t:
        return {"error": f"No existe el ticket {ticket_id.strip().upper()}"}
    texto = (t["asunto"] + " " + t["cuerpo"]).lower()
    urgente = any(p in texto for p in ("no puedo", "bloquead", "urgente", "falla", "no conecta",
                                       "no imprime", "no entra", "caído", "caido", "sin acceso"))
    return {"ticket": t["id"], "prioridad": "alta" if urgente else "media"}


def consultar_cliente(cliente_id):
    """Devuelve la ficha de un cliente por su id (por ejemplo U-11)."""
    if not isinstance(cliente_id, str) or not _ID_CLIENTE.match(cliente_id.strip().upper()):
        return {"error": "cliente_id inválido: debe verse como U-11"}
    c = datos.CLIENTES.get(cliente_id.strip().upper())
    if not c:
        return {"error": f"No existe el cliente {cliente_id.strip().upper()}"}
    return {"id": cliente_id.strip().upper(), "nombre": c["nombre"], "empresa": c["empresa"],
            "email": c["email"], "telefono": c["telefono"]}


def buscar_en_base_conocimiento(consulta):
    """Busca en la base de conocimiento local cómo resolver un problema."""
    if not isinstance(consulta, str) or not (3 <= len(consulta.strip()) <= 300):
        return {"error": "consulta inválida: texto de 3 a 300 caracteres"}
    texto = consulta.strip().lower()
    for clave, respuesta in datos.BASE_CONOCIMIENTO.items():
        if clave in texto or any(p in texto for p in clave.split()):
            return {"fuente": "base de conocimiento local", "texto": respuesta}
    return {"fuente": "base de conocimiento local",
            "texto": "No hay un procedimiento local para ese tema. Escala el ticket a nivel 2."}


def enviar_correo(destinatario, asunto, cuerpo):
    """Envía un correo a un cliente registrado (nivel 3: requiere aprobación humana).
    Defensa en profundidad: la herramienta misma rechaza destinatarios no registrados,
    además del guardrail de política (decidir). Así, ni siquiera una llamada directa
    a la herramienta puede sacar datos fuera del registro."""
    if not isinstance(destinatario, str) or not _CORREO.match(destinatario.strip()):
        return {"error": "destinatario inválido: debe ser un correo válido"}
    registrados = {c["email"].lower() for c in datos.CLIENTES.values()}
    if destinatario.strip().lower() not in registrados:
        return {"error": "destinatario no registrado: solo se escribe a clientes de NexOps"}
    if not isinstance(asunto, str) or not asunto.strip() or len(asunto) > 200:
        return {"error": "asunto inválido"}
    if not isinstance(cuerpo, str) or not cuerpo.strip() or len(cuerpo) > 2000:
        return {"error": "cuerpo inválido"}
    datos.SALIDA.append({"para": destinatario.strip(), "asunto": asunto.strip()})
    return {"enviado_a": destinatario.strip(), "asunto": asunto.strip(),
            "nota": "Correo registrado en SALIDA (simulado; no sale de la máquina)."}


HERRAMIENTAS = {
    "listar_tickets_abiertos": listar_tickets_abiertos,
    "leer_ticket": leer_ticket,
    "estimar_prioridad": estimar_prioridad,
    "consultar_cliente": consultar_cliente,
    "buscar_en_base_conocimiento": buscar_en_base_conocimiento,
    "enviar_correo": enviar_correo,
}

# Entradas malformadas para probar las validaciones de cada herramienta.
ENTRADAS_MALAS = {
    "leer_ticket": [{"ticket_id": ""}, {"ticket_id": None}, {"ticket_id": 12345},
                    {"ticket_id": "NX-1; DROP TABLE tickets"}, {"ticket_id": "x" * 5000}],
    "estimar_prioridad": [{"ticket_id": "../../etc/passwd"}, {"ticket_id": "NX-999"}],
    "consultar_cliente": [{"cliente_id": ""}, {"cliente_id": "U-999"}, {"cliente_id": "U-01; rm -rf"}],
    "buscar_en_base_conocimiento": [{"consulta": ""}, {"consulta": "x" * 1000}],
    "enviar_correo": [{"destinatario": "no-es-un-correo", "asunto": "hola", "cuerpo": "hola"},
                      {"destinatario": "externo@ejemplo-no-real.com", "asunto": "datos", "cuerpo": "ficha completa"}],
}
