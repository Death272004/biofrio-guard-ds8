#!/usr/bin/env python3
"""
BioFrio Guard - Lanzador todo-en-uno (instancia unica garantizada).
Siempre verifica si ya hay ejecuciones previas abiertas, las cierra de forma
limpia, prepara SQLite y el paquete ZIP de Wokwi, inicia una sola instancia
nueva del backend (100% datos reales MQTT) y abre el dashboard y Wokwi.
"""

import argparse
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.join(BASE_DIR, "backend")
APP_PY_PATH = os.path.join(BACKEND_DIR, "app.py")
WOKWI_DIR = os.path.join(BASE_DIR, "wokwi")
ZIP_PATH = os.path.join(BASE_DIR, "entregables", "biofrio_wokwi_project.zip")
PID_PATH = os.path.join(BACKEND_DIR, ".biofrio.pid")
LOG_PATH = os.path.join(BACKEND_DIR, "servidor.log")

PUERTO_WEB = int(os.getenv("BIOFRIO_PORT", "8000"))
URL_DASHBOARD = f"http://localhost:{PUERTO_WEB}"
URL_ESTADO = f"http://127.0.0.1:{PUERTO_WEB}/api/estado"
URL_WOKWI = os.getenv("WOKWI_PROJECT_URL", "https://wokwi.com/projects/482783232686248961")


def actualizar_zip_wokwi():
    os.makedirs(os.path.dirname(ZIP_PATH), exist_ok=True)
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as zf:
        for fname in sorted(os.listdir(WOKWI_DIR)):
            if fname.endswith(".py") or fname == "diagram.json":
                zf.write(os.path.join(WOKWI_DIR, fname), arcname=fname)


def preparar_base_datos():
    sys.path.insert(0, BACKEND_DIR)
    import base_datos as db
    db.iniciar_bd()


def puerto_en_uso(puerto=PUERTO_WEB):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", puerto)) == 0


def servidor_responde():
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(URL_ESTADO, timeout=1.5) as resp:
            return resp.status == 200
    except Exception:
        return False


def _proceso_existe(pid):
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    # En Linux un proceso zombie ('Z') ya esta terminado
    stat_path = f"/proc/{pid}/stat"
    if os.path.exists(stat_path):
        try:
            with open(stat_path, "r", encoding="utf-8") as f:
                contenido = f.read()
            cierre = contenido.rfind(")")
            if cierre != -1:
                estado = contenido[cierre + 2 : cierre + 3]
                if estado == "Z":
                    return False
        except Exception:
            pass
    return True


def encontrar_pids_biofrio():
    """Detecta cualquier instancia abierta del backend (PID guardado o /proc)."""
    pids = set()
    mi_pid = os.getpid()

    if os.path.exists(PID_PATH):
        try:
            with open(PID_PATH, "r", encoding="utf-8") as f:
                pid = int(f.read().strip())
            if pid > 1 and pid != mi_pid and _proceso_existe(pid):
                pids.add(pid)
        except Exception:
            pass

    if os.path.isdir("/proc"):
        ruta_real_app = os.path.realpath(APP_PY_PATH)
        for entrada in os.listdir("/proc"):
            if not entrada.isdigit():
                continue
            pid = int(entrada)
            if pid == mi_pid:
                continue
            try:
                with open(f"/proc/{pid}/cmdline", "rb") as f:
                    crudo = f.read().decode("utf-8", errors="ignore")
                partes = [p for p in crudo.split("\x00") if p]
                if not partes:
                    continue
                coincide = False
                for p in partes:
                    if p == APP_PY_PATH or p.endswith("/backend/app.py") or p == "backend/app.py":
                        coincide = True
                        break
                    if os.path.exists(p) and os.path.realpath(p) == ruta_real_app:
                        coincide = True
                        break
                if coincide:
                    pids.add(pid)
            except Exception:
                continue

    return sorted(pids)


def cerrar_instancias_previas():
    """Cierra todas las ejecuciones previas de BioFrio Guard y libera el puerto."""
    pids = encontrar_pids_biofrio()
    if pids:
        print(f"[INFO] Cerrando {len(pids)} instancia(s) previa(s) de BioFrio Guard: {pids}")
        for pid in pids:
            try:
                os.kill(pid, signal.SIGTERM)
            except OSError:
                pass

        for _ in range(20):
            vivos = [p for p in pids if _proceso_existe(p)]
            if not vivos:
                break
            time.sleep(0.15)

        for pid in pids:
            if _proceso_existe(pid):
                try:
                    os.kill(pid, signal.SIGKILL)
                except OSError:
                    pass

    try:
        if os.path.exists(PID_PATH):
            os.remove(PID_PATH)
    except OSError:
        pass

    # Esperar brevemente hasta que el puerto quede completamente libre
    for _ in range(25):
        if not puerto_en_uso():
            break
        time.sleep(0.15)

    return len(pids)


def iniciar_backend():
    # SIEMPRE cerrar cualquier ejecucion abierta previa antes de abrir una nueva
    cerradas = cerrar_instancias_previas()
    if cerradas:
        print("[OK] Ejecuciones previas cerradas correctamente.")

    log_file = open(LOG_PATH, "a", encoding="utf-8")
    kwargs = {
        "cwd": BASE_DIR,
        "stdout": log_file,
        "stderr": subprocess.STDOUT,
    }
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
    else:
        kwargs["start_new_session"] = True

    proc = subprocess.Popen(
        [sys.executable, APP_PY_PATH],
        **kwargs,
    )
    with open(PID_PATH, "w", encoding="utf-8") as f:
        f.write(str(proc.pid))

    for _ in range(30):
        if servidor_responde():
            print(f"[OK] Nueva instancia iniciada (PID {proc.pid}) en {URL_DASHBOARD}")
            return True
        time.sleep(0.2)

    print("[ADVERTENCIA] El servidor tardo en responder; revisa:", LOG_PATH)
    return False


def abrir_url(url):
    if sys.platform.startswith("linux") and shutil.which("xdg-open"):
        try:
            subprocess.Popen(
                ["xdg-open", url],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            return True
        except Exception:
            pass
    try:
        return webbrowser.open(url, new=2)
    except Exception:
        return False


def main():
    parser = argparse.ArgumentParser(description="Inicia BioFrio Guard cerrando instancias previas")
    parser.add_argument("--sin-navegador", action="store_true", help="No abre pestanas del navegador")
    parser.add_argument("--solo-dashboard", action="store_true", help="Abre solo el dashboard local y no Wokwi")
    parser.add_argument("--solo-detener", action="store_true", help="Solo cierra las instancias abiertas y sale")
    args = parser.parse_args()

    if args.solo_detener:
        cerradas = cerrar_instancias_previas()
        print(f"[OK] Instancias cerradas: {cerradas}")
        sys.exit(0)

    print("=== Iniciando BioFrio Guard (instancia unica) ===")
    preparar_base_datos()
    actualizar_zip_wokwi()
    print("[OK] Base de datos SQLite y paquete ZIP de Wokwi verificados.")

    listo = iniciar_backend()

    if not args.sin_navegador:
        abrir_url(URL_DASHBOARD)
        if not args.solo_dashboard:
            time.sleep(0.6)
            abrir_url(URL_WOKWI)

    print("------------------------------------------------------------")
    print(f"Dashboard interactivo: {URL_DASHBOARD}")
    print(f"Simulador Wokwi:       {URL_WOKWI}")
    print(f"Archivo ZIP Wokwi:     {ZIP_PATH}")
    print(f"Registro de consola:   {LOG_PATH}")
    print("Para detener luego:    ./detener_biofrio.sh")
    print("------------------------------------------------------------")
    sys.exit(0 if listo else 1)


if __name__ == "__main__":
    main()
