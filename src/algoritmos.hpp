// algoritmos.hpp - Algoritmos de grafos usados en el trabajo (tema 4.3).
#pragma once
#include <vector>

#include "grafo.hpp"

// Resultado de una consulta de camino minimo entre dos vertices.
struct Camino {
    bool alcanzado = false;
    double longitud = 0;           // metros recorridos (suma sobre los arcos del camino)
    double tiempo = 0;             // segundos (suma sobre los arcos del camino)
    std::vector<int> nodos;        // vertices del camino, de origen a destino
    std::vector<int> nombres;      // nombre de calle de cada arco (nodos.size()-1 elementos)
    long extraidos = 0;            // vertices cuyo coste minimo se ha fijado
    long empujes = 0;              // inserciones en la cola / mejoras de distancia
    double ms = 0;                 // tiempo de ejecucion de la consulta (milisegundos)

    double coste(Criterio c) const { return c == Criterio::TIEMPO ? tiempo : longitud; }
    int saltos() const { return nodos.empty() ? 0 : static_cast<int>(nodos.size()) - 1; }
};

// Dijkstra con cola de prioridad (montículo binario). Coste O((n+m) log n).
// Se detiene en cuanto se extrae el destino.
Camino dijkstra_heap(const Grafo& g, int origen, int destino, Criterio c);

// Dijkstra "de libro de texto": el minimo se busca recorriendo todos los vertices.
// Coste O(n^2). Misma condicion de parada que la version con cola de prioridad.
Camino dijkstra_lineal(const Grafo& g, int origen, int destino, Criterio c);

// Busqueda en anchura (BFS) desde 'origen'. Devuelve los primeros 'max_nodos'
// vertices alcanzados, en orden de visita (los mas cercanos en numero de arcos primero).
std::vector<int> bfs(const Grafo& g, int origen, int max_nodos);

// Componentes fuertemente conexas con el algoritmo del tema 4.3.4.1: dos busquedas en
// profundidad (una sobre G anotando el orden posterior y otra sobre el grafo invertido).
// Version iterativa para no desbordar la pila con grafos grandes. Rellena comp[v] con el
// identificador de la componente de v y devuelve el numero de componentes. Coste O(n+m).
int componentes_fuertes(const Grafo& g, std::vector<int>& comp);

// Lista de vertices de la componente mas grande.
std::vector<int> mayor_componente(const std::vector<int>& comp, int num_comp);
