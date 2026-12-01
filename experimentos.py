import csv
import os
import platform
import random
import sys
import time

from algoritmo import Producto, Contenedor, Optimizador
from alternativas import ProgramacionDinamica, OptimizadorVariante
from archivos import Archivo
from verificacion import FuerzaBruta

SEMILLA = 2026


def generar_catalogo(rng, n):
    productos = []
    for i in range(n):
        familia = rng.random()
        if familia < 0.33:
            peso = rng.randint(15, 250)
            volumen = max(1, int(peso * rng.uniform(0.3, 1.2)))
        elif familia < 0.66:
            peso = rng.randint(2, 60)
            volumen = int(peso * rng.uniform(4, 20))
        else:
            peso = rng.randint(5, 220)
            volumen = int(peso * rng.uniform(1.2, 5))
        ganancia = peso * rng.uniform(30, 90) + volumen * rng.uniform(5, 25)
        ganancia = int(ganancia / 50) * 50 + 50
        productos.append(Producto("P" + str(i + 1), peso, volumen, ganancia,
                                  rng.randint(5, 300)))
    return productos


def contenedor_alterno(s):
    if s % 2 == 0:
        return Contenedor.estandar("20ft")
    return Contenedor.estandar("40ft")


def voraz_simple(contenedor, productos):
    opt = OptimizadorVariante(contenedor, productos, 0, 1, "completa", "simple")
    opt.preprocesar()
    opt.preparar_ordenes()
    return opt.voraz()[0]


def guardar(nombre, encabezados, filas):
    with open("resultados/" + nombre, "w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(encabezados)
        escritor.writerows(filas)
    print("  -> resultados/" + nombre)


def promedio(lista):
    return sum(lista) / len(lista)


def mediana(lista):
    return sorted(lista)[len(lista) // 2]


# A. de 10 a 800 productos en 20 y 40 pies
def experimento_escala():
    print("A. Escala")
    limite = 10.0
    instancias = 20
    detalle = []
    resumen = []
    for n in [10, 25, 50, 100, 200, 400, 800]:
        tiempos = []
        nodos = []
        brechas = []
        perdida_simple = []
        perdida_adaptativo = []
        certificados = 0
        for s in range(instancias):
            rng = random.Random(SEMILLA * 1000 + n * 100 + s)
            productos = generar_catalogo(rng, n)
            contenedor = contenedor_alterno(s)
            res = Optimizador(contenedor, productos, limite, 20).resolver()
            simple = voraz_simple(contenedor, productos)
            tiempos.append(res.segundos)
            nodos.append(res.nodos)
            brechas.append(100 * res.brecha())
            if res.certificado:
                certificados += 1
            perdida_simple.append(100 * (res.ganancia - simple) / res.ganancia)
            perdida_adaptativo.append(100 * (res.ganancia - res.ganancia_voraz) / res.ganancia)
            detalle.append([n, s, contenedor.nombre, res.ganancia, res.ganancia_voraz,
                            simple, int(res.certificado), round(100 * res.brecha(), 5),
                            res.nodos, res.podas, round(res.segundos, 4),
                            len(res.soluciones), int(res.mas_empates)])
        resumen.append([n, instancias, certificados,
                        round(promedio(tiempos), 4), round(mediana(tiempos), 4),
                        round(max(tiempos), 4), int(promedio(nodos)), int(mediana(nodos)),
                        round(max(brechas), 4),
                        round(promedio(perdida_simple), 3), round(max(perdida_simple), 3),
                        round(promedio(perdida_adaptativo), 3)])
        print("  n=" + str(n), resumen[-1][2:])
    guardar("exp_escala_detalle.csv",
            ["n", "instancia", "contenedor", "ganancia", "voraz_adaptativo", "voraz_simple",
             "certificado", "brecha_pct", "nodos", "podas", "segundos", "soluciones",
             "mas_empates"], detalle)
    guardar("exp_escala.csv",
            ["n", "instancias", "certificadas", "seg_promedio", "seg_mediana", "seg_peor",
             "nodos_promedio", "nodos_mediana", "brecha_max_pct",
             "perdida_voraz_simple_prom_pct", "perdida_voraz_simple_max_pct",
             "perdida_voraz_adaptativo_prom_pct"], resumen)

# B. que aporta cada cota y cada voraz
VARIANTES = [
    ("1. Reporte 3: cota peso/volumen + voraz simple", "peso_volumen", "simple"),
    ("2. + voraz adaptativo", "peso_volumen", "adaptativo"),
    ("3. Cota combinada sola + voraz adaptativo", "combinada", "adaptativo"),
    ("4. Todas las cotas + voraz simple", "completa", "simple"),
    ("5. Final: todas las cotas + voraz adaptativo", "completa", "adaptativo"),
]


def experimento_cotas():
    print("B. Cotas y voraz")
    limite = 3.0
    instancias = 12
    filas = []
    for n in [25, 50, 100, 200]:
        for nombre, tipo_cota, tipo_voraz in VARIANTES:
            tiempos = []
            nodos = []
            brechas = []
            certificados = 0
            for s in range(instancias):
                rng = random.Random(SEMILLA * 1000 + n * 100 + s)
                productos = generar_catalogo(rng, n)
                res = OptimizadorVariante(contenedor_alterno(s), productos, limite, 20,
                                          tipo_cota, tipo_voraz).resolver()
                tiempos.append(res.segundos)
                nodos.append(res.nodos)
                brechas.append(100 * res.brecha())
                if res.certificado:
                    certificados += 1
            filas.append([n, nombre, instancias, certificados,
                          round(promedio(tiempos), 4), int(promedio(nodos)),
                          round(promedio(brechas), 4), round(max(brechas), 4)])
            print("  n=" + str(n), nombre, filas[-1][3:])
    guardar("exp_cotas.csv",
            ["n", "variante", "instancias", "certificadas", "seg_promedio",
             "nodos_promedio", "brecha_prom_pct", "brecha_max_pct"], filas)


# C1. fuerza bruta contra ramificacion
def experimento_bruta():
    print("C1. Fuerza bruta")
    instancias = 10
    filas = []
    for n in range(2, 9):
        t_bruta = []
        t_ryp = []
        nodos = []
        iguales = 0
        for s in range(instancias):
            rng = random.Random(SEMILLA * 7 + n * 100 + s)
            productos = generar_catalogo(rng, n)
            for p in productos:
                p.disponibles = 4
            contenedor = Contenedor("chico", 60 * n, 250 * n)
            juez = FuerzaBruta(contenedor, productos)
            inicio = time.perf_counter()
            mejor, empates = juez.resolver()
            t_bruta.append(time.perf_counter() - inicio)
            res = Optimizador(contenedor, productos, 0, 100000).resolver()
            t_ryp.append(res.segundos)
            nodos.append(res.nodos)
            if res.ganancia == mejor and sorted(res.soluciones) == sorted(empates):
                iguales += 1
        filas.append([n, juez.combinaciones(), round(promedio(t_bruta) * 1000, 3),
                      round(promedio(t_ryp) * 1000, 3), int(promedio(nodos)),
                      iguales, instancias])
        print("  n=" + str(n), filas[-1][1:])
    guardar("exp_bruta.csv",
            ["n", "combinaciones", "ms_fuerza_bruta", "ms_ramificacion_poda",
             "nodos_promedio", "coinciden", "instancias"], filas)


# C2. programacion dinamica contra ramificacion
def experimento_dinamica():
    print("C2. Programacion dinamica")
    instancias = 5
    filas = []
    for porcentaje in [1, 2, 5, 10, 15]:
        t_pd = []
        t_ryp = []
        iguales = 0
        contenedor = Contenedor(str(porcentaje) + "% de 20ft",
                                21700 * porcentaje // 100, 28000 * porcentaje // 100)
        for s in range(instancias):
            rng = random.Random(SEMILLA * 13 + s)
            productos = generar_catalogo(rng, 30)
            dinamica = ProgramacionDinamica(contenedor, productos)
            inicio = time.perf_counter()
            ganancia_pd = dinamica.resolver()
            t_pd.append(time.perf_counter() - inicio)
            res = Optimizador(contenedor, productos, 0, 1).resolver()
            t_ryp.append(res.segundos)
            if res.ganancia == ganancia_pd:
                iguales += 1
        filas.append([porcentaje, contenedor.peso_max, contenedor.volumen_util,
                      dinamica.celdas(), round(dinamica.celdas() * 8 / 1e6, 1),
                      round(promedio(t_pd), 4), round(promedio(t_ryp), 4),
                      iguales, instancias])
        print("  " + str(porcentaje) + "%", filas[-1][1:])
    guardar("exp_dinamica.csv",
            ["pct_20ft", "W", "V", "celdas", "MB_tabla", "seg_dinamica",
             "seg_ramificacion_poda", "coinciden", "instancias"], filas)


# D. catalogo ilustrativo
def experimento_catalogo():
    print("D. Catalogo nautico")
    filas = []
    for nombre in ["20ft", "40ft"]:
        contenedor, productos = Archivo("datos/catalogo_nautico.xlsx").leer(nombre)
        res = Optimizador(contenedor, productos).resolver()
        simple = voraz_simple(contenedor, productos)
        ganancia, peso, volumen = contenedor.totales(productos, res.soluciones[0])
        filas.append([nombre, len(productos), res.ganancia, simple, res.ganancia_voraz,
                      res.ganancia - simple, round(100 * peso / contenedor.peso_max, 1),
                      round(100 * volumen / contenedor.volumen_util, 1),
                      int(res.certificado), res.nodos, round(res.segundos, 4)])
        print("  " + nombre, filas[-1][2:])
    guardar("exp_catalogo.csv",
            ["contenedor", "productos", "ganancia_optima", "voraz_simple", "voraz_adaptativo",
             "diferencia_optimo_vs_simple", "peso_usado_pct", "volumen_usado_pct",
             "certificado", "nodos", "segundos"], filas)


def main():
    os.makedirs("resultados", exist_ok=True)
    with open("resultados/entorno.txt", "w", encoding="utf-8") as archivo:
        archivo.write("Python " + platform.python_version() + "\n")
        archivo.write(platform.platform() + "\n")
        archivo.write("Semilla: " + str(SEMILLA) + "\n")

    disponibles = {"escala": experimento_escala, "cotas": experimento_cotas,
                   "bruta": experimento_bruta, "dinamica": experimento_dinamica,
                   "catalogo": experimento_catalogo}
    if len(sys.argv) > 1:
        disponibles[sys.argv[1]]()
    else:
        for nombre in ["catalogo", "bruta", "dinamica", "escala", "cotas"]:
            disponibles[nombre]()


if __name__ == "__main__":
    main()
