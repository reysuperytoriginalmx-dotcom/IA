import cv2
import numpy as np
import glob

CASCADA = "C:/JarvisIA/camara/modelos/haarcascade_frontalface_default.xml"
RUTA = "C:/JarvisIA/camara/rostro"
UMBRAL = 0.5

detector = cv2.CascadeClassifier(CASCADA)

def huella(gris_cara):
    cara = cv2.resize(gris_cara, (64, 64))
    cara = cv2.equalizeHist(cara).astype(np.float32)
    cara = (cara - cara.mean()) / (cara.std() + 1e-6)
    return cara.flatten()

referencias = []
for archivo in glob.glob(RUTA + "/*.jpg"):
    img = cv2.imread(archivo)
    gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    caras = detector.detectMultiScale(gris, 1.2, 5)
    for (x, y, w, h) in caras:
        referencias.append(huella(gris[y:y+h, x:x+w]))

if not referencias:
    raise SystemExit("No se encontraron rostros en las fotos de referencia")

referencias = np.array(referencias)
print(f"Referencias cargadas: {len(referencias)}")

def similitud(v):
    a = referencias
    sims = a @ v / (np.linalg.norm(a, axis=1) * np.linalg.norm(v) + 1e-6)
    return float(np.max(sims))

cam = cv2.VideoCapture(0)
print("Q = salir")
while True:
    ok, frame = cam.read()
    if not ok:
        break
    gris = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    for (x, y, w, h) in detector.detectMultiScale(gris, 1.2, 5):
        s = similitud(huella(gris[y:y+h, x:x+w]))
        es_tu = s > UMBRAL
        color = (0, 255, 0) if es_tu else (0, 0, 255)
        texto = f"Tu ({s:.2f})" if es_tu else f"Desconocido ({s:.2f})"
        cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
        cv2.putText(frame, texto, (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
    cv2.imshow("Reconocimiento", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cam.release()
cv2.destroyAllWindows()
