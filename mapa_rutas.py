"""
mapa_rutas.py — Calcula (con el C++) y dibuja en un globo terráqueo la ruta con menor número de vuelos.

El cálculo de la ruta lo hace el programa C++ (bfs_vuelos), que este script compila
si hace falta y ejecuta. Genera dos archivos con la misma vista:

  globo_MAD_SYD.html   globo 3D interactivo: gira solo, se puede arrastrar y hacer zoom.
                       Se abre con doble clic en cualquier navegador; funciona sin
                       internet (lleva d3 y los países dentro).
  globo_MAD_SYD.png    imagen del globo para la memoria (PDF).

Uso:
  python3 mapa_rutas.py MAD SYD
  python3 mapa_rutas.py            (pregunta origen y destino)

Detalles del dibujo:
  - Cada vuelo se dibuja como un arco de círculo máximo: la trayectoria más corta sobre
    la esfera, aproximadamente la que sigue un avión.
  - Si hay varias rutas con el mínimo de vuelos, se dibuja la de menos km (variante
    "BFS con desempate" del programa C++).
  - Países: Natural Earth 1:50m (dominio público), archivo paises.geojson.
"""

import json   # lee el archivo de países y pasa los datos al HTML
import math   # aporta las funciones trigonométricas para los cálculos sobre la esfera
import sys    # lee los argumentos y termina el programa si hay un error

# Trae de comun.py las funciones que leen aeropuertos, ejecutan el C++, calculan distancias y dan formato a los números
from comun import cargar_aeropuertos, cpp_clave_valor, haversine_km, miles, plural

PAISES_FILE = "paises.geojson"   # contorno de los países
D3_FILE = "d3.v7.min.js"         # librería d3 que dibuja el globo del HTML

# Colores (los mismos en el HTML y en el PNG)
FONDO = "#0f1b2d"        # fondo
OCEANO = "#1d3352"       # océano
TIERRA = "#3d5a80"       # países
RETICULA = "#2a4468"     # líneas de latitud y longitud
PUNTOS = "#8fb3dd"       # resto de aeropuertos
RUTA = "#ffb347"         # línea de la ruta
RUTA_BORDE = "#ff8c1a"   # borde de los puntos de la ruta
TEXTO = "#ffffff"        # texto principal
TEXTO_2 = "#9fb0c4"      # texto secundario
TEXTO_3 = "#7f93ab"      # pie de página


# =========================================================================== datos
def calcular_ruta(origen, destino):
  """Ejecuta el C++ y devuelve (resultado, camino). Sale con un mensaje si no hay ruta."""
  
  res = cpp_clave_valor(origen, destino, "--maquina")   # el C++ hace la BFS
  estado = res.get("estado")
  # Casos en los que no hay ruta que dibujar: se para con un mensaje claro
  if estado == "no_existe":
    sys.exit(f"Código IATA desconocido: {res.get('desconocido', '?')}")
  if estado == "mismo":
    sys.exit("Origen y destino son el mismo aeropuerto (0 vuelos).")
  if estado == "sin_camino":
    sys.exit(f"No existe ninguna combinación de vuelos de {origen} a {destino}.")
  if estado != "ok":
    sys.exit("El programa C++ no devolvió un resultado válido.")
  # ruta_km es la ruta con menos vuelos y, entre ellas, la de menos km ("MAD,DXB,SYD")
  return res, res["ruta_km"].split(",")


def a_vector(lat, lon):
  """Convierte latitud y longitud en un punto (x, y, z) de una esfera de radio 1."""
  
  la, lo = math.radians(lat), math.radians(lon)
  return (math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la))


def arco(lat1, lon1, lat2, lon2, puntos=64):
  """Puntos (lon, lat) del arco de círculo máximo entre dos aeropuertos."""
  
  a, b = a_vector(lat1, lon1), a_vector(lat2, lon2)
  # Ángulo entre los dos puntos vistos desde el centro de la Tierra
  w = math.acos(max(-1.0, min(1.0, sum(x * y for x, y in zip(a, b)))))
  res = []
  for i in range(puntos + 1):        # calcula puntos intermedios a lo largo del arco
    t = i / puntos                   # t va de 0 (origen) a 1 (destino)
    if w < 1e-9:                     # los dos puntos son el mismo
      p = a
    else:
      # Interpolación sobre la esfera: el punto avanza por la superficie, no en línea recta
      s1, s2 = math.sin((1 - t) * w) / math.sin(w), math.sin(t * w) / math.sin(w)
      p = tuple(s1 * x + s2 * y for x, y in zip(a, b))
    # Vuelve a pasar el punto (x, y, z) a longitud y latitud
    res.append((math.degrees(math.atan2(p[1], p[0])), math.degrees(math.asin(max(-1, min(1, p[2]))))))
  return res


def centro_de_la_ruta(aeropuertos, camino):
  """Punto (lon, lat) hacia el que se orienta el globo: centro de los arcos de la ruta
  (media de los puntos sobre la esfera, con más peso para los vuelos más largos)."""
  
  sx = sy = sz = 0.0
  for u, v in zip(camino, camino[1:]):   # recorre cada vuelo (u -> v) de la ruta
    a, b = aeropuertos[u], aeropuertos[v]
    km = haversine_km(a["lat"], a["lon"], b["lat"], b["lon"])
    pts = arco(a["lat"], a["lon"], b["lat"], b["lon"], 32)
    for lon, lat in pts:                 # suma los puntos del arco, pesados por los km
      x, y, z = a_vector(lat, lon)
      sx, sy, sz = sx + x * km, sy + y * km, sz + z * km
  n = math.sqrt(sx * sx + sy * sy + sz * sz) or 1.0
  # Convierte la suma en longitud y latitud
  return math.degrees(math.atan2(sy, sx)), math.degrees(math.asin(sz / n))


def datos_ruta(aeropuertos, camino):
  """Lista con los datos de cada aeropuerto de la ruta y los km del vuelo que llega a él."""
  
  ruta = []
  for i, iata in enumerate(camino):
    a = aeropuertos[iata]
    # km desde el aeropuerto anterior (0 para el origen)
    km = 0.0 if i == 0 else haversine_km(aeropuertos[camino[i - 1]]["lat"],
                                         aeropuertos[camino[i - 1]]["lon"], a["lat"], a["lon"])
    ruta.append({"iata": iata, "ciudad": a["city"], "pais": a["country"], "nombre": a["name"],
                 "lon": a["lon"], "lat": a["lat"], "km": miles(km)})
  return ruta


def textos(aeropuertos, res, camino):
  """Título y subtítulo del globo, por ejemplo 'MAD → SYD: 2 vuelos'."""
  
  o, d = camino[0], camino[-1]
  vuelos = len(camino) - 1               # nº de vuelos = nº de aeropuertos - 1
  # km totales de la ruta: suma de los km de cada vuelo
  km_total = sum(haversine_km(aeropuertos[u]["lat"], aeropuertos[u]["lon"],
                              aeropuertos[v]["lat"], aeropuertos[v]["lon"])
                 for u, v in zip(camino, camino[1:]))
  titulo = f"{o} → {d}: {plural(vuelos, 'vuelo', 'vuelos')}"
  sub = (f"{aeropuertos[o]['city']} → {aeropuertos[d]['city']} · {miles(km_total)} km · "
         f"{plural(int(res['rutas_minimas']), 'ruta mínima', 'rutas mínimas')}")
  return titulo, sub


# ========================================================================= HTML
# Plantilla de la página del globo interactivo. Las palabras entre dobles guiones bajos
# son huecos que generar_html() rellena con los datos de la ruta, los colores, los países y d3.
PLANTILLA = r"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<title>__TITULO__</title>
<script>__D3__</script>
<style>
  html,body{margin:0;height:100%;background:__FONDO__;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:#efefef;overflow:hidden}
  #info{position:absolute;top:22px;left:26px;max-width:440px;pointer-events:none}
  h1{margin:0 0 6px;font-size:26px}
  .sub{color:__TEXTO2__;font-size:14px;margin-bottom:16px}
  #tramos{font-size:13.5px;line-height:1.8;color:#d8e1ec}
  #tramos b{color:#fff}
  #pie{position:absolute;bottom:16px;left:26px;color:__TEXTO3__;font-size:12px}
  #boton{position:absolute;bottom:12px;right:20px;background:#1d3352;color:#d8e1ec;border:1px solid #3d5a80;border-radius:6px;padding:6px 12px;font:inherit;font-size:12.5px;cursor:pointer}
  #tip{position:absolute;pointer-events:none;background:#fff;color:#191919;padding:6px 9px;border-radius:6px;font-size:12.5px;display:none;box-shadow:0 2px 8px rgba(0,0,0,.3)}
  svg{display:block;cursor:grab}
</style></head><body>
<div id="info"><h1>__TITULO__</h1><div class="sub">__SUB__</div><div id="tramos"></div></div>
<div id="pie">Arrastra para girar · rueda para acercar · doble clic para volver a centrar · ruta calculada con BFS en C++ · datos: OpenFlights, Natural Earth</div>
<button id="boton">Parar giro</button>
<div id="tip"></div>
<svg id="m"></svg>
<script>
const PAISES = __PAISES__;
const AEROS = __AEROS__;          // todos los aeropuertos [lon, lat]
const RUTA = __RUTA__;            // aeropuertos de la ruta, en orden
const CENTRO = __CENTRO__;        // [lon, lat] hacia el que mira el globo
const svg = d3.select("#m");
// Proyección ortográfica: dibuja la Tierra como una esfera vista desde lejos
const proj = d3.geoOrthographic().clipAngle(90);
const path = d3.geoPath(proj);
let W, H, R0, zoom = 1;
// Ajusta el tamaño y la posición del globo al tamaño de la ventana
function tam() {
  W = innerWidth; H = innerHeight; R0 = Math.min(W * 0.55, H) * 0.44;
  svg.attr("width", W).attr("height", H);
  proj.translate([W * 0.62, H / 2]).scale(R0 * zoom);
}
// Gira el globo para que mire al centro de la ruta
function centrar() { proj.rotate([-CENTRO[0], -CENTRO[1]]); }
tam(); centrar();

// Capas del dibujo, de abajo arriba: océano, retícula, países, aeropuertos, ruta, puntos y nombres
const esfera = svg.append("path").datum({type: "Sphere"}).attr("fill", "__OCEANO__");
const reticula = svg.append("path").datum(d3.geoGraticule10()).attr("fill", "none").attr("stroke", "__RETICULA__").attr("stroke-width", .5);
const paises = svg.append("g").selectAll("path").data(PAISES.features).join("path").attr("fill", "__TIERRA__").attr("stroke", "__OCEANO__").attr("stroke-width", .5);
const aeros = svg.append("path").datum({type: "MultiPoint", coordinates: AEROS}).attr("fill", "__PUNTOS__").attr("opacity", .55);
// Un tramo por vuelo; d3 lo dibuja como arco de círculo máximo
const tramos = RUTA.slice(1).map((b, i) => ({type: "LineString", coordinates: [[RUTA[i].lon, RUTA[i].lat], [b.lon, b.lat]]}));
const lineas = svg.append("g").selectAll("path").data(tramos).join("path").attr("fill", "none").attr("stroke", "__RUTA__").attr("stroke-width", 3.2).attr("stroke-linecap", "round");
// Círculos de los aeropuertos de la ruta (origen y destino, más grandes)
const puntos = svg.append("g").selectAll("circle").data(RUTA).join("circle")
  .attr("r", (d, i) => i == 0 || i == RUTA.length - 1 ? 7 : 5.5).attr("fill", "#fff").attr("stroke", "__RUTABORDE__").attr("stroke-width", 2.5);
// Códigos IATA junto a cada aeropuerto de la ruta
const etiquetas = svg.append("g").selectAll("text").data(RUTA).join("text").text(d => d.iata)
  .attr("fill", "#fff").attr("font-size", 13).attr("font-weight", 700).attr("dx", 10).attr("dy", -8)
  .style("paint-order", "stroke").attr("stroke", "__FONDO__").attr("stroke-width", 3).style("pointer-events", "none");
const puntosAeros = d3.geoPath(proj).pointRadius(1.1);

// Indica si un aeropuerto está en la cara visible del globo
function visible(d) { const r = proj.rotate(); return d3.geoDistance([d.lon, d.lat], [-r[0], -r[1]]) < Math.PI / 2; }
// Vuelve a dibujar todo con la rotación y el zoom actuales
function dibujar() {
  esfera.attr("d", path); reticula.attr("d", path); paises.attr("d", path); lineas.attr("d", path);
  aeros.attr("d", puntosAeros);
  puntos.attr("cx", d => proj([d.lon, d.lat])[0]).attr("cy", d => proj([d.lon, d.lat])[1]).attr("display", d => visible(d) ? null : "none");
  etiquetas.attr("x", d => proj([d.lon, d.lat])[0]).attr("y", d => proj([d.lon, d.lat])[1]).attr("display", d => visible(d) ? null : "none");
}
dibujar();

// giro automático, arrastre, zoom y doble clic para volver a centrar
let girando = true;
const boton = d3.select("#boton");
function ponerGiro(v) { girando = v; boton.text(v ? "Parar giro" : "Girar"); }
boton.on("click", () => ponerGiro(!girando));
// Arrastrar con el ratón gira el globo (y para el giro automático)
svg.call(d3.drag().on("start", () => ponerGiro(false)).on("drag", e => {
  const r = proj.rotate(), k = 75 / proj.scale();
  proj.rotate([r[0] + e.dx * k, Math.max(-85, Math.min(85, r[1] - e.dy * k))]); dibujar();
}));
// La rueda del ratón acerca o aleja (entre 0,7 y 8 veces)
svg.call(d3.zoom().scaleExtent([0.7, 8]).on("zoom", e => { zoom = e.transform.k; proj.scale(R0 * zoom); dibujar(); })).on("dblclick.zoom", null);
svg.on("dblclick", () => { ponerGiro(false); centrar(); dibujar(); });
addEventListener("resize", () => { tam(); dibujar(); });
// En cada fotograma, si está girando, avanza un poco la rotación
d3.timer(() => { if (girando) { const r = proj.rotate(); proj.rotate([r[0] + 0.06, r[1]]); dibujar(); } });

// Al pasar el ratón por un aeropuerto de la ruta, muestra su nombre, ciudad y país
const tip = d3.select("#tip");
puntos.on("mousemove", (e, d) => tip.style("display", "block").style("left", e.pageX + 14 + "px").style("top", e.pageY - 10 + "px")
  .html(`<b>${d.iata}</b> · ${d.nombre}<br>${d.ciudad} (${d.pais})`)).on("mouseout", () => tip.style("display", "none"));

// Lista de vuelos del panel de la izquierda
d3.select("#tramos").html(RUTA.slice(1).map((b, i) =>
  `Vuelo ${i + 1}: <b>${RUTA[i].iata}</b> ${RUTA[i].ciudad} → <b>${b.iata}</b> ${b.ciudad} · ${b.km} km`).join("<br>"));
</script></body></html>
"""


def generar_html(aeropuertos, res, camino, centro, salida):
  """Rellena la plantilla con los datos de la ruta y guarda el globo interactivo (HTML)."""
  
  titulo, sub = textos(aeropuertos, res, camino)
  with open(PAISES_FILE, encoding="utf-8") as f:   # contorno de los países
    paises = f.read()
  with open(D3_FILE, encoding="utf-8") as f:       # código de la librería d3
    d3 = f.read()
  # Qué texto va en cada hueco de la plantilla
  reemplazos = {
      "__TITULO__": titulo, "__SUB__": sub,
      "__FONDO__": FONDO, "__OCEANO__": OCEANO, "__TIERRA__": TIERRA, "__RETICULA__": RETICULA,
      "__PUNTOS__": PUNTOS, "__RUTABORDE__": RUTA_BORDE, "__RUTA__": RUTA,
      "__TEXTO2__": TEXTO_2, "__TEXTO3__": TEXTO_3,
  }
  html = PLANTILLA
  # primero los datos grandes con marcadores propios, para no confundirlos con los colores
  html = html.replace("const RUTA = __RUTA__;", "const RUTA = " + json.dumps(datos_ruta(aeropuertos, camino), ensure_ascii=False) + ";")
  html = html.replace("const CENTRO = __CENTRO__;", f"const CENTRO = [{centro[0]:.3f}, {centro[1]:.3f}];")
  html = html.replace("const AEROS = __AEROS__;", "const AEROS = " + json.dumps(
      [[round(a["lon"], 2), round(a["lat"], 2)] for a in aeropuertos.values()]) + ";")
  for k, v in reemplazos.items():                  # después, título y colores
    html = html.replace(k, v)
  html = html.replace("const PAISES = __PAISES__;", "const PAISES = " + paises + ";")
  html = html.replace("<script>__D3__</script>", "<script>" + d3 + "</script>")   # d3 al final
  with open(salida, "w", encoding="utf-8") as f:   # guarda la página
    f.write(html)


# ========================================================================== PNG
def generar_png(aeropuertos, res, camino, centro, salida):
  """Misma vista que el HTML, dibujada con matplotlib (proyección ortográfica propia)."""
  
  import matplotlib
  matplotlib.use("Agg")                        # dibuja en un archivo, sin abrir ventanas
  import matplotlib.pyplot as plt
  import matplotlib.patheffects as pe          # borde oscuro alrededor de los textos
  import numpy as np
  from matplotlib.collections import LineCollection, PolyCollection
  from matplotlib.patches import Circle

  lon0, lat0 = map(math.radians, centro)       # punto al que mira el globo

  def proyectar(lon, lat):
    """Proyección ortográfica centrada en (lon0, lat0): devuelve x, y y si el punto es visible."""
    
    lo, la = np.radians(lon), np.radians(lat)
    x = np.cos(la) * np.sin(lo - lon0)
    y = math.cos(lat0) * np.sin(la) - math.sin(lat0) * np.cos(la) * np.cos(lo - lon0)
    # Visible si está en la mitad de la esfera que mira hacia nosotros
    visible = math.sin(lat0) * np.sin(la) + math.cos(lat0) * np.cos(la) * np.cos(lo - lon0) >= 0
    return x, y, visible

  def densificar(anillo, paso=1.5):
    """Añade puntos a los lados largos de un polígono (para recortarlo bien en el borde del globo)."""
    
    a = np.asarray(anillo, dtype=float)
    out = [a[:1]]
    for p, q in zip(a[:-1], a[1:]):            # para cada lado del polígono
      n = int(max(abs(q[0] - p[0]), abs(q[1] - p[1])) // paso) + 1   # puntos que hacen falta
      t = np.linspace(0, 1, n + 1)[1:, None]
      out.append(p + (q - p) * t)              # puntos repartidos a lo largo del lado
    return np.vstack(out)

  # --- figura: panel de texto a la izquierda, globo a la derecha (como el HTML)
  ancho, alto = 14.0, 8.0                      # tamaño de la imagen en pulgadas
  fig = plt.figure(figsize=(ancho, alto), facecolor=FONDO)
  radio_px = min(ancho * 0.55, alto) * 0.44    # radio del globo
  lado = 2 * radio_px * 1.04
  # Zona del globo dentro de la figura (a la derecha, centrada en vertical)
  ax = fig.add_axes([(ancho * 0.62 - lado / 2) / ancho, (alto / 2 - lado / 2) / alto, lado / ancho, lado / alto])
  ax.set_xlim(-1.04, 1.04)
  ax.set_ylim(-1.04, 1.04)
  ax.set_aspect("equal")                       # para que el globo sea redondo
  ax.axis("off")                               # sin ejes

  # océano con un ligero degradado para dar volumen
  ax.add_patch(Circle((0, 0), 1, fc=OCEANO, ec="none", zorder=0))
  yy, xx = np.mgrid[-1:1:400j, -1:1:400j]
  luz = np.clip(1 - np.hypot(xx + 0.35, yy - 0.35) / 1.9, 0, 1)   # más luz arriba a la izquierda
  img = ax.imshow(np.dstack([np.ones_like(luz)] * 3 + [luz * 0.10]), extent=(-1, 1, -1, 1), zorder=4)
  img.set_clip_path(Circle((0, 0), 1, transform=ax.transData))    # solo dentro del círculo

  # retícula cada 10 grados
  lineas = []
  for lon in range(-180, 180, 10):             # meridianos
    lineas.append((np.full(181, float(lon)), np.linspace(-90, 90, 181)))
  for lat in range(-80, 90, 10):               # paralelos
    lineas.append((np.linspace(-180, 180, 361), np.full(361, float(lat))))
  for lon, lat in lineas:
    x, y, vis = proyectar(lon, lat)
    x, y = np.where(vis, x, np.nan), np.where(vis, y, np.nan)   # oculta la parte de detrás
    ax.plot(x, y, color=RETICULA, lw=0.5, zorder=1)

  # países: los puntos de la cara oculta se pegan al borde del globo
  with open(PAISES_FILE, encoding="utf-8") as f:
    geo = json.load(f)
  polis = []
  for feat in geo["features"]:                 # un país por feature
    g = feat["geometry"]
    # Un país puede ser un polígono o varios (islas)
    for poligono in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
      anillo = densificar(poligono[0])         # contorno exterior
      x, y, vis = proyectar(anillo[:, 0], anillo[:, 1])
      if not vis.any():                        # entero en la cara oculta: no se dibuja
        continue
      r = np.hypot(x, y)
      r[r == 0] = 1
      x, y = np.where(vis, x, x / r), np.where(vis, y, y / r)   # lleva los puntos ocultos al borde
      polis.append(np.column_stack([x, y]))
  ax.add_collection(PolyCollection(polis, facecolors=TIERRA, edgecolors=OCEANO, linewidths=0.45, zorder=2))

  # todos los aeropuertos
  lons = np.array([a["lon"] for a in aeropuertos.values()])
  lats = np.array([a["lat"] for a in aeropuertos.values()])
  x, y, vis = proyectar(lons, lats)
  ax.scatter(x[vis], y[vis], s=1.3, c=PUNTOS, alpha=0.55, edgecolors="none", zorder=3)   # solo los visibles

  # la ruta: arcos de círculo máximo (solo la parte de la cara visible)
  segs = []
  for u, v in zip(camino, camino[1:]):         # un arco por vuelo
    a, b = aeropuertos[u], aeropuertos[v]
    pts = np.array(arco(a["lat"], a["lon"], b["lat"], b["lon"], 120))
    x, y, vis = proyectar(pts[:, 0], pts[:, 1])
    xy = np.column_stack([np.where(vis, x, np.nan), np.where(vis, y, np.nan)])
    segs.append(xy)
  for xy in segs:
    ax.plot(xy[:, 0], xy[:, 1], color=RUTA, lw=3.0, solid_capstyle="round", zorder=5)

  # aeropuertos de la ruta y etiquetas (evitando que se solapen)
  fig.canvas.draw()                            # hace falta para medir el tamaño de los textos
  rend = fig.canvas.get_renderer()
  ocupadas = []                                # zonas que ya tienen una etiqueta
  for i, iata in enumerate(camino):
    a = aeropuertos[iata]
    x, y, vis = proyectar(np.array([a["lon"]]), np.array([a["lat"]]))
    if not vis[0]:                             # en la cara oculta: no se dibuja
      continue
    extremo = i in (0, len(camino) - 1)        # origen o destino: punto más grande
    ax.scatter(x, y, s=95 if extremo else 60, c="white", edgecolors=RUTA_BORDE, linewidths=2.2, zorder=7)
    # Prueba varias posiciones alrededor del punto hasta encontrar una libre
    for dx, dy in [(9, 7), (9, -14), (-9, 7), (-9, -14), (14, -3), (-14, -3), (0, 14), (0, -20),
                   (20, 14), (-20, 14), (20, -24), (-20, -24)]:
      t = ax.annotate(iata, (x[0], y[0]), textcoords="offset points", xytext=(dx, dy),
                      ha="left" if dx > 0 else ("right" if dx < 0 else "center"), fontsize=11,
                      fontweight="bold", color=TEXTO, zorder=8,
                      path_effects=[pe.withStroke(linewidth=3, foreground=FONDO)])
      caja = t.get_window_extent(rend)         # rectángulo que ocupa la etiqueta
      if not any(caja.overlaps(o) for o in ocupadas):   # no choca con ninguna: se queda
        ocupadas.append(caja)
        break
      t.remove()                               # choca: se quita y se prueba la siguiente posición
    else:   # no hay hueco libre: se pone igualmente, más pequeña
      ax.annotate(iata, (x[0], y[0]), textcoords="offset points", xytext=(8, 5), fontsize=8.5,
                  fontweight="bold", color=TEXTO, zorder=8,
                  path_effects=[pe.withStroke(linewidth=2.5, foreground=FONDO)])

  # panel de texto
  titulo, sub = textos(aeropuertos, res, camino)
  fig.text(0.026, 0.95, titulo, fontsize=21, fontweight="bold", color=TEXTO, va="top")
  fig.text(0.026, 0.895, sub, fontsize=11, color=TEXTO_2, va="top")
  ruta = datos_ruta(aeropuertos, camino)
  tam_letra = 11 if len(ruta) <= 6 else 9.5    # letra más pequeña si la ruta es larga
  rend = fig.canvas.get_renderer()

  def texto_mixto(x, y, piezas):
    """Escribe seguidas varias piezas (texto, negrita) en la misma línea."""
    
    for txt, negrita in piezas:
      t = fig.text(x, y, txt, fontsize=tam_letra, va="top", color=TEXTO if negrita else "#d8e1ec",
                   fontweight="bold" if negrita else "normal")
      # La siguiente pieza empieza donde termina esta
      x = fig.transFigure.inverted().transform(t.get_window_extent(rend))[1][0]

  y = 0.835
  for i in range(1, len(ruta)):                # una línea por vuelo: "Vuelo 1: MAD Madrid → DXB Dubai · 5.649 km"
    a, b = ruta[i - 1], ruta[i]
    texto_mixto(0.026, y, [(f"Vuelo {i}:  ", False), (a["iata"], True), (f" {a['ciudad']}  →  ", False),
                           (b["iata"], True), (f" {b['ciudad']}  ·  {b['km']} km", False)])
    y -= 0.042 if tam_letra == 11 else 0.036   # baja a la línea siguiente
  # Pie de página con el método y las fuentes de datos
  fig.text(0.026, 0.03, "Ruta calculada con BFS en C++ (entre las rutas con menos vuelos, la de menos km) · "
           "arcos de círculo máximo · datos: OpenFlights, Natural Earth", fontsize=8.5, color=TEXTO_3)
  fig.savefig(salida, dpi=150, facecolor=FONDO)   # guarda la imagen
  plt.close(fig)


# ========================================================================== main
def main():
  # Origen y destino: de la terminal o, si no se dan, se preguntan por teclado
  if len(sys.argv) >= 3:
    origen, destino = sys.argv[1], sys.argv[2]
  else:
    origen = input("Introduce aeropuerto origen (IATA): ")
    destino = input("Introduce aeropuerto destino (IATA): ")
  origen, destino = origen.strip().upper(), destino.strip().upper()   # admite minúsculas

  res, camino = calcular_ruta(origen, destino)     # el C++ calcula la ruta con BFS
  aeropuertos = cargar_aeropuertos()               # coordenadas y nombres de los aeropuertos
  centro = centro_de_la_ruta(aeropuertos, camino)  # hacia dónde mira el globo

  # Nombres de los archivos de salida, por ejemplo globo_MAD_SYD.html
  html = f"globo_{origen}_{destino}.html"
  png = f"globo_{origen}_{destino}.png"
  generar_html(aeropuertos, res, camino, centro, html)
  generar_png(aeropuertos, res, camino, centro, png)

  # Resumen en la terminal
  print(f"Menor número de vuelos: {res['vuelos']}  "
        f"({plural(int(res['rutas_minimas']), 'ruta mínima', 'rutas mínimas')})")
  print("Ruta:", " -> ".join(camino), f"[{miles(float(res['km_km']))} km]")
  print(f"Generados: {html} (ábrelo con el navegador) y {png}")


if __name__ == "__main__":   # solo se ejecuta si se llama directamente
  main()
