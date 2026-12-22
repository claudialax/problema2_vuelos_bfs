"""
Script de diagnóstico previo para los datasets de OpenFlights (airports.dat y routes.dat).
Objetivo: Detectar datos nulos, códigos inválidos, auto-bucles, rutas duplicadas y nodos huérfanos
antes de realizar el preprocesamiento y construir el grafo para BFS.
"""

import csv                    # lee los archivos CSV
from collections import Counter  # cuenta cuántas veces aparece cada ruta

# Archivos de entrada originales
AIRPORTS_IN = "airports.dat"  # aeropuertos de OpenFlights
ROUTES_IN = "routes.dat"      # rutas de OpenFlights


def is_missing(val: str) -> bool:
  """Indica si un campo está vacío o es nulo (\\N o N)."""
  
  v = val.strip()             # quita los espacios del principio y del final
  return v == "" or v == r"\N" or v == "N"   # la r hace que \N se lea tal cual


def main():
	
  # --- Aeropuertos: cuenta los que no tienen un código IATA válido ---
  airports_total = 0          # aeropuertos leídos
  airports_sin_iata = 0       # aeropuertos sin código IATA válido
  iata_set = set()            # conjunto de códigos IATA válidos

  # Abre el archivo; errors="replace" evita que falle si hay algún carácter raro
  with open(AIRPORTS_IN, "r", encoding="utf-8", errors="replace") as f:
    for row in csv.reader(f):  # cada row es una lista con las columnas de una fila
      if len(row) < 5:        # fila incompleta o vacía: se salta
        continue
      airports_total += 1
      iata = row[4].strip()   # columna 4: código IATA
      if is_missing(iata) or len(iata) != 3:   # vacío, nulo o sin 3 letras
        airports_sin_iata += 1
      else:
        iata_set.add(iata)    # código válido: se guarda

  # --- Rutas: cuenta nulos, escalas, auto-bucles, aeropuertos desconocidos y duplicados ---
  routes_total = 0            # rutas leídas
  routes_nulos = 0            # rutas con origen o destino vacío o nulo
  routes_con_escalas = 0      # rutas que no son directas (columna Stops distinta de 0)
  routes_autobucle = 0        # rutas de un aeropuerto a sí mismo
  routes_destino_desconocido = 0   # rutas con un aeropuerto que no está en iata_set
  route_counts = Counter()    # cuántas veces aparece cada pareja (origen, destino)

  with open(ROUTES_IN, "r", encoding="utf-8", errors="replace") as f:
    for row in csv.reader(f):
      if len(row) < 5:        # fila incompleta: se salta
        continue
      routes_total += 1
      src = row[2].strip()    # columna 2: IATA de origen
      dst = row[4].strip()    # columna 4: IATA de destino

      if is_missing(src) or is_missing(dst):   # origen o destino nulo: no se revisa más
        routes_nulos += 1
        continue
      if len(row) > 7 and row[7].strip() != "0":   # columna 7: número de escalas
        routes_con_escalas += 1
      if src == dst:          # va y vuelve al mismo aeropuerto
        routes_autobucle += 1
      if src not in iata_set or dst not in iata_set:   # aeropuerto que no está en airports.dat
        routes_destino_desconocido += 1
      route_counts[(src, dst)] += 1   # suma una aparición de esta ruta

  # --- Duplicados y aeropuertos huérfanos ---
  # Suma las repeticiones de más: si una ruta aparece 3 veces, cuenta 2 duplicadas
  duplicadas = sum(cnt - 1 for cnt in route_counts.values() if cnt > 1)
  # Junta todos los aeropuertos que salen como origen o destino en alguna ruta
  conectados = {s for s, _ in route_counts} | {d for _, d in route_counts}
  # Aeropuertos válidos que no aparecen en ninguna ruta
  huerfanos = len(iata_set - conectados)

  # Muestra el resumen del diagnóstico
  print(f"Aeropuertos leídos: {airports_total}")
  print(f"Aeropuertos sin IATA válido (3 letras): {airports_sin_iata}")
  print(f"Aeropuertos sin ninguna ruta (huérfanos entre IATA válidos): {huerfanos}")
  print("---")
  print(f"Rutas leídas: {routes_total}")
  print(f"Rutas con origen/destino nulo (\\N o vacío): {routes_nulos}")
  print(f"Rutas con escalas (no son un vuelo directo): {routes_con_escalas}")
  print(f"Auto-bucles (origen == destino): {routes_autobucle}")
  print(f"Rutas con aeropuerto no presente en IATA válidos: {routes_destino_desconocido}")
  print(f"Aristas duplicadas (mismo origen y destino): {duplicadas}")


if __name__ == "__main__":    # solo se ejecuta si se llama directamente
  main()
