import json, datetime
def registrar(datos):
    with open("C:/JarvisIA/router/peticiones.log", "a", encoding="utf-8") as f:
        f.write(datetime.datetime.now().isoformat() + " " + json.dumps(datos, ensure_ascii=False)[:4000] + "\n")
