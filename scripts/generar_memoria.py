#!/usr/bin/env python3
"""Genera memoria.pdf a partir de results/ y data/ (los numeros salen de los ficheros, no se escriben a mano).

Uso:  python scripts/generar_memoria.py [--entrega 1|2] [--horas1 N] [--horas2 N] [--repo URL] [--salida memoria.pdf] [ciudad]
Los datos personales de la portada se pueden cambiar con --nombre1/--dni1/--sub1 y --nombre2/--dni2/--sub2."""
import argparse
import json
from pathlib import Path

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (CondPageBreak, Flowable, Image, KeepTogether, PageBreak, Paragraph, Preformatted,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

ap = argparse.ArgumentParser()
ap.add_argument("ciudad", nargs="?", default="murcia")
ap.add_argument("--nombre1", default="Pablo Alfaro Villalobos")
ap.add_argument("--dni1", default="48128889D")
ap.add_argument("--sub1", default="2.1")
ap.add_argument("--nombre2", default="Yuran Abimael Guaman Freire")
ap.add_argument("--dni2", default="24421602H")
ap.add_argument("--sub2", default="1.1")
ap.add_argument("--entrega", default="0", help="1 o 2: miembro que sube la tarea (se subraya su nombre)")
ap.add_argument("--horas1", default="__")
ap.add_argument("--horas2", default="__")
ap.add_argument("--repo", default="(sin repositorio)")
ap.add_argument("--salida", default="memoria.pdf")
A = ap.parse_args()

R = json.load(open(f"results/{A.ciudad}_resumen.json", encoding="utf-8"))
M, INFO, E1, E2 = R["meta"], R["info"], R["exp1"], R["exp2"]["filas"]
RUTA, VER = R["ruta"], R["verificación"]

AZUL, NARANJA, GRIS = colors.HexColor("#1f3a5f"), colors.HexColor("#e67e22"), colors.HexColor("#f2f4f7")


def num(x, d=1):
    """Numero con coma decimal y punto de millares (formato espanol)."""
    s = f"{x:,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


# ------------------------------------------------------------------ estilos
ss = getSampleStyleSheet()
BODY = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9.6, leading=13.4, spaceAfter=5)
H2 = ParagraphStyle("h2", parent=ss["Heading3"], textColor=AZUL, fontSize=11, spaceBefore=8, spaceAfter=3)
CAP = ParagraphStyle("cap", parent=BODY, fontSize=8.3, textColor=colors.HexColor("#555555"), alignment=1)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=8.6, leading=11, spaceAfter=0)
CODE = ParagraphStyle("code", fontName="Courier", fontSize=7.8, leading=9.6, textColor=colors.HexColor("#e8e8e8"))


def P(t, st=BODY):
    return Paragraph(t, st)


class Seccion(Flowable):
    """Cabecera numerada: cuadrado azul con el numero, titulo y linea de puntos."""
    def __init__(self, n, titulo):
        super().__init__()
        self.n, self.titulo = n, titulo

    def wrap(self, w, h):
        self.w = w
        return w, 1.1 * cm

    def draw(self):
        c = self.canv
        c.setFillColor(AZUL)
        c.roundRect(0, 0.1 * cm, 0.7 * cm, 0.7 * cm, 0.12 * cm, fill=1, stroke=0)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 10)
        c.drawCentredString(0.35 * cm, 0.33 * cm, str(self.n))
        c.setFillColor(AZUL)
        c.setFont("Helvetica-Bold", 13)
        c.drawString(0.95 * cm, 0.32 * cm, self.titulo)
        x = 0.95 * cm + c.stringWidth(self.titulo, "Helvetica-Bold", 13) + 0.3 * cm
        c.setStrokeColor(NARANJA)
        c.setDash(1, 3)
        c.line(x, 0.45 * cm, self.w, 0.45 * cm)


class Portada(Flowable):
    """Bloque superior de la portada."""
    def wrap(self, w, h):
        self.w = w
        return w, 7.2 * cm

    def draw(self):
        c = self.canv
        c.setFillColor(AZUL)
        c.roundRect(0, 0, self.w, 7.2 * cm, 0.4 * cm, fill=1, stroke=0)
        c.setFillColor(NARANJA)
        c.setFont("Helvetica-Bold", 8.5)
        c.drawString(0.8 * cm, 6.2 * cm, "AED I  -  ACTIVIDAD DEL TEMA 4  -  GRAFOS")
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 25)
        c.drawString(0.8 * cm, 4.7 * cm, "Cuánto tarda y cuánto mide")
        c.drawString(0.8 * cm, 3.6 * cm, "la mejor ruta por Murcia")
        c.setFont("Helvetica", 10.5)
        c.drawString(0.8 * cm, 2.3 * cm, "Caminos mínimos en la red de calles de OpenStreetMap con Dijkstra en C++")
        c.setFillColor(colors.HexColor("#b8c7dc"))
        c.setFont("Helvetica", 9)
        c.drawString(0.8 * cm, 1.2 * cm, "Algoritmos y Estructuras de Datos I  -  Universidad de Murcia  -  Curso 2026/27 - Diciembre de 2026")


def tabla(filas, anchos, cabecera=True, zebra=True):
    if cabecera:
        filas = [[f"<font color='white'><b>{c}</b></font>" if c != "" else "" for c in filas[0]]] + list(filas[1:])
    datos = [[c if not isinstance(c, str) else P(c, CELL) for c in f] for f in filas]
    t = Table(datos, colWidths=anchos, repeatRows=1 if cabecera else 0)
    est = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
           ("LINEBELOW", (0, 0), (-1, -1), 0.3, colors.HexColor("#d0d5dd"))]
    if cabecera:
        est += [("BACKGROUND", (0, 0), (-1, 0), AZUL)]
    if zebra:
        est += [("BACKGROUND", (0, i), (-1, i), GRIS) for i in range(2, len(filas), 2)]
    t.setStyle(TableStyle(est))
    return t


def codigo(texto):
    t = Table([[Preformatted(texto, CODE)]], colWidths=[16.6 * cm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#1e2430")), ("LEFTPADDING", (0, 0), (-1, -1), 8),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return t


def figura(fichero, ancho_cm, pie):
    w, h = PILImage.open(fichero).size
    return KeepTogether([Image(fichero, width=ancho_cm * cm, height=ancho_cm * cm * h / w), P(pie, CAP), Spacer(1, 4)])


def nombre(n, i):
    return f"<u>{n}</u>" if A.entrega == str(i) else n


def pie_pagina(c, doc):
    c.setFont("Helvetica", 8)
    c.setFillColor(colors.HexColor("#777777"))
    c.drawString(2 * cm, 1.1 * cm, "AED I - Actividad Tema 4 - Rutas mínimas en Murcia")
    c.drawRightString(A4[0] - 2 * cm, 1.1 * cm, str(doc.page))


r = f"results/{A.ciudad}"
S = []

# ================================================================== PORTADA
S += [Portada(), Spacer(1, 0.8 * cm)]
ficha = [["", "Miembro 1", "Miembro 2"],
         ["Nombre", P(f"<b>{nombre(A.nombre1, 1)}</b>", CELL), P(f"<b>{nombre(A.nombre2, 2)}</b>", CELL)],
         ["DNI", A.dni1, A.dni2],
         ["Subgrupo", A.sub1, A.sub2]]
S.append(tabla(ficha, [3 * cm, 6.8 * cm, 6.8 * cm]))
S += [Spacer(1, 0.5 * cm),
      P(f"<b>Repositorio:</b> {A.repo}"),
      P("<b>Lenguajes:</b> C++17 (algoritmos y experimentos) y Python 3 (descarga del mapa, figuras, verificación y esta memoria)."),
      P("<b>Dataset:</b> red de calles de Murcia (OpenStreetMap, descargada con osmnx)."),
      Spacer(1, 0.4 * cm)]
S.append(tabla([["Pregunta", "Respuesta en una línea"],
                ["¿La ruta más rápida es la más corta?", f"No: difieren en el {num(E1['pct_distintas'])} % de los trayectos."],
                ["¿Cuánto se pierde al elegir mal?", f"De media +{num(E1['pen_tiempo_media_distintas'])} % de tiempo o +{num(E1['pen_dist_media_distintas'])} % de distancia."],
                ["¿Qué versión de Dijkstra escala mejor?", f"La de cola de prioridad: {num(E2[-1]['ms_lineal'] / E2[-1]['ms_heap'], 0)} veces más rápida en el mapa completo."],
                ["¿La red está bien conectada?", f"El {num(INFO['pct_mayor_componente'], 2)} % de los cruces está en una sola zona."]],
               [6.4 * cm, 10.2 * cm]))
S.append(PageBreak())

# ================================================================== 1. OBJETIVO (T1)
S.append(CondPageBreak(6.5 * cm))
S.append(Seccion(1, "Objetivo de la investigación (T1)"))
S.append(P("Cuando un navegador calcula cómo ir de A a B puede minimizar dos cosas distintas: el <b>tiempo</b> de viaje o la <b>distancia</b> recorrida. "
           "Casi nadie se pregunta si son la misma ruta. Este trabajo estudia, con datos reales de la ciudad de Murcia, cuándo coinciden, "
           "cuánto se pierde si se elige el criterio equivocado y qué coste computacional tiene calcularlo. Tiene utilidad práctica directa "
           "en navegación, reparto y logística, o planificación del tráfico urbano."))
S.append(P("Planteamos cuatro preguntas, que corresponden a los problemas 1, 2 y 3 de OpenStreetMap en la web de la asignatura "
           "más el apartado de escalabilidad que ésta propone:"))
S.append(tabla([["", "Pregunta", "Cómo se responde"],
                ["P1", "¿La ruta más rápida coincide con la más corta? ¿Cuánto cuesta elegir mal?", "Dijkstra con los dos pesos sobre 1.000 pares (E1)"],
                ["P2", "¿Es mejor Dijkstra con cola de prioridad o con búsqueda lineal del mínimo? ¿Cómo crece el tiempo con el tamaño del mapa?", "Mismas consultas sobre mapas crecientes (E2)"],
                ["P3", "¿Se puede llegar de cualquier cruce a cualquier otro, teniendo en cuenta los sentidos únicos?", "Componentes fuertemente conexas (E0)"],
                ["P4", "¿Son correctos los resultados de nuestro código?", "Comparación con NetworkX, librería independiente"]],
               [1 * cm, 9.2 * cm, 6.4 * cm]))

# ================================================================== 2. DATASET (T2)
S.append(CondPageBreak(6.5 * cm))
S.append(Seccion(2, "Dataset y modelado como grafo (T2)"))
S.append(P("<b>Por qué OpenStreetMap.</b> La web de la asignatura lo recomienda expresamente para caminos mínimos: es un grafo real, <b>dirigido</b> "
           "(hay calles de sentido único) y con <b>pesos positivos genuinos</b>, justo lo que necesita Dijkstra. Otros datasets de la lista, como RoadNet-CA, "
           "no traen pesos, y OpenFlights tiene una distancia en línea recta, no real. Además permite comparar dos pesos sobre el mismo grafo, "
           "y generar mapas de distinto tamaño para estudiar la escalabilidad."))
S.append(P(f"<b>Modelado.</b> Vértice = cruce (con latitud y longitud). Arco dirigido = tramo de calle transitable en coche. Cada arco lleva <b>dos pesos</b>: "
           "<i>longitud</i> (metros) y <i>tiempo</i> (segundos, calculado como longitud dividida entre la velocidad máxima de la vía; si OSM no la indica, osmnx imputa una según el tipo de vía)."))
S.append(tabla([["Magnitud del grafo de Murcia", "Valor"],
                ["Vértices (cruces) / arcos (tramos)", f"{num(INFO['vertices'], 0)} / {num(INFO['arcos'], 0)}"],
                ["Grado de salida medio / máximo", f"{num(INFO['grado_medio_salida'], 2)} / {num(INFO['grado_maximo_salida'], 0)}"],
                ["Arcos con su inverso (calle de doble sentido)", f"{num(INFO['pct_arcos_con_inverso'])} %"],
                ["Longitud media de un tramo / velocidad media", f"{num(INFO['longitud_media_arco_m'], 0)} m / {num(INFO['velocidad_media_kmh'])} km/h"],
                ["Descarga", f"{M['fecha_descarga_utc'][:10]} con osmnx {M['osmnx']}"],
                ["sha256 de data/murcia.graph", M["sha256"][:32] + "..."]],
               [9.6 * cm, 7 * cm]))
S.append(Spacer(1, 4))
S.append(P("<b>Preprocesamiento (T3.1).</b> <font face='Courier'>scripts/descargar_mapa.py</font> (1) descarga la red con <font face='Courier'>graph_from_place</font> (tipo «drive»), "
           "(2) añade velocidades y tiempos de viaje, (3) renumera los cruces de 0 a N-1 para poder usar vectores en C++, y (4) escribe un fichero de texto sencillo "
           "(<font face='Courier'>data/murcia.graph</font>) más un <font face='Courier'>.meta</font> con la fecha, la versión de osmnx y el hash sha256. "
           "El mapa descargado se entrega en el proyecto, de modo que los resultados se pueden reproducir aunque OpenStreetMap cambie."))

# ================================================================== 3. ALGORITMOS (T3)
S.append(CondPageBreak(6.5 * cm))
S.append(Seccion(3, "Algoritmos implementados en C++ (T3)"))
S.append(tabla([["Algoritmo (apartado del temario)", "Para qué se usa", "Coste"],
                ["Dijkstra con cola de prioridad (4.3.3.1)", "Ruta más rápida y más corta (E1); versión principal", "O((n+m) log n)"],
                ["Dijkstra con búsqueda lineal del mínimo (4.3.3.1)", "Variante a comparar en E2", "O(n^2)"],
                ["BFS, búsqueda en anchura (4.3.1.2)", "Extraer subgrafos de tamaño creciente para E2", "O(n+m)"],
                ["Componentes fuertemente conexas, dos DFS (4.3.4.1)", "Zonas mutuamente alcanzables (E0) y elección de pares", "O(n+m)"]],
               [6.8 * cm, 7 * cm, 2.8 * cm]))
S.append(P(f"<b>Estructura de datos.</b> Listas de adyacencia (<font face='Courier'>vector&lt;vector&lt;Arco&gt;&gt;</font>). El grafo tiene {num(INFO['vertices'], 0)} cruces, así que "
           f"una matriz de adyacencia tendría {num(INFO['vertices'] ** 2 / 1e6, 0)} millones de celdas para guardar solo {num(INFO['arcos'], 0)} arcos "
           f"(grado medio {num(INFO['grado_medio_salida'], 2)}): un grafo disperso. Con listas el recorrido de los vecinos de u cuesta lo que cuesta su grado.", BODY))
S.append(P("<b>Dijkstra con cola de prioridad.</b> Mantiene la mejor distancia conocida a cada cruce. "
           "En cada paso saca de un montículo binario el cruce con menor distancia (que ya es definitiva, porque todos los pesos son positivos) "
           "y <i>relaja</i> sus arcos de salida: si pasar por él mejora la distancia de un vecino, la actualiza y lo inserta de nuevo. "
           "Tres detalles de la implementación (<font face='Courier'>src/algoritmos.cpp</font>):"))
S.append(P("&bull; <b>Borrado perezoso:</b> en vez de modificar una entrada de la cola, se inserta otra y se descartan las obsoletas al sacarlas.<br/>"
           "&bull; <b>Parada temprana:</b> se detiene al extraer el destino, porque su distancia ya es definitiva.<br/>"
           "&bull; <b>Arco predecesor:</b> se guarda de qué arco se llegó a cada cruce, no solo desde qué cruce. Así, con calles paralelas entre dos cruces, "
           "la longitud y el tiempo de la ruta se suman exactamente."))
S.append(codigo("""dist[origen] = 0;  cola.push({0, origen});
while (!cola.empty()) {
    auto [d, u] = cola.top();  cola.pop();
    if (d > dist[u]) continue;            // entrada obsoleta
    if (u == destino) break;              // destino fijado
    for (k = 0; k < ady[u].size(); k++) { // para cada arco que sale de u
        Arco& a = ady[u][k];
        double nd = d + a.peso(criterio); // tiempo o longitud
        if (nd < dist[a.destino]) {       // relajacion
            dist[a.destino] = nd;  pred[a.destino] = u;  parc[a.destino] = k;
            cola.push({nd, a.destino});
        }
    }
}"""))
S.append(P("<i>Fragmento simplificado de dijkstra_heap; el código completo cuenta además operaciones y tiempo para los experimentos.</i>", CAP))
S.append(P("<b>Dijkstra lineal.</b> Es el de los apuntes, con un vector de «fijados» y una búsqueda del mínimo recorriendo los n vértices en cada paso: "
           "cuesta O(n^2) aunque el grafo sea disperso. Hace exactamente las mismas relajaciones y se detiene en el mismo punto, así que la <b>única</b> "
           "diferencia entre ambas versiones es cómo se encuentra el mínimo. Eso hace justa la comparación."))
S.append(P("<b>BFS y componentes fuertemente conexas.</b> El BFS recorre el grafo por niveles y se usa para extraer subgrafos conexos de tamaño creciente "
           "(los n primeros cruces alcanzados desde el centro). Las componentes fuertemente conexas se calculan como en el tema 4.3.4.1: "
           "una DFS sobre G anotando el orden posterior, otra sobre el grafo invertido en orden decreciente, y cada árbol de esta segunda DFS es una componente. "
           "Está implementada de forma iterativa para no desbordar la pila con miles de cruces. Para P1 y P2, origen y destino se eligen siempre dentro de la mayor componente, "
           "con lo que todo par tiene ruta."))
S.append(P("<b>Estructura del proyecto.</b> <font face='Courier'>src/grafo.*</font> (lectura del grafo, cruce más cercano, subgrafos), "
           "<font face='Courier'>src/algoritmos.*</font> (los cuatro algoritmos), <font face='Courier'>src/main.cpp</font> (comandos info, exp1, exp2, ruta), "
           "scripts de Python (descarga, figuras) y <font face='Courier'>tests/verificar.py</font>. Un <font face='Courier'>Makefile</font> automatiza todo el flujo."))

# ================================================================== 4. EXPERIMENTOS (T4)
S.append(CondPageBreak(6.5 * cm))
S.append(Seccion(4, "Experimentación, resultados y conclusiones (T4)"))
S.append(P("<b>E0 · Estructura de la red (P3).</b> "
           f"El grafo tiene {int(INFO['componentes_fuertes'])} componentes fuertemente conexas. La mayor contiene {num(INFO['mayor_componente'], 0)} cruces "
           f"({num(INFO['pct_mayor_componente'], 2)} %), y {int(INFO['componentes_de_un_vertice'])} de las demás son un único cruce (no se puede volver a ellos, o no se puede salir, siguiendo los sentidos de circulación). "
           "Para conducir por Murcia se puede ir de casi cualquier punto a casi cualquier otro."))
S.append(P("<b>E1 · Ruta más rápida frente a ruta más corta (P1).</b> Se eligen 1.000 pares de cruces de la mayor componente con una semilla fija (42). "
           "Para cada par se calcula la ruta que minimiza el tiempo (T) y la que minimiza la distancia (D), y se mide cuánto empeora cada una según el criterio contrario."))
S.append(tabla([["Resultado de E1 (1.000 pares)", "Media", "Mediana", "Percentil 90", "Máximo"],
                ["Tiempo extra de D respecto a T (%)", num(E1["pen_tiempo_media"]), num(E1["pen_tiempo_mediana"]), num(E1["pen_tiempo_p90"]), num(E1["pen_tiempo_max"])],
                ["Distancia extra de T respecto a D (%)", num(E1["pen_dist_media"]), num(E1["pen_dist_mediana"]), num(E1["pen_dist_p90"]), num(E1["pen_dist_max"])]],
               [6.8 * cm, 2.4 * cm, 2.4 * cm, 2.6 * cm, 2.4 * cm]))
S.append(Spacer(1, 3))
S.append(P(f"Las dos rutas son distintas en el <b>{num(E1['pct_distintas'])} %</b> de los pares. Entre estos, el coste medio de elegir mal es "
           f"+{num(E1['pen_tiempo_media_distintas'])} % de tiempo (ruta más corta) o +{num(E1['pen_dist_media_distintas'])} % de distancia (ruta más rápida). "
           f"Un viaje medio dura {num(E1['tiempo_medio_T_min'])} min y {num(E1['longitud_media_T_km'])} km. La ruta más corta suele ser más tortuosa: "
           f"pasa por {num(E1['saltos_medios_D'], 0)} tramos de media frente a {num(E1['saltos_medios_T'], 0)} de la rápida."))
S.append(figura(f"{r}_fig_exp1.png", 15.5, "Figura 1. Distribución de la penalización al usar el criterio contrario (E1)."))
S.append(P(f"<b>Ejemplo concreto.</b> Entre dos puntos del núcleo de la red (figura 2), la ruta más rápida tarda {num(RUTA['tiempo_T'] / 60)} min y mide {num(RUTA['longitud_T'] / 1000, 2)} km; "
           f"la más corta ahorra solo {num((RUTA['longitud_T'] - RUTA['longitud_D']) / 1000, 2)} km ({num(100 * (1 - RUTA['longitud_D'] / RUTA['longitud_T']), 0)} %) "
           f"pero tarda {num(RUTA['tiempo_D'] / 60)} min, un {num(100 * (RUTA['tiempo_D'] / RUTA['tiempo_T'] - 1), 0)} % más. Por eso los navegadores optimizan el tiempo."))
S.append(figura(f"{r}_fig_ruta.png", 14, "Figura 2. Ruta más rápida (T) y más corta (D) en un mismo trayecto."))

S.append(P("<b>E2 · Dijkstra con cola de prioridad frente a lineal (P2).</b> Mismo algoritmo, dos formas de buscar el mínimo. "
           "Se extraen subgrafos conexos de 1.000 hasta el mapa completo con BFS desde el centro de la ciudad. "
           "En cada tamaño se ejecutan las mismas consultas (entre 5 y 200, menos cuanto mayor es el mapa, para acotar el tiempo total) con ambas versiones. "
           "Los recuentos de operaciones son deterministas; los milisegundos dependen del ordenador."))
filas = [["Vértices", "Arcos", "Consultas", "Cola de prioridad (ms)", "Lineal (ms)", "Aceleración"]]
for f in E2:
    filas.append([num(f["vertices"], 0), num(f["arcos"], 0), num(f["consultas"], 0), num(f["ms_heap"], 3), num(f["ms_lineal"], 2),
                  f"{num(f['ms_lineal'] / f['ms_heap'], 0)}x"])
S.append(tabla(filas, [2.4 * cm, 2.4 * cm, 2.4 * cm, 3.6 * cm, 3 * cm, 2.8 * cm]))
S.append(Spacer(1, 3))
S.append(figura(f"{r}_fig_exp2.png", 15.5, "Figura 3. Tiempo por consulta (izquierda) y operaciones realizadas (derecha) según el tamaño del grafo (E2)."))
d = E2[-1]
S.append(P(f"La versión lineal crece de forma cuadrática: al multiplicar por 10 los vértices (1.000 a 10.000) el tiempo se multiplica por unas {num(E2[3]['ms_lineal'] / E2[0]['ms_lineal'], 0)}. "
           f"La de cola de prioridad crece casi linealmente (por {num(E2[3]['ms_heap'] / E2[0]['ms_heap'], 0)}). "
           f"En el mapa completo una consulta tarda {num(d['ms_heap'], 2)} ms frente a {num(d['ms_lineal'], 1)} ms: <b>{num(d['ms_lineal'] / d['ms_heap'], 0)} veces</b> más rápida. "
           "En grafos dispersos (m del orden de n) el montículo vale la pena; con un grafo denso la versión lineal sería competitiva. "
           "En todas las consultas ambas versiones dieron exactamente el mismo coste (0 discrepancias)."))

S.append(P("<b>Verificación (P4).</b> Para 20 pares se recalcularon con NetworkX los costes mínimos por tiempo y por distancia, y se compararon con ambas versiones de Dijkstra, "
           f"además del número de componentes fuertes y el tamaño de la mayor: {int(VER['comparaciones'])} comparaciones, <b>{int(VER['discrepancias'])} discrepancias</b> "
           f"(diferencia máxima {VER['max_diferencia']:.1e}, ruido de coma flotante)."))
S.append(P("<b>Conclusiones.</b>"))
S.append(P(f"1. En una ciudad, la ruta más rápida y la más corta casi siempre son distintas ({num(E1['pct_distintas'], 0)} % de los trayectos): la distancia no es un buen sustituto del tiempo, "
           f"y optimizarla cuesta de media un {num(E1['pen_tiempo_media_distintas'], 0)} % más de viaje.<br/>"
           "2. El criterio no cambia el algoritmo, solo el peso, así que un grafo con dos pesos por arco permite contestar a ambas preguntas.<br/>"
           f"3. Con una cola de prioridad Dijkstra pasa de {num(d['ms_lineal'], 0)} ms a {num(d['ms_heap'], 1)} ms por consulta en el mapa completo: la estructura de datos importa más que el algoritmo.<br/>"
           f"4. La red es prácticamente un único bloque conexo ({num(INFO['pct_mayor_componente'], 1)} %), y los resultados se han verificado con una implementación independiente."))
S.append(P("<b>Limitaciones y mejoras.</b> El tiempo de viaje usa la velocidad máxima: no incluye semáforos, giros ni tráfico, así que es una cota optimista. "
           "Los pares son aleatorios, no viajes reales. Como trabajo futuro: A* y Dijkstra bidireccional (no vistos en clase), puntos de articulación para encontrar cruces críticos, y repetir con otras ciudades."))

# ================================================================== 5. REPRODUCIBILIDAD
S.append(CondPageBreak(6.5 * cm))
S.append(Seccion(5, "Reproducibilidad"))
S.append(P("Todo está en el zip, con instrucciones en el <font face='Courier'>README</font>. Con g++ (C++17), make y Python 3: "
           "<font face='Courier'>python3 -m venv venv; source venv/bin/activate; pip install -r requirements.txt; make reproducir</font>. "
           "Esto recompila y repite los experimentos con el mapa entregado, la verificación, las figuras y esta memoria. "
           f"La semilla es fija, por lo que los CSV de E0 y E1 salen idénticos; los tiempos en ms de E2 varían con la máquina. <font face='Courier'>make todo</font> vuelve a descargar el mapa. "
           f"Entorno usado: Fedora Linux, osmnx {M['osmnx']}."))

# ================================================================== 6. REPARTO E IA
S.append(CondPageBreak(6.5 * cm))
S.append(Seccion(6, "Reparto de tareas y uso de IA generativa"))
S.append(tabla([["Tarea", "Responsable"],
                ["Elección del problema y de los datasets; objetivos y preguntas (T1, T2)", A.nombre2.split()[0] + " con apoyo de la IA"],
                ["Preparación del entorno y descarga real del mapa de Murcia en Fedora", A.nombre1.split()[0]],
                ["Ejecución de los experimentos con los datos reales", A.nombre1.split()[0]],
                ["Revisión y comprensión del código C++ y de los scripts (T3)", "Ambos"],
                ["Análisis de resultados y conclusiones (T4)", "Ambos"],
                ["Redacción y revisión final de la memoria; comprobación del zip", "Ambos"]],
               [11.2 * cm, 5.4 * cm]))
S.append(Spacer(1, 4))
S.append(P("<b>Uso de IA generativa.</b> Hemos usado Claude (Anthropic) a lo largo de todo el trabajo, como permite y fomenta la actividad. "
           "Esto es lo que hizo la IA y lo que hicimos nosotros:"))
S.append(tabla([["Fase", "Qué hizo la IA (Claude)", "Qué hicimos nosotros"],
                ["Planteamiento", "Explicó el enunciado y el temario, propuso temas.", "Elegimos el tema (rutas por Murcia) y las preguntas."],
                ["Código C++ y Python", "Generó el código de los algoritmos y de los scripts, y lo explicó paso a paso.", "Lo compilamos, lo ejecutamos y repasamos las funciones hasta poder explicarlas."],
                ["Datos reales", "Escribió el script de descarga. No pudo acceder a OpenStreetMap desde su entorno.", "Descargamos el mapa y ejecutamos todo con los datos reales."],
                ["Verificación", "Escribió la comparación con NetworkX.", "La ejecutamos y comprobamos que no hay discrepancias."],
                ["Figuras y memoria", "Generó las figuras y un borrador de esta memoria a partir de los ficheros de resultados.", "Revisamos, adaptamos el texto y el alcance del trabajo."],
                ["Tamaño del trabajo", "La primera versión era demasiado grande para defenderla.", "Decidimos qué conservar para poder entender todo el código."]],
               [2.9 * cm, 6.9 * cm, 6.8 * cm]))

# ================================================================== 7. VALORACIÓN
S.append(CondPageBreak(6.5 * cm))
S.append(Seccion(7, "Valoración personal y tiempo empleado"))
S.append(P(f"<b>Tiempo aproximado:</b> {A.nombre1.split()[0]}, {A.horas1} horas; {A.nombre2.split()[0]}, {A.horas2} horas."))
S.append(P("<b>Dificultades.</b> Entender cómo se convierte una ciudad en un grafo dirigido con dos pesos, y por qué Dijkstra necesita pesos positivos. "
           "También que los resultados de rendimiento dependen de detalles como parar al extraer el destino o elegir bien los pares de prueba.<br/>"
           "<b>Aprendizajes.</b> Modelar un problema real, implementar Dijkstra de dos formas y ver con datos que la estructura de datos cambia el coste en un orden de magnitud; "
           "diseñar un experimento reproducible y verificarlo con una herramienta independiente.<br/>"
           "<b>Lo positivo.</b> Trabajar con datos reales de nuestra ciudad. <b>Mejorable.</b> Comparar más ciudades y añadir A*."))

# ================================================================== 8. REFERENCIAS
S.append(CondPageBreak(5 * cm))
S.append(Seccion(8, "Referencias"))
S.append(P("&bull; Web de la asignatura y proyecto de ejemplo: aed-umu.github.io/aed-grafos-ejemplo y github.com/AED-UMU/aed-grafos-ejemplo.<br/>"
           "&bull; Temario del tema 4 de AED I: Dijkstra (4.3.3.1), BFS (4.3.1.2) y componentes fuertemente conexas (4.3.4.1).<br/>"
           "&bull; OpenStreetMap contributors. Datos de openstreetmap.org, licencia ODbL.<br/>"
           "&bull; G. Boeing. OSMnx: New methods for acquiring, constructing, analyzing, and visualizing complex street networks. "
           "Computers, Environment and Urban Systems 65, 126-139, 2017.<br/>"
           "&bull; A. Hagberg, D. Schult, P. Swart. Exploring network structure, dynamics, and function using NetworkX. Proceedings of the 7th Python in Science Conference, 2008."))

doc = SimpleDocTemplate(A.salida, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=1.8 * cm,
                        title="AED I - Actividad Tema 4 - Rutas mínimas en Murcia")
doc.build(S, onFirstPage=lambda c, d: None, onLaterPages=pie_pagina)
print("memoria generada:", A.salida)
