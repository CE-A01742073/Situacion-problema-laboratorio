import csv
import os
import random

from algoritmo import Producto, Contenedor, Optimizador
from archivos import Archivo
from generador import GeneradorPruebas
from verificacion import FuerzaBruta, Prueba
from alternativas import ProgramacionDinamica
from experimentos import generar_catalogo

SEMILLA = 2026
filas = []

def miles(numero):
    return "{:,}".format(numero)


def leer_archivo(ruta):
    return Archivo(ruta).leer()


def anotar(numero, escenario, esperado, obtenido, correcto):
    if correcto:
        estado = "OK"
    else:
        estado = "FALLA"
    filas.append([numero, escenario, esperado, obtenido, estado])
    print("[" + estado + "] " + str(numero) + ". " + escenario)
    print("       esperado: " + esperado)
    print("       obtenido: " + obtenido)


def describir(productos, solucion):
    partes = []
    for i in range(len(productos)):
        partes.append(productos[i].nombre + "=" + str(solucion[i]))
    return ", ".join(partes)


def ejemplo_mano():
    contenedor = Contenedor("Prueba", 600, 3000)
    productos = [Producto("A", 100, 500, 8000, 3),
                 Producto("B", 200, 900, 18000, 2),
                 Producto("C", 60, 200, 5000, 4)]
    return contenedor, productos


def prueba_ejemplo_mano():
    contenedor, productos = ejemplo_mano()
    res = Optimizador(contenedor, productos).resolver()
    ganancia, peso, volumen = contenedor.totales(productos, res.soluciones[0])
    obtenido = (describir(productos, res.soluciones[0]) + " · $" + miles(ganancia)
                + " · " + str(peso) + " kg · " + miles(volumen) + " L")
    correcto = (res.soluciones == [[2, 2, 0]] and ganancia == 52000
                and peso == 600 and volumen == 2800 and res.certificado)
    anotar(1, "Ejemplo a mano (600 kg, 3,000 L)",
           "A=2, B=2, C=0 · $52,000 · 600 kg · 2,800 L", obtenido, correcto)


# 500 casos al azar contra fuerza bruta
def prueba_fuerza_bruta():
    rng = random.Random(SEMILLA)
    casos = 500
    iguales = 0
    con_empate = 0
    for caso in range(casos):
        n = rng.randint(2, 6)
        productos = []
        for i in range(n):
            productos.append(Producto("P" + str(i), rng.randint(1, 60),
                                      rng.randint(1, 300),
                                      rng.randint(1, 40) * 500,
                                      rng.randint(0, 5)))
        contenedor = Contenedor("C", rng.randint(20, 400), rng.randint(100, 2000))
        res = Optimizador(contenedor, productos, 0, 100000).resolver()
        mejor, empates = FuerzaBruta(contenedor, productos).resolver()
        if res.ganancia == mejor and sorted(res.soluciones) == sorted(empates):
            iguales += 1
        if len(empates) > 1:
            con_empate += 1
    anotar(2, "Contra fuerza bruta, 500 casos al azar de 2 a 6 productos",
           "500 de 500 con la misma ganancia y los mismos empates",
           str(iguales) + " de " + str(casos) + " (" + str(con_empate)
           + " casos tenian empates)", iguales == casos)


def prueba_empates():
    contenedor = Contenedor("C", 100, 1000)
    productos = [Producto("X1", 50, 100, 1000, 2), Producto("X2", 50, 100, 1000, 2)]
    res = Optimizador(contenedor, productos).resolver()
    obtenido = "$" + miles(res.ganancia) + " con " + str(sorted(res.soluciones))
    correcto = (res.ganancia == 2000
                and sorted(res.soluciones) == [[0, 2], [1, 1], [2, 0]])
    anotar(3, "Dos productos identicos, caben 2 unidades",
           "$2,000 con [[0, 2], [1, 1], [2, 0]]", obtenido, correcto)

    res = Optimizador(contenedor, productos, max_empates=2).resolver()
    obtenido = (str(len(res.soluciones)) + " combinaciones guardadas, aviso de mas empates: "
                + str(res.mas_empates))
    correcto = len(res.soluciones) == 2 and res.mas_empates and res.ganancia == 2000
    anotar(4, "Mismo caso con tope de 2 empates",
           "2 combinaciones guardadas, aviso de mas empates: True", obtenido, correcto)


# casos limite
def prueba_entradas_raras():
    contenedor = Contenedor("C", 100, 1000)
    productos = [Producto("Gigante", 500, 200, 99999, 5),
                 Producto("Normal", 40, 300, 1000, 5)]
    res = Optimizador(contenedor, productos).resolver()
    obtenido = describir(productos, res.soluciones[0]) + " · $" + miles(res.ganancia)
    anotar(5, "Limite: un producto que no cabe ni una vez",
           "Gigante=0, Normal=2 · $2,000", obtenido,
           res.soluciones == [[0, 2]] and res.ganancia == 2000)

    res = Optimizador(contenedor, []).resolver()
    obtenido = "$" + miles(res.ganancia) + ", soluciones " + str(res.soluciones)
    anotar(6, "Limite: 0 productos", "$0, soluciones [[]]", obtenido,
           res.ganancia == 0 and res.soluciones == [[]] and res.certificado)

    productos = [Producto("Agotado", 10, 10, 5000, 0),
                 Producto("Sin_ganancia", 10, 10, 0, 5)]
    res = Optimizador(contenedor, productos).resolver()
    obtenido = "$" + miles(res.ganancia) + ", soluciones " + str(res.soluciones)
    anotar(7, "Limite: producto agotado y producto sin ganancia",
           "$0, soluciones [[0, 0]]", obtenido,
           res.ganancia == 0 and res.soluciones == [[0, 0]])

    productos = [Producto("Justo", 25, 250, 700, 10)]
    res = Optimizador(contenedor, productos).resolver()
    ganancia, peso, volumen = contenedor.totales(productos, res.soluciones[0])
    obtenido = "Justo=" + str(res.soluciones[0][0]) + " · " + str(peso) + " kg · " + miles(volumen) + " L"
    anotar(8, "Limite: la carga llena exactamente peso y volumen",
           "Justo=4 · 100 kg · 1,000 L", obtenido,
           res.soluciones == [[4]] and peso == 100 and volumen == 1000)

    errores = 0
    malos = ["C 100kg 1000L\nP 10kg 10L $-5 3u\n",
             "C 100kg 1000L\nP 10.5kg 10L $5 3u\n",
             "C 100kg 1000L\nP 10kg 10L $5\n",
             "P 10kg 10L $5 3u\n"]
    for texto in malos:
        with open("resultados/_entrada_mala.txt", "w", encoding="utf-8") as archivo:
            archivo.write(texto)
        try:
            leer_archivo("resultados/_entrada_mala.txt")
        except ValueError:
            errores += 1
    os.remove("resultados/_entrada_mala.txt")
    anotar(9, "Limite: archivos con ganancia negativa, decimales, columna faltante o sin contenedor",
           "4 de 4 rechazados con mensaje de error",
           str(errores) + " de 4 rechazados con mensaje de error", errores == 4)


def prueba_pesados_voluminosos():
    contenedor = Contenedor("C", 1000, 5000)
    pesado = Producto("Pesado", 100, 50, 1000, 50)
    voluminoso = Producto("Voluminoso", 10, 500, 1000, 50)

    res = Optimizador(contenedor, [pesado]).resolver()
    g1, p1, v1 = contenedor.totales([pesado], res.soluciones[0])
    res = Optimizador(contenedor, [voluminoso]).resolver()
    g2, p2, v2 = contenedor.totales([voluminoso], res.soluciones[0])
    res = Optimizador(contenedor, [pesado, voluminoso]).resolver()
    g3, p3, v3 = contenedor.totales([pesado, voluminoso], res.soluciones[0])
    obtenido = ("solo pesados " + str(p1) + " kg y " + str(v1) + " L; solo voluminosos "
                + str(p2) + " kg y " + miles(v2) + " L; juntos $" + miles(g3) + " con "
                + str(p3) + " kg y " + miles(v3) + " L")
    correcto = (p1 == 1000 and v1 == 500 and p2 == 100 and v2 == 5000
                and g3 == 18000 and p3 == 990 and v3 == 4950)
    anotar(10, "Pesados contra voluminosos (1,000 kg, 5,000 L)",
           "solo pesados 1000 kg y 500 L; solo voluminosos 100 kg y 5,000 L; "
           "juntos $18,000 con 990 kg y 4,950 L", obtenido, correcto)


# casos contra programacion dinamica
def prueba_programacion_dinamica():
    rng = random.Random(SEMILLA + 1)
    casos = 40
    iguales = 0
    for caso in range(casos):
        productos = generar_catalogo(rng, rng.randint(8, 30))
        contenedor = Contenedor("C", rng.randint(400, 1500), rng.randint(800, 3000))
        res = Optimizador(contenedor, productos, 0, 1).resolver()
        if res.ganancia == ProgramacionDinamica(contenedor, productos).resolver():
            iguales += 1
    anotar(11, "Contra programacion dinamica, 40 casos de 8 a 30 productos (fuerza bruta ya no alcanza)",
           "40 de 40 con la misma ganancia", str(iguales) + " de " + str(casos), iguales == casos)


def prueba_frases():
    casos = 500
    pasan = 0
    for i in range(casos):
        cont, lista = GeneradorPruebas("frase " + str(i)).generar()
        contenedor = Contenedor(cont[0], cont[1], cont[2])
        productos = [Producto(d[0], d[1], d[2], d[3], d[4]) for d in lista]
        if Prueba("frase " + str(i), contenedor, productos).correr():
            pasan += 1
    anotar(15, "500 pruebas generadas por frase (\"frase 0\" a \"frase 499\") contra fuerza bruta",
           "500 de 500 pasan", str(pasan) + " de " + str(casos), pasan == casos)


def prueba_escala():
    rng = random.Random(SEMILLA + 2)
    productos = generar_catalogo(rng, 300)
    correcto = True
    partes = []
    for nombre in ["20ft", "40ft"]:
        contenedor = Contenedor.estandar(nombre)
        res = Optimizador(contenedor, productos, 10).resolver()
        valida = contenedor.es_valida(productos, res.soluciones[0])
        ganancia = contenedor.totales(productos, res.soluciones[0])[0]
        if not (valida and ganancia == res.ganancia and res.ganancia >= res.ganancia_voraz
                and res.segundos < 11 and res.cota_superior >= res.ganancia):
            correcto = False
        if res.certificado:
            estado = "optimo comprobado"
        else:
            estado = "brecha " + "{:.3f}".format(100 * res.brecha()) + " %"
        partes.append(nombre + ": $" + miles(res.ganancia) + ", valida, "
                      + estado + ", " + "{:.2f}".format(res.segundos) + " s, "
                      + miles(res.nodos) + " nodos")
    anotar(12, "300 productos en contenedores de 20 y 40 pies",
           "carga valida en menos de 10 s, con optimo comprobado o brecha reportada",
           "; ".join(partes), correcto)


# la cota que se reporta al acabarse el tiempo debe ser valida
def prueba_limite_tiempo():
    rng = random.Random(SEMILLA + 3)
    productos = generar_catalogo(rng, 120)
    contenedor = Contenedor.estandar("20ft")
    completo = Optimizador(contenedor, productos, 0, 1).resolver()
    corto = Optimizador(contenedor, productos, 0.001, 1).resolver()
    valida = contenedor.es_valida(productos, corto.soluciones[0])
    obtenido = ("optimo real $" + miles(completo.ganancia) + "; con 1 ms: $"
                + miles(corto.ganancia) + ", valida=" + str(valida) + ", certificado="
                + str(corto.certificado) + ", cota $" + miles(corto.cota_superior))
    correcto = (valida and not corto.certificado
                and corto.ganancia <= completo.ganancia <= corto.cota_superior)
    anotar(13, "Limite de tiempo de 1 ms en un caso de 120 productos",
           "carga valida, sin certificar, y mejor <= optimo real <= cota",
           obtenido, correcto)


def prueba_txt_excel():
    c1, p1 = leer_archivo("datos/ejemplo_mano.txt")
    c2, p2 = leer_archivo("datos/ejemplo_mano.xlsx")
    r1 = Optimizador(c1, p1).resolver()
    r2 = Optimizador(c2, p2).resolver()
    c3, p3 = leer_archivo("datos/catalogo_nautico.txt")
    c4, p4 = leer_archivo("datos/catalogo_nautico.xlsx")
    r3 = Optimizador(c3, p3).resolver()
    r4 = Optimizador(c4, p4).resolver()
    obtenido = ("ejemplo: $" + miles(r1.ganancia) + " y $" + miles(r2.ganancia)
                + "; catalogo: $" + miles(r3.ganancia) + " y $" + miles(r4.ganancia))
    correcto = (r1.ganancia == r2.ganancia and r1.soluciones == r2.soluciones
                and r3.ganancia == r4.ganancia and r3.soluciones == r4.soluciones)
    anotar(14, "Mismo caso leido de .txt y de Excel (ejemplo a mano y catalogo de 40 productos)",
           "misma ganancia y mismas cantidades en los dos formatos", obtenido, correcto)


def main():
    os.makedirs("resultados", exist_ok=True)
    prueba_ejemplo_mano()
    prueba_fuerza_bruta()
    prueba_empates()
    prueba_entradas_raras()
    prueba_pesados_voluminosos()
    prueba_programacion_dinamica()
    prueba_escala()
    prueba_limite_tiempo()
    prueba_txt_excel()
    prueba_frases()

    with open("resultados/pruebas.csv", "w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(["#", "Escenario", "Esperado", "Obtenido", "Estado"])
        escritor.writerows(filas)

    aprobadas = 0
    for fila in filas:
        if fila[4] == "OK":
            aprobadas += 1
    print()
    print(str(aprobadas) + " de " + str(len(filas)) + " pruebas pasaron")


if __name__ == "__main__":
    main()
