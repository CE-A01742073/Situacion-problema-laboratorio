import sys
import time

# finura con la que se busca la mezcla de peso y volumen de la cota
PASOS_MEZCLA = 1000

# mezclas vecinas a la principal que tambien se usan como cota
DESVIOS_MEZCLA = [20, 80, 180]


# peso en kg, volumen en L y ganancia en $ por unidad
class Producto:
    def __init__(self, nombre, peso, volumen, ganancia, disponibles):
        if peso <= 0 or volumen <= 0:
            raise ValueError("El peso y el volumen de " + nombre + " deben ser mayores a cero")
        if ganancia < 0 or disponibles < 0:
            raise ValueError("La ganancia y la cantidad de " + nombre + " no pueden ser negativas")
        self.nombre = nombre
        self.peso = peso
        self.volumen = volumen
        self.ganancia = ganancia
        self.disponibles = disponibles


class Contenedor:
    ESTANDAR = {"20ft": (21700, 28000), "40ft": (26700, 57000)}

    def __init__(self, nombre, peso_max, volumen_util):
        if peso_max <= 0 or volumen_util <= 0:
            raise ValueError("El contenedor debe tener peso y volumen mayores a cero")
        self.nombre = nombre
        self.peso_max = peso_max
        self.volumen_util = volumen_util

    @staticmethod
    def estandar(nombre):
        peso_max, volumen_util = Contenedor.ESTANDAR[nombre]
        return Contenedor(nombre, peso_max, volumen_util)

    def totales(self, productos, cantidades):
        ganancia = 0
        peso = 0
        volumen = 0
        for i in range(len(productos)):
            ganancia += cantidades[i] * productos[i].ganancia
            peso += cantidades[i] * productos[i].peso
            volumen += cantidades[i] * productos[i].volumen
        return ganancia, peso, volumen

    def es_valida(self, productos, cantidades):
        for i in range(len(productos)):
            if cantidades[i] < 0 or cantidades[i] > productos[i].disponibles:
                return False
        ganancia, peso, volumen = self.totales(productos, cantidades)
        return peso <= self.peso_max and volumen <= self.volumen_util


class Resultado:
    def __init__(self):
        self.ganancia = 0
        self.soluciones = []
        self.mas_empates = False
        self.certificado = True
        self.cota_superior = 0
        self.ganancia_voraz = 0
        self.nodos = 0
        self.podas = 0
        self.segundos = 0.0

    # que tan lejos podria estar el optimo si se acaba el tiempo
    def brecha(self):
        if self.cota_superior == 0:
            return 0.0
        return (self.cota_superior - self.ganancia) / self.cota_superior


# ramificacion y poda se toma un nivel por producto y una rama por cantidad
class Optimizador:

    def __init__(self, contenedor, productos, limite_segundos=10.0, max_empates=20):
        self.W = contenedor.peso_max
        self.V = contenedor.volumen_util
        self.originales = productos
        self.limite_segundos = limite_segundos
        self.max_empates = max_empates
        self.res = Resultado()

    # quita lo que no cabe o no deja ganancia y topa las cantidades
    def preprocesar(self):
        self.indices = []
        self.w = []
        self.v = []
        self.g = []
        self.tope = []
        for i in range(len(self.originales)):
            p = self.originales[i]
            tope = min(p.disponibles, self.W // p.peso, self.V // p.volumen)
            if tope == 0 or p.ganancia == 0:
                continue
            self.indices.append(i)
            self.w.append(p.peso)
            self.v.append(p.volumen)
            self.g.append(p.ganancia)
            self.tope.append(tope)
        self.n = len(self.indices)

    # recurso combinado peso y volumen en la misma escala
    def consumo(self, j, a, b):
        return a * self.w[j] * self.V + b * self.v[j] * self.W

    def ordenar_por(self, a, b):
        def rendimiento(j):
            return self.g[j] / self.consumo(j, a, b)
        return sorted(range(self.n), key=rendimiento, reverse=True)

    # llena lo que sobra por rendimiento y parte el ultimo producto
    def cota_fraccionaria(self, mezcla, desde, peso_libre, vol_libre):
        a, b, orden = mezcla
        capacidad = a * peso_libre * self.V + b * vol_libre * self.W
        total = 0
        for j in orden:
            if j < desde:
                continue
            u = self.consumo(j, a, b)
            if self.tope[j] * u <= capacidad:
                capacidad -= self.tope[j] * u
                total += self.tope[j] * self.g[j]
            else:
                total += (capacidad * self.g[j]) // u
                break
        return total

    # busqueda ternaria de la mezcla con la cota mas baja en la raiz
    def elegir_mezcla(self):
        def cota_raiz(a):
            b = PASOS_MEZCLA - a
            return self.cota_fraccionaria((a, b, self.ordenar_por(a, b)),
                                          0, self.W, self.V)
        izq = 0
        der = PASOS_MEZCLA
        while der - izq > 2:
            m1 = izq + (der - izq) // 3
            m2 = der - (der - izq) // 3
            if cota_raiz(m1) <= cota_raiz(m2):
                der = m2
            else:
                izq = m1
        mejor = izq
        for a in range(izq + 1, der + 1):
            if cota_raiz(a) < cota_raiz(mejor):
                mejor = a
        return mejor

    # orden de los niveles del arbol y mezclas que se usan como cota
    def preparar_ordenes(self):
        a = self.elegir_mezcla()
        b = PASOS_MEZCLA - a

        orden = self.ordenar_por(a, b)
        self.indices = [self.indices[j] for j in orden]
        self.w = [self.w[j] for j in orden]
        self.v = [self.v[j] for j in orden]
        self.g = [self.g[j] for j in orden]
        self.tope = [self.tope[j] for j in orden]

        self.principal = (a, b, list(range(self.n)))
        self.solo_peso = (1, 0, self.ordenar_por(1, 0))
        self.solo_volumen = (0, 1, self.ordenar_por(0, 1))
        self.extras = [self.solo_peso, self.solo_volumen]
        for desvio in DESVIOS_MEZCLA:
            for a2 in [a - desvio, a + desvio]:
                if 0 < a2 < PASOS_MEZCLA:
                    b2 = PASOS_MEZCLA - a2
                    self.extras.append((a2, b2, self.ordenar_por(a2, b2)))

        # minimos de lo que falta, para saber cuando ya no cabe nada
        self.min_w = [self.W + 1] * (self.n + 1)
        self.min_v = [self.V + 1] * (self.n + 1)
        for i in range(self.n - 1, -1, -1):
            self.min_w[i] = min(self.w[i], self.min_w[i + 1])
            self.min_v[i] = min(self.v[i], self.min_v[i + 1])

    def cota_extras(self, desde, peso_libre, vol_libre):
        menor = None
        for mezcla in self.extras:
            cota = self.cota_fraccionaria(mezcla, desde, peso_libre, vol_libre)
            if menor is None or cota < menor:
                menor = cota
        return menor

    def cota(self, desde, peso_libre, vol_libre):
        return min(self.cota_fraccionaria(self.principal, desde, peso_libre, vol_libre),
                   self.cota_extras(desde, peso_libre, vol_libre))

    def cuantas_caben(self, j, peso_libre, vol_libre):
        return min(self.tope[j], peso_libre // self.w[j], vol_libre // self.v[j])

    def voraz_simple(self, orden):
        cantidades = [0] * self.n
        peso_libre = self.W
        vol_libre = self.V
        ganancia = 0
        for j in orden:
            k = self.cuantas_caben(j, peso_libre, vol_libre)
            cantidades[j] = k
            peso_libre -= k * self.w[j]
            vol_libre -= k * self.v[j]
            ganancia += k * self.g[j]
        return ganancia, cantidades

    # elige lo que mas gana por la fraccion que gasta de lo que queda
    def voraz_adaptativo(self):
        cantidades = [0] * self.n
        peso_libre = self.W
        vol_libre = self.V
        ganancia = 0
        while True:
            elegido = -1
            mejor_rendimiento = -1.0
            for j in range(self.n):
                if cantidades[j] == self.tope[j]:
                    continue
                if self.w[j] > peso_libre or self.v[j] > vol_libre:
                    continue
                gasto = self.w[j] / peso_libre + self.v[j] / vol_libre
                rendimiento = self.g[j] / gasto
                if rendimiento > mejor_rendimiento:
                    mejor_rendimiento = rendimiento
                    elegido = j
            if elegido == -1:
                break
            caben = min(self.tope[elegido] - cantidades[elegido],
                        self.cuantas_caben(elegido, peso_libre, vol_libre))
            k = max(1, caben // 8)
            cantidades[elegido] += k
            peso_libre -= k * self.w[elegido]
            vol_libre -= k * self.v[elegido]
            ganancia += k * self.g[elegido]
        return ganancia, cantidades

    def voraz(self):
        mejor = -1
        mejor_cantidades = None
        for mezcla in [self.principal, self.solo_peso, self.solo_volumen]:
            ganancia, cantidades = self.voraz_simple(mezcla[2])
            if ganancia > mejor:
                mejor = ganancia
                mejor_cantidades = cantidades
        ganancia, cantidades = self.voraz_adaptativo()
        if ganancia > mejor:
            mejor = ganancia
            mejor_cantidades = cantidades
        return mejor, mejor_cantidades

    def se_poda(self, cota):
        if self.res.mas_empates:
            return cota <= self.mejor
        return cota < self.mejor

    def registrar(self, ganancia, x):
        if ganancia > self.mejor:
            self.mejor = ganancia
            self.empates = [list(x)]
            self.res.mas_empates = False
        elif ganancia == self.mejor and list(x) not in self.empates:
            if len(self.empates) < self.max_empates:
                self.empates.append(list(x))
            else:
                self.res.mas_empates = True

    def se_acabo_el_tiempo(self):
        if self.limite_segundos <= 0 or self.res.nodos % 256 != 0:
            return False
        return time.perf_counter() - self.inicio > self.limite_segundos

    def anotar_pendiente(self, cota):
        if cota > self.cota_abierta:
            self.cota_abierta = cota

    # recorrido del arbol
    def ramificar(self, i, peso_libre, vol_libre, ganancia, x):
        self.res.nodos += 1
        if self.se_acabo_el_tiempo():
            self.detenido = True
            self.anotar_pendiente(ganancia + self.cota(i, peso_libre, vol_libre))
            return

        # hoja
        if i == self.n or peso_libre < self.min_w[i] or vol_libre < self.min_v[i]:
            self.registrar(ganancia, x)
            return

        for k in range(self.cuantas_caben(i, peso_libre, vol_libre), -1, -1):
            g2 = ganancia + k * self.g[i]
            p2 = peso_libre - k * self.w[i]
            v2 = vol_libre - k * self.v[i]

            cota = g2 + self.cota_fraccionaria(self.principal, i + 1, p2, v2)
            if self.se_poda(cota):
                self.res.podas += k + 1
                break
            if self.se_poda(g2 + self.cota_extras(i + 1, p2, v2)):
                self.res.podas += 1
                continue

            x[i] = k
            self.ramificar(i + 1, p2, v2, g2, x)
            x[i] = 0

            if self.detenido:
                # cota de las cantidades que quedaron sin revisar
                if k > 0:
                    self.anotar_pendiente(
                        ganancia + (k - 1) * self.g[i]
                        + self.cota_fraccionaria(self.principal, i + 1,
                                                 peso_libre - (k - 1) * self.w[i],
                                                 vol_libre - (k - 1) * self.v[i]))
                return

    def resolver(self):
        self.inicio = time.perf_counter()
        self.preprocesar()
        self.preparar_ordenes()

        # la solucion voraz es la primera mejor carga
        self.mejor, cantidades = self.voraz()
        self.empates = [cantidades]
        self.res.ganancia_voraz = self.mejor

        self.detenido = False
        self.cota_abierta = 0
        sys.setrecursionlimit(max(10000, self.n + 1000))
        self.ramificar(0, self.W, self.V, 0, [0] * self.n)

        # regresa las cargas en el orden original de los productos
        for carga in self.empates:
            completa = [0] * len(self.originales)
            for j in range(self.n):
                completa[self.indices[j]] = carga[j]
            self.res.soluciones.append(completa)
        self.res.ganancia = self.mejor
        self.res.certificado = not self.detenido
        self.res.cota_superior = max(self.mejor, self.cota_abierta)
        self.res.segundos = time.perf_counter() - self.inicio
        return self.res