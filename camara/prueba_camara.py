import cv2

cam = cv2.VideoCapture(0)
if not cam.isOpened():
    print("No se pudo abrir la cámara")
else:
    ok, frame = cam.read()
    if ok:
        cv2.imwrite("C:/JarvisIA/camara/prueba.jpg", frame)
        print("Foto guardada en C:\\JarvisIA\\camara\\prueba.jpg")
    else:
        print("La cámara abrió pero no entregó imagen")
cam.release()
