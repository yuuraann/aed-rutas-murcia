// main.cpp - Programa de experimentos: caminos minimos en redes viarias urbanas.
//
// Uso (ver README.md):
//   ./rutas info      <grafo>
//   ./rutas exp1      <grafo> <num_pares> <semilla> <salida.csv>
//   ./rutas exp2      <grafo> <semilla> <salida.csv>
//   ./rutas ruta_auto <grafo> <semilla> <prefijo_salida>
//   ./rutas ruta      <grafo> <lat1> <lon1> <lat2> <lon2> <tiempo|distancia> <salida.csv>
//   ./rutas lote      <grafo> <fichero_pares>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <random>
#include <string>
#include <utility>
#include <vector>

#include "algoritmos.hpp"
#include "grafo.hpp"

using Pares = std::vector<std::pair<int, int>>;

namespace {

int uso() {
    std::cerr << "Uso:\n"
                 "  rutas info      <grafo>\n"
                 "  rutas exp1      <grafo> <num_pares> <semilla> <salida.csv>\n"
                 "  rutas exp2      <grafo> <semilla> <salida.csv>\n"
                 "  rutas ruta_auto <grafo> <semilla> <prefijo_salida>\n"
                 "  rutas ruta      <grafo> <lat1> <lon1> <lat2> <lon2> <tiempo|distancia> <salida.csv>\n"
                 "  rutas lote      <grafo> <fichero_pares>\n";
    return 1;
}

bool cargar(const std::string& fichero, Grafo& g) {
    std::string error;
    if (!g.leer(fichero, error)) {
        std::cerr << "Error: " << error << "\n";
        return false;
    }
    return true;
}

// Pares (origen, destino) aleatorios y REPRODUCIBLES: mt19937_64 con semilla fija y
// reduccion por modulo (a diferencia de std::uniform_int_distribution, el resultado
// no depende de la libreria estandar usada).
Pares muestrear_pares(const std::vector<int>& nodos, int cantidad, uint64_t semilla) {
    std::mt19937_64 rng(semilla);
    Pares pares;
    if (nodos.size() < 2) return pares;
    while (static_cast<int>(pares.size()) < cantidad) {
        int s = nodos[rng() % nodos.size()];
        int t = nodos[rng() % nodos.size()];
        if (s != t) pares.push_back({s, t});
    }
    return pares;
}

// Componente fuertemente conexa mas grande del grafo (los pares se toman dentro de ella
// para garantizar que siempre existe camino entre origen y destino).
std::vector<int> nucleo(const Grafo& g) {
    std::vector<int> comp;
    int nc = componentes_fuertes(g, comp);
    return mayor_componente(comp, nc);
}

const char* nombre_criterio(Criterio c) { return c == Criterio::TIEMPO ? "tiempo" : "distancia"; }

// ---------------------------------------------------------------- info
int cmd_info(const Grafo& g) {
    std::vector<int> comp;
    int nc = componentes_fuertes(g, comp);
    std::vector<int> tam(static_cast<size_t>(nc), 0);
    for (int c : comp) tam[static_cast<size_t>(c)]++;
    int mayor = *std::max_element(tam.begin(), tam.end());
    int aislados = static_cast<int>(std::count(tam.begin(), tam.end(), 1));

    // Arcos con arco inverso (calle de doble sentido) frente a sentido unico.
    long con_inverso = 0, total = g.num_arcos();
    for (int u = 0; u < g.num_vertices(); u++) {
        for (const Arco& a : g.ady[static_cast<size_t>(u)]) {
            for (const Arco& b : g.ady[static_cast<size_t>(a.destino)]) {
                if (b.destino == u) {
                    con_inverso++;
                    break;
                }
            }
        }
    }
    int grado_max = 0;
    for (const auto& l : g.ady) grado_max = std::max(grado_max, static_cast<int>(l.size()));
    double suma_len = 0, suma_t = 0;
    for (const auto& l : g.ady)
        for (const Arco& a : l) {
            suma_len += a.longitud;
            suma_t += a.tiempo;
        }

    std::printf("clave,valor\n");
    std::printf("vertices,%d\n", g.num_vertices());
    std::printf("arcos,%ld\n", total);
    std::printf("grado_medio_salida,%.4f\n", static_cast<double>(total) / g.num_vertices());
    std::printf("grado_maximo_salida,%d\n", grado_max);
    std::printf("pct_arcos_con_inverso,%.4f\n", 100.0 * con_inverso / std::max(1L, total));
    std::printf("componentes_fuertes,%d\n", nc);
    std::printf("mayor_componente,%d\n", mayor);
    std::printf("pct_mayor_componente,%.4f\n", 100.0 * mayor / g.num_vertices());
    std::printf("componentes_de_un_vertice,%d\n", aislados);
    std::printf("longitud_media_arco_m,%.4f\n", suma_len / std::max(1L, total));
    std::printf("velocidad_media_kmh,%.4f\n", suma_t > 0 ? (suma_len / suma_t) * 3.6 : 0.0);
    return 0;
}

// ---------------------------------------------------------------- exp1
// Para cada par: ruta que minimiza el TIEMPO (T) y ruta que minimiza la DISTANCIA (D);
// de ambas se mide tiempo y longitud reales para ver cuanto se pierde en el otro criterio.
int cmd_exp1(const Grafo& g, int num_pares, uint64_t semilla, const std::string& salida) {
    Pares pares = muestrear_pares(nucleo(g), num_pares, semilla);
    std::ofstream out(salida);
    if (!out) {
        std::cerr << "No se puede escribir " << salida << "\n";
        return 1;
    }
    out << "origen,destino,saltos_T,tiempo_T,longitud_T,saltos_D,tiempo_D,longitud_D,distintas\n";
    out.setf(std::ios::fixed);
    out.precision(3);
    for (auto [s, t] : pares) {
        Camino ct = dijkstra_heap(g, s, t, Criterio::TIEMPO);
        Camino cd = dijkstra_heap(g, s, t, Criterio::DISTANCIA);
        if (!ct.alcanzado || !cd.alcanzado) continue;  // no ocurre dentro de la componente fuerte
        out << s << ',' << t << ',' << ct.saltos() << ',' << ct.tiempo << ',' << ct.longitud << ','
            << cd.saltos() << ',' << cd.tiempo << ',' << cd.longitud << ',' << (ct.nodos != cd.nodos ? 1 : 0)
            << '\n';
    }
    std::cerr << "exp1: " << pares.size() << " pares -> " << salida << "\n";
    return 0;
}

// ---------------------------------------------------------------- exp2
// Escalabilidad: Dijkstra con cola de prioridad frente a Dijkstra lineal sobre subgrafos
// de tamano creciente (bola BFS alrededor de un vertice central) y sobre el grafo completo.
int cmd_exp2(const Grafo& g, uint64_t semilla, const std::string& salida) {
    std::vector<int> core = nucleo(g);
    double mla = 0, mlo = 0;
    for (int v : core) {
        mla += g.lat[static_cast<size_t>(v)];
        mlo += g.lon[static_cast<size_t>(v)];
    }
    mla /= static_cast<double>(core.size());
    mlo /= static_cast<double>(core.size());
    int centro = core[0];
    double dmin = 1e18;
    for (int v : core) {  // vertice del nucleo mas cercano al centroide
        double d = haversine(mla, mlo, g.lat[static_cast<size_t>(v)], g.lon[static_cast<size_t>(v)]);
        if (d < dmin) {
            dmin = d;
            centro = v;
        }
    }

    std::vector<int> tamanos;
    for (int k : {1000, 2000, 5000, 10000, 20000, 50000, 100000})
        if (k < g.num_vertices()) tamanos.push_back(k);
    tamanos.push_back(g.num_vertices());

    std::ofstream out(salida);
    if (!out) {
        std::cerr << "No se puede escribir " << salida << "\n";
        return 1;
    }
    out << "vertices,arcos,consultas,extraidos_heap,empujes_heap,extraidos_lineal,pasos_lineal,"
           "ms_heap,ms_lineal,discrepancias\n";
    out.setf(std::ios::fixed);
    out.precision(4);

    for (int k : tamanos) {
        Grafo h = (k >= g.num_vertices()) ? g : g.subgrafo(bfs(g, centro, k));
        std::vector<int> nuc = nucleo(h);
        // Menos consultas cuanto mayor es el grafo, porque la version lineal es O(n^2).
        double q = 4e9 / (static_cast<double>(h.num_vertices()) * h.num_vertices());
        int consultas = static_cast<int>(std::max(5.0, std::min(200.0, q)));
        Pares pares = muestrear_pares(nuc, consultas, semilla);
        if (pares.empty()) continue;

        double ex_h = 0, em_h = 0, ex_l = 0, ms_h = 0, ms_l = 0;
        int discrepancias = 0;
        for (auto [s, t] : pares) {
            Camino a = dijkstra_heap(h, s, t, Criterio::TIEMPO);
            Camino b = dijkstra_lineal(h, s, t, Criterio::TIEMPO);
            ex_h += static_cast<double>(a.extraidos);
            em_h += static_cast<double>(a.empujes);
            ex_l += static_cast<double>(b.extraidos);
            ms_h += a.ms;
            ms_l += b.ms;
            if (a.alcanzado != b.alcanzado ||
                std::fabs(a.tiempo - b.tiempo) > 1e-6 * std::max(1.0, a.tiempo))
                discrepancias++;
        }
        double nq = static_cast<double>(pares.size());
        out << h.num_vertices() << ',' << h.num_arcos() << ',' << pares.size() << ',' << ex_h / nq << ','
            << em_h / nq << ',' << ex_l / nq << ',' << (ex_l / nq) * h.num_vertices() << ',' << ms_h / nq << ','
            << ms_l / nq << ',' << discrepancias << '\n';
        std::cerr << "exp2: " << h.num_vertices() << " vertices, " << pares.size() << " consultas\n";
    }
    return 0;
}

// ---------------------------------------------------------------- rutas
void escribir_ruta_csv(const Grafo& g, const Camino& c, const std::string& fichero) {
    std::ofstream out(fichero);
    out << "lat,lon\n";
    out.setf(std::ios::fixed);
    out.precision(7);
    for (int v : c.nodos) out << g.lat[static_cast<size_t>(v)] << ',' << g.lon[static_cast<size_t>(v)] << '\n';
}

void imprimir_ruta(const Grafo& g, const Camino& c, Criterio crit) {
    std::printf("Ruta por %s: %.1f min, %.2f km, %d tramo(s)\n", nombre_criterio(crit), c.tiempo / 60.0,
                c.longitud / 1000.0, c.saltos());
    // Agrupa tramos consecutivos de la misma calle.
    size_t i = 0;
    while (i < c.nombres.size()) {
        size_t j = i;
        while (j < c.nombres.size() && c.nombres[j] == c.nombres[i]) j++;
        std::printf("  - %s (%zu tramo(s))\n", g.nombres[static_cast<size_t>(c.nombres[i])].c_str(), j - i);
        i = j;
    }
}

int cmd_ruta(const Grafo& g, double la1, double lo1, double la2, double lo2, Criterio crit,
             const std::string& salida) {
    int s = g.nodo_mas_cercano(la1, lo1), t = g.nodo_mas_cercano(la2, lo2);
    Camino c = dijkstra_heap(g, s, t, crit);
    if (!c.alcanzado) {
        std::printf("No existe camino entre los vertices %d y %d\n", s, t);
        return 2;
    }
    imprimir_ruta(g, c, crit);
    escribir_ruta_csv(g, c, salida);
    return 0;
}

// Elige, entre 300 pares aleatorios del nucleo, el de mayor diferencia relativa de tiempo
// entre la ruta por distancia y la ruta por tiempo (con al menos 1 km), para ilustrarlo en un mapa.
int cmd_ruta_auto(const Grafo& g, uint64_t semilla, const std::string& prefijo) {
    Pares pares = muestrear_pares(nucleo(g), 300, semilla);
    double mejor = -1;
    int bs = -1, bt = -1;
    for (auto [s, t] : pares) {
        Camino ct = dijkstra_heap(g, s, t, Criterio::TIEMPO);
        Camino cd = dijkstra_heap(g, s, t, Criterio::DISTANCIA);
        if (!ct.alcanzado || !cd.alcanzado || ct.longitud < 1000) continue;
        double rel = (cd.tiempo - ct.tiempo) / ct.tiempo;
        if (rel > mejor) {
            mejor = rel;
            bs = s;
            bt = t;
        }
    }
    if (bs < 0) {
        std::cerr << "No se ha encontrado ningun par adecuado\n";
        return 1;
    }
    Camino ct = dijkstra_heap(g, bs, bt, Criterio::TIEMPO);
    Camino cd = dijkstra_heap(g, bs, bt, Criterio::DISTANCIA);
    imprimir_ruta(g, ct, Criterio::TIEMPO);
    imprimir_ruta(g, cd, Criterio::DISTANCIA);
    escribir_ruta_csv(g, ct, prefijo + "_tiempo.csv");
    escribir_ruta_csv(g, cd, prefijo + "_distancia.csv");
    std::ofstream res(prefijo + "_resumen.csv");
    res.setf(std::ios::fixed);
    res.precision(3);
    res << "clave,valor\norigen," << bs << "\ndestino," << bt << "\n";
    res << "tiempo_T," << ct.tiempo << "\nlongitud_T," << ct.longitud << "\n";
    res << "tiempo_D," << cd.tiempo << "\nlongitud_D," << cd.longitud << "\n";
    return 0;
}

// ---------------------------------------------------------------- lote (verificacion)
// Lee pares "s t" y escribe el coste de las dos versiones de Dijkstra con ambos criterios.
int cmd_lote(const Grafo& g, const std::string& fichero_pares) {
    std::ifstream in(fichero_pares);
    if (!in) {
        std::cerr << "No se puede abrir " << fichero_pares << "\n";
        return 1;
    }
    int s, t;
    std::printf("origen,destino,T_heap,T_lineal,D_heap,D_lineal\n");
    while (in >> s >> t) {
        Camino a = dijkstra_heap(g, s, t, Criterio::TIEMPO);
        Camino b = dijkstra_lineal(g, s, t, Criterio::TIEMPO);
        Camino c = dijkstra_heap(g, s, t, Criterio::DISTANCIA);
        Camino d = dijkstra_lineal(g, s, t, Criterio::DISTANCIA);
        std::printf("%d,%d,%.9g,%.9g,%.9g,%.9g\n", s, t, a.tiempo, b.tiempo, c.longitud, d.longitud);
    }
    return 0;
}

}  // namespace

int main(int argc, char** argv) {
    if (argc < 3) return uso();
    std::string cmd = argv[1];
    Grafo g;
    if (!cargar(argv[2], g)) return 1;

    if (cmd == "info" && argc == 3) return cmd_info(g);
    if (cmd == "exp1" && argc == 6)
        return cmd_exp1(g, std::atoi(argv[3]), std::strtoull(argv[4], nullptr, 10), argv[5]);
    if (cmd == "exp2" && argc == 5) return cmd_exp2(g, std::strtoull(argv[3], nullptr, 10), argv[4]);
    if (cmd == "ruta_auto" && argc == 5) return cmd_ruta_auto(g, std::strtoull(argv[3], nullptr, 10), argv[4]);
    if (cmd == "ruta" && argc == 9) {
        std::string crit = argv[7];
        if (crit != "tiempo" && crit != "distancia") return uso();
        return cmd_ruta(g, std::atof(argv[3]), std::atof(argv[4]), std::atof(argv[5]), std::atof(argv[6]),
                        crit == "tiempo" ? Criterio::TIEMPO : Criterio::DISTANCIA, argv[8]);
    }
    if (cmd == "lote" && argc == 4) return cmd_lote(g, argv[3]);
    return uso();
}
