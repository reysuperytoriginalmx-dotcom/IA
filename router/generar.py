import os, re, time, subprocess, shutil
from docx import Document
from openpyxl import Workbook
from pptx import Presentation

SALIDA = "C:/JarvisIA/documentos"

def _nombre(titulo, ext):
    base = re.sub(r"[^\w\-]+", "_", titulo)[:40]
    return os.path.join(SALIDA, f"{base}_{time.strftime('%Y%m%d_%H%M%S')}.{ext}")

def crear_word(markdown, titulo="Documento"):
    # Pandoc convierte Markdown a .docx con títulos, listas y tablas reales
    ruta = _nombre(titulo, "docx")
    md = os.path.join(SALIDA, "_tmp.md")
    with open(md, "w", encoding="utf-8") as f:
        f.write(markdown)
    pandoc = shutil.which("pandoc") or r"C:\Program Files\Pandoc\pandoc.exe"
    subprocess.run([pandoc, md, "-o", ruta], check=True)
    os.remove(md)
    return ruta

def crear_excel(csv_texto, titulo="Hoja"):
    ruta = _nombre(titulo, "xlsx")
    wb = Workbook()
    ws = wb.active
    for fila in csv_texto.strip().splitlines():
        ws.append([c.strip() for c in fila.split(",")])
    wb.save(ruta)
    return ruta

def crear_powerpoint(diapositivas, titulo="Presentacion"):
    # diapositivas: lista de (titulo_slide, [puntos])
    ruta = _nombre(titulo, "pptx")
    prs = Presentation()
    for t, puntos in diapositivas:
        s = prs.slides.add_slide(prs.slide_layouts[1])
        s.shapes.title.text = t
        s.placeholders[1].text = "\n".join(puntos)
    prs.save(ruta)
    return ruta
