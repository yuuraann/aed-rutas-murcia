#!/usr/bin/env python3
"""Descarga la red viaria de una ciudad desde OpenStreetMap (con osmnx) y la guarda
en un fichero de texto sencillo que lee el programa en C++.

Uso:
    python scripts/descargar_mapa.py "Murcia, Spain" murcia

Genera:
    data/murcia.graph   -> el grafo
    data/murcia.meta    -> fecha de descarga, tamano y hash (reproducibilidad)

Formato de data/<nombre>.graph:
    N M
    <N lineas>  indice lat lon
    <M lineas>  origen destino longitud_m tiempo_s nombre_calle
"""
import hashlib
import sys
from datetime import datetime, timezone
from pathlib import Path


def limpiar_nombre(nombre):
    """El nombre de calle puede faltar o ser una lista; lo dejamos como texto."""
    if nombre is None:
        return "calle sin nombre"
    if isinstance(nombre, list):
        nombre = "/".join(str(n) for n in nombre)
    return " ".join(str(nombre).split()) or "calle sin nombre"  # sin saltos de linea ni tabuladores


def descargar(lugar):
    """Descarga el grafo de OSM y le anade velocidad y tiempo de viaje a cada tramo."""
    import osmnx as ox

    G = ox.graph_from_place(lugar, network_type="drive")
    G = ox.add_edge_speeds(G)        # km/h segun las etiquetas de OSM (imputadas si faltan)
    G = ox.add_edge_travel_times(G)  # segundos = longitud / velocidad
    return G, ox.__version__


def escribir_grafo(G, lugar, nombre, version_osmnx, carpeta=Path("data")):
    """Escribe <nombre>.graph y <nombre>.meta a partir de un MultiDiGraph de networkx."""
    carpeta = Path(carpeta)
    carpeta.mkdir(exist_ok=True)
    fichero = carpeta / f"{nombre}.graph"

    # Los ids de OSM son numeros enormes; los renumeramos de 0 a N-1 para usar vectores en C++.
    nodos = list(G.nodes(data=True))
    indice = {osm_id: i for i, (osm_id, _) in enumerate(nodos)}
    aristas = list(G.edges(data=True))

    with open(fichero, "w", encoding="utf-8") as f:
        f.write(f"{len(nodos)} {len(aristas)}\n")
        for osm_id, datos in nodos:
            f.write(f"{indice[osm_id]} {datos['y']:.7f} {datos['x']:.7f}\n")
        for u, v, datos in aristas:
            f.write(f"{indice[u]} {indice[v]} {datos['length']:.2f} {datos['travel_time']:.2f} "
                    f"{limpiar_nombre(datos.get('name'))}\n")

    # Huella del fichero: si cambia, los resultados dejan de ser comparables.
    sha = hashlib.sha256(fichero.read_bytes()).hexdigest()
    with open(carpeta / f"{nombre}.meta", "w", encoding="utf-8") as f:
        f.write(f"lugar: {lugar}\n")
        f.write("sintetico: no\n")
        f.write(f"fecha_descarga_utc: {datetime.now(timezone.utc).isoformat()}\n")
        f.write(f"osmnx: {version_osmnx}\n")
        f.write(f"vertices: {len(nodos)}\n")
        f.write(f"arcos: {len(aristas)}\n")
        f.write(f"sha256: {sha}\n")
    return len(nodos), len(aristas), sha


def main():
    if len(sys.argv) != 3:
        print('Uso: python scripts/descargar_mapa.py "Murcia, Spain" murcia')
        sys.exit(1)
    lugar, nombre = sys.argv[1], sys.argv[2]
    print(f"Descargando la red de coches de '{lugar}' (puede tardar varios minutos)...")
    G, version = descargar(lugar)
    n, m, sha = escribir_grafo(G, lugar, nombre, version)
    print(f"Listo: data/{nombre}.graph  ({n} vertices, {m} arcos)")
    print(f"sha256: {sha}")


if __name__ == "__main__":
    main()
