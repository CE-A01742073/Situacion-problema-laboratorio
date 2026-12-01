import itertools
import os

from algoritmo import Optimizador
from archivos import Archivo


# prueba todas las combinaciones, solo para comprobar casos chicos
class FuerzaBruta:

    LIMITE = 1000000

    def __init__(self, contenedor, productos):
        self.contenedor = contenedor
        self.productos = productos

    def combinaciones(self):
        total = 1
        for p in self.productos:
            total *= p.disponibles + 1
        return total

    def es_posible(self):
        return self.combinaciones() <= FuerzaBruta.LIMITE

    def resolver(self):
        rangos = [range(p.disponibles + 1) for p in self.productos]
        mejor = -1
        empates = []
        for cantidades in itertools.product(*rangos):
            if not self.contenedor.es_valida(self.productos, cantidades):
                continue
            ganancia = self.contenedor.totales(self.productos, cantidades)[0]
            if ganancia > mejor:
                mejor = ganancia
                empates = [list(cantidades)]
            elif ganancia == mejor:
                empates.append(list(cantidades))
        return mejor, empates

class Prueba:

    def __init__(self, nombre, contenedor, productos):
        self.nombre = nombre
        self.contenedor = contenedor
        self.productos = productos
        self.resultado = None
        self.esperado = None
        self.pasa = False

    def correr(self):
        juez = FuerzaBruta(self.contenedor, self.productos)
        max_empates = 20
        if juez.es_posible():
            max_empates = 100000
        self.resultado = Optimizador(self.contenedor, self.productos,
                                     max_empates=max_empates).resolver()

        self.pasa = True
        # toda carga debe respetar las restricciones
        for carga in self.resultado.soluciones:
            if not self.contenedor.es_valida(self.productos, carga):
                self.pasa = False

        if juez.es_posible():
            self.esperado, cargas = juez.resolver()
            utiles = []
            for carga in cargas:
                sobra = False
                for i in range(len(self.productos)):
                    if self.productos[i].ganancia == 0 and carga[i] > 0:
                        sobra = True
                if not sobra:
                    utiles.append(carga)
            if self.esperado != self.resultado.ganancia:
                self.pasa = False
            if sorted(utiles) != sorted(self.resultado.soluciones):
                self.pasa = False
        return self.pasa


# un archivo .txt, .csv o .xlsx
class CarpetaPruebas:

    def __init__(self, carpeta="pruebas"):
        self.carpeta = carpeta

    def archivos(self):
        nombres = []
        for nombre in sorted(os.listdir(self.carpeta)):
            if nombre.lower().endswith((".txt", ".csv", ".xlsx")):
                nombres.append(nombre)
        return nombres

    def correr(self):
        pruebas = []
        for nombre in self.archivos():
            contenedor, productos = Archivo(os.path.join(self.carpeta, nombre)).leer()
            prueba = Prueba(nombre, contenedor, productos)
            prueba.correr()
            pruebas.append(prueba)
        return pruebas
