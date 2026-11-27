import json
import pickle
import numpy as np
from sentence_transformers import SentenceTransformer

print("Cargando modelo de embeddings (descarga ~90MB la primera vez)...")
modelo = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")

fragmentos = []
with open(r"C:\JarvisIA\training\dataset.jsonl", "r", encoding="utf-8") as f:
    for linea in f:
        fragmentos.append(json.loads(linea)["text"])

print(f"Generando embeddings de {len(fragmentos)} fragmentos...")
embeddings = modelo.encode(fragmentos, show_progress_bar=True, normalize_embeddings=True)

with open(r"C:\JarvisIA\backend\rag_index.pkl", "wb") as f:
    pickle.dump({"textos": fragmentos, "embeddings": embeddings}, f)

print(f"Listo. Indice guardado con {len(fragmentos)} fragmentos.")
