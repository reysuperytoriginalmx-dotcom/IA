import re
import generar

def detecta(texto):
    t = texto.lower()
    return bool(re.search(r"\b(crea|crear|genera|generar|haz|hacer)\b", t)) and bool(re.search(r"\b(word|docx)\b", t))

def manejar(texto, llamar_modelo):
    """Devuelve (ruta, error). ruta es la ruta del .docx o None."""
    tema = re.sub(r"(crea|crear|genera|generar|haz|hacer)\s+(un\s+|una\s+)?(word|docx|documento)\s*(sobre|de|acerca de)?\s*", "", texto, flags=re.I).strip(" .,") or "tema general"
    prompt = (f"Escribe un documento completo en español sobre: {tema}. "
              "Formato Markdown: un título con #, subtítulos con ## y párrafos explicativos. "
              "Contenido real y específico del tema. No saludes ni hagas preguntas.")
    contenido = llamar_modelo([{"role": "user", "content": prompt}])
    if not contenido or not contenido.strip():
        return None, "No pude generar el documento."
    return generar.crear_word(contenido, tema[:60]), None
