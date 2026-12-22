"""
Script de preprocesamiento para los datasets de OpenFlights (airports.dat y routes.dat).
Objetivo: Filtrar y limpiar aeropuertos y rutas para generar clean_airports.dat y
clean_routes.dat de forma reproducible, dejando un grafo listo para BFS y mapas.
"""

import csv   # lee y escribe archivos CSV

# Archivos de entrada originales y archivos limpios de salida
AIRPORTS_IN = "airports.dat"         # aeropuertos de OpenFlights
ROUTES_IN = "routes.dat"             # rutas de OpenFlights
AIRPORTS_OUT = "clean_airports.dat"  # aeropuertos limpios (nodos del grafo)
ROUTES_OUT = "clean_routes.dat"      # rutas limpias (aristas del grafo)


def is_valid_code(code: str) -> bool:
  """Indica si un código existe y no está vacío ni es nulo (\\N o N)."""
  
  if not code:
    return False
  code = code.strip()                # quita los espacios del principio y del final
  return code != "" and code != r"\N" and code != "N"   # la r hace que \N se lea tal cual


def main():
  # --- Aeropuertos: guarda solo los que tienen ID, IATA de 3 letras y coordenadas válidas ---
  valid_airports = {}                # diccionario: código IATA -> datos del aeropuerto
  # Abre el archivo; errors="replace" evita que falle si hay algún carácter raro
  with open(AIRPORTS_IN, "r", encoding="utf-8", errors="replace") as f:
    for row in csv.reader(f):        # cada row es una lista con las columnas de una fila
      if len(row) < 8:               # hacen falta 8 columnas para llegar a la longitud (7)
        continue
      airport_id = row[0].strip()    # columna 0: ID del aeropuerto
      name = row[1].strip()          # columna 1: nombre
      city = row[2].strip()          # columna 2: ciudad
      country = row[3].strip()       # columna 3: país
      iata = row[4].strip()          # columna 4: código IATA

      if not is_valid_code(iata) or not is_valid_code(airport_id):   # sin IATA o sin ID: se descarta
        continue
      if len(iata) != 3:             # el código IATA debe tener 3 letras
        continue

      try:
        lat = float(row[6].strip())  # columna 6: latitud
        lon = float(row[7].strip())  # columna 7: longitud
      except ValueError:
        continue                     # coordenadas que no son números: se descarta

      valid_airports[iata] = (airport_id, name, city, country, lat, lon)   # aeropuerto válido

  # --- Rutas: quita nulas, con escalas, auto-bucles, aeropuertos desconocidos y duplicadas ---
  unique_routes = set()              # conjunto: no guarda elementos repetidos
  with open(ROUTES_IN, "r", encoding="utf-8", errors="replace") as f:
    for row in csv.reader(f):
      if len(row) < 8:               # hacen falta 8 columnas para llegar a las escalas (7)
        continue
      src = row[2].strip()           # columna 2: IATA de origen
      dst = row[4].strip()           # columna 4: IATA de destino
      stops = row[7].strip()         # columna 7: número de escalas (0 = vuelo directo)

      if not is_valid_code(src) or not is_valid_code(dst):   # origen o destino nulo
        continue
      if stops != "0":               # con escalas: son dos vuelos, no uno
        continue
      if src == dst:                 # va y vuelve al mismo aeropuerto
        continue
      if src not in valid_airports or dst not in valid_airports:   # aeropuerto no válido
        continue

      unique_routes.add((src, dst))  # guarda la ruta; si ya estaba, el conjunto no la repite

  # --- Aeropuertos huérfanos: se quedan solo los que aparecen en alguna ruta ---
  connected_airports = set()         # aeropuertos que tienen al menos una ruta
  for src, dst in unique_routes:
    connected_airports.add(src)
    connected_airports.add(dst)

  # Filtra los aeropuertos válidos y deja solo los conectados
  final_airports = {
      iata: info
      for iata, info in valid_airports.items()
      if iata in connected_airports
  }

  # --- Escritura: los archivos se ordenan para que salgan siempre idénticos ---
  # clean_airports.dat, ordenado por código IATA
  with open(AIRPORTS_OUT, "w", newline="", encoding="utf-8") as f:   # "w": crea o sobrescribe el archivo
    writer = csv.writer(f)
    writer.writerow(["iata", "airport_id", "name", "city", "country", "lat", "lon"])   # cabecera
    for iata in sorted(final_airports.keys()):   # en orden alfabético
      airport_id, name, city, country, lat, lon = final_airports[iata]
      writer.writerow([iata, airport_id, name, city, country, lat, lon])

  # clean_routes.dat, ordenado por origen y destino
  with open(ROUTES_OUT, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["source", "target"])   # cabecera
    for src, dst in sorted(unique_routes):  # en orden alfabético
      writer.writerow([src, dst])

  # Muestra cuántos aeropuertos y rutas quedan
  print(f"Aeropuertos finales (sin huérfanos): {len(final_airports)}")
  print(f"Rutas finales (directas, sin duplicados ni bucles): {len(unique_routes)}")


if __name__ == "__main__":   # solo se ejecuta si se llama directamente
  main()
