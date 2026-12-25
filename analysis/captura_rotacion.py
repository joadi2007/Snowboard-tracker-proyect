"""Adquisición serie de mpu6050_lectura. El lector nunca imprime ni escribe al disco."""
from collections import Counter
import csv
import json
from queue import Empty, SimpleQueue
import re
from threading import Event, Thread
from time import monotonic_ns


BAUDIOS = 115200
DURACION = 20
CUENTA = 5
FILA = re.compile(rb"(\d{1,7})\.(\d{3})(?:,-?\d{1,4}\.\d{2}){6}\r?\n")
FASES = (
    (5, "REPOSO · Calibración. No muevas la placa."),
    (8, "IDA · Girá {objetivo:g}° en horizontal."),
    (12, "REPOSO · Mantené la posición."),
    (15, "VUELTA · Girá {objetivo:g}° en sentido contrario."),
    (20, "REPOSO · Esperá hasta el final."),
)


def leer_bloques(ser, cola, parar):
    """El sello es de recepción del bloque en Python, no de adquisición del sensor."""
    try:
        while not parar.is_set():
            pendientes = ser.in_waiting
            bloque = ser.read(min(4096, pendientes or 1))
            if bloque:
                cola.put((monotonic_ns(), pendientes, bloque))
    except Exception as error:
        cola.put(error)


def bloques(cola):
    while True:
        try:
            item = cola.get(timeout=0.1)
        except Empty:
            yield monotonic_ns(), 0, b""
            continue
        if isinstance(item, Exception):
            raise item
        yield item


def motivo(linea):
    if linea.startswith(b"ERROR:"):
        return "error_sensor"
    if not linea.isascii():
        return "no_ascii"
    if linea.count(b",") < 6:
        return "incompleta"
    return "formato"


def procesar(flujo, carpeta, comienzo, reposo=False, avisar=print, reloj=monotonic_ns,
             puerto=None, angulo_objetivo=180):
    """Máquina de estados continua. Los tres estados comparten el mismo ensamblador."""
    fase = "arranque"
    referencia = cero = anterior = None
    ultimo_aviso = None
    ultima_valida = comienzo
    resto = bytearray()
    excesiva = False
    descartes = Counter()
    validas = Counter()
    diag = dict(puerto=puerto, baudios=BAUDIOS, apertura_ns=comienzo, validas=validas,
                modo="reposo" if reposo else "rotacion",
                angulo_objetivo=None if reposo else angulo_objetivo,
                descartes=descartes, bytes_leidos=0, max_pendientes_bytes=0,
                max_demora_procesamiento_ms=0, max_desfase_ms=0,
                max_intervalo_host_ms=0, max_intervalo_esp_ms=0,
                reinicios_cuenta=0, completa=False)
    with (carpeta / "datos_crudos.csv").open("xb") as crudo, \
            (carpeta / "recepcion.csv").open("x", newline="") as archivo:
        log = csv.writer(archivo)
        log.writerow(("host_monotonic_ns", "esp_ms", "fase", "estado", "fila_csv",
                      "bytes_linea", "pendientes_antes_lectura", "demora_proceso_ms",
                      "desfase_host_menos_esp_ms"))
        try:
            for host, pendientes, bloque in flujo:
                demora = (reloj() - host) / 1e6
                diag["bytes_leidos"] += len(bloque)
                diag["max_pendientes_bytes"] = max(diag["max_pendientes_bytes"], pendientes)
                diag["max_demora_procesamiento_ms"] = max(diag["max_demora_procesamiento_ms"], demora)
                if (host - comienzo) / 1e9 > 45:
                    raise TimeoutError("Se agotó el tiempo para sincronizar y grabar.")
                if (host - ultima_valida) / 1e9 > (8 if fase == "arranque" else 3):
                    raise TimeoutError("No llegan muestras válidas. Revisá el puerto y el sensor.")
                resto.extend(bloque)
                while b"\n" in resto:
                    fin = resto.index(10) + 1
                    linea = bytes(resto[:fin])
                    del resto[:fin]
                    m = FILA.fullmatch(linea)
                    if excesiva or not m:
                        causa = "demasiado_larga" if excesiva else motivo(linea)
                        excesiva = False
                        descartes[f"{fase}/{causa}"] += 1
                        log.writerow((host, "", fase, causa, "", len(linea), pendientes, demora, ""))
                        continue

                    esp = int(m[1]) * 1000 + int(m[2])
                    ultima_valida = host
                    if fase == "arranque" and host - comienzo >= 2_000_000_000:
                        referencia = host, esp
                        fase = "cuenta"
                    if fase == "cuenta":
                        dh = (host - referencia[0]) / 1e6
                        de = esp - referencia[1]
                        # Si se vacía una cola antigua, o el ESP se reinicia, volver a sincronizar.
                        if (abs(dh - de) > 250 or demora > 250
                                or (anterior and (esp <= anterior[1] or esp - anterior[1] > 250))):
                            referencia = host, esp
                            diag["reinicios_cuenta"] += 1
                            dh = de = 0
                            ultimo_aviso = None
                        if min(dh, de) >= CUENTA * 1000:
                            cero = host, esp
                            diag.update(inicio_host_ns=host, inicio_esp_ms=esp,
                                        cuenta_host_ms=dh, cuenta_esp_ms=de)
                            fase = "captura"
                            ultimo_aviso = None
                        else:
                            faltan = CUENTA - int(min(dh, de) // 1000)
                            if faltan != ultimo_aviso:
                                avisar(f"Inicio en {faltan}…")
                                ultimo_aviso = faltan

                    fila = desfase = ""
                    if fase == "captura":
                        transcurrido = esp - cero[1]
                        dh = (host - cero[0]) / 1e6
                        desfase = dh - transcurrido
                        if anterior and esp <= anterior[1]:
                            descartes["captura/no_monotono"] += 1
                            log.writerow((host, esp, fase, "no_monotono", "", len(linea),
                                          pendientes, demora, desfase))
                            raise ValueError("Tiempo ESP32 repetido o en retroceso. Captura parcial.")
                        if transcurrido:
                            diag["max_intervalo_host_ms"] = max(diag["max_intervalo_host_ms"],
                                                                 (host - anterior[0]) / 1e6)
                            diag["max_intervalo_esp_ms"] = max(diag["max_intervalo_esp_ms"],
                                                                esp - anterior[1])
                        diag["max_desfase_ms"] = max(diag["max_desfase_ms"], abs(desfase))
                        if transcurrido >= DURACION * 1000:
                            log.writerow((host, esp, fase, "fin", "", len(linea),
                                          pendientes, demora, desfase))
                            diag.update(duracion_host_ms=dh, duracion_esp_ms=transcurrido,
                                        completa=True, relojes_coherentes=diag["max_desfase_ms"] <= 250)
                            avisar("Fin de la captura.")
                            return diag
                        crudo.write(linea)
                        fila = validas[fase] + 1
                        segundo = transcurrido // 1000
                        if segundo != ultimo_aviso:
                            mensaje = "REPOSO · Mantené la placa quieta." if reposo else next(
                                texto.format(objetivo=angulo_objetivo)
                                for hasta, texto in FASES if segundo < hasta)
                            avisar(f"[{segundo:02d}/{DURACION} s] {mensaje}")
                            ultimo_aviso = segundo

                    anterior = host, esp
                    validas[fase] += 1
                    log.writerow((host, esp, fase, "ok", fila, len(linea), pendientes, demora, desfase))
                if len(resto) > 256:  # Acotar memoria incluso si se elige un puerto incorrecto.
                    excesiva = True
                    resto.clear()
            raise EOFError("Flujo interrumpido.")
        except (OSError, ValueError, EOFError, KeyboardInterrupt) as error:
            diag["interrupcion"] = str(error) or type(error).__name__
            raise
        finally:
            if not diag["completa"] and (resto or excesiva):
                descartes[f"{fase}/truncada_al_cierre"] += 1
            with (carpeta / "diagnostico.json").open("x", encoding="utf-8") as salida:
                json.dump(diag, salida, ensure_ascii=False, indent=2)


def capturar(ser, carpeta, reposo=False, angulo_objetivo=180):
    cola = SimpleQueue()
    parar = Event()
    comienzo = monotonic_ns()
    lector = Thread(target=leer_bloques, args=(ser, cola, parar), daemon=True)
    lector.start()
    try:
        return procesar(bloques(cola), carpeta, comienzo, reposo,
                        avisar=lambda texto: print(texto, flush=True), puerto=ser.port,
                        angulo_objetivo=angulo_objetivo)
    finally:
        parar.set()
        lector.join(timeout=1)
