// grafo.hpp - Grafo dirigido y ponderado con listas de adyacencia (tema 4.2.2).
#pragma once
#include <string>
#include <vector>

// Criterio de coste: cada arco tiene DOS pesos y el algoritmo optimiza uno de ellos.
enum class Criterio { TIEMPO, DISTANCIA };

struct Arco {
    int destino;      // vertice al que llega el arco
    double longitud;  // metros
    double tiempo;    // segundos
    int nombre;       // indice en Grafo::nombres (nombre de la calle)

    double peso(Criterio c) const { return c == Criterio::TIEMPO ? tiempo : longitud; }
};

class Grafo {
public:
    std::vector<std::vector<Arco>> ady;  // ady[v] = arcos que SALEN de v
    std::vector<double> lat, lon;        // posicion de cada vertice (grados)
    std::vector<std::string> nombres;    // tabla de nombres de calle (sin repetidos)

    int num_vertices() const { return static_cast<int>(ady.size()); }
    long num_arcos() const;

    // Lee un fichero .graph (formato en README). Devuelve false y rellena 'error' si falla.
    bool leer(const std::string& fichero, std::string& error);

    // Vertice mas cercano a una coordenada (busqueda lineal con distancia haversine).
    int nodo_mas_cercano(double la, double lo) const;

    // Subgrafo inducido por 'nodos': solo se conservan los arcos entre ellos.
    // Los vertices se renumeran segun su posicion en 'nodos'.
    Grafo subgrafo(const std::vector<int>& nodos) const;
};

// Distancia en metros entre dos coordenadas sobre la esfera terrestre.
double haversine(double lat1, double lon1, double lat2, double lon2);
