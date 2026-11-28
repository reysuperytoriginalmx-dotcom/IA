from flask import Flask, request, jsonify, Response, send_from_directory
import requests, time, json, sys, re, os
sys.path.insert(0, "C:/JarvisIA/router")
import generar
import confirmar
import eventos_seguro
import vision

OLLAMA = "http://127.0.0.1:11434/api/chat"
MODELO = "qwen2.5vl:3b"
CARPETA_DOCS = "C:/JarvisIA/documentos"
CARPETA_CLASES = "C:/JarvisIA/clases"
TIMEOUT = 900

app = Flask(__name__)

IDENTIDAD = "Te llamas JARVIS (SuperAssistant), creado por Ángel Arturo Trigo Sánchez (ReySuperYT). No eres un producto de ninguna empresa externa; funcionas de forma local en su equipo. Si preguntan quién te creó, responde eso. Tono cercano, directo, con humor sutil, en español. Respuestas claras y breves salvo que se pida detalle. Si no sabes algo, lo dices; nunca inventas datos."

PALABRAS_PERFIL = r"dolor|pecho|coraz|respira|fatiga|palpit|s[ií]ntoma|m[eé]dic|doctor|imss|escuela|sal[oó]n|pupitre|estr[eé]s|ansiedad|triste|desesper|no quiero vivir|hacerme da|justificaci[oó]n|carta"

def cargar_perfil(texto):
    if re.search(PALABRAS_PERFIL, texto.lower()):
        try:
            with open("C:/JarvisIA/perfil/perfil_angel.txt", encoding="utf-8") as f:
                return "\n\nContexto personal de Ángel (úsalo solo si viene al caso):\n" + f.read()
        except OSError:
            return ""
    return ""

def ollama(mensajes, sistema=None):
    ultimo = texto_de(mensajes[-1].get("content", "")) if mensajes else ""
    sistema = IDENTIDAD + cargar_perfil(ultimo)
    msgs = ([{"role": "system", "content": sistema}] if sistema else []) + mensajes
    r = requests.post(OLLAMA, json={"model": MODELO, "messages": msgs, "stream": False}, timeout=TIMEOUT)
    return r.json().get("message", {}).get("content", "") or ""

def texto_de(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(x.get("text", "") for x in content if isinstance(x, dict))
    return ""

def imagenes_de(mensajes):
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

def responder(texto, stream=False, tool_calls=None, modelo=None):
    modelo = modelo or MODELO
    texto = re.sub(r"(?m)^.*Si es de (Gmail|Calendar).*$\n?", "", texto or "")
    msg = {"role": "assistant", "content": texto or ""}
    if tool_calls:
        msg["tool_calls"] = tool_calls
    fin = "tool_calls" if tool_calls else "stop"
    if stream:
        def gen():
            base = {"id": "chatcmpl-router", "object": "chat.completion.chunk", "created": int(time.time()), "model": modelo}
            yield "data: " + json.dumps({**base, "choices": [{"index": 0, "delta": msg, "finish_reason": None}]}, ensure_ascii=False) + "\n\n"
            yield "data: " + json.dumps({**base, "choices": [{"index": 0, "delta": {}, "finish_reason": fin}]}, ensure_ascii=False) + "\n\n"
            yield "data: [DONE]\n\n"
        return Response(gen(), mimetype="text/event-stream")
    return jsonify({"id": "chatcmpl-router", "object": "chat.completion", "created": int(time.time()), "model": modelo,
                    "choices": [{"index": 0, "message": msg, "finish_reason": fin}],
                    "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}})

def enlace(ruta):
    n = os.path.basename(ruta)
    return f"[Descargar {n}](http://127.0.0.1:5050/descargas/{n})"

def grafico(titulo, datos, tipo="bar"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    nombres = [str(d.get("name", "")) for d in datos]
    valores = [float(d.get("value", 0)) for d in datos]
    fig, ax = plt.subplots(figsize=(8, 5))
    if tipo == "line":
        ax.plot(nombres, valores, marker="o")
    else:
        ax.bar(nombres, valores)
    ax.set_title(titulo)
    nombre = re.sub(r"[^\w\-]+", "_", titulo)[:40] + "_" + time.strftime("%Y%m%d_%H%M%S") + ".png"
    ruta = os.path.join(CARPETA_DOCS, nombre)
    fig.savefig(ruta, dpi=120, bbox_inches="tight")
    plt.close(fig)
    return ruta

def buscar_web(consulta):
    from ddgs import DDGS
    consulta = re.sub(r'^(busca|buscar)?\s*(en internet|en la web)?\s*(qu[e?]|cu[a?]l|cu[a?]les)?\s*(es|son|una|un|el|la)?\s*', '', consulta, flags=re.I).strip(' ?.') or consulta
    try:
        res = list(DDGS().text(consulta, max_results=4))
    except Exception:
        res = []
    if not res:
        return 'No encontr? resultados en internet para: ' + consulta
    contexto = "\n\n".join(f"- {x.get('title','')}: {x.get('body','')} ({x.get('href','')})" for x in res)
    return ollama([{"role": "user", "content": f"Pregunta: {consulta}\n\nResultados:\n{contexto}"}],
                  "Responde en español usando SOLO estos resultados. Cita las fuentes con su enlace.")

@app.route("/descargas/<path:nombre>", methods=["GET"])
def descargar(nombre):
    return send_from_directory(CARPETA_DOCS, nombre, as_attachment=True)

@app.route("/api/models", methods=["GET"])
@app.route("/v1/models", methods=["GET"])
def modelos():
    return jsonify({"object": "list", "data": [
        {"id": "jarvis", "object": "model", "owned_by": "router"},
        {"id": MODELO, "object": "model", "owned_by": "ollama"}]})

@app.route("/api/chat", methods=["POST"])
@app.route("/api/chat/completions", methods=["POST"])
@app.route("/v1/chat/completions", methods=["POST"])
def chat():
    datos = request.get_json(force=True)
    open("C:/JarvisIA/router/PETICION_DEBUG.json","w",encoding="utf-8").write(json.dumps(datos,ensure_ascii=False,indent=1))
    stream = datos.get("stream", False)
    if datos.get("messages") and datos["messages"][-1].get("role") == "tool":
        _cont = str(datos["messages"][-1].get("content", ""))
        if "Event created" in _cont or "Created event" in _cont:
            return responder("Listo, agregué el evento a tu calendario.", stream)

    mensajes_in = datos.get("messages", [])
    tools = datos.get("tools") or []
    nombres_tools = {x.get("function", {}).get("name") for x in tools}
    ultimo = texto_de(mensajes_in[-1].get("content", "")) if mensajes_in else ""
    t = ultimo.lower()

    # 1) Resultado de herramienta: el router lo resume en texto
    if mensajes_in and mensajes_in[-1].get("role") == "tool":
        resultado = texto_de(mensajes_in[-1].get("content", ""))
        final = ollama([{"role": "user", "content": "Pregunta del usuario: " + ultimo + "\n\nResultado de la herramienta:\n" + resultado[:6000] + "\n\nSi es de Gmail, lista los correos con asunto, remitente y fecha. Si es de Calendar, lista los eventos con título, fecha y hora. Si la lista está vacía, dilo sin inventar."}],
                       "Responde en español, en lista corta: asunto, remitente y fecha de cada correo. Si no hay datos, dilo.")
        return responder(final or resultado[:2000], stream)

    # Cámara: "qué ves", "quién está", "cámara"
    if re.search(r"c[aá]mara|qui[eé]n est[aá]|qu[eé] ves|frente a la laptop", t):
        return responder(vision.mirar(), stream)
    # 2) Visión
    import vision_modulo
    imgs = vision_modulo.extraer_imagenes(mensajes_in)
    if imgs:
        pregunta = ultimo.split("Query:")[-1].strip() or "Describe la imagen en español."
        return responder(vision_modulo.describir(pregunta, imgs), stream)

    _post_directo = eventos_seguro.respuesta_post_herramienta(mensajes_in)
    if _post_directo:
        return responder(_post_directo, stream)
    _post = eventos_seguro.respuesta_post_herramienta(mensajes_in)
    if _post:
        return responder(_post, stream)

    # 3e) Eventos con confirmaci?n (eventos_seguro.py)
    _ev = eventos_seguro.manejar(ultimo, nombres_tools)
    if _ev is not None:
        _txt, _tool, _args = _ev
        if _tool:
            return responder('', stream, tool_calls=[{'id': 'call_ev_' + str(int(time.time())), 'type': 'function', 'function': {'name': _tool, 'arguments': json.dumps(_args, ensure_ascii=False)}}])
        return responder(_txt, stream)

    # 3z) Acciones con confirmación "confirmo" (confirmar.py)
    _acc = confirmar.manejar(ultimo, nombres_tools)
    if _acc is not None:
        _txt, _tool, _args = _acc
        if _tool:
            return responder("", stream, tool_calls=[{"id": f"call_acc_{int(time.time())}", "type": "function",
                             "function": {"name": _tool, "arguments": json.dumps(_args, ensure_ascii=False)}}])
        return responder(_txt, stream)

    # 3a) Gmail
    if "gmail-search" in nombres_tools and re.search(r"correo|email|gmail|bandeja|notificaci", t):
        query = "is:unread" if re.search(r"no le[ií]d|notificaci", t) else "is:inbox"
        llamada = [{"id": f"call_gmail_{int(time.time())}", "type": "function",
                    "function": {"name": "gmail-search", "arguments": json.dumps({"query": query, "limit": 5})}}]
        return responder("", stream, tool_calls=llamada)

    # 3d) Crear evento (pide confirmación)
    from datetime import datetime, timedelta
    pend_dir = "C:/JarvisIA/pendientes"
    os.makedirs(pend_dir, exist_ok=True)
    pend_file = os.path.join(pend_dir, "pendiente_gcal.json")
    if "gcal-create-event" in nombres_tools and re.search(r"(crea|crear|agenda|agendar|a[ñn]ade|a[ñn]adir).*evento", t):
        dia_offset = 1 if re.search(r"ma[nñ]ana", t) else 0
        hora = re.search(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)", t)
        h = int(hora.group(1)) if hora else 9
        m = int(hora.group(2)) if hora and hora.group(2) else 0
        if hora and hora.group(3) == "pm" and h < 12:
            h += 12
        inicio = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=dia_offset, hours=h, minutes=m)
        fin = inicio + timedelta(hours=1)
        titulo = re.sub(r"(crea|crear|agenda|agendar|a[ñn]ade|a[ñn]adir)\s+(un\s+)?(evento\s+)?(de\s+prueba\s+)?", "", ultimo, flags=re.I)
        titulo = re.sub(r"\s*(ma[nñ]ana|hoy)?\s*(a\s+las\s+)?\d{1,2}(:\d{2})?\s*(am|pm)?\s*$", "", titulo, flags=re.I).strip(" .,") or "Evento"
        args = {"calendarId": "primary", "title": titulo,
                "startTime": inicio.strftime("%Y-%m-%dT%H:%M:%S"), "endTime": fin.strftime("%Y-%m-%dT%H:%M:%S"),
                "timeZone": "America/Mexico_City"}
        with open(pend_file, "w", encoding="utf-8") as pf:
            json.dump({"tool": "gcal-create-event", "args": args, "creado": time.time()}, pf, ensure_ascii=False)
        return responder(f"Voy a crear este evento:\n- Título: {titulo}\n- Inicio: {inicio:%d/%m/%Y %H:%M}\n- Fin: {fin:%d/%m/%Y %H:%M}\n\nResponde exactamente \"confirmo\" para crearlo, o cualquier otra cosa para cancelar.", stream)

    # 3c) Lectura de Calendar
    if "gcal-get-events" in nombres_tools and re.search(r"evento|calendario|agenda|reuni|cita|semana|hoy|ma[nñ]ana|tengo", t):
        from datetime import datetime, timedelta
        base = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        if re.search(r"ma[nñ]ana", t):
            inicio, fin = base + timedelta(days=1), base + timedelta(days=2)
        elif "semana" in t:
            inicio, fin = base, base + timedelta(days=7)
        else:
            inicio, fin = base, base + timedelta(days=1)
        args = {"calendarId": "primary", "startDate": inicio.strftime("%Y-%m-%dT%H:%M:%S"),
                "endDate": fin.strftime("%Y-%m-%dT%H:%M:%S"), "maxResults": 10}
        llamada = [{"id": f"call_cal_{int(time.time())}", "type": "function",
                    "function": {"name": "gcal-get-events", "arguments": json.dumps(args)}}]
        return responder("", stream, tool_calls=llamada)

    # 4) Gráficos por palabra clave
    if re.search(r"(crea|crear|genera|generar|haz|hacer).*(gr[aá]fic|chart)", t):
        pares = re.findall(r"([a-zA-ZáéíóúñÁÉÍÓÚÑ]+)\s+(\d+(?:\.\d+)?)", ultimo)
        datos_g = [{"name": p[0].capitalize(), "value": float(p[1])} for p in pares] or \
                  [{"name": "Dato 1", "value": 10}, {"name": "Dato 2", "value": 20}]
        ruta = grafico("Gráfico generado", datos_g, "line" if "linea" in t or "línea" in t else "bar")
        return responder(f"Listo, creé el gráfico:\n{enlace(ruta)}", stream)

    # 5) Lista de clases
    if re.search(r"\b(lista|listar|archivos|carpeta)\b.*\b(clases|jarvisia)\b", t) and os.path.exists(CARPETA_CLASES):
        items = sorted(os.listdir(CARPETA_CLASES))
        return responder("Archivos en C:\\JarvisIA\\clases:\n" + ("\n".join(f"- {n}" for n in items) or "La carpeta está vacía."), stream)

    # 6) Búsqueda web
    if re.search(r"busca en internet|busca en la web|buscar en internet", t):
        return responder(buscar_web(ultimo), stream)

    # 7) Documentos Word / Excel / PowerPoint por palabra clave
    if re.search(r"\b(crea|crear|genera|generar|haz|hacer)\b", t):
        if re.search(r"\b(word|docx)\b", t):
            contenido = ollama([{"role": "user", "content": ultimo}], "Responde SOLO con Markdown: título con #, subtítulos con ##, párrafos y listas.")
            if not contenido.strip():
                return responder("No pude generar el documento: el modelo no devolvió contenido.", stream)
            ruta = generar.crear_word(contenido, "Documento")
            return responder(f"Listo, creé el archivo:\n{enlace(ruta)}", stream)
        if re.search(r"\b(excel|xlsx)\b", t):
            contenido = ollama([{"role": "user", "content": ultimo}], "Responde SOLO con CSV: encabezados y filas, sin texto extra.")
            ruta = generar.crear_excel(contenido, "Hoja")
            return responder(f"Listo, creé la hoja:\n{enlace(ruta)}", stream)

    # 7b) PowerPoint (pptx_seguro.py)
    if re.search(r'(crea|crear|genera|generar|haz|hacer)', t) and re.search(r'powerpoint|pptx|presentaci', t):
        import pptx_seguro
        ruta = pptx_seguro.generar_presentacion(ultimo, ollama)
        if ruta is None:
            return responder('No pude generar diapositivas validas.', stream)
        return responder('Listo, cree la presentacion:\n' + enlace(ruta), stream)

    # 8) Chat normal
    mensajes = [{"role": m.get("role", "user"), "content": texto_de(m.get("content", ""))} for m in mensajes_in]
    return responder(ollama(mensajes), stream)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050, threaded=True)
















