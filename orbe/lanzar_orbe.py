# AUTO_VIGILANTE_HOOK
import subprocess as _sp, psutil as _ps
_pyw_v = r"C:\Users\reysu\AppData\Local\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.12_qbz5n2kfra8p0\pythonw.exe"
if not any("vigilante_ia.py" in " ".join(p.info.get("cmdline") or []).lower() for p in _ps.process_iter(["cmdline"])):
    _sp.Popen([_pyw_v, "C:/JarvisIA/vigilante_ia.py"], cwd="C:/JarvisIA", creationflags=0x08000000)

import json, queue, threading, urllib.request, socket
import sounddevice as sd, numpy as np, webview
from vosk import Model, KaldiRecognizer
from piper import PiperVoice
from http.server import HTTPServer, BaseHTTPRequestHandler

ROUTER = "http://127.0.0.1:11434/api/chat"
vosk = Model("C:/JarvisIA/voz/vosk/vosk-model-es-0.42")
voz = PiperVoice.load("C:/JarvisIA/voz/piper/es_MX-claude-high.onnx")
ventana = None
visible = True

def estado(m):
    if ventana: ventana.evaluate_js(f"setModo('{m}')")

def hablar(texto):
    import re
    limpio = re.sub(r"[*_#`>\-]+", " ", texto)
    limpio = re.sub(r"\[(.*?)\]\(.*?\)", r"\1", limpio)
    limpio = re.sub(r"\s+", " ", limpio).strip()
    estado("hablando")
    audio = [c.audio_int16_array for c in voz.synthesize(limpio)]
    datos = np.concatenate(audio)
    silencio = np.zeros(int(voz.config.sample_rate * 0.4), dtype=datos.dtype)
    datos = np.concatenate([datos, silencio])
    sd.play(datos, samplerate=voz.config.sample_rate)
    sd.wait()
    import time; time.sleep(0.2)
    estado("espera")
def conversar():
    estado("escuchando")
    cola = queue.Queue(); rec = KaldiRecognizer(vosk, 16000)
    with sd.RawInputStream(samplerate=16000, blocksize=8000, dtype="int16", channels=1,
                           callback=lambda d,f,t,s: cola.put(bytes(d))):
        while True:
            if rec.AcceptWaveform(cola.get()):
                texto = json.loads(rec.Result()).get("text", "")
                if texto: break
    estado("pensando")
    body = json.dumps({"model": "qwen2.5vl:3b", "stream": False,
                       "messages": [{"role": "user", "content": texto}]}).encode()
    req = urllib.request.Request(ROUTER, data=body, headers={"Content-Type": "application/json"})
    respuesta = json.loads(urllib.request.urlopen(req, timeout=900).read())["message"]["content"]
    hablar(respuesta)

class Api:
    def pulsar(self):
        sd.stop()
        threading.Thread(target=conversar, daemon=True).start()

class Control(BaseHTTPRequestHandler):
    def do_GET(self):
        global visible
        if self.path == "/alternar":
            visible = not visible
            ventana.hide() if not visible else ventana.show()
        self.send_response(200); self.end_headers(); self.wfile.write(b"ok")
    def log_message(self, *a): pass

def servidor():
    HTTPServer(("127.0.0.1", 5151), Control).serve_forever()

threading.Thread(target=servidor, daemon=True).start()
ventana = webview.create_window("JARVIS", "C:/JarvisIA/orbe/orbe.html", js_api=Api(),
                                width=560, height=560, frameless=True, transparent=True, on_top=True)
webview.start()






