"""Prueba guiada con mpu6050_lectura.ino o reprocesamiento sin abrir el puerto."""
from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from datetime import datetime
from math import isfinite, sqrt
from pathlib import Path
from statistics import fmean, median, pstdev

if __package__:
    from .captura_rotacion import BAUDIOS, DURACION, capturar
else:
    from captura_rotacion import BAUDIOS, DURACION, capturar


PASO_MS = 10
EXPERIMENTOS = Path(__file__).resolve().parents[1] / "experimentos"


@dataclass(frozen=True)
class Parametros:
    umbral: float = 10.0        # °/s para entrar
    salida: float = 2.0         # °/s para buscar reposo
    margen_ms: int = 200
    pausa_ms: int = 500         # quietud sostenida para separar eventos
    hueco_ms: int = 15          # 1,5 períodos nominales
    angulo_objetivo: float = 180.0  # referencia manual, independiente de la detección
    angulo_minimo: float = 1.0      # desplazamiento neto absoluto en grados

    def __post_init__(self):
        if not (0 < self.salida < self.umbral < float("inf")):
            raise ValueError("Se requiere 0 < salida < umbral en °/s.")
        if self.margen_ms < 0 or self.pausa_ms <= 0 or self.hueco_ms <= PASO_MS:
            raise ValueError("Revisá los márgenes, pausa y límite de hueco (>10 ms).")
        if not isfinite(self.angulo_objetivo) or self.angulo_objetivo <= 0:
            raise ValueError("El ángulo objetivo debe ser finito y positivo.")
        if not isfinite(self.angulo_minimo) or self.angulo_minimo < 0:
            raise ValueError("El ángulo mínimo debe ser finito y no negativo.")


@dataclass
class Giro:
    inicio: int
    fin: int
    tramo: int
    grados: float | None
    motivo: str = ""


@dataclass
class Resultado:
    ms: list
    ejes: list
    tramos: list
    offset: tuple
    gz: list
    angulo: list
    giros: list
    perturbaciones: list
    tipo: str
    calibracion: list
    alertas: list

    def eventos(self):
        """Orden cronológico de todos los candidatos, incluidos los que no puntúan."""
        pares = [("invalido" if g.motivo else "giro", g) for g in self.giros]
        pares.extend(("perturbacion", g) for g in self.perturbaciones)
        return sorted(pares, key=lambda par: par[1].inicio)


def leer_csv(ruta):
    with ruta.open(newline="", encoding="ascii") as archivo:
        datos = []
        for n, fila in enumerate(csv.reader(archivo), 1):
            if n == 1 and fila == "t,ax,ay,az,gx,gy,gz".split(","):
                continue
            valores = tuple(map(float, fila))
            if len(valores) != 7 or not all(map(isfinite, valores)) or valores[0] < 0:
                raise ValueError(f"Fila inválida en {ruta}, línea {n}.")
            datos.append(valores)
    return datos


def detectar(ms, gz, inicio, fin, p):
    """Intervalos inclusivos dentro de un único tramo. La pausa confirma el final."""
    eventos = []
    i = inicio
    while i < fin:
        if abs(gz[i]) < p.umbral:
            i += 1
            continue
        a = b = i
        while a > inicio and abs(gz[a - 1]) > p.salida:
            a -= 1
        i += 1
        while i < fin and ms[i] - ms[b] <= p.pausa_ms:
            if abs(gz[i]) > p.salida:
                b = i
            i += 1
        # Los márgenes nunca cruzan el borde del tramo ni cuentan muestras dos veces.
        izq, der = a, b
        while izq > inicio and ms[a] - ms[izq] < p.margen_ms:
            izq -= 1
        while der + 1 < fin and ms[der] - ms[b] < p.margen_ms:
            der += 1
        borde = max(p.margen_ms, PASO_MS)
        cortado = ms[a] - ms[inicio] < borde or ms[fin - 1] - ms[b] < borde
        if eventos and eventos[-1][1] > izq:
            previo, limite, invalido = eventos[-1]
            medio = (limite + izq) // 2
            eventos[-1] = previo, medio, invalido
            izq = medio
        eventos.append((izq, der, cortado))
    return eventos


def analizar(datos, p=Parametros(), modo="auto"):
    if len(datos) < 2:
        raise ValueError("No hay suficientes muestras.")
    ms = [round(f[0] * 1000) - round(datos[0][0] * 1000) for f in datos]
    dt = [b - a for a, b in zip(ms, ms[1:])]
    if min(dt) <= 0:
        raise ValueError("Timestamps ESP32 repetidos o en retroceso.")
    cortes = [0] + [i + 1 for i, d in enumerate(dt) if d >= p.hueco_ms] + [len(ms)]
    tramos = list(zip(cortes, cortes[1:]))
    ejes = list(zip(*(fila[1:] for fila in datos)))
    # Solo reposo inicial observado. Evitar que un inicio anticipado sesgue el offset.
    base = [i for i in range(cortes[1]) if ms[i] < 5000]
    centro = median(ejes[5][i] for i in base)
    primero = next((i for i in base if abs(ejes[5][i] - centro) >= p.umbral), None)
    if primero is not None:
        base = [i for i in base if ms[i] < ms[primero] - p.margen_ms]
    if not base or ms[base[-1]] < 1000:
        raise ValueError("Se necesita al menos 1 s continuo de reposo inicial para calibrar.")
    offset = tuple(fmean(eje[i] for i in base) for eje in ejes[3:])
    gz = [v - offset[2] for v in ejes[5]]
    alertas = []
    if len(tramos) > 1:
        alertas.append("Registro discontinuo. Podrían faltar movimientos completos. "
                       "El ángulo global y el residual global son desconocidos.")
    if ms[-1] < 1000 * DURACION - p.hueco_ms:
        alertas.append("Registro más corto que la duración prevista.")
    if max(pstdev(e[i] for i in base) for e in ejes[3:]) > 3:
        alertas.append("Posible movimiento al calibrar. Repetí la prueba en reposo.")
    gravedad = fmean(sqrt(sum(v*v for v in datos[i][1:4])) for i in base)
    if abs(gravedad - 9.81) > 0.5:
        alertas.append("Magnitud de aceleración inicial fuera de 9,81 ± 0,5 m/s².")
    if max(abs(v) for eje in ejes[3:] for v in eje) >= 0.98 * 2000:
        alertas.append("Posible saturación del giroscopio.")

    angulo = [0.0] * len(ms)
    giros, perturbaciones = [], []
    for tramo, (inicio, fin) in enumerate(tramos, 1):
        # Cada tramo tiene su propio origen. Nunca hay trapecios entre tramos.
        for i in range(inicio + 1, fin):
            angulo[i] = angulo[i - 1] + (gz[i - 1] + gz[i]) * dt[i - 1] / 2000
        for a, b, cortado in detectar(ms, gz, inicio, fin, p):
            if cortado:
                giros.append(Giro(a, b, tramo, None,
                                  "movimiento o margen truncado por hueco o límite de captura"))
                continue
            evento = Giro(a, b, tramo, angulo[b] - angulo[a])
            # Clasificar después de integrar. La trayectoria conserva todos los movimientos.
            if abs(evento.grados) < p.angulo_minimo:
                perturbaciones.append(evento)
            else:
                giros.append(evento)

    if modo == "reposo":
        tipo = "Reposo solicitado"
        if giros:
            alertas.append("Se detectó movimiento en la prueba de reposo.")
    elif not giros:
        tipo = "Sin giros detectados" if modo == "rotacion" else "Compatible con reposo en Z"
    else:
        tipo = "Rotación"
    if modo == "rotacion" and len(giros) != 2:
        alertas.append("No se identificó el par esperado de giros.")
    if len(giros) == 2 and all(g.grados is not None for g in giros):
        if giros[0].grados * giros[1].grados >= 0:
            alertas.append("Los giros no tienen signos opuestos.")
    return Resultado(ms, ejes, tramos, offset, gz, angulo, giros, perturbaciones,
                     tipo, base, alertas)


def informe(r, p, modo):
    ms = r.ms
    dt = [b - a for a, b in zip(ms, ms[1:])]
    perdidas = sum(max(0, (d + PASO_MS // 2) // PASO_MS - 1) for d in dt)
    lineas = [
        f"{r.tipo} · modo {modo}",
        f"Muestras: {len(ms)} | Tiempo entre extremos ESP32: {ms[-1]/1000:.3f} s",
        f"Frecuencia efectiva: {1000 / fmean(dt):.3f} Hz",
        f"Intervalos en ms: media {fmean(dt):.3f} | mínimo {min(dt)} | máximo {max(dt)}",
        f"Posibles pérdidas a {PASO_MS} ms: {perdidas} períodos nominales. "
        "El CSV no distingue pérdidas de atrasos.",
        f"Discontinuidades (≥{p.hueco_ms} ms): {len(r.tramos)-1}",
    ]
    for a, _ in r.tramos[1:]:
        lineas.append(f"  {ms[a-1]/1000:.3f}–{ms[a]/1000:.3f} s ({dt[a-1]} ms)")

    aceleracion = [sqrt(x*x + y*y + z*z) for x, y, z in zip(*r.ejes[:3])]
    velocidades = [sqrt(sum((v-o)**2 for v, o in zip(fila, r.offset))) for fila in zip(*r.ejes[3:])]
    lineas += [
        "", "CALIBRACIÓN · reposo inicial continuo dentro de los primeros 5 s",
        f"{len(r.calibracion)} muestras hasta {ms[r.calibracion[-1]]/1000:.3f} s",
        "Offsets (°/s): " + " | ".join(f"{e} {o:+.4f}" for e, o in zip(("gx","gy","gz"), r.offset)),
        f"Máximo XYZ corregido (norma): {max(velocidades):.3f} °/s",
        f"Máximo |gz| corregido: {max(map(abs, r.gz)):.3f} °/s",
        "", "REPOSO · media ± desviación poblacional de las muestras observadas",
    ]
    ocupado = set()
    for _, g in r.eventos():
        ocupado.update(range(g.inicio, g.fin + 1))
    for a, b in ((0, 5), (8, 12), (15, 20)):
        indices = [i for i, t in enumerate(ms) if a*1000 <= t < b*1000 and i not in ocupado]
        lineas.append(f"{a}–{b} s, excluyendo movimientos y márgenes: {len(indices)} muestras")
        if not indices:
            continue
        for nombre, eje in zip(("ax","ay","az","gx","gy","gz","|a|"), r.ejes + [aceleracion]):
            valores = [eje[i] for i in indices]
            unidad = "°/s" if nombre.startswith("g") else "m/s²"
            lineas.append(f"  {nombre:3} {fmean(valores):9.4f} ± {pstdev(valores):.4f} {unidad}")
    lineas += [
        "", "ÁNGULOS · trapecios con gz corregido y tiempos reales del ESP32",
        f"Entrada {p.umbral:g} °/s, salida {p.salida:g} °/s, pausa {p.pausa_ms} ms, "
        f"margen {p.margen_ms} ms por lado. Desplazamiento mínimo {p.angulo_minimo:g}°.",
    ]
    if modo != "reposo":
        lineas.append(f"Referencia manual por giro: {p.angulo_objetivo:g}°.")
    lineas.append(f"Perturbaciones por debajo del mínimo: {len(r.perturbaciones)}")
    for evento in r.perturbaciones:
        lineas.append(f"  {ms[evento.inicio]/1000:.3f}–{ms[evento.fin]/1000:.3f} s "
                      f"· {evento.grados:+.3f}° (incluida en el ángulo acumulado)")
    for j, (a, b) in enumerate(r.tramos, 1):
        valor = f"{r.angulo[b-1]:+.3f}°" if b-a > 1 else "sin intervalo medible"
        lineas.append(f"Tramo {j} ({ms[a]/1000:.3f}–{ms[b-1]/1000:.3f} s), cambio local: {valor}")
    if len(r.tramos) == 1:
        lineas.append(f"Ángulo acumulado al final del registro: {r.angulo[-1]:+.3f}°")
    if not r.giros:
        lineas.append("No se detectaron giros en Z que alcancen el mínimo.")
    for j, g in enumerate(r.giros, 1):
        texto = f"Giro {j} ({ms[g.inicio]/1000:.3f}–{ms[g.fin]/1000:.3f} s): "
        if g.motivo:
            texto += f"INVÁLIDO · {g.motivo}"
        else:
            texto += f"{g.grados:+.3f}°"
            if modo != "reposo":
                error = abs(abs(g.grados) - p.angulo_objetivo)
                texto += (f" | error absoluto {error:.3f}° "
                          f"| error porcentual {100*error/p.angulo_objetivo:.2f} %")
        lineas.append(texto)
    if len(r.giros) == 2 and modo != "reposo":
        ida, vuelta = r.giros
        if (ida.tramo == vuelta.tramo and ida.grados is not None and vuelta.grados is not None
                and ida.grados * vuelta.grados < 0):
            residual = r.angulo[vuelta.fin] - r.angulo[ida.inicio]
            lineas += [f"Suma de giros: {ida.grados + vuelta.grados:+.3f}°",
                       f"Residual local entre inicio y regreso (incluye pausa): {residual:+.3f}° "
                       f"| absoluto {abs(residual):.3f}°"]
        else:
            lineas.append("Residual de ida y vuelta no disponible.")
    lineas.extend(f"AVISO: {aviso}" for aviso in r.alertas)
    return "\n".join(lineas)


def graficar(carpeta, r):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch

    t = [x / 1000 for x in r.ms]
    graficos = (
        ("01_aceleracion", "Aceleración XYZ", "m/s²", r.ejes[:3]),
        ("02_giroscopio", "Velocidad angular XYZ sin corregir", "°/s", r.ejes[3:]),
        ("03_gz_calibrado", "Velocidad angular Z calibrada", "°/s", [r.gz]),
        ("04_angulo", "Ángulo Z relativo al inicio de cada tramo continuo", "°", [r.angulo]),
    )
    for archivo, titulo, unidad, series in graficos:
        fig, ax = plt.subplots(figsize=(11, 4.6), layout="constrained")
        ax.set(xlabel="Tiempo desde la primera muestra del ESP32 (s)", ylabel=unidad,
               xlim=(0, t[-1]))
        ax.set_title(titulo, loc="left", pad=15, weight="bold")
        ax.grid(color="#dfe4eb", linewidth=0.7)
        leyenda = {}
        for a, _ in r.tramos[1:]:
            ax.axvspan(t[a-1], t[a], color="#c9ced6", alpha=0.6)
            leyenda["Sin datos"] = Patch(color="#c9ced6", label="Sin datos")
        estilos = {"perturbacion": ("#b6e5ea", "Perturbación"),
                   "invalido": ("#fdc4be", "Inválido"), "giro": ("#ffe3ae", "Giro")}
        for clase, g in r.eventos():
            color, etiqueta = estilos[clase]
            ax.axvspan(t[g.inicio], t[g.fin], color=color, alpha=0.55)
            leyenda[etiqueta] = Patch(color=color, label=etiqueta)
        for a, b in r.tramos:
            for eje, serie, color in zip("XYZ", series, ("#0072b2", "#d55e00", "#00865d")):
                linea, = ax.plot(t[a:b], serie[a:b], color=color, linewidth=1.15,
                                 label=eje, marker="." if b-a == 1 else None)
                if len(series) == 3:
                    leyenda[eje] = linea
        if leyenda:
            ax.legend(handles=list(leyenda.values()), loc="lower right", ncols=len(leyenda),
                      bbox_to_anchor=(1, 1), frameon=False, fontsize=9)
        fig.savefig(carpeta / f"{archivo}.png", dpi=150)
        plt.close(fig)


def guardar(ruta, carpeta, p, modo, diagnostico=None):
    datos = leer_csv(ruta)
    r = analizar(datos, p, modo)
    cabecera = [
        f"Origen: {ruta.parent.name}/{ruta.name} · mpu6050_lectura.ino",
        "Columnas: t ESP32 (s), ax, ay, az (m/s²), gx, gy, gz (°/s)",
        f"Reloj del ESP32: {datos[0][0]:.3f}–{datos[-1][0]:.3f} s",
    ]
    if diagnostico is not None:
        d = diagnostico
        cabecera += [
            f"Host: {d['duracion_host_ms']:.1f} ms | ESP32: {d['duracion_esp_ms']} ms",
            f"Máximo desfase relativo: {d['max_desfase_ms']:.1f} ms | "
            f"máximo pendiente observado: {d['max_pendientes_bytes']} bytes",
            f"Descartes por fase y causa: {dict(d['descartes']) or 'ninguno'}",
            "recepcion.csv registra la llegada del bloque a Python. "
            "El desfase compara tiempos transcurridos desde la primera fila del CSV.",
        ]
        if not d["relojes_coherentes"] or d["max_demora_procesamiento_ms"] > 250:
            cabecera.append("AVISO: posible retraso de datos o de instrucciones en la terminal.")
    else:
        cabecera.append("Reprocesamiento exclusivo del CSV. No se infieren tiempos del host.")
    texto = "\n".join(cabecera) + "\n\n" + informe(r, p, modo) + "\n"
    with (carpeta / "informe.txt").open("x", encoding="utf-8") as f:
        f.write(texto)
    with (carpeta / "eventos.csv").open("x", newline="", encoding="utf-8") as f:
        eventos = csv.writer(f)
        eventos.writerow(("clase", "tramo", "inicio_ms", "fin_ms", "angulo_grados", "motivo"))
        for clase, g in r.eventos():
            eventos.writerow((clase, g.tramo, r.ms[g.inicio], r.ms[g.fin], g.grados, g.motivo))
    print(texto, flush=True)
    graficar(carpeta, r)


def destino(prefijo):
    carpeta = EXPERIMENTOS / datetime.now().strftime(f"{prefijo}_%Y-%m-%d_%H-%M-%S_%f")
    carpeta.mkdir(parents=True, exist_ok=False)
    print(f"Carpeta local: {carpeta}", flush=True)
    return carpeta


def elegir_puerto(solo_listar):
    from serial.tools import list_ports
    puertos = sorted(list_ports.comports(), key=lambda p: (p.vid is None, p.device))
    if not puertos:
        raise SystemExit("No hay puertos serie disponibles. Revisá el cable USB.")
    for i, p in enumerate(puertos, 1):
        print(f"  {i}. {p.device}  {p.description}")
    if solo_listar:
        return None
    while True:
        opcion = input("Elegí el número del puerto USB del ESP32 (q para salir): ").strip()
        if opcion.lower() == "q":
            return None
        if opcion.isdecimal() and 1 <= int(opcion) <= len(puertos):
            return puertos[int(opcion) - 1].device
        print("Elegí un número de la lista.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    accion = parser.add_mutually_exclusive_group()
    accion.add_argument("--listar-puertos", action="store_true", help="listar sin abrir el puerto")
    accion.add_argument("--reprocesar", nargs="+", type=Path, metavar="CSV",
                        help="analizar CSV existentes sin abrir el puerto ni modificar originales")
    parser.add_argument("--modo", choices=("auto", "reposo", "rotacion"), default="auto",
                        help="auto clasifica los CSV y guía una rotación en captura física")
    parser.add_argument("--umbral", type=float, default=10, help="entrada en °/s")
    parser.add_argument("--salida", type=float, default=2, help="salida en °/s")
    parser.add_argument("--margen-ms", type=int, default=200, help="margen a cada lado")
    parser.add_argument("--pausa-ms", type=int, default=500, help="reposo para separar giros")
    parser.add_argument("--hueco-ms", type=int, default=15, help="intervalo que corta la integración")
    parser.add_argument("--angulo-objetivo", type=float, default=Parametros.angulo_objetivo,
                        help="referencia manual en grados para cada giro")
    parser.add_argument("--angulo-minimo", type=float, default=Parametros.angulo_minimo,
                        help="mínimo de |ángulo neto| en grados (0 desactiva el filtro)")
    args = parser.parse_args()
    p = Parametros(args.umbral, args.salida, args.margen_ms, args.pausa_ms, args.hueco_ms,
                   args.angulo_objetivo, args.angulo_minimo)
    if args.reprocesar:
        base = destino("reanalisis")
        for i, ruta in enumerate(args.reprocesar, 1):
            carpeta = base / f"{i:02d}_{ruta.parent.name}"
            carpeta.mkdir()
            guardar(ruta, carpeta, p, args.modo)
        print(f"Resultados: {base}")
        return

    import serial
    puerto = elegir_puerto(args.listar_puertos)
    if puerto is None:
        return
    reposo = args.modo == "reposo"
    print("Cerrá el monitor serie. Apoyá la placa horizontal, con Z vertical.")
    if reposo:
        print(f"Mantené la placa quieta durante los {DURACION} s.")
    else:
        print(f"Marcá el inicio y el destino a {p.angulo_objetivo:g}°. Girá sin inclinar la placa.\n"
              "5 s quieta, 3 s de ida, 4 s quieta, 3 s de vuelta y 5 s quieta.")
    input("Presioná Enter para preparar la prueba o Ctrl+C para cancelar. ")
    modo = "reposo" if reposo else "rotacion"
    carpeta = destino(modo)
    print("Esperando el arranque y el flujo de datos…", flush=True)
    with serial.Serial(puerto, BAUDIOS, timeout=0.05) as ser:
        diag = capturar(ser, carpeta, reposo, p.angulo_objetivo)
    guardar(carpeta / "datos_crudos.csv", carpeta, p, modo, diag)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        raise SystemExit("\nPrueba cancelada. Se conserva cualquier CSV parcial.")
    except (OSError, ValueError) as error:
        raise SystemExit(f"Prueba interrumpida: {error}\nSe conserva cualquier CSV parcial.")
