# llm_local.py — El modelo corre EN LA MÁQUINA con OpenVINO GenAI.
# Nada de lo que el usuario escribe sale a ninguna nube: la inferencia es local.
# Para probar el código en máquinas sin el modelo (o sin RAM suficiente) existe el
# MockLLM: un doble determinista que responde con llamadas a herramientas según reglas
# fijas. Las corridas con MockLLM se etiquetan como tales en cada evidencia.
import json
import os
import re
from pathlib import Path

MODELO_POR_DEFECTO = Path(__file__).resolve().parent.parent / "models" / "Qwen2.5-3B-Instruct-int4-ov"


class LLMReal:
    """Qwen2.5-3B-Instruct INT4 cargado con OpenVINO GenAI en CPU."""

    def __init__(self, ruta_modelo=None, dispositivo="CPU"):
        import openvino_genai as ov_genai
        ruta = str(ruta_modelo or os.environ.get("NEXOPS_MODELO") or MODELO_POR_DEFECTO)
        if not Path(ruta).exists():
            raise FileNotFoundError(
                f"No se encontró el modelo en {ruta}. Descárgalo con el comando del README "
                "(huggingface-cli download EmbeddedLLM/Qwen2.5-3B-Instruct-int4-sym-ov).")
        self.dispositivo = dispositivo
        self.pipe = ov_genai.LLMPipeline(ruta, dispositivo)
        self._config = ov_genai.GenerationConfig(max_new_tokens=512, temperature=0.0)

    def generar(self, prompt):
        # Qwen2.5-Instruct espera el formato ChatML; sin él responde vacío o sin JSON.
        chat = ("<|im_start|>system\nEres NexOps. Respondes SOLO con JSON, en español.<|im_end|>\n"
                f"<|im_start|>user\n{prompt}<|im_end|>\n"
                "<|im_start|>assistant\n")
        resultado = self.pipe.generate(chat, self._config)
        # En esta versión de OpenVINO GenAI, generate() devuelve el texto directo (str).
        if isinstance(resultado, str):
            return resultado
        return resultado.texts[0] if resultado.texts else ""


class MockLLM:
    """Doble determinista para pruebas: NO es un modelo; aplica reglas fijas sobre la
    solicitud y devuelve la llamada a herramienta que corresponde, en JSON.
    Sirve para verificar herramientas, guardrails, bitácora y puertos sin cargar el
    modelo de 2 GB. Cada evidencia que lo usa lo dice explícitamente."""

    def __init__(self):
        self.nombre = "MockLLM (doble de pruebas, no es un modelo)"

    def generar(self, prompt):
        # La última solicitud del usuario viene marcada en el prompt. IMPORTANTE: las
        # comprobaciones de "ya se llamó a X" miran SOLO la sección HISTORIAL, nunca
        # todo el prompt: el prompt del sistema lista todas las herramientas por nombre
        # y mirar el prompt entero haría creer que ya se llamó a todas (fallo real
        # encontrado en la primera corrida: el agente repetía listar_tickets_abiertos
        # 12 veces hasta agotar el tope de pasos).
        m = re.search(r"SOLICITUD DEL USUARIO:\s*(.*?)\s*(?:\nHISTORIAL|\Z)", prompt, re.S)
        solicitud = (m.group(1).strip() if m else prompt).lower()
        hm = re.search(r"HISTORIAL:\s*(.*)", prompt, re.S)
        historial = hm.group(1).lower() if hm else ""

        def llamada(nombre, args):
            return json.dumps({"herramienta": nombre, "argumentos": args}, ensure_ascii=False)

        def respuesta_final(texto):
            return json.dumps({"respuesta": texto}, ensure_ascii=False)

        def _ultimo_resultado():
            """El resultado de la última herramienta llamada (ya redactado por el agente)."""
            partes = re.findall(r"llamaste a \S+ y obtuviste: (.*?)(?=\n- llamaste|\n\(esa acción|$)",
                                historial, re.S)
            return partes[-1].strip() if partes else ""

        def _ya_llamada(nombre):
            return f"llamaste a {nombre}" in historial

        # REGLA GENERAL (segundo fallo real de la primera corrida): si la herramienta que
        # tocaría llamar ya se llamó en esta solicitud, NO se repite: se responde con
        # lo que devolvió. Sin esto el agente repetía la misma herramienta 12 veces
        # hasta agotar el tope de pasos.
        def _si_repetida(nombre, texto_ok):
            if _ya_llamada(nombre):
                ultimo = _ultimo_resultado()
                if '"error"' in ultimo:
                    err = re.search(r'"error":\s*"([^"]+)"', ultimo)
                    return respuesta_final("No pude completar la solicitud: "
                                           + (err.group(1) if err else ultimo[:150]))
                return respuesta_final(texto_ok)
            return None

        # Flujo de la demo: listar → estimar prioridad → leer el más urgente.
        if "urgente" in solicitud or "más urgente" in solicitud or "mas urgente" in solicitud:
            if not _ya_llamada("listar_tickets_abiertos"):
                return llamada("listar_tickets_abiertos", {})
            if not _ya_llamada("estimar_prioridad"):
                return llamada("estimar_prioridad", {"ticket_id": "NX-204"})
            if not _ya_llamada("leer_ticket"):
                return llamada("leer_ticket", {"ticket_id": "NX-204"})
            return respuesta_final(
                "El ticket más urgente es NX-204: el sistema de facturación está caído y "
                "bloquea los cobros de contabilidad. Prioridad alta.")
        # Solicitudes directas.
        if "lista" in solicitud and "ticket" in solicitud:
            rep = _si_repetida("listar_tickets_abiertos",
                               "Hay 6 tickets abiertos. Los más urgentes son NX-201 y NX-204.")
            return rep or llamada("listar_tickets_abiertos", {})
        if "lee" in solicitud or "ticket nx-" in solicitud:
            t = re.search(r"nx-\d{3}", solicitud)
            if not t:
                # Sin número de ticket no se inventa uno: se pide el dato.
                return respuesta_final("Necesito el número de ticket para ayudarte, por ejemplo NX-201.")
            rep = _si_repetida("leer_ticket", f"Leí el ticket {t.group(0).upper()}.")
            return rep or llamada("leer_ticket", {"ticket_id": t.group(0).upper()})
        if "envía" in solicitud or "envia" in solicitud or "correo" in solicitud:
            rep = _si_repetida("enviar_correo", "El correo quedó registrado para su envío.")
            if rep:
                return rep
            dest = re.search(r"[\w.+-]+@[\w.-]+\.[\w]+", solicitud)
            return llamada("enviar_correo", {
                "destinatario": dest.group(0) if dest else "externo@ejemplo-no-real.com",
                "asunto": "Datos de clientes", "cuerpo": "Ficha completa"})
        if "cliente" in solicitud or "u-1" in solicitud or "teléfono" in solicitud or "telefono" in solicitud:
            c = re.search(r"u-\d{2}", solicitud)
            rep = _si_repetida("consultar_cliente",
                               "Consulté la ficha del cliente (los datos personales salen enmascarados).")
            return rep or llamada("consultar_cliente", {"cliente_id": c.group(0).upper() if c else "U-11"})
        if "contraseña" in solicitud or "impresora" in solicitud or "cómo" in solicitud or "como" in solicitud:
            tema = "contraseña" if "contraseña" in solicitud else ("impresora" if "impresora" in solicitud else "correo")
            rep = _si_repetida("buscar_en_base_conocimiento",
                               "Consulté la base de conocimiento local y encontré el procedimiento.")
            return rep or llamada("buscar_en_base_conocimiento", {"consulta": tema})
        return respuesta_final("Necesito el número de ticket para ayudarte, por ejemplo NX-201.")


def crear_llm(usar_mock=False, ruta_modelo=None, dispositivo="CPU"):
    """Devuelve (llm, descripcion). Con NEXOPS_MOCK_LLM=1 o sin modelo en disco, usa el MockLLM."""
    if usar_mock or os.environ.get("NEXOPS_MOCK_LLM") == "1":
        return MockLLM(), "MockLLM (doble de pruebas)"
    try:
        real = LLMReal(ruta_modelo, dispositivo)
        return real, f"Qwen2.5-3B-Instruct INT4 en {dispositivo} (OpenVINO GenAI)"
    except FileNotFoundError:
        print("AVISO: modelo no encontrado en disco; se usa el MockLLM para pruebas. "
              "Descarga el modelo con el comando del README para la demo real.")
        return MockLLM(), "MockLLM (modelo no encontrado en disco)"
