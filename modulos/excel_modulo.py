import re
import generar

def manejar(texto, llamar_modelo):
    """Devuelve (ruta, error). Pide CSV al modelo y crea la hoja."""
    tema = re.sub(r"(crea|crear|genera|generar|haz|hacer)\s+(un\s+|una\s+)?(excel|xlsx|hoja)\s*(de|sobre)?\s*", "", texto, flags=re.I).strip(" .,") or "datos generales"
    prompt = (f"Crea una tabla en formato CSV sobre: {tema}. "
              "Responde SOLO con CSV: primera línea encabezados separados por coma, luego una fila por línea. "
              "Sin texto extra, sin Markdown, sin comillas, sin bloques de código.")
    csv_txt = llamar_modelo([{"role": "user", "content": prompt}])
    limpio = "\n".join(l.strip() for l in (csv_txt or "").splitlines() if "," in l)
    if not limpio:
        return None, "No pude generar la tabla."
    return generar.crear_excel(limpio, tema[:40] or "Hoja"), None
