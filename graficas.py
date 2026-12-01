import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

AZUL = "#257de0"
NARANJA = "#f47230"
TINTA = "#191919"
GRIS = "#666666"

plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": "#bbbbbb", "axes.labelcolor": GRIS,
    "xtick.color": GRIS, "ytick.color": GRIS, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e6e6",
    "grid.linewidth": 0.6, "axes.titlesize": 11, "axes.titleweight": "bold",
    "axes.titlecolor": TINTA, "legend.frameon": False,
})


def leer(nombre):
    with open("resultados/" + nombre, encoding="utf-8") as archivo:
        return list(csv.DictReader(archivo))


def guardar(fig, nombre):
    fig.tight_layout()
    fig.savefig("figuras/" + nombre, dpi=170)
    plt.close(fig)
    print("  -> figuras/" + nombre)


def figura_bruta():
    filas = leer("exp_bruta.csv")
    n = [int(f["n"]) for f in filas]
    bruta = [float(f["ms_fuerza_bruta"]) for f in filas]
    ryp = [float(f["ms_ramificacion_poda"]) for f in filas]
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    ax.plot(n, bruta, color=NARANJA, linewidth=2, marker="o", markersize=6, label="Fuerza bruta")
    ax.plot(n, ryp, color=AZUL, linewidth=2, marker="s", markersize=6, label="Ramificación y poda")
    ax.set_yscale("log")
    ax.set_xlabel("Productos (5 cantidades posibles por producto)")
    ax.set_ylabel("Milisegundos (escala logarítmica)")
    ax.set_title("Fuerza bruta contra ramificación y poda")
    ax.annotate(f"{bruta[-1]:,.0f} ms", (n[-1], bruta[-1]), textcoords="offset points",
                xytext=(-8, 6), ha="right", color=TINTA)
    ax.annotate(f"{ryp[-1]:.2f} ms", (n[-1], ryp[-1]), textcoords="offset points",
                xytext=(-8, 8), ha="right", color=TINTA)
    ax.legend(loc="upper left")
    guardar(fig, "fig1_fuerza_bruta.png")


def figura_dinamica():
    filas = leer("exp_dinamica.csv")
    celdas = [int(f["celdas"]) / 1e6 for f in filas]
    pd = [float(f["seg_dinamica"]) for f in filas]
    ryp = [float(f["seg_ramificacion_poda"]) for f in filas]
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    ax.plot(celdas, pd, color=NARANJA, linewidth=2, marker="o", markersize=6,
            label="Programación dinámica")
    ax.plot(celdas, ryp, color=AZUL, linewidth=2, marker="s", markersize=6,
            label="Ramificación y poda")
    for i in range(2, len(filas)):
        ax.annotate(filas[i]["pct_20ft"] + " %", (celdas[i], pd[i]),
                    textcoords="offset points", xytext=(0, 7), ha="center", color=GRIS, fontsize=8)
    ax.set_xlabel("Millones de celdas de la tabla (la etiqueta es el % de un contenedor de 20 pies)")
    ax.set_ylabel("Segundos")
    ax.set_title("Programación dinámica contra ramificación y poda, 30 productos")
    ax.legend(loc="upper left")
    guardar(fig, "fig2_programacion_dinamica.png")


def figura_escala():
    filas = leer("exp_escala.csv")
    n = [int(f["n"]) for f in filas]
    mediana = [float(f["seg_mediana"]) for f in filas]
    peor = [float(f["seg_peor"]) for f in filas]
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    ax.plot(n, peor, color=NARANJA, linewidth=2, marker="o", markersize=6, label="Peor caso")
    ax.plot(n, mediana, color=AZUL, linewidth=2, marker="s", markersize=6, label="Mediana")
    ax.axhline(10, color=GRIS, linewidth=1, linestyle="--")
    ax.annotate("límite de 10 s", (n[0], 10), textcoords="offset points", xytext=(0, 4),
                color=GRIS, fontsize=8)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(n)
    ax.set_xticklabels([str(x) for x in n])
    ax.minorticks_off()
    ax.set_xlabel("Productos en el catálogo")
    ax.set_ylabel("Segundos (escala logarítmica)")
    ax.set_title("Tiempo de respuesta en contenedores de 20 y 40 pies")
    ax.legend(loc="upper left")
    guardar(fig, "fig3_escala.png")


def figura_cotas():
    filas = leer("exp_cotas.csv")
    nombres = []
    certificadas = {}
    total = {}
    for f in filas:
        nombre = f["variante"]
        if nombre not in certificadas:
            nombres.append(nombre)
            certificadas[nombre] = 0
            total[nombre] = 0
        certificadas[nombre] += int(f["certificadas"])
        total[nombre] += int(f["instancias"])
    nombres.reverse()
    valores = [100 * certificadas[x] / total[x] for x in nombres]
    fig, ax = plt.subplots(figsize=(8.2, 3.2))
    barras = ax.barh(nombres, valores, color=AZUL, height=0.6)
    barras[0].set_color(NARANJA)
    for i in range(len(nombres)):
        ax.annotate(str(certificadas[nombres[i]]) + " de " + str(total[nombres[i]]),
                    (valores[i], i), textcoords="offset points", xytext=(5, -3), color=TINTA)
    ax.set_xlim(0, 118)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("% de 48 instancias (25 a 200 productos) con óptimo comprobado en 3 s")
    ax.set_title("Qué aporta cada decisión de diseño", loc="left")
    guardar(fig, "fig4_cotas.png")


def figura_voraz():
    filas = leer("exp_escala.csv")
    n = [f["n"] for f in filas]
    simple = [float(f["perdida_voraz_simple_prom_pct"]) for f in filas]
    adaptativo = [float(f["perdida_voraz_adaptativo_prom_pct"]) for f in filas]
    posiciones = list(range(len(n)))
    ancho = 0.38
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    ax.bar([p - ancho / 2 - 0.01 for p in posiciones], simple, ancho, color=NARANJA,
           label="Voraz simple (orden fijo)")
    ax.bar([p + ancho / 2 + 0.01 for p in posiciones], adaptativo, ancho, color=AZUL,
           label="Voraz adaptativo")
    ax.set_xticks(posiciones)
    ax.set_xticklabels(n)
    ax.grid(axis="x", visible=False)
    ax.set_xlabel("Productos en el catálogo")
    ax.set_ylabel("% de ganancia perdida frente al óptimo")
    ax.set_title("Cuánto deja de ganar una solución voraz")
    ax.set_ylim(0, max(simple) * 1.3)
    ax.legend(loc="upper center", ncol=2)
    guardar(fig, "fig5_voraz.png")


if __name__ == "__main__":
    os.makedirs("figuras", exist_ok=True)
    figura_bruta()
    figura_dinamica()
    figura_escala()
    figura_cotas()
    figura_voraz()
