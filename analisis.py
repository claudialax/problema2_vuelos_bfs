"""
analisis.py — Experimentación con las variantes de BFS implementadas en C++ (T4).

1. Ejecuta ./bfs_vuelos --experimento N SEMILLA  (pares origen/destino aleatorios,
   semilla fija => mismos pares y mismos resultados en cualquier ordenador)
2. Ejecuta ./bfs_vuelos --desde AEROPUERTO        (alcance por número de vuelos)
3. Guarda los CSV y genera las gráficas:
     grafica_vuelos.png      ¿cuántos vuelos hacen falta entre dos aeropuertos al azar?
     grafica_nodos.png       coste: nodos explorados por BFS completa / temprana / desempate
     grafica_km_extra.png    km de más de la ruta BFS clásica frente a la de desempate
     grafica_alcance_XXX.png aeropuertos alcanzables desde XXX con k vuelos

Uso:  python3 analisis.py [N] [SEMILLA] [AEROPUERTO]     (por defecto 2000 42 MAD)
"""

import csv                                   # lee los CSV que escribe el C++
import subprocess                            # ejecuta el programa C++ desde Python
import sys                                   # lee los argumentos de la terminal
from collections import Counter, defaultdict # cuenta valores y agrupa datos

import matplotlib

matplotlib.use("Agg")                        # dibuja en archivos PNG, sin abrir las ventanas
import matplotlib.pyplot as plt              # dibuja las gráficas
import numpy as np                           # calcula medias y medianas y opera con listas
from matplotlib.ticker import FuncFormatter  # da formato a los números de los ejes

from comun import CPP_BIN, asegurar_binario  # trae la ruta del ejecutable C++ y la función que lo compila


# Colores de las gráficas: azul, naranja y verde (uno por variante de BFS)
C1, C2, C3 = "#257de0", "#f47230", "#00b894"
GRIS = "#9aa3ad"                             # para "sin camino" y líneas de referencia
TEXTO, TEXTO_2 = "#191919", "#666666"        # texto principal y texto secundario


def num(x, decimales=0):
  """Número a la española: 2000 -> '2.000', 3.94 -> '3,94'."""
  
  texto = f"{x:,.{decimales}f}"              # formato inglés: 2,000.00
  # Intercambia comas y puntos: 2,000.00 -> 2.000,00 para pasarlo a formato español
  return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def estilo(ax, titulo, xlabel, ylabel):
  """Aplica el mismo aspecto a todas las gráficas (título, ejes y cuadrícula)."""
  
  ax.set_title(titulo, loc="left", fontsize=13, fontweight="bold", color=TEXTO, pad=12)
  ax.set_xlabel(xlabel, color=TEXTO_2)
  ax.set_ylabel(ylabel, color=TEXTO_2)
  ax.grid(axis="y", color="#e5e7eb", linewidth=0.8)   # líneas horizontales suaves
  ax.set_axisbelow(True)                              # la cuadrícula queda detrás de las barras
  for lado in ("top", "right"):                       # quita los bordes de arriba y derecha
    ax.spines[lado].set_visible(False)
  for lado in ("left", "bottom"):                     # bordes de abajo e izquierda en gris
    ax.spines[lado].set_color("#d0d5db")
  ax.tick_params(colors=TEXTO_2)
  ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: num(v)))  # eje Y en formato español


def ejecutar(args, salida_csv):
  """Ejecuta el programa C++ con unos argumentos, guarda su salida en un CSV y la devuelve."""
  
  # Lanza ./bfs_vuelos con los argumentos y captura lo que imprime
  proc = subprocess.run([CPP_BIN] + args, text=True, capture_output=True, check=True)
  with open(salida_csv, "w", encoding="utf-8") as f:  # guarda la salida (CSV) en un archivo
    f.write(proc.stdout)
  if proc.stderr.strip():                             # el C++ escribe un resumen por stderr
    print(proc.stderr.strip())
  with open(salida_csv, encoding="utf-8") as f:       # lee el CSV: una fila = un diccionario
    return list(csv.DictReader(f))


def grafica_vuelos(filas, n):
  """Gráfica 1: cuántos pares necesitan 1, 2, 3... vuelos (y cuántos no tienen camino)."""
  
  cuenta = Counter(int(f["vuelos"]) for f in filas)  # nº de pares para cada nº de vuelos
  sin_camino = cuenta.pop(-1, 0)                     # -1 significa "no hay camino"
  ks = sorted(cuenta)                                # nº de vuelos que aparecen: 1, 2, 3...
  fig, ax = plt.subplots(figsize=(8, 4.6))
  etiquetas = [str(k) for k in ks] + ["sin camino"]
  valores = [cuenta[k] for k in ks] + [sin_camino]
  colores = [C1] * len(ks) + [GRIS]                  # "sin camino" en gris
  barras = ax.bar(etiquetas, valores, color=colores, width=0.7)
  for b, v in zip(barras, valores):                  # escribe el % encima de cada barra
    ax.annotate(f"{num(100 * v / n, 1)} %", (b.get_x() + b.get_width() / 2, v), xytext=(0, 3),
                textcoords="offset points", ha="center", fontsize=9, color=TEXTO)
                
  # Media de vuelos, solo de los pares que tienen camino
  media = np.mean([int(f["vuelos"]) for f in filas if int(f["vuelos"]) > 0])
  estilo(ax, f"Menor número de vuelos entre {num(n)} pares aleatorios de aeropuertos",
         "Vuelos necesarios", "Pares de aeropuertos")
  ax.text(0.99, 0.95, f"Media (pares con camino): {num(media, 2)} vuelos", transform=ax.transAxes,
          ha="right", va="top", fontsize=10, color=TEXTO_2)
  fig.tight_layout()
  fig.savefig("grafica_vuelos.png", dpi=160)         # guarda la imagen
  plt.close(fig)


def grafica_nodos(filas, total_nodos):
  """Gráfica 2: nodos que explora cada variante de BFS, según los vuelos de la ruta."""
  
  # por_k[k] = (nodos BFS completa, nodos parada temprana, nodos desempate) de los pares con k vuelos
  por_k = defaultdict(lambda: ([], [], []))
  for f in filas:
    k = int(f["vuelos"])
    if k <= 0:                                       # sin camino: no se usa
      continue
    por_k[k][0].append(int(f["nodos_bfs_completa"]))
    por_k[k][1].append(int(f["nodos_bfs_temprana"]))
    por_k[k][2].append(int(f["nodos_desempate"]))
    
  # Solo se dibujan los nº de vuelos con al menos 5 pares (con menos, la media no es fiable)
  ks = sorted(k for k in por_k if len(por_k[k][0]) >= 5)
  x = np.arange(len(ks))                             # posición de cada grupo de barras
  w = 0.27                                           # ancho de cada barra
  fig, ax = plt.subplots(figsize=(8.5, 4.8))
  series = [("BFS completa (clase)", C1, 0), ("BFS con parada temprana", C2, 1),
            ("BFS con desempate por km", C3, 2)]
            
  for i, (nombre, color, j) in enumerate(series):    # una barra por variante, una al lado de otra
    medias = [np.mean(por_k[k][j]) for k in ks]
    ax.bar(x + (i - 1) * w, medias, width=w - 0.03, color=color, label=nombre)
    
  # Línea discontinua con el total de aeropuertos del grafo (el máximo posible)
  ax.axhline(total_nodos, color=GRIS, linestyle="--", linewidth=1)
  ax.text(x[-1] + 0.45, total_nodos, f"  {num(total_nodos)} aeropuertos", va="bottom", ha="right", fontsize=9, color=TEXTO_2)
  ax.set_xticks(x, [str(k) for k in ks])
  estilo(ax, "Nodos explorados (media) según la longitud de la ruta mínima",
         "Vuelos de la ruta mínima", "Nodos extraídos de la cola")
  ax.set_ylim(0, total_nodos * 1.2)                  # deja hueco arriba para la leyenda
  ax.legend(frameon=False, fontsize=9, loc="upper left", ncol=3)
  fig.tight_layout()
  fig.savefig("grafica_nodos.png", dpi=160)
  plt.close(fig)


def grafica_km_extra(filas):
  """Gráfica 3: % de km de más que recorre la ruta de la BFS clásica frente a la de desempate."""
  
  extra = []
  for f in filas:
    if int(f["vuelos"]) >= 2:                        # con 1 vuelo solo hay una ruta posible
      a, b = float(f["km_bfs"]), float(f["km_desempate"])
      extra.append(100.0 * (a - b) / b if b > 0 else 0.0)   # % de km de más
  extra = np.array(extra)
  fig, ax = plt.subplots(figsize=(8, 4.6))
  
  # Histograma en tramos de 2,5 %; los valores mayores de 100 % se juntan en la última barra
  ax.hist(np.clip(extra, 0, 100), bins=np.arange(0, 102.5, 2.5), color=C1, edgecolor="white",
          linewidth=1.5)
  estilo(ax, "Km de más que recorre la ruta BFS clásica frente a la de desempate",
         "Distancia extra (%)  ·  valores > 100 % agrupados en 100", "Pares de aeropuertos")
  iguales = np.mean(extra < 0.05) * 100              # % de pares en los que ambas rutas miden igual
  ax.text(0.99, 0.95,
          f"Misma distancia: {num(iguales)} % de los pares\n"
          f"Mediana: {num(np.median(extra), 1)} %   ·   Media: {num(np.mean(extra), 1)} %",
          transform=ax.transAxes, ha="right", va="top", fontsize=10, color=TEXTO_2)
  fig.tight_layout()
  fig.savefig("grafica_km_extra.png", dpi=160)
  plt.close(fig)
  return extra                                       # se devuelve para imprimir el resumen


def grafica_alcance(filas, aeropuerto):
  """Gráfica 4: cuántos aeropuertos hay a 1, 2, 3... vuelos del aeropuerto elegido."""
  
  ks = [int(f["vuelos"]) for f in filas][1:]         # el nivel 0 es el propio aeropuerto
  vals = [int(f["aeropuertos"]) for f in filas][1:]  # aeropuertos en cada nivel de la BFS
  acumulado = np.cumsum(vals)                        # total alcanzado hasta cada nivel
  fig, ax = plt.subplots(figsize=(8, 4.6))
  barras = ax.bar([str(k) for k in ks], vals, color=C1, width=0.7)
  for b, v, acc in zip(barras, vals, acumulado):     # escribe el valor y el acumulado encima
    ax.annotate(f"{num(v)}\n(acum. {num(acc)})", (b.get_x() + b.get_width() / 2, v), xytext=(0, 3),
                textcoords="offset points", ha="center", fontsize=8.5, color=TEXTO)
  ax.set_ylim(0, max(vals) * 1.22)                   # deja hueco arriba para los textos
  estilo(ax, f"Aeropuertos alcanzables desde {aeropuerto} con exactamente k vuelos",
         "k (vuelos mínimos)", "Aeropuertos")
  fig.tight_layout()
  fig.savefig(f"grafica_alcance_{aeropuerto}.png", dpi=160)
  plt.close(fig)


def main():
	
  # Argumentos opcionales: nº de pares, semilla y aeropuerto (por defecto 2000, 42 y MAD)
  n = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
  semilla = int(sys.argv[2]) if len(sys.argv) > 2 else 42
  aeropuerto = sys.argv[3].upper() if len(sys.argv) > 3 else "MAD"
  asegurar_binario()                                 # compila el C++ si hace falta

  # El C++ hace todos los cálculos con BFS; Python solo los guarda y los dibuja
  filas = ejecutar(["--experimento", str(n), str(semilla)], "experimento.csv")
  alcance = ejecutar(["--desde", aeropuerto], f"alcance_{aeropuerto}.csv")
  with open("clean_airports.dat", encoding="utf-8") as f:
    total_nodos = sum(1 for _ in f) - 1              # nº de aeropuertos (sin la cabecera)

  # Genera las cuatro gráficas
  grafica_vuelos(filas, n)
  grafica_nodos(filas, total_nodos)
  extra = grafica_km_extra(filas)
  grafica_alcance(alcance, aeropuerto)

  # Resumen en la terminal (son los números que aparecen en la memoria)
  con_camino = [f for f in filas if int(f["vuelos"]) > 0]   # pares que tienen ruta
  def media(col, fs=con_camino):                    # media de una columna del CSV
    return np.mean([float(f[col]) for f in fs])
  print(f"\nPares: {n}  (semilla {semilla})")
  print(f"Con camino: {len(con_camino)} ({100 * len(con_camino) / n:.1f}%)")
  print(f"Vuelos mínimos: media {media('vuelos'):.2f}, máximo {max(int(f['vuelos']) for f in filas)}")
  print(f"Rutas mínimas distintas por par: mediana "
        f"{np.median([int(f['rutas_minimas']) for f in con_camino]):.0f}")
  print(f"Nodos explorados (media): completa {media('nodos_bfs_completa'):.0f}, "
        f"temprana {media('nodos_bfs_temprana'):.0f}, desempate {media('nodos_desempate'):.0f}")
  print(f"Tiempo medio (µs): completa {media('us_bfs_completa'):.1f}, "
        f"temprana {media('us_bfs_temprana'):.1f}, desempate {media('us_desempate'):.1f}")
  print(f"Km extra de la BFS clásica (rutas de >=2 vuelos): mediana {np.median(extra):.1f}%, "
        f"media {np.mean(extra):.1f}%")
  print("Generadas: experimento.csv, alcance_*.csv, grafica_vuelos.png, grafica_nodos.png, "
        f"grafica_km_extra.png, grafica_alcance_{aeropuerto}.png")


if __name__ == "__main__":                           # solo se ejecuta si se llama directamente
  main()
