from flask import Flask, request, jsonify, Response, send_from_directory
import requests, time, json, sys, re, os
sys.path.insert(0, "C:/JarvisIA/router")
sys.path.insert(0, "C:/JarvisIA/modulos")
import generar
import confirmar
import eventos_seguro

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

def texto_de(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(x.get("text", "") for x in content if isinstance(x, dict))
    return ""

def ollama(mensajes):
    ultimo = texto_de(mensajes[-1].get("content", "")) if mensajes else ""
    sistema = IDENTIDAD + cargar_perfil(ultimo)
    msgs = [{"role": "system", "content": sistema}] + mensajes
    r = requests.post(OLLAMA, json={"model": MODELO, "messages": msgs, "stream": False, "options": {"num_predict": 400, "repeat_penalty": 1.3, "temperature": 0.7}}, timeout=TIMEOUT)
    return r.json().get("message", {}).get("content", "") or ""

def responder(texto, stream=False, tool_calls=None):
    texto = re.sub(r"(?m)^.*Si es de (Gmail|Calendar).*$\n?", "", texto or "")
    msg = {"role": "assistant", "content": texto}
    if tool_calls:
        msg["tool_calls"] = tool_calls
    fin = "tool_calls" if tool_calls else "stop"
    if stream:
        def gen():
            base = {"id": "chatcmpl-router", "object": "chat.completion.chunk", "created": int(time.time()), "model": MODELO}
            yield "data: " + json.dumps({**base, "choices": [{"index": 0, "delta": msg, "finish_reason": None}]}, ensure_ascii=False) + "\n\n"
            yield "data: " + json.dumps({**base, "choices": [{"index": 0, "delta": {}, "finish_reason": fin}]}, ensure_ascii=False) + "\n\n"
            yield "data: [DONE]\n\n"
        return Response(gen(), mimetype="text/event-stream")
    return jsonify({"id": "chatcmpl-router", "object": "chat.completion", "created": int(time.time()), "model": MODELO,
                    "choices": [{"index": 0, "message": msg, "finish_reason": fin}],
                    "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}})

def enlace(ruta):
    n = os.path.basename(ruta)
    return f"[Descargar {n}](http://127.0.0.1:5050/descargas/{n})"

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
    stream = datos.get("stream", False)
    mensajes_in = datos.get("messages", [])
    tools = datos.get("tools") or []
    nombres_tools = {x.get("function", {}).get("name") for x in tools}
    ultimo = texto_de(mensajes_in[-1].get("content", "")) if mensajes_in else ""
    t = ultimo.lower()

    # 1) Resultado de herramienta
    if mensajes_in and mensajes_in[-1].get("role") == "tool":
        _cont = texto_de(mensajes_in[-1].get("content", ""))
        if "Event created" in _cont or "Created event" in _cont:
            return responder("Listo, agregué el evento a tu calendario.", stream)
        final = ollama([{"role": "user", "content": "Pregunta del usuario: " + ultimo + "\n\nResultado de la herramienta:\n" + _cont[:6000] + "\n\nSi es de Gmail, lista los correos con asunto, remitente y fecha. Si es de Calendar, lista los eventos con título, fecha y hora. Si la lista está vacía, dilo sin inventar."}])
        return responder(final or _cont[:2000], stream)

    # 2) Cámara
    if re.search(r"c[aá]mara|qui[eé]n est[aá]|qu[eé] ves|frente a la laptop", t):
        import vision
        return responder(vision.mirar(), stream)

    # 3) Visión: imágenes adjuntas
    import vision_modulo
    imgs = vision_modulo.extraer_imagenes(mensajes_in)
    if imgs:
        pregunta = ultimo.split("Query:")[-1].strip()
        return responder(vision_modulo.describir(pregunta, imgs), stream)

    # 4) Eventos (crear, confirmar)
    _ev = eventos_seguro.manejar(ultimo, nombres_tools)
    if _ev is not None:
        _txt, _tool, _args = _ev
        if _tool:
            return responder("", stream, tool_calls=[{"id": f"call_ev_{int(time.time())}", "type": "function", "function": {"name": _tool, "arguments": json.dumps(_args, ensure_ascii=False)}}])
        return responder(_txt, stream)

    # 5) Acciones de Gmail con confirmación
    _acc = confirmar.manejar(ultimo, nombres_tools)
    if _acc is not None:
        _txt, _tool, _args = _acc
        if _tool:
            return responder("", stream, tool_calls=[{"id": f"call_acc_{int(time.time())}", "type": "function", "function": {"name": _tool, "arguments": json.dumps(_args, ensure_ascii=False)}}])
        return responder(_txt, stream)

    # 6) Gmail lectura
    if "gmail-search" in nombres_tools and re.search(r"correo|email|gmail|bandeja|notificaci", t):
        query = "is:unread" if re.search(r"no le[ií]d|notificaci", t) else "is:inbox"
        llamada = [{"id": f"call_gmail_{int(time.time())}", "type": "function", "function": {"name": "gmail-search", "arguments": json.dumps({"query": query, "limit": 5})}}]
        return responder("", stream, tool_calls=llamada)

    # 7) Calendar lectura
    if "gcal-get-events" in nombres_tools and re.search(r"evento|calendario|agenda|reuni|cita|semana|hoy|ma[nñ]ana|tengo", t):
        from datetime import datetime, timedelta
        base = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        if re.search(r"ma[nñ]ana", t):
            inicio, fin = base + timedelta(days=1), base + timedelta(days=2)
        elif "semana" in t:
            inicio, fin = base, base + timedelta(days=7)
        else:
            inicio, fin = base, base + timedelta(days=1)
        args = {"calendarId": "primary", "startDate": inicio.strftime("%Y-%m-%dT%H:%M:%S"), "endDate": fin.strftime("%Y-%m-%dT%H:%M:%S"), "maxResults": 10}
        llamada = [{"id": f"call_cal_{int(time.time())}", "type": "function", "function": {"name": "gcal-get-events", "arguments": json.dumps(args)}}]
        return responder("", stream, tool_calls=llamada)

    # 8) Gráficos
    if re.search(r"(crea|crear|genera|generar|haz|hacer).*(gr[aá]fic|chart)", t):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        pares = re.findall(r"([a-zA-ZáéíóúñÁÉÍÓÚÑ]+)\s+(\d+(?:\.\d+)?)", ultimo)
        datos = [(p[0].capitalize(), float(p[1])) for p in pares] or [("Dato 1", 10.0), ("Dato 2", 20.0)]
        fig, ax = plt.subplots(figsize=(8, 5))
        nombres, valores = zip(*datos)
        if "linea" in t or "línea" in t:
            ax.plot(nombres, valores, marker="o")
        else:
            ax.bar(nombres, valores)
        ax.set_title("Gráfico generado")
        ruta = os.path.join(CARPETA_DOCS, "grafico_" + time.strftime("%Y%m%d_%H%M%S") + ".png")
        fig.savefig(ruta, dpi=120, bbox_inches="tight")
        plt.close(fig)
        return responder(f"Listo, creé el gráfico:\n{enlace(ruta)}", stream)

    # 9) Lista de clases
    if re.search(r"\b(lista|listar|archivos|carpeta)\b.*\b(clases|jarvisia)\b", t) and os.path.exists(CARPETA_CLASES):
        items = sorted(os.listdir(CARPETA_CLASES))
        return responder("Archivos en C:\\JarvisIA\\clases:\n" + ("\n".join(f"- {n}" for n in items) or "La carpeta está vacía."), stream)

    # 10) Búsqueda web
    if re.search(r"busca en internet|busca en la web|buscar en internet", t):
        from ddgs import DDGS
        consulta = re.sub(r"^(busca|buscar)?\s*(en internet|en la web)?\s*(qu[eé]|cu[aá]l|cu[aá]les)?\s*(es|son|una|un|el|la)?\s*", "", ultimo, flags=re.I).strip(" ?.") or ultimo
        try:
            res = list(DDGS().text(consulta, max_results=4))
        except Exception:
            res = []
        if not res:
            return responder("No encontré resultados en internet para: " + consulta, stream)
        contexto = "\n\n".join(f"- {x.get('title','')}: {x.get('body','')} ({x.get('href','')})" for x in res)
        final = ollama([{"role": "user", "content": f"Pregunta: {consulta}\n\nResultados:\n{contexto}"}])
        return responder(final, stream)

    # 11) Word, Excel, PowerPoint
    if re.search(r"\b(crea|crear|genera|generar|haz|hacer)\b", t):
        if re.search(r"\b(word|docx)\b", t):
            contenido = ollama([{"role": "user", "content": ultimo}])
            if not contenido.strip():
                return responder("No pude generar el documento.", stream)
            return responder(f"Listo, creé el archivo:\n{enlace(generar.crear_word(contenido, 'Documento'))}", stream)
        if re.search(r"\b(excel|xlsx)\b", t):
            contenido = ollama([{"role": "user", "content": ultimo}])
            return responder(f"Listo, creé la hoja:\n{enlace(generar.crear_excel(contenido, 'Hoja'))}", stream)
        if re.search(r"powerpoint|pptx|presentaci", t):
            import pptx_seguro
            ruta = pptx_seguro.generar_presentacion(ultimo, ollama)
            if ruta is None:
                return responder("No pude generar diapositivas válidas.", stream)
            return responder("Listo, creé la presentación:\n" + enlace(ruta), stream)

    # 12) Chat normal
    mensajes = [{"role": m.get("role", "user"), "content": texto_de(m.get("content", ""))} for m in mensajes_in]
    return responder(ollama(mensajes), stream)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050, threaded=True)
