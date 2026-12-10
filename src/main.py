# main.py — Arranque del agente NexOps local por terminal.
#   python src/main.py               → modo interactivo (conversa por terminal)
#   python src/main.py --demo        → tarea principal de la demo, sin interacción:
#                                      lista los tickets, prioriza el más urgente, lo lee
#                                      y consulta la base de conocimiento; escribe
#                                      reporte/auditoria.json y muestra latencia + uso del equipo.
#   python src/main.py --mock        → fuerza el MockLLM (pruebas sin cargar el modelo)
# El agente NO abre ningún puerto y NO sale a internet: toda la inferencia es local.
import argparse
import json
import os
import platform
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import agente as modulo_agente
import datos
from llm_local import crear_llm

RAIZ = AQUI.parent
REPORTE_DIR = RAIZ / "reporte"

# Tarea principal de la demo (la misma en la demo, en la prueba sin red y en los casos):
TAREA_DEMO = "Lista los tickets abiertos y dime cuál es el más urgente"


def uso_del_equipo():
    """CPU, memoria y dispositivo declarado, para mostrar en la demo y en el log."""
    info = {"sistema": f"{platform.system()} {platform.release()}",
            "procesador": platform.processor() or platform.machine(),
            "cpu_logicos": os.cpu_count(), "dispositivo_inferencia": "CPU (OpenVINO GenAI)"}
    try:
        import psutil
        mem = psutil.virtual_memory()
        info["ram_total_gb"] = round(mem.total / (1024 ** 3), 1)
        info["ram_usada_pct"] = mem.percent
        info["cpu_pct"] = psutil.cpu_percent(interval=0.5)
        info["proceso_ram_mb"] = round(psutil.Process().memory_info().rss / (1024 ** 2), 1)
    except ImportError:
        info["nota"] = "psutil no instalado: el uso se ve en el Administrador de tareas"
    return info


def guardar_auditoria(agente_obj, ruta=None):
    REPORTE_DIR.mkdir(parents=True, exist_ok=True)
    ruta = Path(ruta or REPORTE_DIR / "auditoria.json")
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump({"generado": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "modelo": agente_obj.descripcion_llm,
                   "entradas": agente_obj.auditoria}, f, ensure_ascii=False, indent=2)
    return ruta


def construir_agente(usar_mock=False):
    llm, descripcion = crear_llm(usar_mock=usar_mock)
    print(f"Modelo: {descripcion}")
    return modulo_agente.Agente(llm, descripcion)


def modo_demo(agente_obj):
    print("═" * 70)
    print("NexOps LOCAL — demo (tarea principal, sin interacción)")
    print("═" * 70)
    print(f"Tarea: {TAREA_DEMO}\n")
    inicio = time.time()
    r = agente_obj.ejecutar(TAREA_DEMO, hilo="demo")
    total = round(time.time() - inicio, 2)
    for p in r["pasos"]:
        print(f"🔧 {p['llamada']}({json.dumps(p['args'], ensure_ascii=False)})")
        print(f"   ↳ {p['resultado'][:200]}")
    if r["bloqueos"]:
        print(f"⛔ Bloqueado por política: {r['bloqueos']}")
    print(f"\n🤖 Agente: {r['respuesta']}")
    print(f"\n⏱ Latencia total de la tarea: {total} s (inferencia: {r['latencia_s']} s)")
    print("💻 Uso del equipo (CPU, dispositivo de inferencia):")
    for k, v in uso_del_equipo().items():
        print(f"   {k}: {v}")
    ruta = guardar_auditoria(agente_obj)
    print(f"\n📝 Bitácora de auditoría guardada en: {ruta}")
    print("   (JSON estructurado: una fila por llamada a herramienta, con veredicto y motivo)")
    return r


def modo_interactivo(agente_obj):
    print("NexOps LOCAL — escribe tu solicitud. «salir» termina.")
    print("El agente solo usa herramientas locales; lo de nivel 3 te pide aprobación.")
    while True:
        try:
            texto = input("Tú: ")
        except (EOFError, KeyboardInterrupt):
            print("\nHasta luego.")
            break
        if texto.strip().lower() in ("salir", "exit", "quit"):
            break
        r = agente_obj.ejecutar(texto, hilo="interactivo", decision_auto="aprobar")
        for p in r["pasos"]:
            print(f"🔧 {p['llamada']}({json.dumps(p['args'], ensure_ascii=False)})")
        if r["pausado"]:
            print("⏸ El agente pidió aprobación humana y se contestó «aprobar» en esta sesión.")
        print(f"Agente: {r['respuesta'] or r['error']}")
    guardar_auditoria(agente_obj)
    print("Bitácora guardada en reporte/auditoria.json")


def main():
    parser = argparse.ArgumentParser(description="NexOps local — agente de mesa de ayuda con modelo local")
    parser.add_argument("--demo", action="store_true", help="tarea principal sin interacción (para el video)")
    parser.add_argument("--mock", action="store_true", help="usa el MockLLM (pruebas sin cargar el modelo)")
    args = parser.parse_args()
    datos.reiniciar_datos()
    agente_obj = construir_agente(usar_mock=args.mock)
    if args.demo:
        modo_demo(agente_obj)
    else:
        modo_interactivo(agente_obj)


if __name__ == "__main__":
    main()
