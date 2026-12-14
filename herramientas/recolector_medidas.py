#!/usr/bin/env python3
"""Recolector de medidas del probador de uñas (corre en TU computadora).

Uso:
  1. En el celular, en la página, toca "Copiar medidas aprendidas" (o "Guardar archivo").
  2. Pasa el archivo .json a la carpeta  medidas_recibidas/  (junto a este script).
  3. Corre:  python3 recolector_medidas.py
     Junta todos los archivos, promedia por dedo (con mediana, para ignorar valores raros),
     guarda el resultado en prior.json y, si esta carpeta es el repositorio, lo sube a GitHub.

Solo se guardan NÚMEROS (posición, ancho y largo de cada uña relativos al tamaño de la mano).
Nunca fotos ni video.
"""
import json, glob, os, statistics, subprocess, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
CARPETA = os.path.join(AQUI, "medidas_recibidas")
SALIDA = os.path.join(AQUI, "..", "prior.json")
CLAVES = ["a", "b", "d", "L", "w"]

os.makedirs(CARPETA, exist_ok=True)
por_dedo = [[] for _ in range(5)]
archivos = sorted(glob.glob(os.path.join(CARPETA, "*.json")))
for f in archivos:
    try:
        datos = json.load(open(f, encoding="utf8"))
        for i, d in enumerate(datos.get("fingers", [])[:5]):
            if d and all(isinstance(d.get(k), (int, float)) for k in CLAVES) and 0.05 < d["w"] < 0.6 and 0.05 < d["L"] < 1.2:
                por_dedo[i].append(d)
    except Exception as e:
        print("Archivo ignorado:", f, e)

dedos = []
for lista in por_dedo:
    dedos.append({k: statistics.median(x[k] for x in lista) for k in CLAVES} if lista else None)

if not any(dedos):
    sys.exit("No hay medidas válidas en " + CARPETA)
json.dump({"version": 1, "note": "medidas normalizadas por el tamaño de la mano; sin imágenes", "muestras": len(archivos), "fingers": dedos},
          open(SALIDA, "w", encoding="utf8"), indent=1)
print("prior.json actualizado con", len(archivos), "archivo(s).")

repo = os.path.abspath(os.path.join(AQUI, ".."))
if os.path.isdir(os.path.join(repo, ".git")):
    subprocess.run(["git", "-C", repo, "add", "prior.json"])
    subprocess.run(["git", "-C", repo, "commit", "-m", "Medidas aprendidas (solo números)"])
    subprocess.run(["git", "-C", repo, "push"])
