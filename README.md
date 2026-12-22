# Menor número de vuelos entre dos aeropuertos (BFS)

Actividad del tema 4 (Grafos) de **Algoritmos y Estructuras de Datos I** · Universidad de Murcia · curso 2026/27  
Problema 2: *dados dos aeropuertos, encontrar una ruta que use el menor número de vuelos posible.*

La red aérea mundial se modela como un **grafo dirigido** de 3.257 aeropuertos y 37.041 rutas directas (datos de [OpenFlights](https://openflights.org/data.html)). La ruta se calcula con una **búsqueda primero en anchura (BFS)** programada en C++ y se dibuja sobre un globo terráqueo.

![Ruta MAD -> SYD](resultados/globo_MAD_SYD.png)

De Madrid a Sídney hacen falta como mínimo **2 vuelos**. Hay 6 rutas distintas con 2 vuelos, y la más corta en km pasa por Dubái: `MAD -> DXB -> SYD`, con 17.693 km.

## Ver los globos interactivos sin instalar nada

Estos enlaces abren los globos en el navegador. Giran solos, se pueden arrastrar y se puede hacer zoom:

- [MAD -> SYD](https://claudialax.github.io/problema2_vuelos_bfs/resultados/globo_MAD_SYD.html) (Madrid a Sídney, 2 vuelos)
- [MAD -> JFK](https://claudialax.github.io/problema2_vuelos_bfs/resultados/globo_MAD_JFK.html) (Madrid a Nueva York, vuelo directo)
- [EZE -> NRT](https://claudialax.github.io/problema2_vuelos_bfs/resultados/globo_EZE_NRT.html) (Buenos Aires a Tokio, 2 vuelos)
- [VLC -> HNL](https://claudialax.github.io/problema2_vuelos_bfs/resultados/globo_VLC_HNL.html) (Valencia a Honolulu, 3 vuelos)
- [GKA -> YPO](https://claudialax.github.io/problema2_vuelos_bfs/resultados/globo_GKA_YPO.html) (Papúa Nueva Guinea a Canadá, 9 vuelos: la ruta más larga encontrada)

## Requisitos

- Un compilador de C++ (`g++`).
- Python 3 con `matplotlib` y `numpy`.
- Un navegador web para abrir el globo interactivo.

Los datos ya están incluidos en el repositorio y todo funciona sin conexión a internet.

## Instalación

**Linux (Ubuntu, Debian y similares):**

```bash
sudo apt install g++ python3 python3-matplotlib python3-numpy
```

**macOS:**

```bash
xcode-select --install                     # instala g++ y Python 3
python3 -m pip install -r requirements.txt # instala matplotlib y numpy
```

Después se descarga el repositorio (botón **Code → Download ZIP**, o `git clone`) y se entra en la carpeta.

## Uso

**Reproducir todo el proyecto con un solo comando:**

```bash
python3 ejecutar_todo.py
```

Compila el C++, analiza y limpia los datos, calcula la ruta MAD -> SYD, dibuja los globos de las rutas de ejemplo y repite el experimento. Los resultados se guardan en `resultados/`.

**Calcular y dibujar una ruta concreta:**

```bash
python3 mapa_rutas.py BCN LAX      # genera globo_BCN_LAX.html y globo_BCN_LAX.png
xdg-open globo_BCN_LAX.html        # en macOS: open globo_BCN_LAX.html
```

**Usar solo el programa C++:**

```bash
g++ -O2 -std=c++17 -o bfs_vuelos bfs_vuelos.cpp
./bfs_vuelos MAD SYD
```

```
Grafo: 3257 aeropuertos, 37041 rutas dirigidas

Menor numero de vuelos: 2
Rutas distintas con 2 vuelo(s): 6

Ruta: MAD -> BKK -> SYD   (17708 km, BFS clasica)
Ruta: MAD -> DXB -> SYD   (17693 km, la mas corta entre las de 2 vuelo(s))
```

Otros modos: `./bfs_vuelos --desde MAD` (aeropuertos alcanzables con k vuelos) y `./bfs_vuelos --experimento 2000 42` (experimento con pares aleatorios).

## Cómo funciona

**Modelo.** Los aeropuertos son los nodos y los vuelos directos, las aristas. El grafo es dirigido (que haya vuelo de A a B no implica que lo haya de B a A) y sin pesos: cada arista es un vuelo. Por eso el número de vuelos de una ruta es la longitud del camino. Se guarda con **listas de adyacencia**, porque hay muchas menos aristas que n² .

**BFS.** Recorre el grafo por niveles con una cola: primero los aeropuertos a 1 vuelo del origen, luego los que están a 2, etc. Así, la primera vez que llega al destino lo hace con el menor número de vuelos. El array `marca` guarda el padre de cada nodo (−1 = no visitado, 0 = raíz), y con él se reconstruye la ruta desde el destino. Coste: O(n + a).

Se implementan **tres variantes** para compararlas:

| Variante | Función | Qué hace |
|---|---|---|
| BFS completa | `bpa()` | La versión de clase: recorre todo lo alcanzable desde el origen |
| BFS con parada temprana | `bpa_hasta()` | Se detiene en cuanto descubre el destino |
| BFS con desempate por km | `bpa_desempate()` | Cuenta cuántas rutas tienen el mínimo de vuelos y elige la de menos km |

**Limpieza de los datos.** Se descartan los aeropuertos sin código IATA válido, las rutas con escalas, las rutas de un aeropuerto a sí mismo, las rutas a aeropuertos que no existen, las rutas repetidas y los aeropuertos sin ninguna ruta.

## Resultados

Experimento con **2.000 pares de aeropuertos al azar** (semilla 42):

| Pregunta | Respuesta |
|---|---|
| ¿Cuántos vuelos hacen falta en general? | De media 3,94. Lo habitual son 3 o 4, y el máximo, 9. El 2,9 % de los pares no tiene ruta |
| ¿A dónde se llega desde Madrid? | A 3.209 de 3.256 aeropuertos, el 86 % de ellos con 3 vuelos o menos |
| ¿Cuánto ahorran las variantes? | La parada temprana explora unas 6 veces menos nodos que la BFS completa |
| ¿Importa qué ruta mínima se elige? | Sí: la BFS clásica recorre de media un 20,5 % más de km que la de desempate |

| Variante | Nodos explorados (media) | Tiempo medio |
|---|---|---|
| BFS completa | 3.210 | 64,1 µs |
| BFS con parada temprana | 561 | 24,4 µs |
| BFS con desempate por km | 1.023 | 277,9 µs |

<p>
  <img src="resultados/grafica_vuelos.png" width="49%">
  <img src="resultados/grafica_alcance_MAD.png" width="49%">
  <img src="resultados/grafica_nodos.png" width="49%">
  <img src="resultados/grafica_km_extra.png" width="49%">
</p>

El análisis completo está en la memoria entregada (PDF).

## Estructura del repositorio

| Archivo | Función |
|---|---|
| `bfs_vuelos.cpp` | Núcleo en C++: grafo con listas de adyacencia y las tres variantes de BFS |
| `diagnostico.py` | Detecta los problemas de los datos originales |
| `preprocess.py` | Limpia los datos y genera `clean_airports.dat` y `clean_routes.dat` |
| `mapa_rutas.py` | Ejecuta el C++ y dibuja la ruta en un globo (HTML y PNG) |
| `analisis.py` | Experimento con pares aleatorios y gráficas |
| `comun.py` | Funciones compartidas: compilar y ejecutar el C++, leer datos y calcular distancias |
| `ejecutar_todo.py` | Reproduce todo el proyecto |
| `airports.dat`, `routes.dat` | Datos originales de OpenFlights |
| `clean_airports.dat`, `clean_routes.dat` | Datos limpios |
| `paises.geojson` | Contorno de los países (Natural Earth) |
| `d3.v7.min.js` | Librería d3, incluida para que el globo funcione sin internet |
| `resultados/` | Globos, gráficas y CSV generados por `ejecutar_todo.py` |

## Reproducibilidad

- Un solo comando, `python3 ejecutar_todo.py`, repite todo desde los datos originales.
- Los datos limpios se escriben ordenados, así que la BFS recorre los vecinos siempre en el mismo orden.
- El experimento usa `std::mt19937` con semilla fija (42): los pares son los mismos en cualquier ordenador.
- Lo único que cambia entre ordenadores son los tiempos.

## Uso de IA

Se usaron Gemini y Claude para escribir y mejorar el código, proponer las visualizaciones y revisar los datos. Todas las propuestas se ejecutaron y se comprobaron antes de aceptarlas. Los prompts y los errores detectados están en el apartado 6 de la memoria.

## Autoras

Claudia Lax Corbalán y Meryem Ziani · grupo de prácticas 1.2

## Referencias

- García Mateos, G. (2024). *Tema 4. Grafos* [Diapositivas de clase]. AED I, Universidad de Murcia.
- [OpenFlights](https://openflights.org/data.html): datos de aeropuertos y rutas.
- [Natural Earth](https://www.naturalearthdata.com): contorno de los países (dominio público).
- [D3.js](https://d3js.org): librería del globo interactivo.
