#!/usr/bin/env python3
"""Verificacion cruzada: compara los costes que calcula el programa en C++ (Dijkstra con
cola de prioridad y Dijkstra lineal, criterios tiempo y distancia) con NetworkX, una
libreria independiente, sobre pares aleatorios de la componente fuertemente conexa mayor.

Uso: python tests/verificar.py <ciudad> [num_pares] [semilla]
Escribe results/<ciudad>_verificacion.txt y devuelve codigo != 0 si hay discrepancias.
"""
import random
import subprocess
import sys
import tempfile
from pathlib import Path

import networkx as nx


def main():
    ciudad = sys.argv[1]
    n_pares = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    semilla = int(sys.argv[3]) if len(sys.argv) > 3 else 7
    fichero = Path("data") / f"{ciudad}.graph"

    G = nx.MultiDiGraph()
    with open(fichero, encoding="utf-8") as f:
        n, m = map(int, f.readline().split())
        G.add_nodes_from(range(n))
        for _ in range(n):
            f.readline()
        for _ in range(m):
            partes = f.readline().split(maxsplit=4)
            u, v = int(partes[0]), int(partes[1])
            G.add_edge(u, v, length=float(partes[2]), time=float(partes[3]))

    nucleo = max(nx.strongly_connected_components(G), key=len)
    nucleo = sorted(nucleo)
    rng = random.Random(semilla)
    pares = []
    while len(pares) < n_pares:
        s, t = rng.choice(nucleo), rng.choice(nucleo)
        if s != t:
            pares.append((s, t))

    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as tmp:
        for s, t in pares:
            tmp.write(f"{s} {t}\n")
        ruta_pares = tmp.name
    salida = subprocess.run(["./rutas", "lote", str(fichero), ruta_pares],
                            capture_output=True, text=True, check=True).stdout.splitlines()[1:]

    discrepancias, max_dif = 0, 0.0
    for linea, (s, t) in zip(salida, pares):
        _, _, t_heap, t_lin, d_heap, d_lin = linea.split(",")
        esperado_t = nx.shortest_path_length(G, s, t, weight="time")
        esperado_d = nx.shortest_path_length(G, s, t, weight="length")
        for obtenido, esperado in ((t_heap, esperado_t), (t_lin, esperado_t),
                                   (d_heap, esperado_d), (d_lin, esperado_d)):
            dif = abs(float(obtenido) - esperado)
            max_dif = max(max_dif, dif)
            if dif > 1e-6 * max(1.0, esperado):
                discrepancias += 1

    # Componentes fuertemente conexas: se compara con NetworkX el numero y el tamano de la mayor.
    info = subprocess.run(["./rutas", "info", str(fichero)], capture_output=True, text=True,
                          check=True).stdout.splitlines()[1:]
    info = dict(l.split(",") for l in info)
    comps = list(nx.strongly_connected_components(G))
    err_comp = int(int(info["componentes_fuertes"]) != len(comps)) + \
        int(int(info["mayor_componente"]) != max(len(c) for c in comps))
    discrepancias += err_comp

    Path("results").mkdir(exist_ok=True)
    texto = (f"pares: {n_pares}\ncomparaciones: {n_pares * 4}\n"
             f"componentes_comparadas: 2\n"
             f"discrepancias: {discrepancias}\nmax_diferencia: {max_dif:.3e}\n")
    Path(f"results/{ciudad}_verificacion.txt").write_text(texto)
    print(texto, end="")
    sys.exit(1 if discrepancias else 0)


if __name__ == "__main__":
    main()
