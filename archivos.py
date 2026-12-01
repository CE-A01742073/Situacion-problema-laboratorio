import csv

from algoritmo import Producto, Contenedor


class Archivo:

    def __init__(self, ruta):
        self.ruta = ruta
        self.contenedor = None
        self.productos = []

    # convierte en entero
    @staticmethod
    def a_entero(texto, campo):
        limpio = str(texto).strip().replace(",", "").replace("$", "")
        while len(limpio) > 0 and not limpio[-1].isdigit():
            limpio = limpio[:-1]
        try:
            valor = float(limpio)
        except ValueError:
            raise ValueError("El valor '" + str(texto) + "' de " + campo + " no es un numero")
        if valor != int(valor):
            raise ValueError("El valor de " + campo + " debe ser entero: " + str(texto))
        return int(valor)

    def agregar_producto(self, campos):
        if len(campos) < 5 or campos[4] is None:
            raise ValueError("Producto incompleto: " + str(campos[0]))
        self.productos.append(Producto(str(campos[0]).strip(),
                                       Archivo.a_entero(campos[1], "peso"),
                                       Archivo.a_entero(campos[2], "volumen"),
                                       Archivo.a_entero(campos[3], "ganancia"),
                                       Archivo.a_entero(campos[4], "disponibles")))

    def leer_txt(self):
        with open(self.ruta, encoding="utf-8") as archivo:
            for linea in archivo:
                partes = linea.split()
                if len(partes) == 0 or partes[0].startswith("#"):
                    continue
                if self.contenedor is None:
                    if len(partes) != 3:
                        raise ValueError("La primera linea debe ser: nombre peso volumen")
                    self.contenedor = Contenedor(partes[0],
                                                 Archivo.a_entero(partes[1], "peso maximo"),
                                                 Archivo.a_entero(partes[2], "volumen util"))
                else:
                    self.agregar_producto(partes)

    def leer_csv(self):
        with open(self.ruta, newline="", encoding="utf-8") as archivo:
            for fila in csv.reader(archivo):
                if len(fila) == 0 or fila[0].strip() == "" or fila[0].startswith("#"):
                    continue
                if fila[0].strip().lower() == "producto":
                    continue
                if self.contenedor is None:
                    if len(fila) != 3:
                        raise ValueError("La primera fila debe ser: nombre,peso,volumen")
                    self.contenedor = Contenedor(fila[0].strip(),
                                                 Archivo.a_entero(fila[1], "peso maximo"),
                                                 Archivo.a_entero(fila[2], "volumen util"))
                else:
                    self.agregar_producto(fila)

    def leer_excel(self):
        import openpyxl
        libro = openpyxl.load_workbook(self.ruta, data_only=True)
        if "Productos" in libro.sheetnames:
            hoja = libro["Productos"]
        else:
            hoja = libro.worksheets[0]
        for fila in hoja.iter_rows(min_row=2, values_only=True):
            if fila[0] is not None:
                self.agregar_producto(fila)
        if "Contenedor" in libro.sheetnames:
            fila = list(libro["Contenedor"].iter_rows(min_row=2, max_row=2, values_only=True))[0]
            self.contenedor = Contenedor(str(fila[0]),
                                         Archivo.a_entero(fila[1], "peso maximo"),
                                         Archivo.a_entero(fila[2], "volumen util"))

    def leer(self, nombre_contenedor=None):
        if self.ruta.lower().endswith(".xlsx"):
            self.leer_excel()
        elif self.ruta.lower().endswith(".csv"):
            self.leer_csv()
        else:
            self.leer_txt()
        if nombre_contenedor is not None:
            self.contenedor = Contenedor.estandar(nombre_contenedor)
        if self.contenedor is None:
            raise ValueError("Falta el contenedor: usa --contenedor 20ft o 40ft")
        return self.contenedor, self.productos


def guardar_pedido(ruta, productos, carga):
    with open(ruta, "w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(["Producto", "Unidades", "Peso total (kg)",
                           "Volumen total (L)", "Ganancia total ($)"])
        for i in range(len(productos)):
            if carga[i] > 0:
                p = productos[i]
                escritor.writerow([p.nombre, carga[i], carga[i] * p.peso,
                                   carga[i] * p.volumen, carga[i] * p.ganancia])