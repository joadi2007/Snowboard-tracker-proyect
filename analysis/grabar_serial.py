"""Grabación directa desde tracker_completo o datos_falsos."""
import time

from sesiones import BAUDIOS, PUERTO, guardar, leer_fila

DURACION = 10


def grabar(ser, duracion=DURACION):
    datos = {"I": [], "G": []}
    descartadas = 0
    t0 = None
    ser.reset_input_buffer()
    ser.readline()  # Puede arrancar en mitad de una línea.
    limite = time.monotonic() + duracion + 5
    while time.monotonic() < limite:
        raw = ser.readline()
        if not raw:
            continue
        if raw.startswith(b"#"):
            print(raw.decode(errors="replace").strip())
            continue
        try:
            if not raw.endswith(b"\n"):
                raise ValueError("Muestra truncada")
            tipo, campos = leer_fila(raw.decode().strip())
        except ValueError:
            descartadas += 1
            continue
        t = float(campos[0])
        if t0 is None:
            t0 = t
        if t < t0:
            raise ValueError("El reloj de la placa se reinició")
        if t - t0 >= duracion:
            if not datos["I"]:
                raise ValueError("No se recibieron muestras IMU")
            return datos, descartadas
        campos[0] = f"{t - t0:.3f}"
        datos[tipo].append(",".join(campos))
    raise TimeoutError("Captura incompleta. Revisá el puerto y el firmware.")


def main():
    import serial
    with serial.Serial(PUERTO, BAUDIOS, timeout=1) as ser:
        time.sleep(2)
        datos, descartadas = grabar(ser)
    for tipo, ruta in guardar(datos, "sesion").items():
        print(f"{ruta}: {len(datos[tipo])} filas")
    print(f"Descartadas: {descartadas}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(f"Error de grabación. {error}")
