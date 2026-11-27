import socket as _sock_lock
_lock_s = _sock_lock.socket(_sock_lock.AF_INET, _sock_lock.SOCK_STREAM)
try:
    _lock_s.bind(("127.0.0.1", 50599))
except OSError:
    raise SystemExit(0)

import subprocess, time, os, shutil, glob, socket, threading
import psutil
from PIL import Image, ImageDraw
import pystray

ORIGEN = os.path.expandvars(r"%USERPROFILE%\Downloads")
DESTINO = "C:/JarvisIA/clases"
OLLAMA = os.path.expandvars(r"%LOCALAPPDATA%\Programs\Ollama\ollama.exe")
LEMONADE = os.path.expandvars(r"%LOCALAPPDATA%\lemonade_server\bin\LemonadeServer.exe")
PYTHONW = r"C:\Users\reysu\AppData\Local\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.12_qbz5n2kfra8p0\pythonw.exe"
ROUTER = "C:/JarvisIA/router/router.py"
ORBE = "C:/JarvisIA/orbe/lanzar_orbe.py"
NO_WINDOW = 0x08000000
os.makedirs(DESTINO, exist_ok=True)

pausado = False
cooldown_hasta = 0.0

def crear_icono(activo_flag):
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    color = (0, 170, 255, 255) if activo_flag else (120, 120, 120, 255)
    d.ellipse((6, 6, 58, 58), fill=color, outline=(255, 255, 255, 220), width=3)
    d.ellipse((20, 20, 44, 44), fill=(255, 255, 255, 230))
    return img

def activo(texto):
    t = texto.lower()
    for p in psutil.process_iter(["name", "cmdline"]):
        try:
            nombre = (p.info["name"] or "").lower()
            cmd = " ".join(p.info["cmdline"] or []).lower()
            if t in nombre or t in cmd:
                return True
        except Exception:
            pass
    return False

def cerrar_por_texto(texto):
    t = texto.lower()
    for p in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            if p.info["pid"] == os.getpid():
                continue
            nombre = (p.info["name"] or "").lower()
            cmd = " ".join(p.info["cmdline"] or []).lower()
            if t in nombre or t in cmd:
                p.kill()
        except Exception:
            pass

def puerto_ok(puerto):
    with socket.socket() as s:
        s.settimeout(1)
        return s.connect_ex(("127.0.0.1", puerto)) == 0

def apagar_motores():
    cerrar_por_texto("ollama.exe")
    cerrar_por_texto("ollama app.exe")
    cerrar_por_texto("LemonadeServer.exe")
    cerrar_por_texto("sd-server.exe")

def ejecutar_cierre_total():
    apagar_motores()
    cerrar_por_texto("lanzar_orbe.py")
    cerrar_por_texto("router.py")
    cerrar_por_texto("anythingllm")

def cerrar_todo_ahora(icon, item):
    global cooldown_hasta
    cooldown_hasta = time.time() + 60.0
    icon.visible = False
    threading.Thread(target=ejecutar_cierre_total, daemon=True).start()

def toggle_pausa(icon, item):
    global pausado
    pausado = not pausado
    icon.icon = crear_icono(not pausado)
    if pausado:
        threading.Thread(target=apagar_motores, daemon=True).start()

def toggle_orbe(icon, item):
    if activo("lanzar_orbe.py"):
        threading.Thread(target=cerrar_por_texto, args=("lanzar_orbe.py",), daemon=True).start()
    else:
        subprocess.Popen([PYTHONW, ORBE], cwd="C:/JarvisIA/orbe", creationflags=NO_WINDOW)

def bucle_vigilante(icon):
    while True:
        try:
            ahora = time.time()
            if ahora < cooldown_hasta:
                if icon.visible:
                    icon.visible = False
                ejecutar_cierre_total()
                time.sleep(2)
                continue

            anything_on = activo("anythingllm")
            orbe_on = activo("lanzar_orbe.py")
            en_uso = anything_on or orbe_on

            debe_verse = en_uso or pausado
            if icon.visible != debe_verse:
                icon.visible = debe_verse

            if not pausado:
                if en_uso:
                    if not puerto_ok(5050):
                        subprocess.Popen([PYTHONW, ROUTER], cwd="C:/JarvisIA/router", creationflags=NO_WINDOW)
                    if not puerto_ok(11434) and not activo("ollama.exe") and os.path.exists(OLLAMA):
                        subprocess.Popen([OLLAMA, "serve"], creationflags=NO_WINDOW)
                    if anything_on:
                        if not puerto_ok(13305) and not activo("lemonadeserver.exe") and os.path.exists(LEMONADE):
                            subprocess.Popen([LEMONADE], creationflags=NO_WINDOW)
                    else:
                        if activo("lemonadeserver.exe") or activo("sd-server.exe"):
                            cerrar_por_texto("LemonadeServer.exe")
                            cerrar_por_texto("sd-server.exe")
                else:
                    if activo("ollama.exe") or activo("ollama app.exe") or activo("lemonadeserver.exe") or activo("router.py"):
                        apagar_motores()
                        cerrar_por_texto("router.py")

            for txt in glob.glob(ORIGEN + "/*transcribed*.txt"):
                destino = os.path.join(DESTINO, os.path.basename(txt))
                if not os.path.exists(destino):
                    time.sleep(2)
                    shutil.copy2(txt, destino)
        except Exception:
            pass
        time.sleep(2)

def al_iniciar(icon):
    icon.visible = False
    threading.Thread(target=bucle_vigilante, args=(icon,), daemon=True).start()

menu = pystray.Menu(
    pystray.MenuItem(lambda item: "Estado: PAUSADO (Clic para activar)" if pausado else "Estado: ACTIVO (Clic para pausar)", toggle_pausa),
    pystray.MenuItem(lambda item: "Cerrar Orbe" if activo("lanzar_orbe.py") else "Abrir Orbe", toggle_orbe),
    pystray.Menu.SEPARATOR,
    pystray.MenuItem("Cerrar todo (espera 1 min)", cerrar_todo_ahora)
)

icono = pystray.Icon("JarvisIA", crear_icono(True), "Jarvis IA - Control Total", menu)
icono.run(setup=al_iniciar)
