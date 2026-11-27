import os, time, shutil, glob

ORIGEN = os.path.expandvars(r"%USERPROFILE%\Downloads")
DESTINO = "C:/JarvisIA/clases"
os.makedirs(DESTINO, exist_ok=True)

print("Vigilando Descargas por transcripciones nuevas...")
while True:
    for txt in glob.glob(ORIGEN + "/*transcribed*.txt"):
        destino = os.path.join(DESTINO, os.path.basename(txt))
        if os.path.exists(destino):
            continue
        time.sleep(2)  # espera a que termine de escribirse
        shutil.copy2(txt, destino)
        print("Movido:", destino)
    time.sleep(5)
