import cv2

RUTA = "C:/JarvisIA/camara/rostro"
META = 20
detector = cv2.CascadeClassifier("C:/JarvisIA/camara/modelos/haarcascade_frontalface_default.xml")
cam = cv2.VideoCapture(0)
n = 0

print("Mira a la cámara. ESPACIO = guardar foto (20 veces), Q = salir")
while n < META:
    ok, frame = cam.read()
    if not ok:
        print("No se pudo leer la cámara")
        break
    gris = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    caras = detector.detectMultiScale(gris, 1.2, 5)
    for (x, y, w, h) in caras:
        cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
    cv2.putText(frame, f"Fotos: {n}/{META}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
    cv2.imshow("Registro de rostro", frame)
    tecla = cv2.waitKey(1) & 0xFF
    if tecla == ord(" ") and len(caras) > 0:
        n += 1
        cv2.imwrite(f"{RUTA}/foto_{n:02d}.jpg", frame)
        print(f"Guardada {n}/{META}")
    elif tecla == ord("q"):
        break

cam.release()
cv2.destroyAllWindows()
print("Registro terminado")

