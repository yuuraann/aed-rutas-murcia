#!/usr/bin/env python3
"""Analiza los resultados de una ciudad: genera las figuras y un resumen en JSON.

Uso: python scripts/analizar.py <ciudad>

Lee    results/<ciudad>_{info,exp1,exp2}.csv, results/<ciudad>_ruta_*.csv,
       results/<ciudad>_verificacion.txt (opcional), data/<ciudad>.meta
Escribe results/<ciudad>_fig_exp1.png, _fig_exp2.png, _fig_ruta.png, _mapa.html (si hay
        folium) y results/<ciudad>_resumen.json
"""
import json
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

AZUL, NARANJA, GRIS = "#1f5f99", "#d9731a", "#666666"


def leer_meta(ciudad):
    meta = {}
    ruta = Path("data") / f"{ciudad}.meta"
    if ruta.exists():
        for línea in ruta.read_text(encoding="utf-8").splitlines():
            if ": " in línea:
                clave, valor = línea.split(": ", 1)
                meta[clave] = valor
    return meta


def estilo(ax, titulo, xlabel, ylabel):
    ax.set_title(titulo, fontsize=10)
    ax.set_xlabel(xlabel, fontsize=9)
    ax.set_ylabel(ylabel, fontsize=9)
    ax.tick_params(labelsize=8)
    ax.grid(alpha=0.3)


def analizar_exp1(ciudad, res):
    df = pd.read_csv(f"results/{ciudad}_exp1.csv")
    pen_t = (df["tiempo_D"] - df["tiempo_T"]) / df["tiempo_T"] * 100  # coste de ir por la más corta
    pen_d = (df["longitud_T"] - df["longitud_D"]) / df["longitud_D"] * 100  # coste de ir por la más rápida
    dist = df["distintas"] == 1
    res["exp1"] = {
        "pares": int(len(df)),
        "pct_distintas": float(100 * dist.mean()),
        "pen_tiempo_media": float(pen_t.mean()),
        "pen_tiempo_mediana": float(pen_t.median()),
        "pen_tiempo_p90": float(pen_t.quantile(0.9)),
        "pen_tiempo_max": float(pen_t.max()),
        "pen_dist_media": float(pen_d.mean()),
        "pen_dist_mediana": float(pen_d.median()),
        "pen_dist_p90": float(pen_d.quantile(0.9)),
        "pen_dist_max": float(pen_d.max()),
        "pen_tiempo_media_distintas": float(pen_t[dist].mean()) if dist.any() else 0.0,
        "pen_dist_media_distintas": float(pen_d[dist].mean()) if dist.any() else 0.0,
        "tiempo_medio_T_min": float(df["tiempo_T"].mean() / 60),
        "longitud_media_T_km": float(df["longitud_T"].mean() / 1000),
        "saltos_medios_T": float(df["saltos_T"].mean()),
        "saltos_medios_D": float(df["saltos_D"].mean()),
    }
    fig, ejes = plt.subplots(1, 2, figsize=(9, 3.4))
    ejes[0].hist(pen_t, bins=40, color=AZUL)
    estilo(ejes[0], "Ruta más corta (distancia) frente a la más rápida",
           "Tiempo extra respecto a la ruta rápida (%)", "Número de pares")
    ejes[1].hist(pen_d, bins=40, color=NARANJA)
    estilo(ejes[1], "Ruta más rápida (tiempo) frente a la más corta",
           "Distancia extra respecto a la ruta corta (%)", "Número de pares")
    fig.tight_layout()
    fig.savefig(f"results/{ciudad}_fig_exp1.png", dpi=170)
    plt.close(fig)


def analizar_exp2(ciudad, res):
    df = pd.read_csv(f"results/{ciudad}_exp2.csv")
    n = df["vertices"].to_numpy(dtype=float)
    pend_h = float(np.polyfit(np.log(n), np.log(df["ms_heap"]), 1)[0]) if len(df) > 1 else float("nan")
    pend_l = float(np.polyfit(np.log(n), np.log(df["ms_lineal"]), 1)[0]) if len(df) > 1 else float("nan")
    res["exp2"] = {
        "filas": df.to_dict(orient="records"),
        "exponente_heap": pend_h,
        "exponente_lineal": pend_l,
        "aceleracion_ultima": float(df["ms_lineal"].iloc[-1] / df["ms_heap"].iloc[-1]),
        "aceleracion_primera": float(df["ms_lineal"].iloc[0] / df["ms_heap"].iloc[0]),
        "discrepancias_total": int(df["discrepancias"].sum()),
        "consultas_total": int(df["consultas"].sum()),
    }
    fig, ejes = plt.subplots(1, 2, figsize=(9, 3.4))
    ejes[0].loglog(n, df["ms_heap"], "o-", color=AZUL, label="Dijkstra con cola de prioridad")
    ejes[0].loglog(n, df["ms_lineal"], "s-", color=NARANJA, label="Dijkstra lineal (O(n^2))")
    estilo(ejes[0], "Tiempo medio por consulta", "Número de vértices", "Milisegundos")
    ejes[0].legend(fontsize=8)
    ejes[1].loglog(n, df["pasos_lineal"], "s-", color=NARANJA, label="Lineal: vértices extraídos x n")
    ejes[1].loglog(n, df["extraidos_heap"] + df["empujes_heap"], "o-", color=AZUL,
                   label="Cola: extracciones + inserciones")
    estilo(ejes[1], "Operaciones elementales por consulta (independiente de la máquina)",
           "Número de vértices", "Operaciones")
    ejes[1].legend(fontsize=8)
    ejes[1].title.set_fontsize(9)
    fig.tight_layout()
    fig.savefig(f"results/{ciudad}_fig_exp2.png", dpi=170)
    plt.close(fig)


def dibujar_rutas(ciudad):
    rt = Path(f"results/{ciudad}_ruta_tiempo.csv")
    rd = Path(f"results/{ciudad}_ruta_distancia.csv")
    if not (rt.exists() and rd.exists()):
        return False
    t, d = pd.read_csv(rt), pd.read_csv(rd)
    fig, ax = plt.subplots(figsize=(5.2, 4.4))
    ax.plot(d["lon"], d["lat"], "-", color=NARANJA, lw=2.2, label="Ruta más corta (distancia)")
    ax.plot(t["lon"], t["lat"], "-", color=AZUL, lw=2.2, label="Ruta más rápida (tiempo)")
    ax.plot(t["lon"].iloc[0], t["lat"].iloc[0], "o", color="green", ms=8, label="Origen")
    ax.plot(t["lon"].iloc[-1], t["lat"].iloc[-1], "*", color="red", ms=12, label="Destino")
    ax.set_aspect(1 / math.cos(math.radians(t["lat"].mean())))
    estilo(ax, "Ejemplo: dos criterios, dos rutas distintas", "Longitud", "Latitud")
    ax.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2)
    fig.tight_layout()
    fig.savefig(f"results/{ciudad}_fig_ruta.png", dpi=170)
    plt.close(fig)
    try:  # mapa interactivo opcional
        import folium

        m = folium.Map(location=[t["lat"].mean(), t["lon"].mean()], zoom_start=13)
        folium.PolyLine(list(zip(d["lat"], d["lon"])), color="orange", weight=5,
                        tooltip="Ruta más corta").add_to(m)
        folium.PolyLine(list(zip(t["lat"], t["lon"])), color="blue", weight=5,
                        tooltip="Ruta más rápida").add_to(m)
        m.save(f"results/{ciudad}_mapa.html")
    except Exception:
        pass
    return True


def main():
    ciudad = sys.argv[1]
    res = {"ciudad": ciudad, "meta": leer_meta(ciudad)}
    info = pd.read_csv(f"results/{ciudad}_info.csv").set_index("clave")["valor"]
    res["info"] = {k: float(v) for k, v in info.items()}
    analizar_exp1(ciudad, res)
    analizar_exp2(ciudad, res)
    res["tiene_ruta"] = dibujar_rutas(ciudad)
    resumen_ruta = Path(f"results/{ciudad}_ruta_resumen.csv")
    if resumen_ruta.exists():
        r = pd.read_csv(resumen_ruta).set_index("clave")["valor"]
        res["ruta"] = {k: float(v) for k, v in r.items()}
    ver = Path(f"results/{ciudad}_verificacion.txt")
    if ver.exists():
        res["verificación"] = {k: float(v) for k, v in
                               (l.split(": ") for l in ver.read_text().splitlines() if ": " in l)}
    Path(f"results/{ciudad}_resumen.json").write_text(json.dumps(res, indent=2, ensure_ascii=False))
    print(f"Analisis de '{ciudad}' listo: figuras y results/{ciudad}_resumen.json")


if __name__ == "__main__":
    main()
