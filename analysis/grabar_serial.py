import serial
import time

PUERTO = "/dev/cu.usbserial-0001"
BAUDIOS = 115200
DURACION = 10                       # segundos a grabar (según el reloj de la placa)
ARCHIVO_IMU = "analysis/sesion_imu.csv"
ARCHIVO_GPS = "analysis/sesion_gps.csv"
CAMPOS = {"I": 8, "G": 4}           # campos por tipo de línea, contando la letra

contador = {"I": 0, "G": 0}
descartadas = 0
t0 = None

with serial.Serial(PUERTO, BAUDIOS, timeout=1) as ser, \
     open(ARCHIVO_IMU, "w") as f_imu, open(ARCHIVO_GPS, "w") as f_gps:
    f_imu.write("t,ax,ay,az,gx,gy,gz\n")
    f_gps.write("t,velocidad,altitud\n")
    archivos = {"I": f_imu, "G": f_gps}

    time.sleep(2)                   # dejar que el puerto se estabilice
    ser.reset_input_buffer          # tirar lo acumulado
    ser.readline()                  # descartar una linea que puede venir cortada

    inicio = time.time()
    while time.time() - inicio < DURACION + 5:      #tope de seguridad
        linea = ser.readline().decode("utf-8", errors="ignore").strip()

        if linea.startswith("#"):                   # mensaje de diagnóstico
            print(linea)
            continue

        partes = linea.split(",")
        tipo = partes[0]
        if tipo not in CAMPOS or len(partes) != CAMPOS[tipo]:
            descartadas += 1
            continue
        try:
            valores = [float(p) for p in partes[1:]]
        except ValueError:
            descartadas += 1
            continue

        if t0 is None:
            t0 = valores[0]                         # tiempos de la primera muestra
        if valores[0] - t0 >= DURACION:
            break

        partes[1] = f"{valores[0] - t0:.3f}"        # tiempo relativo, desde 0
        archivos[tipo].write(",".join(partes[1:]) + "\n")
        contador[tipo] += 1

print(f"IMU: {contador['I']} líneas | GPS: {contador['G']} líneas | descartadas: {descartadas}")