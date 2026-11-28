import re, requests
from ddgs import DDGS

OLLAMA = "http://127.0.0.1:11434/api/chat"
MODELO = "qwen2.5vl:3b"
UA = {"User-Agent": "Mozilla/5.0"}

def limpiar_consulta(texto):
    c = re.sub(r"^(busca|buscar)?\s*(en internet|en la web)?\s*(qu[eé]|cu[aá]l|cu[aá]les)?\s*(es|son)?\s*", "", texto, flags=re.I).strip(" ?.")
    return c or texto

def buscar(consulta):
    for q in (consulta, re.sub(r"^(el|la|los|las|un|una)\s+", "", consulta, flags=re.I)):
        try:
            res = list(DDGS().text(q, max_results=3))
            if res:
                return res
        except Exception:
            pass
    return []

def leer_pagina(url, limite=2500):
    try:
        html = requests.get(url, headers=UA, timeout=15).text
        html = re.sub(r"(?is)<(script|style|nav|footer|header).*?>.*?</\1>", " ", html)
        texto = re.sub(r"<[^>]+>", " ", html)
        texto = re.sub(r"\s+", " ", texto).strip()
        return texto[:limite]
    except Exception:
        return ""

def manejar(texto, llamar_modelo=None):
    """Devuelve (respuesta, error). Lee el contenido real de cada página."""
    consulta = limpiar_consulta(texto)
    res = buscar(consulta)
    if not res:
        return None, "No encontré resultados en internet para: " + consulta
    bloques = []
    for i, x in enumerate(res):
        cuerpo = leer_pagina(x.get("href", ""))
        if cuerpo:
            bloques.append(f"[{i+1}] {x.get('title','')} ({x.get('href','')})\n{cuerpo}")
    if not bloques:
        return None, "Encontré enlaces pero no pude leer su contenido."
    msgs = [
        {"role": "system", "content": "Resumes textos de internet en español. Usas SOLO el texto dado; si algo no está, lo dices."},
        {"role": "user", "content": f"Tema: {consulta}\n\nTextos:\n" + "\n\n".join(bloques) +
         "\n\nExplica el tema en 2 a 4 párrafos: definición, cómo se calcula y un ejemplo si aparece. No saludes ni hables de la persona. Cita las fuentes por número."}
    ]
    r = requests.post(OLLAMA, json={"model": MODELO, "messages": msgs, "stream": False,
                                    "options": {"num_predict": 500, "temperature": 0.3}}, timeout=900)
    respuesta = r.json().get("message", {}).get("content", "")
    if not respuesta.strip():
        return None, "No pude resumir los resultados."
    return respuesta, None
