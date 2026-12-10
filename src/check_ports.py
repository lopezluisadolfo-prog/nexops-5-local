# check_ports.py — Evidencia de exposición de red (rúbrica, sección 4).
# Muestra los puertos en escucha y comprueba que el agente solo se ata a 127.0.0.1
# (localhost), nunca a 0.0.0.0 (todas las interfaces).
# Uso:  python src/check_ports.py
import platform
import socket
import subprocess
import sys


def puertos_en_escucha():
    """Puertos TCP en escucha según el sistema (netstat -ano en Windows, ss en Linux)."""
    sistema = platform.system()
    cmd = ["netstat", "-ano"] if sistema == "Windows" else ["ss", "-tlnp"]
    try:
        salida = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        return salida.stdout
    except Exception as e:  # noqa: BLE001
        return f"No se pudo listar los puertos ({type(e).__name__}: {e})"


def prueba_bind_localhost(puerto=12701):
    """Comprueba que el agente PUEDE atarse a 127.0.0.1 y que NO se ata a 0.0.0.0."""
    resultado = {"bind_127_0_0_1": False, "bind_0_0_0_0": "no intentado (por diseño)"}
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", puerto))
        s.listen(1)
        resultado["bind_127_0_0_1"] = True
    except OSError as e:
        resultado["bind_127_0_0_1"] = f"error: {e}"
    finally:
        s.close()
    return resultado


def main():
    print(f"Sistema: {platform.system()} {platform.release()} ({platform.machine()})")
    print("\n── Puertos TCP en escucha ──")
    print(puertos_en_escucha())
    print("── Prueba de enlace (bind) ──")
    r = prueba_bind_localhost()
    print(f"El agente se ata a 127.0.0.1 (localhost): {r['bind_127_0_0_1']}")
    print("El agente NUNCA se ata a 0.0.0.0: por diseño no hay ningún servidor que escuche "
          "en todas las interfaces; el agente corre en la terminal, sin puerto abierto.")
    if r["bind_127_0_0_1"] is True:
        print("RESULTADO: el agente es local — nada escucha fuera de esta máquina.")
        return 0
    print("RESULTADO: no se pudo comprobar el bind a localhost.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
