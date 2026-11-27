from flask import Flask, request, jsonify, Response, send_from_directory
import requests, time, json, sys, re, os
sys.path.insert(0, "C:/JarvisIA/router")
import vision
import generar

OLLAMA = "http://127.0.0.1:11434/api/chat"
MODELO_RAPIDO = "qwen2.5vl:3b"
MODELO_PRECISO = "qwen2.5vl:3b"
CARPETA_DOCS = "C:/JarvisIA/documentos"
LOG = "C:/JarvisIA/router/vias.log"
TIMEOUT_OLLAMA = 900
PALABRAS_PRECISAS = ["explica", "explicame", "explícame", "explicar", "redacta", "redactar", "escribe", "escribir", "resume", "resumen", "resumir", "analiza", "analisis", "análisis", "detalle", "detalla", "detallado", "compara", "comparar", "diferencia", "diferencias", "por que", "por qué", "porque", "como funciona", "cómo funciona", "que es", "qué es", "que significa", "qué significa", "dime que es", "dime qué es", "ejemplo", "ejemplos", "paso a paso", "ventajas", "desventajas", "tutorial", "ensayo", "apuntes", "haz un resumen", "documento"]
PALABRAS_CAMARA = ["cámara", "camara", "quién está", "quien esta", "frente a la laptop", "qué ves", "que ves"]

app = Flask(__name__)

def log(linea):
    pass

def elegir_modelo(texto):
    t = texto.lower()
    if len(t) > 120 or any(p in t for p in PALABRAS_PRECISAS):
        return MODELO_PRECISO
    return MODELO_RAPIDO

def llamar_ollama(modelo, mensajes, tools=None, num_ctx=None):
    cuerpo = {"model": modelo, "messages": mensajes, "stream": False}
    tiene_imagen = bool(mensajes and any(m.get("images") for m in mensajes))
    if tiene_imagen:
        mensajes = [
            *[m for m in mensajes if m.get("role") != "system"]
        ]
        cuerpo["messages"] = mensajes
    if tools and not tiene_imagen:
        cuerpo["tools"] = tools
    if num_ctx:
        cuerpo["options"] = {"num_ctx": num_ctx}
    r = requests.post(OLLAMA, json=cuerpo, timeout=TIMEOUT_OLLAMA)
    data = r.json()
    return data.get("message", {})

def respuesta(texto, modelo, stream, tool_calls=None):
    mensaje = {"role": "assistant", "content": texto or ""}
    if tool_calls:
        mensaje["tool_calls"] = tool_calls
    fin = "tool_calls" if tool_calls else "stop"
    if stream:
        def gen():
            base = {"id": "chatcmpl-router", "object": "chat.completion.chunk", "created": int(time.time()), "model": modelo}
            yield "data: " + json.dumps({**base, "choices": [{"index": 0, "delta": mensaje, "finish_reason": None}]}, ensure_ascii=False) + "\n\n"
            yield "data: " + json.dumps({**base, "choices": [{"index": 0, "delta": {}, "finish_reason": fin}]}, ensure_ascii=False) + "\n\n"
            yield "data: [DONE]\n\n"
        return Response(gen(), mimetype="text/event-stream")
    return jsonify({"id": "chatcmpl-router", "object": "chat.completion", "created": int(time.time()), "model": modelo,
                    "choices": [{"index": 0, "message": mensaje, "finish_reason": fin}],
                    "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}})

def formatear_tool_calls(llamadas):
    salida = []
    for i, tc in enumerate(llamadas):
        f = tc.get("function", {})
        args = f.get("arguments", {})
        salida.append({"index": i, "id": tc.get("id", f"call_{i}"), "type": "function",
                       "function": {"name": f.get("name", ""),
                                    "arguments": args if isinstance(args, str) else json.dumps(args, ensure_ascii=False)}})
    return salida

def detectar_formato(t):
    if re.search(r"\b(word|docx|documento)\b", t): return "word"
    if re.search(r"\b(excel|xlsx|hoja de c[a?]lculo)\b", t): return "excel"
    if re.search(r"\b(powerpoint|pptx|presentaci[o?]n|diapositivas)\b", t): return "pptx"
    return None

INSTRUCCIONES = {
    "word": "Responde SOLO con Markdown: un t?tulo con #, subt?tulos con ##, p?rrafos y listas con guiones. Sin texto fuera del documento.",
    "excel": "Responde SOLO con CSV: primera l?nea son los encabezados separados por comas, luego una fila por l?nea. Sin texto extra ni bloques de c?digo.",
    "pptx": "Responde SOLO con diapositivas: '## T?tulo' seguido de l?neas que empiecen con '- '. Sin texto extra.",
}

def ruta_a_enlace(ruta):
    nombre = os.path.basename(ruta)
    return f"[Descargar {nombre}](http://127.0.0.1:5050/descargas/{nombre})"

@app.route("/descargas/<path:nombre>", methods=["GET"])
def descargar(nombre):
    return send_from_directory(CARPETA_DOCS, nombre, as_attachment=True)

@app.route("/api/models", methods=["GET"])
@app.route("/api/v1/models", methods=["GET"])
@app.route("/v1/models", methods=["GET"])
def modelos():
    unicos = list(dict.fromkeys([MODELO_RAPIDO, MODELO_PRECISO]))
    data = [{"id": "auto", "object": "model", "owned_by": "router"}] + [{"id": m, "object": "model", "owned_by": "ollama"} for m in unicos]
    return jsonify({"object": "list", "data": data})

def buscar_imagenes_recursivo(obj, encontradas=None):
    if encontradas is None:
        encontradas = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, str):
                if v.startswith("data:image/") and "," in v:
                    encontradas.append(v.split(",", 1)[1])
                elif k in ("url", "data", "contentString", "image", "image_url", "images", "base64") and len(v) > 200 and " " not in v[:50]:
                    encontradas.append(v)
            else:
                buscar_imagenes_recursivo(v, encontradas)
    elif isinstance(obj, list):
        for item in obj:
            buscar_imagenes_recursivo(item, encontradas)
    return encontradas

def normalizar_mensajes_ollama(lista_mensajes, adjuntos_raiz=None):
    salida = []
    for m in lista_mensajes:
        mc = dict(m)
        c = mc.get("content", "")
        imgs = buscar_imagenes_recursivo(mc)
        if isinstance(c, list):
            textos = [item.get("text", "") if isinstance(item, dict) else (item if isinstance(item, str) else "") for item in c if not (isinstance(item, dict) and item.get("type") in ("image_url", "image", "input_image"))]
            mc["content"] = "\n".join(t for t in textos if t).strip()
        imgs_limpias = []
        for im in imgs:
            if isinstance(im, list):
                im = im[-1] if im else ""
            if isinstance(im, str):
                if "," in im and im.startswith("data:"):
                    im = im.split(",", 1)[-1]
                im = im.strip()
                if len(im) > 100:
                    imgs_limpias.append(im)
        if imgs_limpias:
            mc["images"] = list(dict.fromkeys(imgs_limpias))
        salida.append(mc)
    if adjuntos_raiz and salida:
        imgs_raiz = buscar_imagenes_recursivo(adjuntos_raiz)
        if imgs_raiz:
            salida[-1]["images"] = list(dict.fromkeys(list(salida[-1].get("images", [])) + imgs_raiz))
    return salida

@app.route("/api/chat/completions", methods=["POST"])
@app.route("/v1/chat/completions", methods=["POST"])
@app.route("/api/chat", methods=["POST"])
def chat():
    datos = request.get_json(force=True)
    open('C:/JarvisIA/router/PETICION_DEBUG.json','w',encoding='utf-8').write(json.dumps(datos,ensure_ascii=False,indent=1))  # PETICION_DEBUG
    mensajes = normalizar_mensajes_ollama(datos.get("messages", []), datos.get("attachments"))
    tools_entrada = datos.get("tools") or []
    tools = None  # el modelo responde en texto; Gmail se resuelve abajo
    stream = datos.get("stream", False)
    raw_ult = mensajes[-1].get("content", "") if mensajes else ""
    ultimo = raw_ult if isinstance(raw_ult, str) else " ".join(x.get("text", "") for x in raw_ult if isinstance(x, dict))
    t = ultimo.lower()

    # CÁMARA: tiene prioridad aunque venga como agente
    # GR?FICOS DIRECTOS (sin pasar por herramientas ni fallos de acentos)
    if any(w in t for w in ("crea", "crear", "genera", "generar", "haz", "hacer")) and any(g in t for g in ("grafico", "gr\u00e1fico", "grafica", "gr\u00e1fica", "chart")):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        pares = re.findall(r"([a-zA-Z\u00e1\u00e9\u00ed\u00f3\u00fa\u00f1\u00c1\u00c9\u00cd\u00d3\u00da\u00d1]+)\s+(\d+(?:\.\d+)?)", ultimo)
        if len(pares) >= 2:
            nombres = [p[0].capitalize() for p in pares]
            valores = [float(p[1]) for p in pares]
        else:
            nombres, valores = ["Dato 1", "Dato 2", "Dato 3"], [10.0, 20.0, 30.0]
        fig, ax = plt.subplots(figsize=(8, 5))
        if "linea" in t or "l\u00ednea" in t:
            ax.plot(nombres, valores, marker="o")
        else:
            ax.bar(nombres, valores)
        ax.set_title("Gr\u00e1fico generado")
        nombre = "grafico_" + time.strftime("%Y%m%d_%H%M%S") + ".png"
        ruta_g = os.path.join(CARPETA_DOCS, nombre)
        fig.savefig(ruta_g, dpi=120, bbox_inches="tight")
        plt.close(fig)
        return respuesta(f"Listo, cre\u00e9 el gr\u00e1fico:\n{ruta_a_enlace(ruta_g)}", MODELO_PRECISO, stream)

    # LISTAR CARPETA CLASES DIRECTO
    if any(w in t for w in ("lista", "listar", "archivos", "carpeta")) and ("clases" in t or "jarvisia" in t):
        carpeta = "C:/JarvisIA/clases"
        if os.path.exists(carpeta):
            items = sorted(os.listdir(carpeta))
            lista = "\n".join(f"- {n}" for n in items) or "La carpeta est\u00e1 vac\u00eda."
            return respuesta(f"Archivos en C:\\JarvisIA\\clases:\n{lista}", MODELO_PRECISO, stream)

    if any(p in t for p in PALABRAS_CAMARA):
        return respuesta(vision.mirar(), "camara", stream)

    # RESULTADO DE HERRAMIENTA: resumir y responder en texto
    if mensajes and mensajes[-1].get("role") == "tool":
        resultado = extraer_texto(mensajes[-1].get("content", ""))
        final = llamar_ollama([
            {"role": "system", "content": "Responde en español, en lista corta. Resume estos correos: asunto, remitente y fecha de cada uno."},
            {"role": "user", "content": resultado[:6000]}
        ])
        return respuesta(final or resultado[:2000], MODELO_PRECISO, stream)
    # GMAIL SOLO LECTURA (sin depender del modelo)
    if re.search(r"correo|correos|email|emails|gmail|bandeja", t) and re.search(r"no le[ií]d|lee|leer|[uú]ltim|bandeja", t):
        if any(x.get("function", {}).get("name") == "gmail-search" for x in tools_entrada):
            query = "is:unread" if "no le" in t else "is:inbox"
            msg_g = {"role": "assistant", "content": "", "tool_calls": [{"id": f"call_gmail_{int(time.time())}", "type": "function", "function": {"name": "gmail-search", "arguments": json.dumps({"query": query, "limit": 5}, ensure_ascii=False)}}]}
            if stream:
                def gen_g():
                    base = {"id": "chatcmpl-router", "object": "chat.completion.chunk", "created": int(time.time()), "model": MODELO_PRECISO}
                    yield "data: " + json.dumps({**base, "choices": [{"index": 0, "delta": msg_g, "finish_reason": None}]}, ensure_ascii=False) + "\n\n"
                    yield "data: " + json.dumps({**base, "choices": [{"index": 0, "delta": {}, "finish_reason": "tool_calls"}]}, ensure_ascii=False) + "\n\n"
                    yield "data: [DONE]\n\n"
                return Response(gen_g(), mimetype="text/event-stream")
            return jsonify({"id": "chatcmpl-router", "object": "chat.completion", "created": int(time.time()), "model": MODELO_PRECISO,
                            "choices": [{"index": 0, "finish_reason": "tool_calls",
                                         "message": {"role": "assistant", "content": "", "tool_calls": [{
                                             "id": f"call_gmail_{int(time.time())}", "type": "function",
                                             "function": {"name": "gmail-search", "arguments": json.dumps({"query": query, "limit": 5}, ensure_ascii=False)}}]}}]})
    # AGENTE: solo si AnythingLLM envía herramientas
    msgs_con_img = [mensajes[-1]] if (mensajes and mensajes[-1].get("images")) else []
    tiene_imagen = bool(msgs_con_img)
    if tiene_imagen:
        m_img = msgs_con_img[-1]
        txt_u = m_img.get("content", "")
        if "Query:" in txt_u:
            txt_u = txt_u.split("Query:")[-1].strip()
        mensajes = [
            {"role": "user", "content": txt_u or "Describe y transcribe todo el texto que aparece en esta imagen en espa?ol.", "images": m_img["images"]}
        ]
        return respuesta(llamar_ollama(MODELO_PRECISO, mensajes).get("content", ""), MODELO_PRECISO, stream)
    pide_herramienta = bool(re.search(r"\b(crea|crear|genera|generar|haz|hacer|exporta|exportar)\b.*\b(gr.fico|gr.fica|chart)\b|\b(carpeta|carpetas|directorio|listar|lista los archivos|tarea programada|recordatorio)\b|c:\\", t))
    if tools:
        limpios = []
        for m in mensajes:
            m_copia = dict(m)
            if m_copia.get("role") == "system":
                m_copia["content"] = re.sub(r"When you need information from the user.*", "", m_copia.get("content", ""), flags=re.S).strip()
            if isinstance(m_copia.get("tool_calls"), list):
                nuevos = []
                for tc in m_copia["tool_calls"]:
                    tc_c = dict(tc)
                    fn = dict(tc_c.get("function", {}))
                    if isinstance(fn.get("arguments"), str):
                        try:
                            fn["arguments"] = json.loads(fn["arguments"])
                        except Exception:
                            fn["arguments"] = {}
                    tc_c["function"] = fn
                    nuevos.append(tc_c)
                m_copia["tool_calls"] = nuevos
            limpios.append(m_copia)

        desc_tools = []
        for tb in tools:
            fn_t = tb.get("function", {})
            desc_tools.append(f"- {fn_t.get('name')}: {fn_t.get('description', '')} | params: {json.dumps(fn_t.get('parameters', {}), ensure_ascii=False)}")
        guia_tools = (
            "Tienes disponibles estas herramientas:\n" + "\n".join(desc_tools) +
            "\nSi el usuario pide realizar una accion que requiera una herramienta (como Gmail o Google Calendar), "
            "responde UNICAMENTE con un JSON valido sin texto extra ni bloques markdown con este formato exacto: "
            '{"tool": "nombre_herramienta", "arguments": {}}. '
            "Si ya tienes los resultados de la herramienta en el historial o no necesitas herramienta, responde normal en espanol."
        )
        limpios_txt = [{"role": "system", "content": guia_tools}] + [m for m in limpios if m.get("role") != "system"]
        msg = llamar_ollama(MODELO_PRECISO, limpios_txt, tools=None, num_ctx=8192)
        raw_c = (msg.get("content") or "").strip()
        m_json = re.search(r'\{\s*"tool"\s*:[\s\S]*\}', raw_c)
        if m_json:
            try:
                parsed = json.loads(m_json.group(0))
                if parsed.get("tool"):
                    msg = {
                        "role": "assistant",
                        "content": "",
                        "tool_calls": [{
                            "id": f"call_{int(time.time())}",
                            "type": "function",
                            "function": {"name": parsed["tool"], "arguments": parsed.get("arguments", {})}
                        }]
                    }
            except Exception:
                pass
        log(f"RESPUESTA_AGENTE {json.dumps(msg, ensure_ascii=False)}")

        if msg.get("tool_calls"):
            for tc in msg["tool_calls"]:
                fn = tc.get("function", {})
                args = fn.get("arguments", {})
                if isinstance(args, str):
                    args = json.loads(args)
                if fn.get("name") == "create-docx-file":
                    ruta = generar.crear_word(args.get("content", ""), args.get("filename", "Documento"))
                    return respuesta(f"Listo, creé el archivo:\n{ruta_a_enlace(ruta)}", MODELO_PRECISO, stream)
                if fn.get("name") == "create-pptx-presentation":
                    diap = [(s.get("title", ""), s.get("keyPoints", [])) for s in args.get("sections", [])]
                    ruta = generar.crear_powerpoint(diap, args.get("title", "Presentacion"))
                    return respuesta(f"Listo, creé la presentación:\n{ruta_a_enlace(ruta)}", MODELO_PRECISO, stream)
                if fn.get("name") == "create-excel-file":
                    ruta = generar.crear_excel(args.get("csvData", ""), args.get("filename", "Hoja"))
                    return respuesta(f"Listo, creé la hoja de cálculo:\n{ruta_a_enlace(ruta)}", MODELO_PRECISO, stream)
                if fn.get("name") == "create-chart":
                    import matplotlib
                    matplotlib.use("Agg")
                    import matplotlib.pyplot as plt
                    datos_g = args.get("dataset", "[]")
                    if isinstance(datos_g, str):
                        datos_g = json.loads(datos_g)
                    nombres = [str(d.get("name", "")) for d in datos_g]
                    valores = [float(d.get("value", 0)) for d in datos_g]
                    if not nombres:
                        return respuesta("No pude crear el gráfico porque el modelo no envió datos. Intenta pedir los valores explícitamente, por ejemplo: genera un gráfico de barras con tensión 12 V, corriente 2 A y resistencia 6 Ω.", MODELO_PRECISO, stream)
                    fig, ax = plt.subplots(figsize=(8, 5))
                    if args.get("type", "bar") == "line":
                        ax.plot(nombres, valores, marker="o")
                    else:
                        ax.bar(nombres, valores)
                    ax.set_title(args.get("title", "Gráfico"))
                    nombre = re.sub(r"[^\w\-]+", "_", args.get("title", "grafico"))[:40] + "_" + time.strftime("%Y%m%d_%H%M%S") + ".png"
                    ruta = os.path.join(CARPETA_DOCS, nombre)
                    fig.savefig(ruta, dpi=120, bbox_inches="tight")
                    plt.close(fig)
                    return respuesta(f"Listo, creé el gráfico:\n{ruta_a_enlace(ruta)}", MODELO_PRECISO, stream)
                if fn.get("name") == "web-browsing":
                    from ddgs import DDGS
                    consulta = args.get("query", "")
                    resultados = list(DDGS().text(consulta, max_results=4))
                    contexto = "\n\n".join(f"- {x.get('title','')}: {x.get('body','')} ({x.get('href','')})" for x in resultados)
                    final = llamar_ollama(MODELO_PRECISO, [
                        {"role": "system", "content": "Responde en español usando SOLO la información de estos resultados de búsqueda. Cita las fuentes con su enlace. Si no basta, dilo."},
                        {"role": "user", "content": f"Pregunta: {consulta}\n\nResultados:\n{contexto}"},
                    ]).get("content", "")
                    return respuesta(final or "No encontré información suficiente.", MODELO_PRECISO, stream)
                if fn.get("name") in ("filesystem-list-directory", "filesystem-read-file"):
                    carpeta = "C:/JarvisIA/clases"
                    if fn.get("name") == "filesystem-list-directory":
                        items = sorted(os.listdir(carpeta))
                        lista = "\n".join(f"- {n}" for n in items) or "La carpeta está vacía."
                        return respuesta(f"Archivos en C:\\JarvisIA\\clases:\n{lista}", MODELO_PRECISO, stream)
                    nombre_txt = os.path.basename(str(args.get("path", "")).replace("\\", "/"))
                    with open(os.path.join(carpeta, nombre_txt), encoding="utf-8") as f:
                        return respuesta(f.read(), MODELO_PRECISO, stream)
            pass
        if msg.get("content", "").strip():
            return respuesta(msg["content"], MODELO_PRECISO, stream)
        tc_list = msg.get("tool_calls") or []
        return respuesta(msg.get("content", ""), MODELO_PRECISO, stream, tool_calls=formatear_tool_calls(tc_list) if tc_list else None)

    # CHAT NORMAL: creación de archivos por palabra clave
    # Gr?ficos r?pidos por palabra clave
    if any(w in t for w in ("crea", "crear", "genera", "generar", "haz", "hacer")) and any(g in t for g in ("grafico", "gr?fico", "grafica", "gr?fica", "chart")):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        pares = re.findall(r"([a-zA-Z????????????]+)\s+(\d+(?:\.\d+)?)", ultimo)
        if len(pares) >= 2:
            nombres = [p[0].capitalize() for p in pares]
            valores = [float(p[1]) for p in pares]
        else:
            nombres, valores = ["Dato 1", "Dato 2", "Dato 3"], [10, 20, 30]
        fig, ax = plt.subplots(figsize=(8, 5))
        if "linea" in t or "l?nea" in t:
            ax.plot(nombres, valores, marker="o")
        else:
            ax.bar(nombres, valores)
        ax.set_title("Gr?fico generado")
        nombre = "grafico_" + time.strftime("%Y%m%d_%H%M%S") + ".png"
        ruta_g = os.path.join(CARPETA_DOCS, nombre)
        fig.savefig(ruta_g, dpi=120, bbox_inches="tight")
        plt.close(fig)
        return respuesta(f"Listo, cre? el gr?fico:\n{ruta_a_enlace(ruta_g)}", MODELO_PRECISO, stream)

    # Listar archivos de C:\JarvisIA\clases
    if re.search(r"\b(lista|listar|archivos|carpeta)\b.*\b(clases|jarvisia)\b", t):
        carpeta = "C:/JarvisIA/clases"
        if os.path.exists(carpeta):
            items = sorted(os.listdir(carpeta))
            lista = "\n".join(f"- {n}" for n in items) or "La carpeta est? vac?a."
            return respuesta(f"Archivos en C:\\JarvisIA\\clases:\n{lista}", MODELO_PRECISO, stream)

    formato = detectar_formato(t) if re.search(r"\b(crea|crear|genera|generar|haz|hacer)\b", t) else None
    if formato:
        tema = re.sub(r"\b(crea|crear|genera|generar|haz|hacer|un|una|el|la|word|docx|excel|xlsx|powerpoint|pptx|documento|hoja de c[aá]lculo|presentaci[oó]n|diapositivas|sobre|de)\b", "", t).strip(" .,:") or "Documento"
        contenido = llamar_ollama(MODELO_PRECISO, [
            {"role": "system", "content": INSTRUCCIONES[formato] + " Escribe en español."},
            {"role": "user", "content": f"Tema: {tema}"},
        ]).get("content", "").strip()
        if not contenido:
            return respuesta("No pude generar el archivo: el modelo no devolvió contenido.", MODELO_PRECISO, stream)
        if formato == "word":
            ruta = generar.crear_word(contenido, tema)
        elif formato == "excel":
            ruta = generar.crear_excel(contenido, tema)
        else:
            bloques = re.split(r"^##\s*", contenido, flags=re.M)[1:]
            diap = []
            for b in bloques:
                lineas = b.strip().splitlines()
                if lineas:
                    diap.append((lineas[0], [l[2:] for l in lineas[1:] if l.startswith("- ")]))
            if not diap:
                return respuesta("No pude generar diapositivas válidas.", MODELO_PRECISO, stream)
            ruta = generar.crear_powerpoint(diap, tema)
        return respuesta(f"Listo, creé el archivo:\n{ruta_a_enlace(ruta)}", MODELO_PRECISO, stream)

    # Chat normal
    modelo = elegir_modelo(ultimo)
    return respuesta(llamar_ollama(modelo, mensajes).get("content", ""), modelo, stream)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050, threaded=True)




























