#include "grafo.hpp"

#include <cmath>
#include <fstream>
#include <limits>
#include <unordered_map>

long Grafo::num_arcos() const {
    long m = 0;
    for (const auto& lista : ady) m += static_cast<long>(lista.size());
    return m;
}

bool Grafo::leer(const std::string& fichero, std::string& error) {
    std::ifstream in(fichero);
    if (!in) {
        error = "no se puede abrir " + fichero + " (ejecuta antes 'make descargar' o 'make demo-datos')";
        return false;
    }
    long n = 0, m = 0;
    if (!(in >> n >> m) || n <= 0 || m < 0) {
        error = "cabecera incorrecta en " + fichero;
        return false;
    }
    ady.assign(static_cast<size_t>(n), {});
    lat.assign(static_cast<size_t>(n), 0.0);
    lon.assign(static_cast<size_t>(n), 0.0);
    nombres.clear();
    std::unordered_map<std::string, int> indice_nombre;

    for (long i = 0; i < n; i++) {
        long id;
        double la, lo;
        if (!(in >> id >> la >> lo) || id != i) {
            error = "linea de vertice incorrecta (esperado indice " + std::to_string(i) + ")";
            return false;
        }
        lat[static_cast<size_t>(i)] = la;
        lon[static_cast<size_t>(i)] = lo;
    }
    for (long j = 0; j < m; j++) {
        long u, v;
        double longitud, tiempo;
        if (!(in >> u >> v >> longitud >> tiempo) || u < 0 || u >= n || v < 0 || v >= n) {
            error = "linea de arco incorrecta (arco numero " + std::to_string(j) + ")";
            return false;
        }
        std::string nombre;
        std::getline(in, nombre);  // el resto de la linea es el nombre de la calle
        size_t ini = nombre.find_first_not_of(" \t\r");
        nombre = (ini == std::string::npos) ? "calle sin nombre" : nombre.substr(ini);
        while (!nombre.empty() && (nombre.back() == '\r' || nombre.back() == ' ')) nombre.pop_back();

        auto it = indice_nombre.find(nombre);
        int id_nombre;
        if (it == indice_nombre.end()) {
            id_nombre = static_cast<int>(nombres.size());
            nombres.push_back(nombre);
            indice_nombre[nombre] = id_nombre;
        } else {
            id_nombre = it->second;
        }
        ady[static_cast<size_t>(u)].push_back({static_cast<int>(v), longitud, tiempo, id_nombre});
    }
    return true;
}

double haversine(double lat1, double lon1, double lat2, double lon2) {
    const double R = 6371000.0;  // radio medio de la Tierra en metros
    const double rad = M_PI / 180.0;
    double dlat = (lat2 - lat1) * rad, dlon = (lon2 - lon1) * rad;
    double a = std::sin(dlat / 2) * std::sin(dlat / 2) +
               std::cos(lat1 * rad) * std::cos(lat2 * rad) * std::sin(dlon / 2) * std::sin(dlon / 2);
    return 2 * R * std::asin(std::sqrt(a));
}

int Grafo::nodo_mas_cercano(double la, double lo) const {
    int mejor = -1;
    double dmin = std::numeric_limits<double>::infinity();
    for (int v = 0; v < num_vertices(); v++) {
        double d = haversine(la, lo, lat[static_cast<size_t>(v)], lon[static_cast<size_t>(v)]);
        if (d < dmin) {
            dmin = d;
            mejor = v;
        }
    }
    return mejor;
}

Grafo Grafo::subgrafo(const std::vector<int>& nodos) const {
    std::vector<int> nuevo(static_cast<size_t>(num_vertices()), -1);
    for (size_t i = 0; i < nodos.size(); i++) nuevo[static_cast<size_t>(nodos[i])] = static_cast<int>(i);

    Grafo h;
    h.nombres = nombres;
    h.ady.assign(nodos.size(), {});
    h.lat.resize(nodos.size());
    h.lon.resize(nodos.size());
    for (size_t i = 0; i < nodos.size(); i++) {
        int v = nodos[i];
        h.lat[i] = lat[static_cast<size_t>(v)];
        h.lon[i] = lon[static_cast<size_t>(v)];
        for (const Arco& a : ady[static_cast<size_t>(v)]) {
            int w = nuevo[static_cast<size_t>(a.destino)];
            if (w != -1) h.ady[i].push_back({w, a.longitud, a.tiempo, a.nombre});
        }
    }
    return h;
}
