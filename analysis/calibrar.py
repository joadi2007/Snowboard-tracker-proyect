import sys
import numpy as np

VENTANA = 3.0           # segundos iniciales con la placa quieta
MAX_RUIDO_GIRO = 3.0    # °/s; si la desviacion es mayor, no estaba quieta
TOL_GRAVEDAD = 0.5       # m/s²

RUTA = sys.argv[1] if len(sys.argv) > 1 else "analysis/sesion_simulada.csv"
SALIDA = RUTA.replace(".csv", "_cal.csv")

datos = np.loadtxt(RUTA, delimiter=",", skiprows=1)
t = datos[:, 0]
acel = datos[:, 1:4]
giro = datos[:, 4:7]

quieta = t < t[0] + VENTANA
sesgo = giro[quieta].mean(axis=0)
ruido = giro[quieta].std(axis=0)
gravedad = np.linalg.norm(acel[quieta], axis=1).mean()

print(f"Sesgo medido (°/s): gx={sesgo[0]:.2f}  gy={sesgo[1]:.2f}  gz={sesgo[2]:.2f}")
print(f"Ruido en reposo (°/s): {ruido.round(2)}")
print(f"Gravedad medida: {gravedad:.2f} m/s²")

if ruido.max() > MAX_RUIDO_GIRO or abs(gravedad - 9.81) > TOL_GRAVEDAD:
    print("ADVERTENCIA: la placa no parece haber estado quieta. No se calibra.")
    sys.exit(1)

datos[:, 4:7] = giro - sesgo
np.savetxt(SALIDA, datos, delimiter=",", header="t,ax,ay,az,gx,gy,gz",
           comments="", fmt="%.4f")
print("Guardado:", SALIDA)