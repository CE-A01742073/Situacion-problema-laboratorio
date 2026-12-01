import numpy

from algoritmo import Optimizador


class ProgramacionDinamica:

    LIMITE_CELDAS = 30000000

    def __init__(self, contenedor, productos):
        self.W = contenedor.peso_max
        self.V = contenedor.volumen_util
        self.productos = productos

    def celdas(self):
        return (self.W + 1) * (self.V + 1)

    def resolver(self):
        if self.celdas() > ProgramacionDinamica.LIMITE_CELDAS:
            raise ValueError("La tabla no cabe en memoria")
        tabla = numpy.zeros((self.W + 1, self.V + 1), dtype=numpy.int64)
        for p in self.productos:
            restantes = min(p.disponibles, self.W // p.peso, self.V // p.volumen)
            paquete = 1
            while restantes > 0 and p.ganancia > 0:
                k = min(paquete, restantes)
                restantes -= k
                paquete *= 2
                peso = k * p.peso
                volumen = k * p.volumen
                con_paquete = tabla[:self.W + 1 - peso, :self.V + 1 - volumen] + k * p.ganancia
                numpy.maximum(tabla[peso:, volumen:], con_paquete, out=tabla[peso:, volumen:])
        return int(tabla[self.W][self.V])


class OptimizadorVariante(Optimizador):

    def __init__(self, contenedor, productos, limite_segundos, max_empates,
                 tipo_cota, tipo_voraz):
        Optimizador.__init__(self, contenedor, productos, limite_segundos, max_empates)
        self.tipo_cota = tipo_cota
        self.tipo_voraz = tipo_voraz

    def preparar_ordenes(self):
        Optimizador.preparar_ordenes(self)
        if self.tipo_cota == "combinada":
            self.extras = []
        elif self.tipo_cota == "peso_volumen":
            self.extras = [self.solo_peso, self.solo_volumen]

    def cota_extras(self, desde, peso_libre, vol_libre):
        if len(self.extras) == 0:
            return self.cota_fraccionaria(self.principal, desde, peso_libre, vol_libre)
        return Optimizador.cota_extras(self, desde, peso_libre, vol_libre)

    def cota(self, desde, peso_libre, vol_libre):
        if self.tipo_cota == "peso_volumen":
            return self.cota_extras(desde, peso_libre, vol_libre)
        return Optimizador.cota(self, desde, peso_libre, vol_libre)

    def voraz(self):
        if self.tipo_voraz == "adaptativo":
            return Optimizador.voraz(self)
        mejor = -1
        mejor_cantidades = None
        for mezcla in [self.principal, self.solo_peso, self.solo_volumen]:
            ganancia, cantidades = self.voraz_simple(mezcla[2])
            if ganancia > mejor:
                mejor = ganancia
                mejor_cantidades = cantidades
        return mejor, mejor_cantidades

    def ramificar(self, i, peso_libre, vol_libre, ganancia, x):
        if self.tipo_cota != "peso_volumen":
            Optimizador.ramificar(self, i, peso_libre, vol_libre, ganancia, x)
            return
        # cota del reporte 3: el menor entre solo peso y solo volumen
        self.res.nodos += 1
        if self.se_acabo_el_tiempo():
            self.detenido = True
            self.anotar_pendiente(ganancia + self.cota(i, peso_libre, vol_libre))
            return
        if i == self.n or peso_libre < self.min_w[i] or vol_libre < self.min_v[i]:
            self.registrar(ganancia, x)
            return
        for k in range(self.cuantas_caben(i, peso_libre, vol_libre), -1, -1):
            g2 = ganancia + k * self.g[i]
            p2 = peso_libre - k * self.w[i]
            v2 = vol_libre - k * self.v[i]
            if self.se_poda(g2 + self.cota_extras(i + 1, p2, v2)):
                self.res.podas += 1
                continue
            x[i] = k
            self.ramificar(i + 1, p2, v2, g2, x)
            x[i] = 0
            if self.detenido:
                if k > 0:
                    self.anotar_pendiente(ganancia + self.cota(i, peso_libre, vol_libre))
                return
