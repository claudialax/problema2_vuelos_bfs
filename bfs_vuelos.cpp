// =============================================================================
// bfs_vuelos.cpp — Problema 2: menor número de vuelos entre dos aeropuertos
// AED1 · Actividad del tema 4 (Grafos)
//
// Modelo:  grafo dirigido G = (V, A)
//          V = aeropuertos (código IATA)        -> clean_airports.dat
//          A = rutas directas origen -> destino -> clean_routes.dat
//          Todas las aristas pesan 1 (un vuelo), así que el camino con menos
//          aristas se obtiene con una Búsqueda Primero en Anchura (BFS / BPA).
//
// Variantes de BFS implementadas (para comparar en la experimentación):
//   1. bpa()            BPA clásica de clase: recorre todo lo alcanzable desde v.
//   2. bpa_hasta()      BPA con parada temprana: termina al descubrir la meta.
//   3. bpa_desempate()  BPA por niveles que además
//                         - cuenta cuántas rutas mínimas distintas existen, y
//                         - entre todas ellas elige la de menos kilómetros.
//
// Modos de uso:
//   ./bfs_vuelos                         pide origen y destino por teclado
//   ./bfs_vuelos MAD SYD                 ruta mínima (salida legible)
//   ./bfs_vuelos MAD SYD --maquina       misma ruta en formato clave=valor (Python)
//   ./bfs_vuelos --desde MAD             aeropuertos alcanzables con k vuelos
//   ./bfs_vuelos --experimento 2000 42   N pares aleatorios (semilla fija) -> CSV
//
// Compilar:  g++ -O2 -std=c++17 -o bfs_vuelos bfs_vuelos.cpp
//            (en Windows con MinGW: g++ -O2 -std=c++17 -o bfs_vuelos.exe bfs_vuelos.cpp)
// =============================================================================

#include <algorithm>      // find, remove, reverse
#include <cctype>         // isspace, toupper (para normalizar códigos)
#include <chrono>         // medir tiempos
#include <cmath>          // sin, cos, sqrt (distancia en km)
#include <cstdint>        // uint64_t (para contar rutas muy grandes)
#include <fstream>        // leer archivos
#include <iomanip>        // fijar el número de decimales al imprimir
#include <iostream>       // entrada y salida por terminal
#include <limits>         // infinito (km iniciales)
#include <queue>          // cola de la BFS
#include <random>         // generador aleatorio mt19937
#include <sstream>
#include <string>
#include <unordered_map>  // diccionario IATA -> número de nodo
#include <vector>

const char* ARCHIVO_AEROPUERTOS = "clean_airports.dat";   // nodos: aeropuertos limpios
const char* ARCHIVO_RUTAS = "clean_routes.dat";           // aristas: rutas limpias

// -----------------------------------------------------------------------------
// Datos de un aeropuerto (solo para mostrar resultados y medir kilómetros)
// -----------------------------------------------------------------------------
struct Aeropuerto {
  std::string nombre, ciudad, pais;
  double lat = 0.0, lon = 0.0;          // coordenadas en grados
  bool tiene_coords = false;            // false si no se pudieron leer las coordenadas
};

// -----------------------------------------------------------------------------
// Grafo dirigido con listas de adyacencia y nodos numerados de 1 a n
// -----------------------------------------------------------------------------
struct Grafo {
  int n = 0;                                      // número de nodos (aeropuertos)
  long long m = 0;                                // número de aristas (rutas)
  std::unordered_map<std::string, int> iata_a_id; // IATA -> ID (1..n)
  std::vector<std::string> id_a_iata = {""};      // ID -> IATA (índice 0 sin usar)
  std::vector<std::vector<int>> adj = {{}};       // adj[u] = destinos directos desde u
  std::vector<Aeropuerto> info = {{}};            // info[u] = datos del aeropuerto u

  // Devuelve el ID del aeropuerto o le asigna uno nuevo si aparece por primera vez
  int obtener_o_crear_nodo(const std::string& codigo) {
    auto it = iata_a_id.find(codigo);
    if (it != iata_a_id.end()) return it->second;   // ya existía: devuelve su ID
    int id = ++n;                                    // nuevo: recibe el siguiente número
    iata_a_id[codigo] = id;
    id_a_iata.push_back(codigo);
    adj.emplace_back();                              // lista de adyacencia vacía
    info.emplace_back();                             // datos vacíos (se rellenan después)
    return id;
  }

  // Devuelve el ID de un código IATA o 0 si no existe en el grafo
  int buscar(const std::string& codigo) const {
    auto it = iata_a_id.find(codigo);
    return it == iata_a_id.end() ? 0 : it->second;
  }

  // Añade la arista dirigida origen -> destino
  void agregar_ruta(const std::string& origen, const std::string& destino) {
    int u = obtener_o_crear_nodo(origen);
    int v = obtener_o_crear_nodo(destino);
    adj[u].push_back(v);                             // v pasa a ser adyacente de u
    ++m;
  }
};

// -----------------------------------------------------------------------------
// Utilidades
// -----------------------------------------------------------------------------

// Distancia ortodrómica (fórmula del haversine) en km entre los aeropuertos u y v
double distancia_km(const Grafo& g, int u, int v) {
  const Aeropuerto& a = g.info[u];
  const Aeropuerto& b = g.info[v];
  if (!a.tiene_coords || !b.tiene_coords) return 0.0;   // sin coordenadas no se puede medir
  const double R = 6371.0;                      // radio medio de la Tierra (km)
  const double rad = 3.14159265358979323846 / 180.0;   // para pasar de grados a radianes
  double dlat = (b.lat - a.lat) * rad;
  double dlon = (b.lon - a.lon) * rad;
  double h = std::sin(dlat / 2) * std::sin(dlat / 2) +
             std::cos(a.lat * rad) * std::cos(b.lat * rad) *
             std::sin(dlon / 2) * std::sin(dlon / 2);
  return 2 * R * std::asin(std::sqrt(h));      // distancia sobre la superficie de la Tierra
}

// Pasa un código a mayúsculas y quita espacios ("mad " -> "MAD")
std::string normalizar_codigo(std::string s) {
  s.erase(std::remove_if(s.begin(), s.end(), [](unsigned char c) { return std::isspace(c); }), s.end());   // quita espacios
  for (char& c : s) c = static_cast<char>(std::toupper(static_cast<unsigned char>(c)));
  return s;
}

// Separa una línea CSV respetando campos entre comillas ("Aeropuerto, Ciudad")
std::vector<std::string> separar_csv(const std::string& linea) {
  std::vector<std::string> campos;
  std::string actual;
  bool entre_comillas = false;          // true mientras se está dentro de "..."
  for (size_t i = 0; i < linea.size(); ++i) {
    char c = linea[i];
    if (entre_comillas) {
      if (c == '"' && i + 1 < linea.size() && linea[i + 1] == '"') { actual += '"'; ++i; }   // "" = una comilla
      else if (c == '"') entre_comillas = false;   // cierra las comillas
      else actual += c;                            // la coma dentro de comillas es texto
    } else if (c == '"') {
      entre_comillas = true;
    } else if (c == ',') {                         // coma fuera de comillas: termina el campo
      campos.push_back(actual);
      actual.clear();
    } else if (c != '\r') {                        // ignora el \r de los finales de línea de Windows
      actual += c;
    }
  }
  campos.push_back(actual);                        // último campo
  return campos;
}

// -----------------------------------------------------------------------------
// Carga de datos
// -----------------------------------------------------------------------------

// Lee clean_routes.dat (cabecera "source,target") y construye el grafo
bool cargar_rutas(const std::string& nombre_archivo, Grafo& g) {
  std::ifstream archivo(nombre_archivo);
  if (!archivo.is_open()) {
    std::cerr << "No se pudo abrir " << nombre_archivo << "\n";
    return false;
  }
  std::string linea;
  bool es_cabecera = true;
  while (std::getline(archivo, linea)) {           // lee el archivo línea a línea
    if (linea.empty()) continue;                   // salta líneas vacías
    if (es_cabecera) { es_cabecera = false; continue; }   // salta la cabecera
    std::vector<std::string> c = separar_csv(linea);
    if (c.size() >= 2 && !c[0].empty() && !c[1].empty()) g.agregar_ruta(c[0], c[1]);   // c[0] -> c[1]
  }
  return true;
}

// Lee clean_airports.dat (iata,airport_id,name,city,country,lat,lon) y rellena g.info.
// Solo añade datos a aeropuertos que ya están en el grafo; no crea nodos nuevos.
bool cargar_aeropuertos(const std::string& nombre_archivo, Grafo& g) {
  std::ifstream archivo(nombre_archivo);
  if (!archivo.is_open()) {
    std::cerr << "Aviso: no se pudo abrir " << nombre_archivo
              << " (se mostrarán rutas sin nombres ni km)\n";
    return false;
  }
  std::string linea;
  bool es_cabecera = true;
  while (std::getline(archivo, linea)) {
    if (linea.empty()) continue;
    if (es_cabecera) { es_cabecera = false; continue; }
    std::vector<std::string> c = separar_csv(linea);
    if (c.size() < 7) continue;                    // fila incompleta
    int id = g.buscar(c[0]);                       // c[0] = código IATA
    if (id == 0) continue;                         // no está en ninguna ruta: se ignora
    Aeropuerto& a = g.info[id];
    a.nombre = c[2];
    a.ciudad = c[3];
    a.pais = c[4];
    try {                                          // stod pasa texto a número
      a.lat = std::stod(c[5]);
      a.lon = std::stod(c[6]);
      a.tiene_coords = true;
    } catch (...) {                                // si no es un número, se queda sin coordenadas
      a.tiene_coords = false;
    }
  }
  return true;
}

// -----------------------------------------------------------------------------
// Búsqueda Primero en Anchura (BPA / BFS)
// marca[x] = padre de x en el árbol BFS (0 = raíz, -1 = no visitado)
// -----------------------------------------------------------------------------

// Inicializa marca[1..n] a -1 (no visitado)
void BorraMarcas(std::vector<int>& marca, int n) {
  for (int i = 1; i <= n; ++i) marca[i] = -1;
}

// Variante 1 — BPA clásica desde v: visita todo lo alcanzable.
// Devuelve el número de nodos extraídos de la cola (coste del recorrido).
int bpa(const Grafo& g, int v, std::vector<int>& marca) {
  std::queue<int> C;                 // cola de nodos pendientes
  int extraidos = 0;
  marca[v] = 0;                      // v es la raíz del árbol BFS
  C.push(v);
  while (!C.empty()) {
    int x = C.front();               // saca el primer nodo de la cola
    C.pop();
    ++extraidos;
    for (int y : g.adj[x]) {         // recorre los adyacentes de x (vuelos directos desde x)
      if (marca[y] == -1) {          // y no visitado
        marca[y] = x;                // x es el padre de y
        C.push(y);                   // y se visitará más tarde
      }
    }
  }
  return extraidos;
}

// Variante 2 — BPA con parada temprana: deja de buscar en cuanto descubre "meta".
// Es correcto parar ahí porque BFS descubre cada nodo por primera vez desde el
// nivel más bajo posible: el primer camino encontrado ya es mínimo.
int bpa_hasta(const Grafo& g, int v, int meta, std::vector<int>& marca) {
  // Igual que bpa(), pero termina al encontrar la meta
  std::queue<int> C;
  int extraidos = 0;
  marca[v] = 0;
  C.push(v);
  while (!C.empty()) {
    int x = C.front();
    C.pop();
    ++extraidos;
    for (int y : g.adj[x]) {
      if (marca[y] == -1) {
        marca[y] = x;                    // x es el padre de y
        if (y == meta) return extraidos;   // camino mínimo encontrado
        C.push(y);
      }
    }
  }
  return extraidos;
}

// Resultado de la variante 3
struct ResultadoDesempate {
  std::vector<int> nivel;              // nivel[x] = nº mínimo de vuelos hasta x (-1 = no visto)
  std::vector<int> padre;              // padre en la ruta mínima de menos km
  std::vector<double> km;              // km acumulados por esa ruta
  std::vector<std::uint64_t> cuenta;   // nº de rutas mínimas distintas hasta x
  int extraidos = 0;                   // nodos sacados de la cola
};

// Variante 3 — BPA por niveles con conteo de caminos mínimos y desempate por km.
// Si y está en el nivel d+1 y x en el nivel d, la arista x->y pertenece a algún
// camino mínimo. Como BFS saca de la cola todos los nodos del nivel d antes que
// los del nivel d+1, cuando y sale de la cola ya conoce TODOS sus predecesores
// mínimos: su cuenta y su mejor km son definitivos. Se para al terminar el nivel
// de la meta (no hace falta explorar más allá).
ResultadoDesempate bpa_desempate(const Grafo& g, int v, int meta) {
  ResultadoDesempate r;
  // Valores iniciales: nadie visitado, km infinitos y 0 rutas
  r.nivel.assign(g.n + 1, -1);
  r.padre.assign(g.n + 1, -1);
  r.km.assign(g.n + 1, std::numeric_limits<double>::infinity());
  r.cuenta.assign(g.n + 1, 0);

  std::queue<int> C;
  r.nivel[v] = 0;                    // el origen está a 0 vuelos
  r.padre[v] = 0;                    // y es la raíz
  r.km[v] = 0.0;
  r.cuenta[v] = 1;                   // hay 1 forma de llegar al origen
  C.push(v);
  while (!C.empty()) {
    int x = C.front();
    C.pop();
    if (r.nivel[meta] != -1 && r.nivel[x] >= r.nivel[meta]) break;  // nivel de la meta cerrado
    ++r.extraidos;
    for (int y : g.adj[x]) {
      if (r.nivel[y] == -1) {                     // primera vez que se ve y
        r.nivel[y] = r.nivel[x] + 1;              // un vuelo más que x
        C.push(y);
      }
      if (r.nivel[y] == r.nivel[x] + 1) {         // x es predecesor mínimo de y
        std::uint64_t suma = r.cuenta[y] + r.cuenta[x];   // las rutas a x también llegan a y
        r.cuenta[y] = (suma < r.cuenta[y]) ? UINT64_MAX : suma;  // satura en vez de desbordar
        double km_por_x = r.km[x] + distancia_km(g, x, y);   // km llegando a y por x
        if (km_por_x < r.km[y]) {                 // si es más corto, x pasa a ser el padre de y
          r.km[y] = km_por_x;
          r.padre[y] = x;
        }
      }
    }
  }
  return r;
}

// Reconstruye el camino origen -> meta subiendo por un vector de padres (0 = raíz)
std::vector<int> reconstruir(const std::vector<int>& padre, int meta) {
  std::vector<int> camino;
  for (int actual = meta; actual != 0; actual = padre[actual]) camino.push_back(actual);   // sube hasta la raíz
  std::reverse(camino.begin(), camino.end());      // lo da la vuelta: de origen a meta
  return camino;
}

// Suma los km de todos los vuelos de un camino
double km_camino(const Grafo& g, const std::vector<int>& camino) {
  double total = 0.0;
  for (size_t i = 0; i + 1 < camino.size(); ++i) total += distancia_km(g, camino[i], camino[i + 1]);
  return total;
}

// Escribe un camino con sus códigos IATA: "MAD -> DXB -> SYD"
std::string camino_a_texto(const Grafo& g, const std::vector<int>& camino, const char* sep) {
  std::string s;
  for (size_t i = 0; i < camino.size(); ++i) {
    if (i) s += sep;                               // separador entre códigos (no antes del primero)
    s += g.id_a_iata[camino[i]];
  }
  return s;
}

// -----------------------------------------------------------------------------
// Modo 1: ruta mínima entre dos aeropuertos
// -----------------------------------------------------------------------------
int modo_ruta(const Grafo& g, const std::string& origen_cod, const std::string& destino_cod, bool maquina) {
  int inicio = g.buscar(origen_cod);   // número de nodo del origen (0 si no existe)
  int meta = g.buscar(destino_cod);

  if (inicio == 0 || meta == 0) {        // algún código no existe en el grafo
    if (maquina) {
      std::cout << "estado=no_existe\n";
      if (inicio == 0) std::cout << "desconocido=" << origen_cod << "\n";
      if (meta == 0) std::cout << "desconocido=" << destino_cod << "\n";
    } else {
      if (inicio == 0) std::cout << "Error: el codigo IATA '" << origen_cod << "' no existe en el grafo.\n";
      if (meta == 0) std::cout << "Error: el codigo IATA '" << destino_cod << "' no existe en el grafo.\n";
    }
    return 2;
  }
  if (inicio == meta) {                  // origen y destino iguales
    if (maquina) std::cout << "estado=mismo\nvuelos=0\n";
    else std::cout << "Origen y destino son el mismo aeropuerto (0 vuelos).\n";
    return 0;
  }

  // Variante 2: BFS con parada temprana (ruta "clásica")
  std::vector<int> marca(g.n + 1);
  BorraMarcas(marca, g.n);
  auto t0 = std::chrono::steady_clock::now();   // empieza a medir el tiempo
  int extraidos_bfs = bpa_hasta(g, inicio, meta, marca);
  auto t1 = std::chrono::steady_clock::now();

  if (marca[meta] == -1) {                 // la BFS no llegó a la meta: no hay camino
    if (maquina) std::cout << "estado=sin_camino\nnodos_explorados=" << extraidos_bfs << "\n";
    else std::cout << "No existe camino de vuelos entre " << origen_cod << " y " << destino_cod << ".\n";
    return 1;
  }
  std::vector<int> ruta_bfs = reconstruir(marca, meta);   // ruta siguiendo los padres de marca

  // Variante 3: mismas rutas mínimas, desempatando por kilómetros
  ResultadoDesempate d = bpa_desempate(g, inicio, meta);
  auto t2 = std::chrono::steady_clock::now();
  std::vector<int> ruta_km = reconstruir(d.padre, meta);

  int vuelos = static_cast<int>(ruta_bfs.size()) - 1;   // nº de vuelos = nº de aeropuertos - 1
  double km_bfs = km_camino(g, ruta_bfs);
  double km_min = km_camino(g, ruta_km);
  // Tiempos en microsegundos
  double us_bfs = std::chrono::duration<double, std::micro>(t1 - t0).count();
  double us_des = std::chrono::duration<double, std::micro>(t2 - t1).count();

  // Salida para Python (mapa_rutas.py): una línea clave=valor por dato
  if (maquina) {
    std::cout << std::fixed << std::setprecision(1);
    std::cout << "estado=ok\n"
              << "origen=" << origen_cod << "\n"
              << "destino=" << destino_cod << "\n"
              << "vuelos=" << vuelos << "\n"
              << "rutas_minimas=" << d.cuenta[meta] << "\n"
              << "ruta_bfs=" << camino_a_texto(g, ruta_bfs, ",") << "\n"
              << "km_bfs=" << km_bfs << "\n"
              << "ruta_km=" << camino_a_texto(g, ruta_km, ",") << "\n"
              << "km_km=" << km_min << "\n"
              << "nodos_explorados_bfs=" << extraidos_bfs << "\n"
              << "nodos_explorados_desempate=" << d.extraidos << "\n"
              << "us_bfs=" << us_bfs << "\n"
              << "us_desempate=" << us_des << "\n";
    return 0;
  }

  // Salida legible para una persona
  std::cout << std::fixed << std::setprecision(0);
  std::cout << "Grafo: " << g.n << " aeropuertos, " << g.m << " rutas dirigidas\n\n";
  std::cout << "Menor numero de vuelos: " << vuelos << "\n";
  std::cout << "Rutas distintas con " << vuelos << " vuelo(s): " << d.cuenta[meta] << "\n\n";
  std::cout << "Ruta: " << camino_a_texto(g, ruta_bfs, " -> ") << "   (" << km_bfs << " km, BFS clasica)\n";
  if (ruta_km != ruta_bfs) {              // la ruta de desempate es distinta: se muestran las dos
    std::cout << "Ruta: " << camino_a_texto(g, ruta_km, " -> ") << "   (" << km_min
              << " km, la mas corta entre las de " << vuelos << " vuelo(s))\n";
  } else {
    std::cout << "La ruta BFS ya es la mas corta en km entre las de " << vuelos << " vuelo(s).\n";
  }

  std::cout << "\nDetalle (ruta mas corta en km):\n";
  for (size_t i = 0; i + 1 < ruta_km.size(); ++i) {   // una línea por vuelo
    int u = ruta_km[i], v = ruta_km[i + 1];
    std::cout << "  Vuelo " << i + 1 << ": " << g.id_a_iata[u] << " (" << g.info[u].ciudad << ") -> "
              << g.id_a_iata[v] << " (" << g.info[v].ciudad << ")  " << distancia_km(g, u, v) << " km\n";
  }
  std::cout << std::setprecision(1);
  std::cout << "\nNodos explorados: " << extraidos_bfs << " (BFS con parada temprana), "
            << d.extraidos << " (BFS con desempate) de " << g.n << "\n";
  return 0;
}

// -----------------------------------------------------------------------------
// Modo 2: alcance desde un aeropuerto (cuántos aeropuertos hay a k vuelos)
// -----------------------------------------------------------------------------
int modo_desde(const Grafo& g, const std::string& origen_cod) {
  int inicio = g.buscar(origen_cod);
  if (inicio == 0) {
    std::cout << "Error: el codigo IATA '" << origen_cod << "' no existe en el grafo.\n";
    return 2;
  }
  std::vector<int> marca(g.n + 1);
  BorraMarcas(marca, g.n);
  bpa(g, inicio, marca);                   // BFS completa desde el origen

  // nivel[x] = profundidad de x en el árbol BFS (se calcula siguiendo los padres)
  std::vector<int> nivel(g.n + 1, -1);
  nivel[inicio] = 0;
  std::vector<int> por_nivel;              // por_nivel[k] = aeropuertos a k vuelos
  int max_nivel = 0, alcanzables = 0, mas_lejano = inicio;
  for (int x = 1; x <= g.n; ++x) {
    if (marca[x] == -1) continue;          // no alcanzable desde el origen
    // Sube por los padres hasta un nodo de nivel conocido y baja sumando 1 en cada paso
    std::vector<int> pila;
    int y = x;
    while (nivel[y] == -1) { pila.push_back(y); y = marca[y]; }
    while (!pila.empty()) { nivel[pila.back()] = nivel[y] + 1; y = pila.back(); pila.pop_back(); }
    if (nivel[x] >= static_cast<int>(por_nivel.size())) por_nivel.resize(nivel[x] + 1, 0);
    ++por_nivel[nivel[x]];                 // cuenta x en su nivel
    ++alcanzables;
    if (nivel[x] > max_nivel) { max_nivel = nivel[x]; mas_lejano = x; }   // el más lejano hasta ahora
  }

  // CSV por la salida estándar y resumen por la salida de errores
  std::cout << "vuelos,aeropuertos\n";
  for (size_t k = 0; k < por_nivel.size(); ++k) std::cout << k << "," << por_nivel[k] << "\n";
  std::cerr << "Alcanzables desde " << origen_cod << ": " << alcanzables - 1 << " de " << g.n - 1
            << " | maximo de vuelos necesarios: " << max_nivel << " (p. ej. "
            << g.id_a_iata[mas_lejano] << ", " << g.info[mas_lejano].ciudad << ")\n";
  return 0;
}

// -----------------------------------------------------------------------------
// Modo 3: experimento con N pares aleatorios reproducibles (CSV por stdout)
// -----------------------------------------------------------------------------
int modo_experimento(const Grafo& g, int num_pares, unsigned semilla) {
  std::mt19937 gen(semilla);   // mt19937 produce la misma secuencia en cualquier compilador
  std::vector<int> marca(g.n + 1);

  // Cabecera del CSV
  std::cout << "origen,destino,vuelos,rutas_minimas,km_bfs,km_desempate,"
               "nodos_bfs_completa,nodos_bfs_temprana,nodos_desempate,"
               "us_bfs_completa,us_bfs_temprana,us_desempate\n";
  std::cout << std::fixed << std::setprecision(1);

  for (int i = 0; i < num_pares; ++i) {
    // Elige dos aeropuertos al azar (números de 1 a n)
    int a = 1 + static_cast<int>(gen() % static_cast<unsigned>(g.n));
    int b = 1 + static_cast<int>(gen() % static_cast<unsigned>(g.n));
    if (a == b) { --i; continue; }         // el mismo aeropuerto: se repite el sorteo

    // Variante 1: BFS completa
    BorraMarcas(marca, g.n);
    auto t0 = std::chrono::steady_clock::now();
    int n_completa = bpa(g, a, marca);
    auto t1 = std::chrono::steady_clock::now();

    // Variante 2: BFS con parada temprana
    BorraMarcas(marca, g.n);
    int n_temprana = bpa_hasta(g, a, b, marca);
    auto t2 = std::chrono::steady_clock::now();

    std::cout << g.id_a_iata[a] << "," << g.id_a_iata[b] << ",";
    if (marca[b] == -1) {   // sin camino
      std::cout << "-1,0,,,"
                << n_completa << "," << n_temprana << ",,"
                << std::chrono::duration<double, std::micro>(t1 - t0).count() << ","
                << std::chrono::duration<double, std::micro>(t2 - t1).count() << ",\n";
      continue;
    }
    std::vector<int> ruta_bfs = reconstruir(marca, b);
    // Variante 3: BFS con desempate por km
    auto t3 = std::chrono::steady_clock::now();
    ResultadoDesempate d = bpa_desempate(g, a, b);
    auto t4 = std::chrono::steady_clock::now();
    std::vector<int> ruta_km = reconstruir(d.padre, b);

    // Escribe una fila del CSV con todas las medidas del par
    std::cout << ruta_bfs.size() - 1 << "," << d.cuenta[b] << ","
              << km_camino(g, ruta_bfs) << "," << km_camino(g, ruta_km) << ","
              << n_completa << "," << n_temprana << "," << d.extraidos << ","
              << std::chrono::duration<double, std::micro>(t1 - t0).count() << ","
              << std::chrono::duration<double, std::micro>(t2 - t1).count() << ","
              << std::chrono::duration<double, std::micro>(t4 - t3).count() << "\n";
  }
  return 0;
}

// -----------------------------------------------------------------------------
// Programa principal: carga el grafo y elige el modo según los argumentos
// -----------------------------------------------------------------------------
int main(int argc, char* argv[]) {
  Grafo g;
  if (!cargar_rutas(ARCHIVO_RUTAS, g)) return 1;   // construye el grafo con las rutas
  cargar_aeropuertos(ARCHIVO_AEROPUERTOS, g);      // añade nombres y coordenadas

  std::vector<std::string> args(argv + 1, argv + argc);   // argumentos de la terminal
  // --maquina puede ir en cualquier posición: se anota y se quita de la lista
  bool maquina = std::find(args.begin(), args.end(), "--maquina") != args.end();
  args.erase(std::remove(args.begin(), args.end(), "--maquina"), args.end());

  if (!args.empty() && args[0] == "--desde") {        // modo alcance
    if (args.size() < 2) { std::cerr << "Uso: ./bfs_vuelos --desde IATA\n"; return 1; }
    return modo_desde(g, normalizar_codigo(args[1]));
  }
  if (!args.empty() && args[0] == "--experimento") {  // modo experimento
    int n = args.size() > 1 ? std::stoi(args[1]) : 1000;   // nº de pares (1000 si no se indica)
    unsigned semilla = args.size() > 2 ? static_cast<unsigned>(std::stoul(args[2])) : 42u;
    return modo_experimento(g, n, semilla);
  }

  // Modo ruta: origen y destino de la terminal o, si no se dan, por teclado
  std::string origen, destino;
  if (args.size() >= 2) {
    origen = args[0];
    destino = args[1];
  } else {
    std::cout << "Introduce aeropuerto origen (IATA): ";
    std::cin >> origen;
    std::cout << "Introduce aeropuerto destino (IATA): ";
    std::cin >> destino;
    std::cout << "\n";
  }
  return modo_ruta(g, normalizar_codigo(origen), normalizar_codigo(destino), maquina);
}
