import serial 
import time

PUERTO = "/dev/cu.usbserial-0001"
BAUDIOS = 115200
CAMPOS = {"I": 8, "G": 4}               # campos por linea contando letra
ENCABEZADO = {"I": "t,ax,ay,az,gx,gy,gz", "G": "t,velocidad,altitud"}
NOMBRE = {"I": "imu", "G": "gps"}

sesiones = {}       #numer de sesion -> {"I": [líneas], "G": [líneas]}
actual = None
descartadas = 0
terminado = False
with serial.Serial(PUERTO, BAUDIOS, timeout=2) as ser:
    time.sleep(2)       # abrir el puerto reinicia la plca: esperar
    ser.reset_input_buffer()
    ser.write(b"d")

    ultimo_dato = time.time()
    while time.time() - ultimo_dato < 10:    # corta si pasan 10 s sin recibir nada
        linea = ser.readline().decode("utf-8", errors="ignore").strip()
        if not linea:
            continue
        ultimo_dato = time.time()

        if linea.startswith('# SESION'):
            actual = int(linea.split()[-1])
            sesiones[actual] = {"I": [], "G": []}
            continue
        if linea == "# FIN":
            terminado = True
            break
        if linea.startswith("#") or actual is None:
            continue

        partes = linea.split(",")
        tipo = partes[0]
        if tipo not in CAMPOS or len(partes) != CAMPOS[tipo]:
            descartadas += 1
            continue
        try:
            [float(p) for p in partes[1:]]
        except ValueError:
            descartadas += 1 
            continue
        sesiones[actual][tipo].append(','.join(partes[1:]))

for n, datos in sesiones.items():
    for tipo in ("I", "G"):
        ruta = f"analysis/sesion{n}_{NOMBRE[tipo]}.csv"
        with open(ruta, "w") as f:
            f.write(ENCABEZADO[tipo] + "\n")
            for fila in datos[tipo]:
                f.write(fila + "\n")
        print(f"{ruta}: {len(datos[tipo])} filas")

print(f"Sesiones: {len(sesiones)} | descartadas: {descartadas}")
if not terminado:
    print("ADVERTENCIA: no llegó la marca de fin, la descarga puede estar incompleta.")
