import os
import json
import re
from docx import Document
from pypdf import PdfReader

CARPETA_NOTAS = r"C:\Centro de Enseñanza Tecnica Industrial"
SALIDA = r"C:\JarvisIA\training\dataset_reportes.jsonl"
MAX_PALABRAS_RESPUESTA = 999999

def extraer_docx(ruta):
    try:
        doc = Document(ruta)
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    except Exception:
        return ""

def extraer_pdf(ruta):
    try:
        reader = PdfReader(ruta)
        return "\n".join(p.extract_text() or "" for p in reader.pages)
    except Exception:
        return ""

def limpiar(texto):
    texto = re.sub(r"\n{3,}", "\n\n", texto)
    texto = re.sub(r"[ \t]{2,}", " ", texto)
    return texto.strip()

def obtener_titulo(nombre_archivo, texto):
    primera_linea = texto.split("\n")[0].strip()
    if 5 < len(primera_linea) < 100:
        return primera_linea
    return os.path.splitext(nombre_archivo)[0].replace("_", " ").replace("-", " ")

def main():
    total = 0
    with open(SALIDA, "w", encoding="utf-8") as out:
        for root, _, files in os.walk(CARPETA_NOTAS):
            for f in files:
                ruta = os.path.join(root, f)
                if f.lower().endswith(".docx"):
                    texto = extraer_docx(ruta)
                elif f.lower().endswith(".pdf"):
                    texto = extraer_pdf(ruta)
                else:
                    continue

                texto = limpiar(texto)
                if len(texto.split()) < 50:
                    continue

                titulo = obtener_titulo(f, texto)
                palabras = texto.split()[:MAX_PALABRAS_RESPUESTA]
                cuerpo = " ".join(palabras)

                ejemplo = (
                    "<|im_start|>system\n"
                    "Eres la IA personal de ReySuperYT. Redactas reportes tecnicos con su mismo estilo y formato.\n"
                    "<|im_end|>\n"
                    f"<|im_start|>user\nRedacta un reporte tecnico sobre: {titulo}\n<|im_end|>\n"
                    f"<|im_start|>assistant\n{cuerpo}<|im_end|>"
                )
                out.write(json.dumps({"text": ejemplo}, ensure_ascii=False) + "\n")
                total += 1
                print(f"[ok] {titulo}")

    print(f"\nListo. {total} ejemplos de reportes guardados en {SALIDA}")

if __name__ == "__main__":
    main()

