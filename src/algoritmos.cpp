#include "algoritmos.hpp"

#include <algorithm>
#include <chrono>
#include <functional>
#include <limits>
#include <queue>
#include <utility>

namespace {

const double INF = std::numeric_limits<double>::infinity();

using Reloj = std::chrono::steady_clock;

double ms_desde(Reloj::time_point t0) {
    return std::chrono::duration<double, std::milli>(Reloj::now() - t0).count();
}

// Reconstruye el camino siguiendo los predecesores desde el destino hasta el origen.
// pred[v]  = vertice anterior en el camino optimo
// parc[v]  = posicion del arco usado dentro de g.ady[pred[v]]
void reconstruir(const Grafo& g, int origen, int destino, const std::vector<int>& pred,
                 const std::vector<int>& parc, Camino& r) {
    r.alcanzado = true;
    std::vector<int> nodos, nombres;
    double longitud = 0, tiempo = 0;
    int v = destino;
    nodos.push_back(v);
    while (v != origen) {
        const Arco& a = g.ady[static_cast<size_t>(pred[static_cast<size_t>(v)])]
                             [static_cast<size_t>(parc[static_cast<size_t>(v)])];
        longitud += a.longitud;
        tiempo += a.tiempo;
        nombres.push_back(a.nombre);
        v = pred[static_cast<size_t>(v)];
        nodos.push_back(v);
    }
    std::reverse(nodos.begin(), nodos.end());
    std::reverse(nombres.begin(), nombres.end());
    r.nodos = std::move(nodos);
    r.nombres = std::move(nombres);
    r.longitud = longitud;
    r.tiempo = tiempo;
}

}  // namespace

Camino dijkstra_heap(const Grafo& g, int origen, int destino, Criterio c) {
    auto t0 = Reloj::now();
    const size_t n = static_cast<size_t>(g.num_vertices());
    std::vector<double> dist(n, INF);
    std::vector<int> pred(n, -1), parc(n, -1);
    using Par = std::pair<double, int>;  // (distancia, vertice)
    std::priority_queue<Par, std::vector<Par>, std::greater<Par>> cola;

    Camino r;
    dist[static_cast<size_t>(origen)] = 0;
    cola.push({0.0, origen});
    r.empujes = 1;

    while (!cola.empty()) {
        auto [d, u] = cola.top();
        cola.pop();
        if (d > dist[static_cast<size_t>(u)]) continue;  // entrada obsoleta: ya hay un camino mejor
        r.extraidos++;
        if (u == destino) break;
        const auto& lista = g.ady[static_cast<size_t>(u)];
        for (size_t k = 0; k < lista.size(); k++) {
            const Arco& a = lista[k];
            double nd = d + a.peso(c);
            if (nd < dist[static_cast<size_t>(a.destino)]) {
                dist[static_cast<size_t>(a.destino)] = nd;
                pred[static_cast<size_t>(a.destino)] = u;
                parc[static_cast<size_t>(a.destino)] = static_cast<int>(k);
                cola.push({nd, a.destino});
                r.empujes++;
            }
        }
    }
    if (dist[static_cast<size_t>(destino)] < INF) reconstruir(g, origen, destino, pred, parc, r);
    r.ms = ms_desde(t0);
    return r;
}

Camino dijkstra_lineal(const Grafo& g, int origen, int destino, Criterio c) {
    auto t0 = Reloj::now();
    const size_t n = static_cast<size_t>(g.num_vertices());
    std::vector<double> dist(n, INF);
    std::vector<int> pred(n, -1), parc(n, -1);
    std::vector<char> fijo(n, 0);  // fijo[v] = true cuando ya se conoce su coste minimo

    Camino r;
    dist[static_cast<size_t>(origen)] = 0;

    while (true) {
        // Busqueda lineal del vertice no fijado con menor distancia: es el paso O(n).
        int u = -1;
        double mejor = INF;
        for (size_t i = 0; i < n; i++) {
            if (!fijo[i] && dist[i] < mejor) {
                mejor = dist[i];
                u = static_cast<int>(i);
            }
        }
        if (u == -1) break;  // no quedan vertices alcanzables
        fijo[static_cast<size_t>(u)] = 1;
        r.extraidos++;
        if (u == destino) break;
        const auto& lista = g.ady[static_cast<size_t>(u)];
        for (size_t k = 0; k < lista.size(); k++) {
            const Arco& a = lista[k];
            double nd = mejor + a.peso(c);
            if (!fijo[static_cast<size_t>(a.destino)] && nd < dist[static_cast<size_t>(a.destino)]) {
                dist[static_cast<size_t>(a.destino)] = nd;
                pred[static_cast<size_t>(a.destino)] = u;
                parc[static_cast<size_t>(a.destino)] = static_cast<int>(k);
                r.empujes++;
            }
        }
    }
    if (dist[static_cast<size_t>(destino)] < INF) reconstruir(g, origen, destino, pred, parc, r);
    r.ms = ms_desde(t0);
    return r;
}

std::vector<int> bfs(const Grafo& g, int origen, int max_nodos) {
    std::vector<char> visto(static_cast<size_t>(g.num_vertices()), 0);
    std::vector<int> orden;
    std::queue<int> cola;
    visto[static_cast<size_t>(origen)] = 1;
    cola.push(origen);
    while (!cola.empty() && static_cast<int>(orden.size()) < max_nodos) {
        int u = cola.front();
        cola.pop();
        orden.push_back(u);
        for (const Arco& a : g.ady[static_cast<size_t>(u)]) {
            if (!visto[static_cast<size_t>(a.destino)]) {
                visto[static_cast<size_t>(a.destino)] = 1;
                cola.push(a.destino);
            }
        }
    }
    return orden;
}

int componentes_fuertes(const Grafo& g, std::vector<int>& comp) {
    const size_t n = static_cast<size_t>(g.num_vertices());

    // Paso 1 (tema 4.3.4.1): busqueda en profundidad (BPP) sobre G anotando el ORDEN POSTERIOR,
    // es decir, el orden en que terminan las "llamadas recursivas". Se hace con pila explicita
    // porque la recursion se desbordaria con grafos de cientos de miles de vertices.
    std::vector<char> visto(n, 0);
    std::vector<int> orden_post;
    orden_post.reserve(n);
    struct Marco {
        int v;
        size_t k;  // siguiente arco de v por explorar
    };
    std::vector<Marco> llamadas;
    for (size_t raiz = 0; raiz < n; raiz++) {
        if (visto[raiz]) continue;
        visto[raiz] = 1;
        llamadas.push_back({static_cast<int>(raiz), 0});
        while (!llamadas.empty()) {
            int v = llamadas.back().v;
            size_t& k = llamadas.back().k;
            const auto& lista = g.ady[static_cast<size_t>(v)];
            if (k < lista.size()) {
                int w = lista[k++].destino;
                if (!visto[static_cast<size_t>(w)]) {
                    visto[static_cast<size_t>(w)] = 1;
                    llamadas.push_back({w, 0});  // 'k' deja de ser valida: no se usa mas
                }
            } else {
                orden_post.push_back(v);  // la llamada de v termina
                llamadas.pop_back();
            }
        }
    }

    // Paso 2: grafo invertido G' (para cada arco <v,w> de G, el arco <w,v> en G'),
    // guardado en formato compacto (inicio/lista) para no crear n vectores.
    std::vector<size_t> inicio(n + 1, 0);
    for (size_t v = 0; v < n; v++)
        for (const Arco& a : g.ady[v]) inicio[static_cast<size_t>(a.destino) + 1]++;
    for (size_t v = 0; v < n; v++) inicio[v + 1] += inicio[v];
    std::vector<int> lista_inv(inicio[n]);
    std::vector<size_t> pos(inicio.begin(), inicio.end() - 1);
    for (size_t v = 0; v < n; v++)
        for (const Arco& a : g.ady[v]) lista_inv[pos[static_cast<size_t>(a.destino)]++] = static_cast<int>(v);

    // Paso 3: BPP sobre G' empezando por el vertice de mayor orden posterior. Cada arbol del
    // bosque resultante es una componente fuertemente conexa de G.
    comp.assign(n, -1);
    int num_comp = 0;
    std::vector<int> pila;
    for (size_t i = n; i-- > 0;) {
        int raiz = orden_post[i];
        if (comp[static_cast<size_t>(raiz)] != -1) continue;
        comp[static_cast<size_t>(raiz)] = num_comp;
        pila.push_back(raiz);
        while (!pila.empty()) {
            int v = pila.back();
            pila.pop_back();
            for (size_t j = inicio[static_cast<size_t>(v)]; j < inicio[static_cast<size_t>(v) + 1]; j++) {
                int w = lista_inv[j];
                if (comp[static_cast<size_t>(w)] == -1) {
                    comp[static_cast<size_t>(w)] = num_comp;
                    pila.push_back(w);
                }
            }
        }
        num_comp++;
    }
    return num_comp;
}

std::vector<int> mayor_componente(const std::vector<int>& comp, int num_comp) {
    std::vector<int> tam(static_cast<size_t>(num_comp), 0);
    for (int c : comp) tam[static_cast<size_t>(c)]++;
    int mejor = static_cast<int>(std::max_element(tam.begin(), tam.end()) - tam.begin());
    std::vector<int> nodos;
    for (size_t v = 0; v < comp.size(); v++)
        if (comp[v] == mejor) nodos.push_back(static_cast<int>(v));
    return nodos;
}
