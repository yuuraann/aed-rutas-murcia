# Caminos mínimos en redes viarias urbanas

Actividad del tema 4 (Grafos) · Algoritmos y Estructuras de Datos I · Grado en Ingeniería Informática · Curso 26/27

Se modela la red de calles de una ciudad (datos de OpenStreetMap) como un **grafo dirigido y ponderado**
(cruces = vértices, tramos de calle = arcos con longitud y tiempo) y se estudia:

* **E1** – ruta más rápida frente a ruta más corta (mismo algoritmo, dos criterios de coste).
* **E2** – Dijkstra con cola de prioridad frente a Dijkstra con búsqueda lineal del mínimo, sobre redes de tamaño creciente.
* **Estructura** de la red: sentido único, componentes fuertemente conexas.

El núcleo está en **C++17** (`src/`); la descarga de datos, las gráficas y la memoria PDF están en Python (`scripts/`).

## Requisitos

* Linux (pensado para Fedora), `g++` con C++17, `make`, Python ≥ 3.10 y conexión a Internet (solo para descargar el mapa).
* En Fedora: `sudo dnf install gcc-c++ make python3 git`.
* Si `pip install osmnx` falla compilando dependencias: `sudo dnf install gcc python3-devel geos-devel proj-devel gdal-devel`.

## Uso rápido

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

make todo      # descarga Murcia, compila, experimenta, verifica y genera memoria.pdf
```

`make todo` ejecuta, en orden: `descargar` → `experimentos` → `verificar` → `informe`. Cada paso se puede lanzar por separado:

| Comando | Qué hace |
|---|---|
| `make` | Compila el programa `./rutas` |
| `make descargar` | Descarga el mapa de OSM y crea `data/<ciudad>.graph` y `.meta` |
| `make experimentos` | Estructura, E1, E2 y ruta de ejemplo → `results/*.csv` |
| `make verificar` | Compara los costes con NetworkX (librería independiente) |
| `make informe` | Figuras + `memoria.pdf` con todas las cifras leídas de los resultados |

Más ciudades: `make todo CIUDADES="murcia valencia"`. Otra semilla: `make experimentos SEMILLA=7`.

**Si el mapa es demasiado grande** (más de ~300.000 vértices o la descarga tarda mucho), `Murcia, Spain` puede estar
resolviéndose a un área mayor de la esperada; se puede cambiar con `make descargar LUGAR_murcia="otro lugar, Spain"`.

## Estructura

```
src/          C++: grafo.{hpp,cpp} (lista de adyacencia), algoritmos.{hpp,cpp} (Dijkstra x2, BFS, CFC), main.cpp
scripts/      descargar_mapa.py, analizar.py, generar_memoria.py
tests/        verificar.py (contraste con NetworkX)
data/         grafos generados (.graph) y su ficha (.meta con fecha, versión y SHA-256)
results/      CSV, figuras (.png), mapa interactivo (.html) y resúmenes (.json)
Makefile      flujo de trabajo
```

## Formato de `data/<ciudad>.graph`

```
N M                                     # numero de vertices y de arcos
i lat lon                               # N lineas: indice (0..N-1) y posicion
u v longitud_m tiempo_s nombre_calle    # M lineas: arco dirigido u -> v
```

## Programa `./rutas`

```
./rutas info      <grafo>                                   # estadisticas de la red (CSV)
./rutas exp1      <grafo> <num_pares> <semilla> <salida.csv>
./rutas exp2      <grafo> <semilla> <salida.csv>
./rutas ruta_auto <grafo> <semilla> <prefijo>               # ruta de ejemplo con mayor diferencia entre criterios
./rutas ruta      <grafo> <lat1> <lon1> <lat2> <lon2> <tiempo|distancia> <salida.csv>
./rutas lote      <grafo> <fichero_pares>                   # costes de cada par (lo usa verificar.py)
```

Ejemplo (coordenadas aproximadas de la Catedral y del campus de Espinardo): `./rutas ruta data/murcia.graph 37.9847 -1.1286 38.0231 -1.1740 tiempo results/mi_ruta.csv`
calcula la ruta entre dos coordenadas y escribe sus puntos en un CSV.

## Reproducir los resultados entregados

El repositorio incluye `data/murcia.graph` (y su ficha `data/murcia.meta` con fecha y SHA-256). Para repetir los experimentos
**con esos mismos datos** (sin volver a descargar el mapa):

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
make reproducir
```

`make todo` vuelve a descargar el mapa de OpenStreetMap y sobrescribe `data/`, así que el hash (y los resultados) pueden cambiar.

## Reproducibilidad

* Pares de prueba con `mt19937_64` y semilla fija (42): pares, costes y recuentos de operaciones son **idénticos** en cualquier máquina.
  Los milisegundos dependen del equipo.
* OpenStreetMap cambia con el tiempo: `data/<ciudad>.meta` guarda la fecha y el SHA-256 del `.graph`. Para repetir los
  resultados **exactamente** hay que usar el mismo `.graph` (se entrega junto al código).


