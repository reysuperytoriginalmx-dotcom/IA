import json, queue, sounddevice as sd
from vosk import Model, KaldiRecognizer

modelo = Model("C:/JarvisIA/voz/vosk/vosk-model-es-0.42")
reconocedor = KaldiRecognizer(modelo, 16000)
cola = queue.Queue()

def callback(datos, frames, tiempo, estado):
    cola.put(bytes(datos))

print("Habla ahora. Di una frase y haz una pausa. Ctrl+C para salir.")
with sd.RawInputStream(samplerate=16000, blocksize=8000, dtype="int16", channels=1, callback=callback):
    while True:
        if reconocedor.AcceptWaveform(cola.get()):
            texto = json.loads(reconocedor.Result()).get("text", "")
            if texto:
                print("Entendí:", texto)

