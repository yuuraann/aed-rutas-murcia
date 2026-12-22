# Makefile - AED1, Actividad Tema 4 (Grafos): caminos minimos en redes viarias
#
#   make todo                 flujo completo para las ciudades de CIUDADES
#   make                      solo compila el programa en C++
#
# Variables que se pueden cambiar:  make todo CIUDADES="murcia valencia"

CXX       ?= g++
CXXFLAGS  ?= -O2 -std=c++17 -Wall -Wextra
PYTHON    ?= python3
SEMILLA   ?= 42
PARES     ?= 1000
MEMORIA   ?=   # opciones de la memoria, p. ej. MEMORIA="--entrega 1 --horas1 10 --horas2 10"
CIUDADES  ?= murcia

# Lugar que se busca en OpenStreetMap para cada ciudad
LUGAR_murcia   = Murcia, Spain
LUGAR_valencia = Valencia, Spain

FUENTES := $(wildcard src/*.cpp)

.PHONY: all rutas descargar experimentos verificar informe todo reproducir limpiar

all: rutas

rutas: $(FUENTES) $(wildcard src/*.hpp)
	$(CXX) $(CXXFLAGS) -o rutas $(FUENTES)

# T3.1: descarga y conversion de los mapas (necesita Internet y el entorno virtual activo)
descargar:
	@$(foreach c,$(CIUDADES),$(PYTHON) scripts/descargar_mapa.py "$(LUGAR_$(c))" $(c);)

# T4: info de la red, E1 (rutas tiempo vs distancia), E2 (Dijkstra cola vs lineal) y ruta de ejemplo
experimentos: rutas
	@mkdir -p results
	@$(foreach c,$(CIUDADES), \
	  echo "== $(c): estructura" && ./rutas info data/$(c).graph > results/$(c)_info.csv && \
	  echo "== $(c): E1" && ./rutas exp1 data/$(c).graph $(PARES) $(SEMILLA) results/$(c)_exp1.csv && \
	  echo "== $(c): E2 (puede tardar unos minutos)" && ./rutas exp2 data/$(c).graph $(SEMILLA) results/$(c)_exp2.csv && \
	  echo "== $(c): ruta de ejemplo" && ./rutas ruta_auto data/$(c).graph $(SEMILLA) results/$(c)_ruta > results/$(c)_ruta.txt;)

# Comparacion con NetworkX (libreria independiente)
verificar: rutas
	@$(foreach c,$(CIUDADES),$(PYTHON) tests/verificar.py $(c) 20;)

# T3.3 y T5: figuras, resumen y memoria en PDF
informe:
	@$(foreach c,$(CIUDADES),$(PYTHON) scripts/analizar.py $(c);)
	$(PYTHON) scripts/generar_memoria.py $(MEMORIA) --salida memoria.pdf $(CIUDADES)

todo: descargar experimentos verificar informe

# Repite todo con los datos YA descargados (data/<ciudad>.graph entregado), sin volver a bajar el mapa.
reproducir: experimentos verificar informe

limpiar:
	rm -f rutas memoria.pdf memoria_demo.pdf
	rm -rf results/*
