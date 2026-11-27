import cv2, numpy as np, glob

CASCADA = "C:/JarvisIA/camara/modelos/haarcascade_frontalface_default.xml"
RUTA = "C:/JarvisIA/camara/rostro"
UMBRAL = 0.5

detector = cv2.CascadeClassifier(CASCADA)

def huella(g):
    c = cv2.resize(g, (64, 64))
    c = cv2.equalizeHist(c).astype(np.float32)
    c = (c - c.mean()) / (c.std() + 1e-6)
    return c.flatten()

refs = []
for archivo in glob.glob(RUTA + "/*.jpg"):
    g = cv2.cvtColor(cv2.imread(archivo), cv2.COLOR_BGR2GRAY)
    for (x, y, w, h) in detector.detectMultiScale(g, 1.2, 5):
        refs.append(huella(g[y:y+h, x:x+w]))
REFS = np.array(refs)

def mirar():
    cam = cv2.VideoCapture(0)
    if not cam.isOpened():
        return "No pude abrir la cámara en este momento."
    ok, frame = False, None
    for _ in range(10):  # descarta cuadros iniciales (la cámara tarda en ajustar luz)
        ok, frame = cam.read()
    cam.release()
    if not ok:
        return "La cámara no entregó imagen."
    g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    caras = detector.detectMultiScale(g, 1.2, 5)
    if len(caras) == 0:
        return "La cámara no detecta a nadie frente a la laptop."
    partes = []
    for (x, y, w, h) in caras:
        v = huella(g[y:y+h, x:x+w])
        s = float(np.max(REFS @ v / (np.linalg.norm(REFS, axis=1) * np.linalg.norm(v) + 1e-6)))
        partes.append("tú" if s > UMBRAL else "una persona desconocida")
    return f"La cámara detecta {len(caras)} rostro(s): " + ", ".join(partes) + "."
