import re, json
import generar

def generar_presentacion(pregunta, llamar_modelo):
    tema = re.sub(r"(crea|crear|genera|generar|haz|hacer)\s+(una?\s+)?(presentaci[oó]n|powerpoint|pptx|diapositivas)\s*(sobre|de|acerca de)?\s*", "", pregunta, flags=re.I).strip(" .,")
    if not tema:
        tema = "tema general"
    prompt = (
        f"Escribe una presentación de 5 diapositivas sobre: {tema}.\n"
        "Formato obligatorio: cada diapositiva empieza con una línea que inicia con '## ' "
        "seguida del título, y luego líneas que empiezan con '- ' con datos reales del tema.\n"
        "No saludes ni te presentes. Solo el contenido."
    )
    texto = llamar_modelo([{"role": "user", "content": prompt}],
                          "Eres un generador de diapositivas en español. Solo entregas el contenido pedido.")
    diap = []
    for bloque in re.split(r"^##\s*", texto, flags=re.M)[1:]:
        lineas = [l.strip() for l in bloque.strip().splitlines() if l.strip()]
        if lineas:
            diap.append((lineas[0], [l[2:].strip() for l in lineas[1:] if l.startswith("- ")]))
    if not diap:
        return None
    return generar.crear_powerpoint(diap, tema[:60])
