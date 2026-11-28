import re
import generar

def manejar(texto, llamar_modelo):
    """Devuelve (ruta, error). Crea un .pptx con diapositivas del tema."""
    tema = re.sub(r"(crea|crear|genera|generar|haz|hacer)\s+(una?\s+)?(presentaci[oó]n|powerpoint|pptx|diapositivas)\s*(sobre|de|acerca de)?\s*", "", texto, flags=re.I).strip(" .,") or "tema general"
    prompt = (f"Escribe 5 diapositivas sobre: {tema}. "
              "Formato obligatorio: cada diapositiva empieza con una línea '## Título' y luego líneas que empiezan con '- ' con datos reales del tema. "
              "No saludes ni hagas preguntas.")
    texto_modelo = llamar_modelo([{"role": "user", "content": prompt}])
    diap = []
    for bloque in re.split(r"^##\s*", texto_modelo or "", flags=re.M)[1:]:
        lineas = [l.strip() for l in bloque.strip().splitlines() if l.strip()]
        if lineas:
            diap.append((lineas[0], [l[2:].strip() for l in lineas[1:] if l.startswith("- ")]))
    if not diap:
        return None, "No pude generar diapositivas validas."
    return generar.crear_powerpoint(diap, tema[:60]), None
