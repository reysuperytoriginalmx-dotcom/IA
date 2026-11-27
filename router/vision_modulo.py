import requests

OLLAMA = "http://127.0.0.1:11434/api/chat"
MODELO = "qwen2.5vl:3b"

def extraer_imagenes(mensajes):
    """Devuelve la lista de imágenes en base64 que vienen en los mensajes."""
    imgs = []
    for m in mensajes:
        for it in (m.get("images") or []):
            if isinstance(it, str) and len(it) > 100:
                imgs.append(it.split(",", 1)[-1])
        if isinstance(m.get("content"), list):
            for it in m["content"]:
                if isinstance(it, dict) and it.get("type") == "image_url":
                    url = it.get("image_url", {}).get("url", "")
                    if "," in url:
                        imgs.append(url.split(",", 1)[1])
    return imgs

def describir(pregunta, imagenes):
    """Manda la imagen al modelo de visión y devuelve la respuesta en texto."""
    msg = {"role": "user", "content": pregunta or "Describe la imagen en español.", "images": imagenes}
    r = requests.post(OLLAMA, json={"model": MODELO, "messages": [msg], "stream": False}, timeout=900)
    return r.json().get("message", {}).get("content", "") or "No pude leer la imagen."
