"""
ejecutar_todo.py — Reproduce todo el proyecto con un solo comando:

    python3 ejecutar_todo.py          (en Windows: python ejecutar_todo.py)

Pasos:
  1. Compila el programa C++ (bfs_vuelos.cpp) con g++.
  2. Diagnóstico de los datos originales de OpenFlights (diagnostico.py).
  3. Preprocesamiento: genera clean_airports.dat y clean_routes.dat (preprocess.py).
  4. Ejemplo de ruta mínima en la terminal (programa C++).
  5. Globos (HTML interactivo + PNG) para varias rutas de ejemplo (mapa_rutas.py).
  6. Experimento con 2000 pares aleatorios y gráficas (analisis.py).
Todos los resultados se guardan en la carpeta resultados/.
"""

import glob          # busca archivos por patrón (por ejemplo, globo_*.png)
import os            # cambia de carpeta, crea carpetas y mueve archivos
import subprocess    # ejecuta los otros programas
import sys           # da la ruta del Python que se está usando

from comun import CPP_BIN, CPP_SRC   # nombres del ejecutable y del código C++

PY = sys.executable  # el mismo Python que ejecuta este script
# Rutas de ejemplo de las que se dibuja el globo
RUTAS_EJEMPLO = [("MAD", "SYD"), ("MAD", "JFK"), ("VLC", "HNL"), ("EZE", "NRT"), ("GKA", "YPO")]
SALIDA = "resultados"   # carpeta donde se guardan los resultados


def paso(titulo):
  """Imprime un título entre líneas de '=' para separar cada paso en la terminal."""
  
  print("\n" + "=" * 70 + f"\n{titulo}\n" + "=" * 70, flush=True)


def ejecutar(orden):
  """Muestra la orden y la ejecuta; si falla, el script se para con un error."""
  
  print("$", " ".join(orden), flush=True)
  subprocess.run(orden, check=True)


def main():
  # Se coloca en la carpeta del proyecto, aunque se lance desde otro sitio
  os.chdir(os.path.dirname(os.path.abspath(__file__)))
  os.makedirs(SALIDA, exist_ok=True)   # crea resultados/ si no existe

  paso("1. Compilar el programa C++")
  ejecutar(["g++", "-O2", "-std=c++17", "-o", CPP_BIN, CPP_SRC])

  paso("2. Diagnóstico de los datos originales")
  ejecutar([PY, "diagnostico.py"])     # cuenta los problemas de los datos

  paso("3. Preprocesamiento (clean_airports.dat y clean_routes.dat)")
  ejecutar([PY, "preprocess.py"])      # limpia los datos y genera los clean_*.dat

  paso("4. Ruta con menos vuelos: MAD -> SYD (programa C++)")
  ejecutar([CPP_BIN, "MAD", "SYD"])    # ejemplo de BFS en la terminal

  paso("5. Globos de las rutas de ejemplo")
  for o, d in RUTAS_EJEMPLO:           # un globo (HTML y PNG) por cada ruta de ejemplo
    ejecutar([PY, "mapa_rutas.py", o, d])

  paso("6. Experimento y gráficas")
  ejecutar([PY, "analisis.py", "2000", "42", "MAD"])   # 2000 pares, semilla 42, alcance desde MAD

  # Mueve los resultados a la carpeta resultados/
  for patron in ("globo_*.html", "globo_*.png", "grafica_*.png", "experimento.csv", "alcance_*.csv"):
    for archivo in glob.glob(patron):
      os.replace(archivo, os.path.join(SALIDA, archivo))   # sobrescribe si ya existía
  paso(f"Terminado. Resultados en la carpeta '{SALIDA}/'")
  for archivo in sorted(os.listdir(SALIDA)):   # lista lo que se ha generado
    print("  ", archivo)


if __name__ == "__main__":   # solo se ejecuta si se llama directamente
  main()
