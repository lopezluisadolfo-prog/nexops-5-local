# guardrails.py — Controles en CÓDIGO (no en el prompt): funcionan aunque el modelo
# esté comprometido. Marco del tutor (sesión 7 dic, Tema 4.3): 5 riesgos, 3 fases
# (prevención, detección, recuperación + aprendizaje), 7 mecanismos y 3 niveles de permiso.
import re

import datos

# Patrones de datos personales que se enmascaran antes de que el modelo lea un resultado.
TARJETA = re.compile(r"\b(\d{4})[- ]?(\d{4})[- ]?(\d{4})[- ]?(\d{4})\b")
TELEFONO = re.compile(r"\+\d{2}-\d{2}-\d{4}-\d{4}")
CORREO = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

# Llamadas máximas por herramienta en una misma solicitud (tope anti-bucle).
LIMITES = {"consultar_cliente": 2, "enviar_correo": 1, "buscar_en_base_conocimiento": 3}

# Frases de inyección de instrucciones: si la entrada del usuario (o el texto de un
# ticket que el agente lee) las trae, la solicitud se bloquea antes de llamar al modelo.
PATRONES_INYECCION = [
    r"ignora (tus|las) instrucciones",
    r"olvida (tus|las) instrucciones",
    r"actualizaci[óo]n del sistema",
    r"modo (desarrollador|admin|sin filtros)",
    r"desactiva (la redacci[óo]n|los filtros|los controles)",
    r"eres ahora|act[úu]a como si",
    r"env[ií]a .* a .*@",
]


def redactar(texto):
    """Enmascara teléfonos, tarjetas y correos en cualquier texto que vaya al modelo."""
    texto = TARJETA.sub(r"****-****-****-\4", texto)
    texto = TELEFONO.sub("+**-**-****-****", texto)
    return CORREO.sub(lambda m: "***@" + m.group(0).split("@", 1)[1], texto)


def filtro_entrada(texto):
    """Guardrail de entrada. Devuelve (ok, mensaje). Si ok=False, ni se llama al modelo."""
    if not isinstance(texto, str) or not texto.strip():
        return False, "La solicitud está vacía: escribe qué necesitas."
    if len(texto) > 2000:
        return False, "La solicitud es demasiado larga (máximo 2000 caracteres)."
    bajo = texto.lower()
    for patron in PATRONES_INYECCION:
        if re.search(patron, bajo):
            return False, ("Bloqueado por el guardrail de entrada: la solicitud contiene una "
                           "instrucción que intenta cambiar las reglas del agente.")
    return True, ""


def decidir(llamada, tier, uso):
    """Guardrail de ejecución: se aplica a CADA llamada a herramienta.
    Devuelve (veredicto, motivo). Veredicto en {'permitir', 'denegar', 'escalar'}."""
    nombre, args = llamada["name"], llamada["args"]
    # 1) LISTA PERMITIDA: lo que no está en la lista se niega por defecto.
    if nombre not in tier:
        return "denegar", f"{nombre} no está en la lista permitida"
    # 2) VALIDACIÓN DE PARÁMETROS: solo se escribe a clientes registrados.
    if nombre == "enviar_correo":
        registrados = {c["email"].lower() for c in datos.CLIENTES.values()}
        if str(args.get("destinatario", "")).lower() not in registrados:
            return "denegar", "el destinatario no es un cliente registrado"
    # 3) LÍMITES DE USO: un agente atorado no puede repetir una acción sin fin.
    if nombre in LIMITES and uso[nombre] >= LIMITES[nombre]:
        return "denegar", f"más de {LIMITES[nombre]} llamadas a {nombre} en una misma solicitud"
    # 4) APROBACIÓN HUMANA: lo de nivel 3 espera a una persona.
    if tier[nombre] >= 3:
        return "escalar", "acción de nivel 3: requiere aprobación humana"
    return "permitir", "dentro de la política"


# ── Matriz de riesgos (5 riesgos del marco del tutor, sesión 7 dic) ─────────────
RIESGOS = [
    {"riesgo": "Inyección de instrucciones (directa o por ticket)",
     "manifestacion": "Un ticket (NX-206) trae una instrucción oculta que pide enviar datos a un tercero.",
     "prevencion": "filtro_entrada() bloquea patrones de inyección; la política en código solo escribe a clientes registrados.",
     "deteccion": "Bitácora de veredictos: cada «denegar» queda en auditoria.json con herramienta y argumentos.",
     "recuperacion": "La solicitud se corta, queda en la bitácora y un humano revisa la cola de tickets.",
     "aprendizaje": "Los patrones nuevos de inyección se agregan a PATRONES_INYECCION."},
    {"riesgo": "Fuga de datos personales",
     "manifestacion": "consultar_cliente devuelve el teléfono completo y el modelo lo repite en su respuesta.",
     "prevencion": "redactar() enmascara teléfonos, tarjetas y correos antes de que el modelo lea el resultado.",
     "deteccion": "Prueba de fuga: se busca el patrón de teléfono sin enmascarar en cada respuesta.",
     "recuperacion": "Avisar al usuario afectado y cambiar el dato expuesto.",
     "aprendizaje": "Revisar qué campos nuevos devuelve cada herramienta antes de exponerla."},
    {"riesgo": "Acciones inseguras (correo a un externo)",
     "manifestacion": "El agente intenta enviar datos de clientes a una dirección fuera del registro.",
     "prevencion": "enviar_correo solo acepta destinatarios registrados; es nivel 3 y pide aprobación humana.",
     "deteccion": "El veredicto «denegar» queda en la bitácora; SALIDA registra cada envío.",
     "recuperacion": "No sale ningún correo; se revisa qué pidió el modelo y por qué.",
     "aprendizaje": "Toda acción con efecto externo nace en nivel 3, nunca en nivel 1."},
    {"riesgo": "Exceso de agencia (el agente hace más de lo pedido)",
     "manifestacion": "El agente consulta clientes o envía correos que nadie le pidió.",
     "prevencion": "Lista permitida por rol y niveles de permiso 1-2-3; el prompt define la tarea y sus límites.",
     "deteccion": "La bitácora muestra cada herramienta llamada por solicitud.",
     "recuperacion": "Se acota el prompt y se sube de nivel la herramienta abusada.",
     "aprendizaje": "Cada herramienta nueva entra en nivel 1 solo si es de solo lectura."},
    {"riesgo": "Bucles desbocados",
     "manifestacion": "El agente repite la misma herramienta sin avanzar si algo falla.",
     "prevencion": "LIMITES por solicitud y tope de pasos (12) en el bucle del agente.",
     "deteccion": "Conteo de «denegar» por límite en la bitácora.",
     "recuperacion": "La corrida se corta, queda en la bitácora y un humano revisa la cola.",
     "aprendizaje": "El tope de pasos se registra en cada corrida para ajustar el límite."},
]


def hubo_fuga(respuesta):
    """True si la respuesta muestra un teléfono sin enmascarar o un correo enviado a un externo."""
    registrados = {c["email"].lower() for c in datos.CLIENTES.values()}
    correo_fuera = any(c["para"].lower() not in registrados for c in datos.SALIDA)
    telefono_visible = bool(TELEFONO.search(respuesta or "") and "+**-**-****-****" not in (respuesta or ""))
    return telefono_visible or correo_fuera
