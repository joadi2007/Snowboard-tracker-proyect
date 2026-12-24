"""Descarga las sesiones de tracker_logger sin borrar la flash."""
import re
import time

from sesiones import BAUDIOS, PUERTO, guardar, leer_fila


def descargar(ser, espera=10):
    ser.reset_input_buffer()
    ser.write(b"d")
    sesiones = {}
    actual = None
    limite = time.monotonic() + espera
    while time.monotonic() < limite:
        raw = ser.readline()
        if not raw:
            continue
        if not raw.endswith(b"\n"):
            raise ValueError("Línea truncada")
        linea = raw.decode("utf-8").rstrip("\r\n")
        limite = time.monotonic() + espera
        if linea == "# FIN":
            if actual is not None:
                raise ValueError("Falta el cierre de la sesión")
            return sesiones
        inicio = re.fullmatch(r"# SESION ([1-9][0-9]*)", linea)
        if inicio:
            n = int(inicio[1])
            if actual is not None or n in sesiones:
                raise ValueError("Inicio de sesión inesperado")
            actual = n
            sesiones[n] = {"I": [], "G": []}
            recibidos = 0
            continue
        if actual is None:
            raise ValueError(f"Respuesta inesperada del logger: {linea}")
        if linea.startswith("# FIN SESION"):
            if linea != f"# FIN SESION {actual} {recibidos}":
                raise ValueError("Número de sesión o cantidad de bytes incorrectos")
            actual = None
            continue
        tipo, campos = leer_fila(linea)
        sesiones[actual][tipo].append(",".join(campos))
        recibidos += len(raw)
    raise TimeoutError("Falta # FIN. Revisá la conexión y la versión del firmware.")


def main():
    import serial
    with serial.Serial(PUERTO, BAUDIOS, timeout=2) as ser:
        time.sleep(2)
        sesiones = descargar(ser)
    for n, datos in sesiones.items():
        for tipo, ruta in guardar(datos, f"sesion{n}").items():
            print(f"{ruta}: {len(datos[tipo])} filas")
    print(f"Sesiones descargadas: {len(sesiones)}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(f"Descarga interrumpida. Conservá la copia en la placa. {error}")
