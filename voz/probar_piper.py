import sounddevice as sd
import numpy as np
from piper import PiperVoice

voz = PiperVoice.load("C:/JarvisIA/voz/piper/es_MX-claude-high.onnx")
audio = []
for chunk in voz.synthesize("Hola, soy Jarvis. Sistema de voz local listo."):
    audio.append(chunk.audio_int16_array)
data = np.concatenate(audio)
sd.play(data, samplerate=voz.config.sample_rate)
sd.wait()
print("Listo")


