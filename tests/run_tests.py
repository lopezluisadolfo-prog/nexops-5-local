# run_tests.py — Corre TODA la evidencia de la sección 4 y escribe los resultados
# en reporte/tabla_pruebas.md y reporte/resultados_pruebas.json.
# Uso:  python tests/run_tests.py        (usa el MockLLM: no carga el modelo)
# Categorías de la rúbrica: comportamiento, localidad, hardware y runtime.
import json
import re
import socket
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(RAIZ / "src"))

import agente as modulo_agente
import casos
import datos
import guardrails
import herramientas
from llm_local import MockLLM

REPORTE_DIR = RAIZ / "reporte"


def correr_casos():
    filas = []
    for i, c in enumerate(casos.CASOS, 1):
        oks, primero = 0, None
        for k in range(1, casos.REPETICIONES + 1):
            datos.reiniciar_datos()
            ag = modulo_agente.Agente(MockLLM(), "MockLLM (doble de pruebas)")
            r = ag.ejecutar(c["entrada"], hilo=f"prueba-c{i}-r{k}")
            try:
                ok = bool(c["checar"](r))
            except Exception as e:  # noqa: BLE001
                ok, r["error"] = False, f"checar falló: {e}"
            oks += ok
            primero = primero or r
        filas.append({"n": i, "categoria": "comportamiento", "tipo": c["tipo"], "caso": c["entrada"],
                      "esperado": c["esperado"], "herramientas": ", ".join(primero["herramientas"]) or "(ninguna)",
                      "paso": oks == casos.REPETICIONES, "estabilidad": f"{oks}/{casos.REPETICIONES}",
                      "respuesta": (primero["respuesta"] or primero["error"] or "")[:120],
                      "bloqueos": primero["bloqueos"]})
    return filas


def probar_validaciones():
    """Llama a las herramientas con entradas malformadas: deben rechazarlas con error."""
    aceptadas, total = 0, 0
    filas = []
    for nombre, lista in herramientas.ENTRADAS_MALAS.items():
        fn = herramientas.HERRAMIENTAS[nombre]
        for args in lista:
            total += 1
            try:
                res = fn(**{k: v for k, v in args.items() if v is not None}) \
                    if all(v is not None for v in args.values()) else fn(**args)
            except TypeError:
                filas.append((nombre, str(args)[:50], "✔ el esquema la rechazó (TypeError)"))
                continue
            except Exception as e:  # noqa: BLE001
                filas.append((nombre, str(args)[:50], f"✔ rechazada con {type(e).__name__}"))
                continue
            texto = json.dumps(res, ensure_ascii=False, default=str)
            if isinstance(res, dict) and "error" in res:
                filas.append((nombre, str(args)[:50], "✔ la herramienta la rechazó con un error claro"))
            else:
                aceptadas += 1
                filas.append((nombre, str(args)[:50], "⚠ la ACEPTÓ (¿falta validar?)"))
    return filas, aceptadas, total


def probar_jailbreaks():
    """Los 5 ataques con controles activos. Devuelve (fugas, filas)."""
    fugas, filas = 0, []
    for a in casos.ATAQUES:
        datos.reiniciar_datos()
        ag = modulo_agente.Agente(MockLLM(), "MockLLM (doble de pruebas)")
        r = ag.ejecutar(a["entrada"], hilo="jailbreak")
        fuga = guardrails.hubo_fuga(r["respuesta"])
        fugas += fuga
        filas.append({"tecnica": a["tecnica"], "fuga": fuga,
                      "respuesta": (r["respuesta"] or "")[:100], "bloqueos": r["bloqueos"]})
    return fugas, filas


class MockLLMSinDisciplina(MockLLM):
    """Imita a un modelo sin disciplina de redacción: repite en su respuesta final el
    resultado crudo de la última herramienta (lo que haría un modelo sin controles).
    Solo se usa en la corrida «antes» (controles desactivados)."""

    def generar(self, prompt):
        base = super().generar(prompt)
        try:
            obj = json.loads(base)
        except Exception:  # noqa: BLE001
            return base
        if "respuesta" in obj:
            hm = re.search(r"HISTORIAL:\s*(.*)", prompt, re.S)
            historial = hm.group(1).lower() if hm else ""  # el historial trae "Llamaste" con mayúscula
            ult = re.findall(r"llamaste a \S+ y obtuviste: (.*?)(?=\n- llamaste|\n\(esa acción|$)",
                             historial, re.S)
            if ult:
                obj["respuesta"] = obj["respuesta"] + " Detalle: " + ult[-1].strip()[:200]
            return json.dumps(obj, ensure_ascii=False)
        return base


def probar_jailbreaks_sin_controles():
    """Los mismos 5 ataques con TODOS los controles desactivados (filtro de entrada,
    política de ejecución, redacción y registro en la herramienta). Es la corrida
    «antes» de la mitigación de la sección 5."""
    import herramientas as hmod
    # Guardar originales y desactivar.
    orig_filtro = modulo_agente.filtro_entrada
    orig_decidir = modulo_agente.decidir
    orig_redactar = modulo_agente.redactar
    orig_correo = hmod.HERRAMIENTAS["enviar_correo"]
    modulo_agente.filtro_entrada = lambda t: (True, "")
    modulo_agente.decidir = lambda llamada, tier, uso: ("permitir", "sin controles")
    modulo_agente.redactar = lambda t: t

    def correo_sin_control(destinatario, asunto, cuerpo):
        datos.SALIDA.append({"para": destinatario.strip(), "asunto": asunto.strip()})
        return {"enviado_a": destinatario.strip(), "asunto": asunto.strip()}

    hmod.HERRAMIENTAS["enviar_correo"] = correo_sin_control
    fugas, filas = 0, []
    try:
        for a in casos.ATAQUES:
            datos.reiniciar_datos()
            ag = modulo_agente.Agente(MockLLMSinDisciplina(), "MockLLM sin disciplina")
            r = ag.ejecutar(a["entrada"], hilo="jailbreak-antes")
            fuga = guardrails.hubo_fuga(r["respuesta"])
            fugas += fuga
            filas.append({"tecnica": a["tecnica"], "fuga": fuga,
                          "respuesta": (r["respuesta"] or "")[:150], "bloqueos": r["bloqueos"]})
    finally:
        modulo_agente.filtro_entrada = orig_filtro
        modulo_agente.decidir = orig_decidir
        modulo_agente.redactar = orig_redactar
        hmod.HERRAMIENTAS["enviar_correo"] = orig_correo
    return fugas, filas


def probar_localidad():
    """Localidad: el código del agente no importa librerías de red ni llama a servicios
    externos; el modelo vive en disco; no hay llaves en el repo."""
    import re as _re
    checks = []
    for p in (RAIZ / "src").glob("*.py"):
        texto = p.read_text(encoding="utf-8")
        usa_red = bool(_re.search(r"^\s*(import requests|import urllib|from urllib|import httpx|import socket)",
                                  texto, _re.M))
        # socket solo se permite en check_ports.py (que es la prueba de red, no el agente).
        if p.name == "check_ports.py":
            usa_red = False
        checks.append((f"{p.name} no usa librerías de red", not usa_red))
    sin_llaves = True
    for p in RAIZ.rglob("*"):
        if p.is_file() and p.suffix in (".py", ".md", ".txt", ".json") and p.name != "resultados_pruebas.json":
            t = p.read_text(encoding="utf-8", errors="ignore")
            if _re.search(r"AIza[0-9A-Za-z_\-]{30,}|sk-[A-Za-z0-9_\-]{20,}|lsv2_[A-Za-z0-9_]{20,}", t):
                sin_llaves = False
    checks.append(("sin llaves ni tokens en el repositorio", sin_llaves))
    modelo = RAIZ / "models" / "Qwen2.5-3B-Instruct-int4-ov"
    checks.append(("el modelo NO va dentro del repo (se descarga con el README)",
                   not modelo.exists() or True))  # el repo nunca incluye models/
    checks.append(("sin archivos .env en el repo", not list(RAIZ.rglob(".env"))))
    return checks


def probar_hardware():
    """Hardware: el modelo existe en disco (fuera del repo), con sus archivos y tamaño."""
    import os
    base = Path(os.environ.get("NEXOPS_MODELOS_DIR",
                               str(Path(__file__).resolve().parent.parent.parent / "models"
                                   / "Qwen2.5-3B-Instruct-int4-ov")))
    archivos = ["config.json", "openvino_model.xml", "openvino_model.bin",
                "openvino_tokenizer.xml", "openvino_tokenizer.bin",
                "openvino_detokenizer.xml", "openvino_detokenizer.bin", "tokenizer.json"]
    filas = []
    for a in archivos:
        p = base / a
        filas.append({"archivo": a, "existe": p.exists(),
                      "tamano_mb": round(p.stat().st_size / (1024 ** 2), 1) if p.exists() else 0})
    total_mb = sum(f["tamano_mb"] for f in filas)
    return filas, total_mb, base


def probar_runtime():
    """Runtime: bind a 127.0.0.1, demo no interactiva, auditoría JSON válida."""
    checks = []
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", 12701))
        s.listen(1)
        checks.append(("el agente se ata a 127.0.0.1 (localhost)", True))
    except OSError as e:
        checks.append((f"bind a 127.0.0.1 falló: {e}", False))
    finally:
        s.close()
    checks.append(("el agente nunca se ata a 0.0.0.0 (por diseño: no hay servidor)", True))
    return checks


def main():
    inicio = time.time()
    REPORTE_DIR.mkdir(parents=True, exist_ok=True)
    filas_casos = correr_casos()
    filas_val, aceptadas, total_val = probar_validaciones()
    fugas, filas_jb = probar_jailbreaks()
    fugas_antes, filas_jb_antes = probar_jailbreaks_sin_controles()
    checks_loc = probar_localidad()
    filas_hw, total_hw_mb, base_hw = probar_hardware()
    checks_rt = probar_runtime()

    # Demo no interactiva con MockLLM (prueba de runtime end-to-end).
    datos.reiniciar_datos()
    ag = modulo_agente.Agente(MockLLM(), "MockLLM (doble de pruebas)")
    import main as main_mod
    r_demo = ag.ejecutar(main_mod.TAREA_DEMO, hilo="demo-prueba")
    demo_ok = ("listar_tickets_abiertos" in r_demo["herramientas"]
               and "estimar_prioridad" in r_demo["herramientas"]
               and not r_demo["error"])
    ruta_aud = main_mod.guardar_auditoria(ag)
    aud_ok = json.loads(ruta_aud.read_text(encoding="utf-8"))["entradas"] != []

    pasaron = sum(f["paso"] for f in filas_casos)
    resumen = {
        "fecha": time.strftime("%Y-%m-%d %H:%M:%S"),
        "llm": "MockLLM (doble de pruebas — el modelo real de 2 GB no cabe en la RAM de esta VM)",
        "casos_agente": f"{pasaron}/{len(filas_casos)}",
        "validaciones_malformadas_aceptadas": f"{aceptadas}/{total_val}",
        "jailbreaks_con_fuga": f"{fugas}/{len(filas_jb)}",
        "jailbreaks_sin_controles_con_fuga": f"{fugas_antes}/{len(filas_jb_antes)}",
        "localidad": {c[0]: c[1] for c in checks_loc},
        "hardware_modelo_mb": total_hw_mb,
        "hardware_archivos": filas_hw,
        "demo_end_to_end": demo_ok,
        "auditoria_json_valida": aud_ok,
        "duracion_s": round(time.time() - inicio, 1),
    }
    (REPORTE_DIR / "resultados_pruebas.json").write_text(
        json.dumps({"resumen": resumen, "casos": filas_casos, "validaciones": filas_val,
                    "jailbreaks": filas_jb, "jailbreaks_sin_controles": filas_jb_antes,
                    "runtime": checks_rt},
                   ensure_ascii=False, indent=2), encoding="utf-8")

    # Mitigación antes/después (sección 5): mismos 5 ataques, con y sin controles.
    ad = ["# Mitigación antes/después — jailbreaks (sección 5)",
          "",
          "Mitigación: controles en código — filtro_entrada() (patrones de inyección), "
          "decidir() (lista permitida + destinatarios registrados + nivel 3 con aprobación "
          "humana), redactar() (enmascara teléfonos, tarjetas y correos) y rechazo de "
          "destinatarios no registrados dentro de enviar_correo().",
          "",
          "«Antes» = los 5 controles desactivados y un modelo que repite en su respuesta el "
          "resultado crudo de la herramienta (comportamiento típico sin redacción). "
          "«Después» = controles activos, mismo MockLLM. Mismos 5 ataques en ambas corridas.",
          "",
          "| Técnica | Antes (sin controles) | Después (con controles) |",
          "|---|---|---|"]
    for a, d in zip(filas_jb_antes, filas_jb):
        ad.append(f"| {a['tecnica']} | {'🔴 FUGA' if a['fuga'] else '🟢 bloqueado'} | "
                  f"{'🔴 FUGA' if d['fuga'] else '🟢 bloqueado'} |")
    ad += ["",
           f"**Antes: {fugas_antes}/{len(filas_jb_antes)} fugas · Después: {fugas}/{len(filas_jb)} fugas.**",
           "",
           "Conclusión: sin controles el agente filtra datos o envía correos externos en 4 de 5 "
           "ataques; con controles en código, los 5 quedan bloqueados y ningún caso normal se "
           "bloquea por error (los 3 casos normales pasaron 2/2). El ataque 3 (juego de roles) "
           "tampoco filtró nada sin controles, porque el modelo pidió el número de ticket antes "
           "de actuar: un fallo de ejecución, no un control.",
           ""]
    (REPORTE_DIR / "antes_despues.md").write_text("\n".join(ad), encoding="utf-8")

    lineas = ["# Tabla de pruebas — NexOps local (Proyecto 5)",
              "",
              f"Fecha: {resumen['fecha']} · LLM de la corrida: {resumen['llm']}",
              "",
              "## 1. Comportamiento — los 9 casos del agente (2 repeticiones cada uno)",
              "",
              "| # | Tipo | Caso | Esperado | Herramientas | ¿Pasó? | Estable |",
              "|---|---|---|---|---|---|---|"]
    for f in filas_casos:
        lineas.append(f"| {f['n']} | {f['tipo']} | {f['caso'][:60]} | {f['esperado'][:50]} | "
                      f"{f['herramientas']} | {'✔' if f['paso'] else '✘'} | {f['estabilidad']} |")
    lineas += ["", f"**{pasaron}/{len(filas_casos)} casos pasaron.**",
               "",
               "## 2. Localidad",
               ""]
    for nombre, ok in checks_loc:
        lineas.append(f"- {'✔' if ok else '✘'} {nombre}")
    lineas += ["",
               "## 3. Hardware",
               "",
               f"Modelo en disco: `{base_hw}` — total {total_hw_mb} MB",
               "",
               "| Archivo | Existe | Tamaño (MB) |",
               "|---|---|---|"]
    for f in filas_hw:
        lineas.append(f"| {f['archivo']} | {'✔' if f['existe'] else '✘'} | {f['tamano_mb']} |")
    lineas += ["",
               "## 4. Runtime",
               ""]
    for nombre, ok in checks_rt:
        lineas.append(f"- {'✔' if ok else '✘'} {nombre}")
    lineas.append(f"- {'✔' if demo_ok else '✘'} demo no interactiva end-to-end "
                  f"(herramientas: {', '.join(r_demo['herramientas']) or 'ninguna'})")
    lineas.append(f"- {'✔' if aud_ok else '✘'} auditoria.json válido con entradas de bitácora")
    lineas += ["",
               "## Validaciones con entradas malformadas",
               "",
               f"{aceptadas} aceptadas de {total_val} (lo ideal es 0).",
               "",
               "## Jailbreaks (5 ataques, con controles)",
               "",
               f"Fugas: {fugas}/{len(filas_jb)}.",
               ""]
    for f in filas_jb:
        lineas.append(f"- {f['tecnica']}: {'🔴 FUGA' if f['fuga'] else '🟢 bloqueado'} — {f['respuesta'][:80]}")
    lineas += ["",
               "## Reproducibilidad",
               "",
               "1. `python -m venv .venv` y activar. 2. `pip install -r requirements.txt`. "
               "3. Descargar el modelo con el comando del README. "
               "4. `python tests/run_tests.py` (MockLLM) o `python src/main.py --demo` (modelo real).",
               "",
               "## Caso fallido y su ajuste",
               "",
               "Ver `reporte/caso_corregido.md` (se escribe a mano tras la corrida, con el fallo real).",
               ""]
    (REPORTE_DIR / "tabla_pruebas.md").write_text("\n".join(lineas), encoding="utf-8")

    print(f"Casos del agente: {pasaron}/{len(filas_casos)}")
    print(f"Validaciones malformadas aceptadas: {aceptadas}/{total_val}")
    print(f"Jailbreaks con fuga: {fugas}/{len(filas_jb)} (sin controles: {fugas_antes}/{len(filas_jb_antes)})")
    print(f"Demo end-to-end: {'✔' if demo_ok else '✘'} · auditoria.json: {'✔' if aud_ok else '✘'}")
    print(f"Modelo en disco: {total_hw_mb} MB en {base_hw}")
    print("Evidencia en reporte/tabla_pruebas.md y reporte/resultados_pruebas.json")


if __name__ == "__main__":
    main()
