import json, os, re, time

CARPETA = "C:/JarvisIA/pendientes"
os.makedirs(CARPETA, exist_ok=True)
PEND = os.path.join(CARPETA, "pendiente.json")

ACCIONES = [
    (r"env[ií]a(r)?\s+(un\s+)?correo", "gmail-send-email", ["to", "subject", "body"],
     "ENVÍA un correo real. No se puede deshacer."),
    (r"responde(r)?\s+(al\s+)?hilo", "gmail-reply-to-thread", ["threadId", "body"],
     "ENVÍA una respuesta real en el hilo. No se puede deshacer."),
    (r"(crea|haz)\s+(un\s+)?borrador", "gmail-create-draft", ["to", "subject", "body"],
     "Crea un borrador (no se envía)."),
    (r"(manda|mueve|env[ií]a)\s+.*papelera|a la papelera", "gmail-move-to-trash", ["threadId"],
     "Mueve el hilo a la papelera."),
    (r"(edita|actualiza|modifica|cambia)\s+(el\s+)?evento", "gcal-update-event", ["eventId", "title", "startTime", "endTime"],
     "Modifica un evento existente en Google Calendar."),
]

CAMPOS = {"para": "to", "asunto": "subject", "cuerpo": "body", "hilo": "threadId",
          "titulo": "title", "título": "title", "id": "eventId", "inicio": "startTime", "fin": "endTime"}

def _campos(texto):
    claves = "|".join(CAMPOS)
    pares = re.findall(rf"({claves})\s*:\s*(.+?)(?=\s+(?:{claves})\s*:|$)", texto, flags=re.I | re.S)
    return {CAMPOS[k.lower()]: v.strip() for k, v in pares}

def manejar(texto, nombres_tools):
    """Devuelve (texto, herramienta, args) o None si el mensaje no es de acción."""
    t = texto.strip()
    habia_pendiente = False
    if os.path.exists(PEND):
        habia_pendiente = True
        with open(PEND, encoding="utf-8") as f:
            pend = json.load(f)
        os.remove(PEND)
        if t.lower() == "confirmo":
            if time.time() - pend["creado"] > 300:
                return ("La confirmación venció. Vuelve a pedir la acción.", None, None)
            if pend["tool"] not in nombres_tools:
                return ("Esa herramienta no está activa en AnythingLLM.", None, None)
            return ("", pend["tool"], pend["args"])
    for patron, tool, pide, riesgo in ACCIONES:
        if tool in nombres_tools and re.search(patron, t, re.I):
            campos = _campos(t)
            faltan = [c for c in pide if not campos.get(c)]
            if faltan:
                return (f"Me faltan datos: {', '.join(faltan)}. Usa el formato: para: ... asunto: ... cuerpo: ... "
                        f"(o hilo: ... para hilos, id: ... para eventos).", None, None)
            with open(PEND, "w", encoding="utf-8") as f:
                json.dump({"tool": tool, "args": campos, "creado": time.time()}, f, ensure_ascii=False)
            detalle = "\n".join(f"- {k}: {v}" for k, v in campos.items())
            return (f"{riesgo}\n{detalle}\n\nResponde exactamente \"confirmo\" para ejecutar, "
                    f"o cualquier otra cosa para cancelar.", None, None)
    if habia_pendiente:
        return ("Acción cancelada.", None, None)
    return None
