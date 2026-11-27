import json, os, re, time
from datetime import datetime, timedelta

PEND = "C:/JarvisIA/pendientes/evento_pendiente.json"
os.makedirs(os.path.dirname(PEND), exist_ok=True)

def manejar(texto, nombres_tools):
    """Devuelve (texto, herramienta, args) o None si no es asunto de eventos."""
    t = texto.strip()
    if os.path.exists(PEND):
        with open(PEND, encoding="utf-8") as f:
            pend = json.load(f)
        os.remove(PEND)
        if t.lower() == "confirmo":
            if time.time() - pend["creado"] > 300:
                return ("La confirmación venció. Vuelve a pedir el evento.", None, None)
            return ("", "gcal-create-event", pend["args"])
        return ("Evento cancelado.", None, None)
    if "gcal-create-event" in nombres_tools and re.search(r"(crea|crear|agenda|agendar|a[ñn]ade|a[ñn]adir).*evento", t, re.I):
        dia = 1 if re.search(r"ma[nñ]ana", t, re.I) else 0
        hora = re.search(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)", t, re.I)
        h = int(hora.group(1)) if hora else 9
        m = int(hora.group(2)) if hora and hora.group(2) else 0
        if hora and hora.group(3).lower() == "pm" and h < 12:
            h += 12
        inicio = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=dia, hours=h, minutes=m)
        fin = inicio + timedelta(hours=1)
        titulo = re.sub(r"(crea|crear|agenda|agendar|a[ñn]ade|a[ñn]adir)\s+(un\s+)?(evento\s+)?(de\s+prueba\s+)?", "", t, flags=re.I)
        titulo = re.sub(r"\s*(ma[nñ]ana|hoy)?\s*(a\s+las\s+)?\d{1,2}(:\d{2})?\s*(am|pm)?\s*$", "", titulo, flags=re.I).strip(" .,") or "Evento"
        args = {"calendarId": "primary", "title": titulo,
                "startTime": inicio.strftime("%Y-%m-%dT%H:%M:%S"), "endTime": fin.strftime("%Y-%m-%dT%H:%M:%S"),
                "timeZone": "America/Mexico_City"}
        with open(PEND, "w", encoding="utf-8") as f:
            json.dump({"args": args, "creado": time.time()}, f, ensure_ascii=False)
        return (f"Voy a crear este evento:\n- Título: {titulo}\n- Inicio: {inicio:%d/%m/%Y %H:%M}\n- Fin: {fin:%d/%m/%Y %H:%M}\n\nResponde exactamente \"confirmo\" para crearlo, o cualquier otra cosa para cancelar.", None, None)
    return None
def respuesta_post_herramienta(mensajes):
    """Si el último mensaje es el resultado de una herramienta de Calendar, devuelve texto de confirmación."""
    if not mensajes:
        return None
    ultimo = mensajes[-1]
    if ultimo.get("role") != "tool":
        return None
    contenido = ultimo.get("content", "")
    if isinstance(contenido, list):
        contenido = " ".join(x.get("text", "") for x in contenido if isinstance(x, dict))
    if "Created event" in contenido or "Event created" in contenido or "creado" in contenido.lower():
        return "Listo, agregué el evento a tu calendario."
    return None
