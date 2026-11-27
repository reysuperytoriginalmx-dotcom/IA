import os
import json
import re
from docx import Document
from pypdf import PdfReader

# <<<<<<<<<<<<<<<< EDITA ESTA LINEA con la carpeta donde estan tus documentos >>>>>>>>>>>>>>>>
CARPETA_NOTAS = r"C:\Centro de Enseñanza Tecnica Industrial"
SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dataset.jsonl")

def extraer_docx(ruta):
    try:
        doc = Document(ruta)
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    except Exception as e:
        print(f"  [saltado] {ruta}: {e}")
        return ""

def extraer_pdf(ruta):
    try:
        reader = PdfReader(ruta)
        texto = []
        for pagina in reader.pages:
            t = pagina.extract_text()
            if t:
                texto.append(t)
        return "\n".join(texto)
    except Exception as e:
        print(f"  [saltado] {ruta}: {e}")
        return ""

def limpiar(texto):
    texto = re.sub(r"\n{3,}", "\n\n", texto)
    texto = re.sub(r"[ \t]{2,}", " ", texto)
    return texto.strip()

def chunkear(texto, palabras_por_chunk=350):
    palabras = texto.split()
    chunks = []
    for i in range(0, len(palabras), palabras_por_chunk):
        chunk = " ".join(palabras[i:i+palabras_por_chunk])
        if len(chunk.split()) > 30:  # ignora fragmentos muy chicos
            chunks.append(chunk)
    return chunks

def main():
    total_archivos = 0
    total_chunks = 0
    with open(SALIDA, "w", encoding="utf-8") as out:
        for root, _, files in os.walk(CARPETA_NOTAS):
            for f in files:
                ruta = os.path.join(root, f)
                texto = ""
                if f.lower().endswith(".docx"):
                    texto = extraer_docx(ruta)
                elif f.lower().endswith(".pdf"):
                    texto = extraer_pdf(ruta)
                else:
                    continue

                texto = limpiar(texto)
                if len(texto.split()) < 30:
                    continue

                total_archivos += 1
                print(f"[ok] {ruta} ({len(texto.split())} palabras)")

                for chunk in chunkear(texto):
                    out.write(json.dumps({"text": chunk}, ensure_ascii=False) + "\n")
                    total_chunks += 1

    print(f"\nListo. {total_archivos} archivos procesados, {total_chunks} fragmentos guardados en {SALIDA}")

if __name__ == "__main__":
    main()

