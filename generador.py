import os
import sys
import time

# peso maximo, volumen util
CONTENEDOR_20FT = (21700, 28000)

# nombre, peso , volumen, ganancia
CATALOGO = [
    ("Motor_2.5HP", 19, 95, 2400), ("Motor_5HP", 27, 130, 3600),
    ("Motor_9.9HP", 42, 190, 5500), ("Motor_15HP", 52, 230, 7000),
    ("Motor_25HP", 75, 330, 9800), ("Motor_40HP", 105, 450, 13500),
    ("Motor_60HP", 125, 560, 17000), ("Motor_90HP", 170, 760, 23500),
    ("Motor_115HP", 185, 820, 27000), ("Motor_150HP", 230, 980, 33000),
    ("Motor_electrico_arrastre", 12, 60, 3200), ("Helice_aluminio", 3, 18, 600),
    ("Helice_acero_inox", 7, 24, 2100), ("Caja_helices_surtidas", 60, 100, 5000),
    ("Soporte_motor_auxiliar", 6, 20, 950),
    ("Bateria_ciclo_profundo", 28, 15, 1200), ("Bateria_arranque", 19, 11, 850),
    ("Cargador_baterias", 4, 9, 900), ("Panel_solar_100W", 8, 55, 1500),
    ("Interruptor_baterias", 1, 2, 220), ("Luz_navegacion_LED", 1, 2, 260),
    ("Reflector_busqueda", 2, 8, 700), ("Rollo_cable_marino", 11, 14, 650),
    ("Tanque_combustible_12L", 3, 26, 380), ("Tanque_combustible_24L", 5, 48, 560),
    ("Caja_aceite_2T", 13, 16, 650), ("Caja_aceite_4T", 12, 15, 720),
    ("Filtro_separador_agua", 2, 5, 450), ("Manguera_combustible", 1, 6, 180),
    ("Bidon_20L", 2, 28, 150),
    ("Caja_chalecos_adulto", 15, 250, 3000), ("Caja_chalecos_infantil", 10, 180, 2300),
    ("Aro_salvavidas", 3, 45, 500), ("Extintor_marino", 4, 7, 480),
    ("Kit_bengalas", 2, 6, 900), ("Botiquin_marino", 2, 10, 520),
    ("Balsa_salvavidas_4p", 30, 120, 9500), ("Radio_VHF_portatil", 1, 3, 1800),
    ("Ancla_galvanizada_5kg", 5, 8, 420), ("Ancla_galvanizada_10kg", 10, 14, 700),
    ("Cadena_ancla_10m", 14, 6, 520), ("Cabo_nylon_rollo", 9, 35, 480),
    ("Defensa_inflable", 2, 45, 350), ("Boya_amarre", 4, 90, 600),
    ("Cornamusa_acero", 1, 1, 190), ("Molinete_electrico", 18, 40, 6200),
    ("Kit_direccion_mecanica", 9, 40, 1900), ("Kit_direccion_hidraulica", 14, 55, 4200),
    ("Caja_control_remoto", 4, 14, 1500), ("Juego_cables_mando", 3, 18, 600),
    ("Volante_acero", 3, 22, 850),
    ("Sonda_pesca", 2, 9, 1700), ("GPS_marino", 1, 5, 3400),
    ("Compas_magnetico", 1, 3, 620), ("Portacanas_acero", 1, 4, 240),
    ("Caja_carnada_viva", 6, 70, 800), ("Hielera_60L", 7, 110, 950),
    ("Bomba_achique", 1, 3, 310), ("Bomba_agua_dulce", 2, 5, 780),
    ("Asiento_plegable", 6, 75, 780), ("Toldo_bimini", 8, 60, 1600),
    ("Escalera_bano", 5, 50, 900), ("Mesa_cubierta", 9, 85, 1100),
    ("Lona_cubre_lancha", 7, 45, 1300), ("Remo_aluminio_par", 3, 30, 400),
    ("Kayak_inflable", 14, 95, 2600), ("Tabla_paddle", 11, 160, 3100),
    ("Esqui_acuatico_par", 6, 70, 1400), ("Tubo_arrastre_inflable", 5, 40, 1200),
    ("Kit_mantenimiento_motor", 3, 7, 540), ("Pintura_antifouling_4L", 7, 5, 1100),
    ("Caja_anodos_zinc", 8, 4, 700), ("Juego_bujias", 1, 1, 160),
    ("Impulsor_bomba_agua", 1, 1, 280), ("Resina_fibra_vidrio", 6, 6, 640),
    ("Winch_remolque", 5, 9, 750), ("Llanta_remolque", 12, 55, 900),
    ("Rodillo_remolque", 2, 4, 210), ("Gato_remolque", 6, 12, 680),
]


# numeros al azar a partir de una frase
class Azar:

    def __init__(self, frase):
        self.estado = 7
        for letra in frase:
            self.estado = (self.estado * 31 + ord(letra)) % 2147483647
        if self.estado == 0:
            self.estado = 1

    def siguiente(self):
        self.estado = (self.estado * 48271) % 2147483647
        return self.estado

    def entre(self, minimo, maximo):
        return minimo + self.siguiente() % (maximo - minimo + 1)


class GeneradorPruebas:

    def __init__(self, frase):
        self.frase = frase
        self.azar = Azar(frase)
        self.usados = [0] * len(CATALOGO)

    # producto base sin repetir variado entre 80 % y 120 %
    def producto(self, chica):
        azar = self.azar
        i = azar.entre(0, len(CATALOGO) - 1)
        while self.usados[i] > min(self.usados):
            i = (i + 1) % len(CATALOGO)
        self.usados[i] += 1
        nombre, peso, volumen, ganancia = CATALOGO[i]
        if self.usados[i] > 1:
            nombre = nombre + "_modelo" + str(self.usados[i])

        peso = max(1, peso * azar.entre(80, 120) // 100)
        volumen = max(1, volumen * azar.entre(80, 120) // 100)
        ganancia = ganancia * azar.entre(80, 120) // 100
        ganancia = ganancia // 10 * 10 + 10
        if chica:
            disponibles = azar.entre(0, 5)
        else:
            disponibles = azar.entre(5, 300)
        return (nombre, peso, volumen, ganancia, disponibles)

    def generar(self, n=0):
        chica = (n == 0)
        if chica:
            n = self.azar.entre(2, 6)
        productos = [self.producto(chica) for i in range(n)]
        if not chica:
            return ("20ft", CONTENEDOR_20FT[0], CONTENEDOR_20FT[1]), productos

        peso_total = 0
        volumen_total = 0
        for nombre, peso, volumen, ganancia, disponibles in productos:
            peso_total += peso * disponibles
            volumen_total += volumen * disponibles
        peso_max = max(50, peso_total * self.azar.entre(20, 60) // 100)
        volumen_util = max(100, volumen_total * self.azar.entre(20, 60) // 100)
        return ("Prueba", peso_max, volumen_util), productos

    def guardar(self, n=0, formato="txt", carpeta="pruebas"):
        contenedor, productos = self.generar(n)
        nombre = ""
        for letra in self.frase.lower():
            if letra.isalnum():
                nombre += letra
            else:
                nombre += "_"
        os.makedirs(carpeta, exist_ok=True)
        ruta = os.path.join(carpeta, nombre + "." + formato)
        with open(ruta, "w", encoding="utf-8") as archivo:
            archivo.write("# Generado con la frase: " + self.frase + "\n")
            if formato == "csv":
                archivo.write(contenedor[0] + "," + str(contenedor[1]) + ","
                              + str(contenedor[2]) + "\n")
                archivo.write("producto,peso,volumen,ganancia,disponibles\n")
                for nombre, peso, volumen, ganancia, disponibles in productos:
                    archivo.write(nombre + "," + str(peso) + "," + str(volumen) + ","
                                  + str(ganancia) + "," + str(disponibles) + "\n")
            else:
                archivo.write(contenedor[0] + " " + str(contenedor[1]) + "kg "
                              + str(contenedor[2]) + "L\n")
                for nombre, peso, volumen, ganancia, disponibles in productos:
                    archivo.write(nombre + " " + str(peso) + "kg " + str(volumen)
                                  + "L $" + str(ganancia) + " " + str(disponibles) + "u\n")
        return ruta


if __name__ == "__main__":
    if len(sys.argv) > 1:
        frase = sys.argv[1]
    else:
        frase = "prueba " + str(int(time.time() * 1000) % 1000000)
    n = 0
    if len(sys.argv) > 2:
        n = int(sys.argv[2])
    formato = "txt"
    if len(sys.argv) > 3 and sys.argv[3] == "csv":
        formato = "csv"
    print("Archivo generado: " + GeneradorPruebas(frase).guardar(n, formato))
