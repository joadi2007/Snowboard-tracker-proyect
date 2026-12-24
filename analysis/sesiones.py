"""Formato serie compartido por el logger y la captura USB."""
import math
from pathlib import Path

PUERTO = "/dev/cu.usbserial-0001"
BAUDIOS = 115200
CABECERAS = {"I": "t,ax,ay,az,gx,gy,gz", "G": "t,velocidad,altitud"}
NOMBRES = {"I": "imu", "G": "gps"}


def leer_fila(linea):
    tipo, *campos = linea.split(",")
    if tipo not in CABECERAS or len(campos) != len(CABECERAS[tipo].split(",")):
        raise ValueError("Formato de muestra incorrecto")
    if not all(math.isfinite(float(x)) for x in campos) or float(campos[0]) < 0:
        raise ValueError("Valor de muestra inválido")
    return tipo, campos


def guardar(datos, prefijo, carpeta=None):
    carpeta = Path(carpeta) if carpeta else Path(__file__).resolve().parent
    # Reservar el par en modo exclusivo, incluso si existe un solo CSV anterior.
    numero = 1
    while True:
        base = prefijo if numero == 1 else f"{prefijo}_{numero}"
        rutas = {k: carpeta / f"{base}_{v}.csv" for k, v in NOMBRES.items()}
        creados = []
        try:
            for tipo, ruta in rutas.items():
                with ruta.open("x", encoding="utf-8") as archivo:
                    creados.append(ruta)
                    archivo.write(CABECERAS[tipo] + "\n")
                    for fila in datos[tipo]:
                        archivo.write(fila + "\n")
            return rutas
        except BaseException as error:
            for ruta in creados:
                ruta.unlink(missing_ok=True)
            if not isinstance(error, FileExistsError):
                raise
            numero += 1
