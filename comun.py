"""
comun.py — Funciones compartidas por mapa_rutas.py y analisis.py.

- Compila bfs_vuelos.cpp si hace falta y ejecuta el programa C++.
- Carga los aeropuertos limpios.
- Distancia ortodrómica (haversine).
Solo usa la biblioteca estándar de Python.
"""

import csv          # lee los archivos CSV
import io           # trata un texto como si fuera un archivo
import math         # aporta las funciones trigonométricas para la distancia
import os           # comprueba si existen los archivos y sus fechas
import subprocess   # ejecuta g++ y el programa C++ desde Python
import sys          # termina el programa con un mensaje de error

# Nombres de los archivos que usa el proyecto
AIRPORTS_FILE = "clean_airports.dat"   # aeropuertos limpios
ROUTES_FILE = "clean_routes.dat"       # rutas limpias
CPP_SRC = "bfs_vuelos.cpp"             # código fuente C++
CPP_BIN = "bfs_vuelos.exe" if os.name == "nt" else "./bfs_vuelos"   # ejecutable (Windows o Linux/macOS)


def asegurar_binario() -> None:
  """Compila bfs_vuelos.cpp si el ejecutable no existe o es más antiguo que el fuente."""
  
  # Si el ejecutable ya existe y está al día, no hace nada
  if os.path.isfile(CPP_BIN) and os.path.getmtime(CPP_BIN) >= os.path.getmtime(CPP_SRC):
    return
  orden = ["g++", "-O2", "-std=c++17", "-o", CPP_BIN, CPP_SRC]   # orden de compilación
  print("Compilando:", " ".join(orden))
  try:
    subprocess.run(orden, check=True)                # compila; si falla, salta al except
  except (OSError, subprocess.CalledProcessError):
    # No hay g++ o hay un error al compilar: se para y explica cómo hacerlo a mano
    sys.exit("No se pudo compilar. Compílalo a mano con:  " + " ".join(orden))


def cpp(*args) -> str:
  """Ejecuta el programa C++ con los argumentos dados y devuelve su salida estándar."""
  
  asegurar_binario()                                 # primero, que esté compilado
  
  # Ejecuta ./bfs_vuelos con los argumentos (pasados a texto) y captura lo que imprime
  proc = subprocess.run([CPP_BIN, *map(str, args)], text=True, capture_output=True)
  if proc.stderr.strip():                            # si el C++ escribe mensajes, se muestran
    print(proc.stderr.strip())
  return proc.stdout                                 # devuelve el resultado como texto


def cpp_csv(*args) -> list:
  """Ejecuta el programa C++ y lee su salida como CSV (lista de diccionarios)."""
  
  # Cada fila del CSV se convierte en un diccionario {columna: valor}
  return list(csv.DictReader(io.StringIO(cpp(*args))))


def cpp_clave_valor(*args) -> dict:
  """Ejecuta el programa C++ y lee su salida 'clave=valor' (modo --maquina)."""
  
  res = {}
  for linea in cpp(*args).splitlines():              # recorre la salida línea a línea
    if "=" in linea:
      k, v = linea.split("=", 1)                     # "vuelos=2" -> clave "vuelos", valor "2"
      res.setdefault(k.strip(), v.strip())           # guarda solo la primera vez que aparece
  return res


def cargar_aeropuertos() -> dict:
  """{iata: {lat, lon, name, city, country}} desde clean_airports.dat."""
  
  aeropuertos = {}
  with open(AIRPORTS_FILE, encoding="utf-8") as f:
    for r in csv.DictReader(f):                      # una fila por aeropuerto
      # Guarda los datos de cada aeropuerto usando su código IATA como clave
      aeropuertos[r["iata"]] = {"lat": float(r["lat"]), "lon": float(r["lon"]), "name": r["name"],
                                "city": r["city"], "country": r["country"]}
  return aeropuertos


def haversine_km(lat1, lon1, lat2, lon2) -> float:
  """Distancia ortodrómica en km (misma fórmula que distancia_km() en C++)."""
  
  # Pasa las coordenadas de grados a radianes
  la1, lo1, la2, lo2 = map(math.radians, (lat1, lon1, lat2, lon2))
  # Fórmula del haversine: distancia más corta entre dos puntos de una esfera
  h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
  return 2 * 6371.0 * math.asin(math.sqrt(h))      # 6371 km = radio de la Tierra


def miles(x) -> str:
  """12345.6 -> '12.346' (separador de miles a la española)."""
  
  # Python pone comas en los miles (12,346); se cambian por puntos (12.346)
  return f"{x:,.0f}".replace(",", ".")


def plural(n, singular, plural_) -> str:
  """Escribe el número con la palabra en singular o plural: '1 vuelo', '2 vuelos'."""
  
  return f"{miles(n)} {singular if n == 1 else plural_}"
