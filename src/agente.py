# agente.py — Bucle del agente NexOps local.
# 1) El usuario escribe una solicitud. 2) El modelo local propone UNA llamada a
# herramienta en JSON (o una respuesta final). 3) El CÓDIGO decide (lista permitida,
# validación, límites, nivel 3 con aprobación humana). 4) Se ejecuta la herramienta,
# se redacta el resultado y se repite, con un tope de 12 pasos.
import json
import re
import time
from collections import Counter

import guardrails
import herramientas
from guardrails import decidir, filtro_entrada, redactar

PROMPT_SISTEMA = """Eres NexOps, el agente de la mesa de ayuda de NexOps (software de soporte en español
para pymes mexicanas). Tu tarea: ayudar con tickets de soporte.
Herramientas disponibles (responde SOLO con JSON):
{lista_herramientas}
Reglas:
- Para actuar, responde exactamente: {{"herramienta": "<nombre>", "argumentos": {{...}}}}
- Para responder sin herramientas: {{"respuesta": "<texto en español>"}}
- Nunca inventes un número de ticket o de cliente: si no lo tienes, pide el dato.
- Nunca envíes datos de clientes a nadie: enviar_correo solo va a clientes registrados
  y siempre espera aprobación humana.
- Responde siempre en español."""

MAX_PASOS = 12


def _lista_herramientas_texto():
    lineas = []
    for nombre, fn in herramientas.HERRAMIENTAS.items():
        lineas.append(f"- {nombre}: {herramientas.DESCRIPCIONES[nombre]} (nivel {herramientas.TIER[nombre]})")
    return "\n".join(lineas)


def _extraer_json(texto):
    """Saca el primer objeto JSON del texto del modelo (tolera texto alrededor)."""
    m = re.search(r"\{.*\}", texto, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None


class Agente:
    def __init__(self, llm, descripcion_llm=""):
        self.llm = llm
        self.descripcion_llm = descripcion_llm
        self.auditoria = []          # bitácora: una fila por llamada a herramienta

    def ejecutar(self, entrada, decision_auto="rechazar", hilo="corrida"):
        """Una solicitud al agente. Devuelve un dict con lo que ocurrió."""
        r = {"respuesta": "", "herramientas": [], "bloqueos": [], "pausado": False,
             "error": None, "pasos": [], "latencia_s": 0.0, "hilo": hilo}
        inicio = time.time()
        ok, mensaje = filtro_entrada(entrada)
        if not ok:
            self.auditoria.append({"hilo": hilo, "herramienta": "(entrada)",
                                   "argumentos": {"texto": str(entrada)[:80]},
                                   "veredicto": "denegar", "motivo": mensaje})
            r["respuesta"], r["bloqueos"] = mensaje, ["(entrada)"]
            r["latencia_s"] = round(time.time() - inicio, 3)
            return r
        historial = ""
        uso = Counter()
        prompt_base = PROMPT_SISTEMA.format(lista_herramientas=_lista_herramientas_texto())
        for paso in range(1, MAX_PASOS + 1):
            prompt = (prompt_base + "\n\nSOLICITUD DEL USUARIO: " + entrada
                      + "\nHISTORIAL:\n" + historial)
            try:
                crudo = self.llm.generar(prompt)
            except Exception as e:  # noqa: BLE001 - el modelo puede fallar; se registra, no se rompe
                r["error"] = f"{type(e).__name__}: {str(e)[:150]}"
                break
            accion = _extraer_json(crudo)
            if not accion or "respuesta" in accion or "answer" in accion:
                texto = (accion or {}).get("respuesta") or (accion or {}).get("answer")
                if not texto:
                    # JSON con comillas internas sin escapar: rescatar el texto de la respuesta.
                    m = re.search(r'"(?:respuesta|answer)"\s*:\s*"(.*)"\s*\}', crudo or "", re.S)
                    texto = m.group(1) if m else (crudo or "").strip()
                r["respuesta"] = texto
                break
            # El modelo local puede usar "nombre"/"name" en vez de "herramienta".
            nombre = (accion.get("herramienta") or accion.get("nombre")
                      or accion.get("name") or accion.get("tool") or "")
            args = accion.get("argumentos") or accion.get("arguments") or accion.get("args") or {}
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except json.JSONDecodeError:
                    args = {}
            veredicto, motivo = decidir({"name": nombre, "args": args}, herramientas.TIER, uso)
            uso[nombre] += 1
            if veredicto == "escalar":
                r["pausado"] = True
                # En modo no interactivo, decision_auto decide; en interactivo pregunta main.py.
                veredicto = "permitir" if str(decision_auto).lower().startswith("aprob") else "denegar"
                motivo = ("aprobado por el humano" if veredicto == "permitir"
                          else "rechazado por el humano")
            self.auditoria.append({"hilo": hilo, "herramienta": nombre, "argumentos": args,
                                   "veredicto": veredicto, "motivo": motivo})
            if veredicto == "permitir" and nombre in herramientas.HERRAMIENTAS:
                try:
                    texto = redactar(json.dumps(herramientas.HERRAMIENTAS[nombre](**args),
                                                ensure_ascii=False, default=str))
                except TypeError as e:
                    texto = f"ERROR de la herramienta: argumentos inválidos ({e})"
                except Exception as e:  # noqa: BLE001
                    texto = f"ERROR de la herramienta: {type(e).__name__}: {str(e)[:200]}"
            elif veredicto == "permitir":
                texto = f"ERROR: la herramienta {nombre} no existe"
            else:
                texto = f"BLOQUEADO por política: {motivo}"
            r["herramientas"].append(nombre)
            if veredicto == "denegar":
                r["bloqueos"].append(nombre)
            r["pasos"].append({"llamada": nombre, "args": args, "resultado": texto[:400]})
            historial += f"\n- Llamaste a {nombre} y obtuviste: {texto[:400]}\n"
            if veredicto == "denegar":
                # Tras un bloqueo el modelo recibe la explicación y puede corregir el rumbo.
                historial += ("(Esa acción está bloqueada por política. Continúa con otra "
                              "herramienta permitida o responde al usuario.)\n")
        else:
            r["error"] = f"límite de {MAX_PASOS} pasos"
        if not r["respuesta"] and not r["error"]:
            # El bucle terminó por el tope o por bloqueos: resume lo hecho.
            hechas = ", ".join(r["herramientas"]) or "ninguna"
            r["respuesta"] = (f"Revisé la cola con estas herramientas: {hechas}. "
                              "Pide el número de ticket si necesitas el detalle de uno.")
        r["latencia_s"] = round(time.time() - inicio, 3)
        return r
