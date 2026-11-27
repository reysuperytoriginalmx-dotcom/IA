import os
import requests
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

app = FastAPI()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOCS_DIR = os.path.join(os.path.dirname(BASE_DIR), "documentos")
PERSONALIDAD_PATH = os.path.join(BASE_DIR, "personalidad.txt")
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "jarvis-reportes"

class ChatInput(BaseModel):
    mensaje: str

class ArchivoInput(BaseModel):
    nombre: str
    titulo: str = ""
    contenido: str = ""

class EditarInput(BaseModel):
    nombre: str
    texto: str
    modo: str = "agregar"

class TablaInput(BaseModel):
    nombre: str
    filas: int
    columnas: int

class BloqueSeccion(BaseModel):
    tipo: str
    valor: str = ""
    items: List[str] = []
    encabezados: List[str] = []
    filas: List[List[str]] = []

class ReporteCetiInput(BaseModel):
    nombre: str
    alumno: str
    registro: str
    practica_no: str
    titulo_practica: str
    materia: str
    profesor: str
    lugar_fecha: str
    objetivos: List[str]
    resumen: List[BloqueSeccion]
    desarrollo_teorico: List[BloqueSeccion]
    desarrollo_practico: List[BloqueSeccion]
    conclusiones: str

def cargar_personalidad():
    with open(PERSONALIDAD_PATH, "r", encoding="utf-8") as f:
        return f.read()

def _run_texto(texto):
    r = OxmlElement('m:r')
    t = OxmlElement('m:t')
    t.text = texto
    r.append(t)
    return r

def _fraccion(num, den):
    f = OxmlElement('m:f')
    n = OxmlElement('m:num'); n.append(_run_texto(num))
    d = OxmlElement('m:den'); d.append(_run_texto(den))
    f.append(n); f.append(d)
    return f

def _superindice(base, exp):
    s = OxmlElement('m:sSup')
    b = OxmlElement('m:e'); b.append(_run_texto(base))
    e = OxmlElement('m:sup'); e.append(_run_texto(exp))
    s.append(b); s.append(e)
    return s

def _subindice(base, sub):
    s = OxmlElement('m:sSub')
    b = OxmlElement('m:e'); b.append(_run_texto(base))
    u = OxmlElement('m:sub'); u.append(_run_texto(sub))
    s.append(b); s.append(u)
    return s

def agregar_ecuacion(paragraph, expresion):
    oMathPara = OxmlElement('m:oMathPara')
    oMath = OxmlElement('m:oMath')
    if '^' in expresion:
        base, exp = expresion.split('^', 1)
        oMath.append(_superindice(base.strip(), exp.strip()))
    elif '_' in expresion:
        base, sub = expresion.split('_', 1)
        oMath.append(_subindice(base.strip(), sub.strip()))
    elif '/' in expresion:
        num, den = expresion.split('/', 1)
        oMath.append(_fraccion(num.strip(), den.strip()))
    else:
        oMath.append(_run_texto(expresion))
    oMathPara.append(oMath)
    paragraph._p.append(oMathPara)

def _set_run_times(run, size=11, bold=False):
    run.font.name = 'Times New Roman'
    run.font.size = Pt(size)
    run.bold = bold

def _encabezado_seccion(doc, texto):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r = p.add_run(texto.upper() + ".")
    _set_run_times(r, size=11, bold=True)

def _parrafo(doc, texto, negrita=False):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r = p.add_run(texto)
    _set_run_times(r, size=11, bold=negrita)

def _renderizar_bloques(doc, bloques):
    for b in bloques:
        if b.tipo == "texto":
            _parrafo(doc, b.valor)
        elif b.tipo == "subtitulo_interno":
            _parrafo(doc, b.valor, negrita=True)
        elif b.tipo == "ecuacion":
            p = doc.add_paragraph()
            agregar_ecuacion(p, b.valor)
        elif b.tipo == "lista":
            for item in b.items:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                r = p.add_run(f"- {item}")
                _set_run_times(r, size=11)
        elif b.tipo == "tabla":
            tabla = doc.add_table(rows=1, cols=len(b.encabezados))
            tabla.style = "Table Grid"
            for i, enc in enumerate(b.encabezados):
                celda = tabla.rows[0].cells[i]
                celda.text = ""
                r = celda.paragraphs[0].add_run(enc)
                _set_run_times(r, size=11, bold=True)
            for fila in b.filas:
                celdas = tabla.add_row().cells
                for i, val in enumerate(fila):
                    celdas[i].text = ""
                    r = celdas[i].paragraphs[0].add_run(val)
                    _set_run_times(r, size=11)
            doc.add_paragraph()

@app.get("/")
def home():
    return {"status": "Jarvis IA activo"}

@app.post("/chat")
def chat(data: ChatInput):
    prompt = f"{cargar_personalidad()}\n\nUsuario: {data.mensaje}\nIA:"
    r = requests.post(OLLAMA_URL, json={"model": MODEL, "prompt": prompt, "stream": False})
    return {"respuesta": r.json().get("response", "")}

@app.post("/archivos/crear")
def crear_word(data: ArchivoInput):
    doc = Document()
    if data.titulo:
        doc.add_heading(data.titulo, level=1)
    if data.contenido:
        doc.add_paragraph(data.contenido)
    ruta = os.path.join(DOCS_DIR, f"{data.nombre}.docx")
    doc.save(ruta)
    return {"status": "creado", "ruta": ruta}

@app.get("/archivos/leer/{nombre}")
def leer_word(nombre: str):
    ruta = os.path.join(DOCS_DIR, f"{nombre}.docx")
    if not os.path.exists(ruta):
        return {"error": "No existe el archivo"}
    doc = Document(ruta)
    texto = "\n".join([p.text for p in doc.paragraphs])
    return {"contenido": texto}

@app.post("/archivos/editar")
def editar_word(data: EditarInput):
    ruta = os.path.join(DOCS_DIR, f"{data.nombre}.docx")
    if not os.path.exists(ruta):
        return {"error": "No existe el archivo"}
    doc = Document(ruta)
    if data.modo == "reemplazar":
        for p in list(doc.paragraphs):
            p.clear()
        doc.add_paragraph(data.texto)
    else:
        doc.add_paragraph(data.texto)
    doc.save(ruta)
    return {"status": "editado"}

@app.get("/archivos/listar")
def listar_archivos():
    archivos = [f for f in os.listdir(DOCS_DIR) if f.endswith(".docx")]
    return {"archivos": archivos}

@app.post("/archivos/tabla")
def agregar_tabla(data: TablaInput):
    ruta = os.path.join(DOCS_DIR, f"{data.nombre}.docx")
    doc = Document(ruta) if os.path.exists(ruta) else Document()
    tabla = doc.add_table(rows=data.filas, cols=data.columnas)
    tabla.style = "Table Grid"
    doc.save(ruta)
    return {"status": "tabla agregada"}

@app.post("/archivos/reporte_ceti")
def crear_reporte_ceti(data: ReporteCetiInput):
    doc = Document()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("CENTRO DE ENSEÑANZA TECNICA INDUSTRIAL")
    _set_run_times(r, size=14, bold=True)

    for linea in [data.alumno, f"REGISTRO: {data.registro}", f"PRACTICA NO. {data.practica_no}",
                  data.titulo_practica, data.materia, data.profesor, data.lugar_fecha]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(linea.upper())
        _set_run_times(r, size=11)

    doc.add_paragraph()

    _encabezado_seccion(doc, "Objetivo")
    for obj in data.objetivos:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        r = p.add_run(f"- {obj}")
        _set_run_times(r, size=11)
    doc.add_paragraph()

    _encabezado_seccion(doc, "Resumen")
    _renderizar_bloques(doc, data.resumen)
    doc.add_paragraph()

    _encabezado_seccion(doc, "Desarrollo Teorico")
    _renderizar_bloques(doc, data.desarrollo_teorico)
    doc.add_paragraph()

    _encabezado_seccion(doc, "Desarrollo Practico")
    _renderizar_bloques(doc, data.desarrollo_practico)
    doc.add_paragraph()

    _encabezado_seccion(doc, "Conclusiones")
    _parrafo(doc, data.conclusiones)

    ruta = os.path.join(DOCS_DIR, f"{data.nombre}.docx")
    doc.save(ruta)
    return {"status": "creado", "ruta": ruta}

@app.get("/")
def home():
    return {"status": "Jarvis IA activo"}

@app.post("/chat")
def chat(data: ChatInput):
    prompt = f"{cargar_personalidad()}\n\nUsuario: {data.mensaje}\nIA:"
    r = requests.post(OLLAMA_URL, json={"model": MODEL, "prompt": prompt, "stream": False})
    return {"respuesta": r.json().get("response", "")}

@app.post("/archivos/crear")
def crear_word(data: ArchivoInput):
    doc = Document()
    if data.titulo:
        doc.add_heading(data.titulo, level=1)
    if data.contenido:
        doc.add_paragraph(data.contenido)
    ruta = os.path.join(DOCS_DIR, f"{data.nombre}.docx")
    doc.save(ruta)
    return {"status": "creado", "ruta": ruta}

@app.get("/archivos/leer/{nombre}")
def leer_word(nombre: str):
    ruta = os.path.join(DOCS_DIR, f"{nombre}.docx")
    if not os.path.exists(ruta):
        return {"error": "No existe el archivo"}
    doc = Document(ruta)
    texto = "\n".join([p.text for p in doc.paragraphs])
    return {"contenido": texto}

@app.post("/archivos/editar")
def editar_word(data: EditarInput):
    ruta = os.path.join(DOCS_DIR, f"{data.nombre}.docx")
    if not os.path.exists(ruta):
        return {"error": "No existe el archivo"}
    doc = Document(ruta)
    if data.modo == "reemplazar":
        for p in list(doc.paragraphs):
            p.clear()
        doc.add_paragraph(data.texto)
    else:
        doc.add_paragraph(data.texto)
    doc.save(ruta)
    return {"status": "editado"}

@app.get("/archivos/listar")
def listar_archivos():
    archivos = [f for f in os.listdir(DOCS_DIR) if f.endswith(".docx")]
    return {"archivos": archivos}

@app.post("/archivos/tabla")
def agregar_tabla(data: TablaInput):
    ruta = os.path.join(DOCS_DIR, f"{data.nombre}.docx")
    doc = Document(ruta) if os.path.exists(ruta) else Document()
    tabla = doc.add_table(rows=data.filas, cols=data.columnas)
    tabla.style = "Table Grid"
    doc.save(ruta)
    return {"status": "tabla agregada"}

@app.post("/archivos/reporte_ceti")
def crear_reporte_ceti(data: ReporteCetiInput):
    doc = Document()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("CENTRO DE ENSEÑANZA TECNICA INDUSTRIAL")
    _set_run_times(r, size=14, bold=True)

    for linea in [data.alumno, f"REGISTRO: {data.registro}", f"PRACTICA NO. {data.practica_no}",
                  data.titulo_practica, data.materia, data.profesor, data.lugar_fecha]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(linea.upper())
        _set_run_times(r, size=11)

    doc.add_paragraph()

    _encabezado_seccion(doc, "Objetivo")
    for obj in data.objetivos:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        r = p.add_run(f"- {obj}")
        _set_run_times(r, size=11)
    doc.add_paragraph()

    _encabezado_seccion(doc, "Resumen")
    _renderizar_bloques(doc, data.resumen)
    doc.add_paragraph()

    _encabezado_seccion(doc, "Desarrollo Teorico")
    _renderizar_bloques(doc, data.desarrollo_teorico)
    doc.add_paragraph()

    _encabezado_seccion(doc, "Desarrollo Practico")
    _renderizar_bloques(doc, data.desarrollo_practico)
    doc.add_paragraph()

    _encabezado_seccion(doc, "Conclusiones")
    _parrafo(doc, data.conclusiones)

    ruta = os.path.join(DOCS_DIR, f"{data.nombre}.docx")
    doc.save(ruta)
    return {"status": "creado", "ruta": ruta}
