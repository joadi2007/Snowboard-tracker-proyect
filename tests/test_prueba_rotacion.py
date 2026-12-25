"""Regresiones sin dispositivo, paquetes externos ni capturas privadas obligatorias."""
import csv
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from analysis import captura_rotacion as captura
from analysis import prueba_rotacion as prueba


def muestra(ms, gz=0):
    return (1000 + ms / 1000, 0, 0, 9.81, 0.3, -0.2, gz + 0.5)


def linea(ms):
    return f"{1000 + ms/1000:.3f},0.00,-0.00,9.81,0.30,-0.20,0.50\r\n".encode()


def flujo():
    for ms in range(0, 27001, 10):
        yield ms * 1_000_000, 43, linea(ms)


class Captura(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.carpeta = Path(temporal.name)
        self.avisos = []

    def ejecutar(self, bloques, reposo=False, objetivo=180):
        def generador():
            for bloque in bloques:
                self.ahora = bloque[0]
                yield bloque
        return captura.procesar(generador(), self.carpeta, 0, reposo,
                                self.avisos.append, lambda: self.ahora, angulo_objetivo=objetivo)

    def test_referencia_en_guia_y_diagnostico(self):
        d = self.ejecutar(flujo(), objetivo=360)
        self.assertEqual(d["angulo_objetivo"], 360)
        for fase in ("IDA", "VUELTA"):
            self.assertTrue(any(fase in aviso and "360°" in aviso for aviso in self.avisos))
        self.assertNotIn("180°", " ".join(self.avisos))

    def test_cuenta_continua_y_reloj_doble(self):
        # Más de 16 KiB durante la cuenta. Cada línea se procesa sin una purga.
        d = self.ejecutar(flujo())
        self.assertEqual(d["validas"], {"arranque": 200, "cuenta": 500, "captura": 2000})
        self.assertGreater(500 * len(linea(0)), 16384)
        self.assertEqual(d["inicio_host_ns"], 7_000_000_000)
        self.assertEqual(d["inicio_esp_ms"], 1007000)
        self.assertEqual(d["duracion_host_ms"], 20000)
        self.assertEqual(d["max_desfase_ms"], 0)
        self.assertEqual(self.avisos[0:5], [f"Inicio en {n}…" for n in range(5, 0, -1)])
        self.assertIn("IDA", self.avisos[10])
        original = b"".join(linea(t) for t in range(7000, 27000, 10))
        self.assertEqual((self.carpeta / "datos_crudos.csv").read_bytes(), original)
        with (self.carpeta / "recepcion.csv").open() as f:
            eventos = list(csv.DictReader(f))
        self.assertEqual(eventos[700]["fila_csv"], "1")
        self.assertEqual(eventos[700]["host_monotonic_ns"], "7000000000")
        self.assertEqual(eventos[-1]["estado"], "fin")
        with self.assertRaises(FileExistsError):
            self.ejecutar(flujo())

    def test_fragmentos_rafaga_y_descartes(self):
        def paquetes():
            for h, n, fila in flujo():
                if h == 8_000_000_000:
                    yield h, n, b"ERROR: el sensor no responde\r\ntruncada\n\xff\n" + fila[:8]
                    yield h, n, fila[8:] + linea(8010)
                elif h != 8_010_000_000:
                    yield h, n, fila
        d = self.ejecutar(paquetes(), True)
        self.assertIsNone(d["angulo_objetivo"])
        self.assertEqual(d["validas"]["captura"], 2000)
        self.assertEqual(d["descartes"], {"captura/error_sensor": 1,
                         "captura/incompleta": 1, "captura/no_ascii": 1})
        self.assertEqual(d["max_desfase_ms"], 10)
        self.assertNotIn("IDA", " ".join(self.avisos))

    def test_cola_antigua_no_inicia_la_captura(self):
        def paquetes():
            yield 2_000_000_000, 16000, linea(10)
            yield 2_001_000_000, 15000, linea(1000)
            for ms in range(2010, 27021, 10):
                yield ms * 1_000_000, 0, linea(ms)
        d = self.ejecutar(paquetes())
        self.assertGreaterEqual(d["reinicios_cuenta"], 1)
        self.assertEqual(d["inicio_esp_ms"], 1007010)
        self.assertEqual(d["max_pendientes_bytes"], 16000)

    def test_reinicio_no_inventa_continuidad(self):
        with self.assertRaises(ValueError):
            self.ejecutar([*list(flujo())[:710], (7_100_000_000, 0, linea(0))])
        d = json.loads((self.carpeta / "diagnostico.json").read_text())
        self.assertFalse(d["completa"])
        self.assertEqual(d["descartes"]["captura/no_monotono"], 1)
        self.assertEqual(d["validas"]["captura"], 10)

    def test_hueco_esp_y_diagnostico_de_relojes(self):
        # Los mismos tiempos de recepción con un salto de 2,78 s en el ESP32.
        paquetes = ((h, n, linea(h // 1_000_000 + 2780) if h > 10_780_000_000 else fila)
                    for h, n, fila in flujo())
        d = self.ejecutar(paquetes)
        self.assertEqual(d["max_intervalo_esp_ms"], 2790)
        self.assertEqual(d["max_desfase_ms"], 2780)
        self.assertFalse(d["relojes_coherentes"])

    def test_desconexion_con_fila_parcial(self):
        with self.assertRaises(TimeoutError):
            self.ejecutar([*list(flujo())[:710], (7_100_000_000, 4, b"1007"),
                           (11_000_000_000, 0, b"")])
        d = json.loads((self.carpeta / "diagnostico.json").read_text())
        self.assertFalse(d["completa"])
        self.assertEqual(d["descartes"]["captura/truncada_al_cierre"], 1)
        self.assertEqual(len((self.carpeta / "datos_crudos.csv").read_bytes().splitlines()), 10)


class Rotaciones(unittest.TestCase):
    def test_360_con_perturbacion_entre_giros(self):
        def velocidad(t):
            if 6000 <= t < 8000:
                return -180
            if 10000 <= t < 10020:
                return -20
            return 180 if 13000 <= t < 15000 else 0

        datos = [muestra(t, velocidad(t)) for t in range(0, 20000, 10)]
        p = prueba.Parametros(angulo_objetivo=360)
        r = prueba.analizar(datos, p, "rotacion")
        self.assertEqual([clase for clase, _ in r.eventos()], ["giro", "perturbacion", "giro"])
        self.assertAlmostEqual(r.giros[0].grados, -360)
        self.assertAlmostEqual(r.giros[1].grados, 360)
        self.assertAlmostEqual(r.perturbaciones[0].grados, -0.4)
        self.assertAlmostEqual(r.angulo[-1], -0.4)
        self.assertFalse(r.alertas)
        texto = prueba.informe(r, p, "rotacion")
        self.assertEqual(texto.count("error porcentual 0.00 %"), 2)
        self.assertIn("incluye pausa): -0.400°", texto)

        base = prueba.analizar(datos)
        self.assertEqual(base.angulo, r.angulo)
        self.assertEqual(base.eventos(), r.eventos())
        anterior = prueba.informe(base, prueba.Parametros(), "rotacion")
        self.assertEqual(anterior.count("error porcentual 100.00 %"), 2)

    def test_minimo_inclusivo_sobre_desplazamiento_neto(self):
        datos = [muestra(t, -100 if t == 6000 else 0) for t in range(0, 8000, 10)]
        self.assertEqual(prueba.analizar(datos).giros[0].grados, -1)
        r = prueba.analizar(datos, prueba.Parametros(angulo_minimo=1.1))
        self.assertFalse(r.giros)
        self.assertEqual(r.perturbaciones[0].grados, -1)

    def test_perturbacion_real_anonimizada_y_diagnostico_cli(self):
        ruta = Path(__file__).parent / "fixtures" / "perturbacion_z.csv"
        datos = prueba.leer_csv(ruta)
        r = prueba.analizar(datos)
        self.assertFalse(r.giros)
        self.assertIn("reposo", r.tipo)
        evento, = r.perturbaciones
        # El recorte usa su propio reposo inicial para el offset.
        self.assertAlmostEqual(evento.grados, -0.427, places=3)
        sin_filtro = prueba.analizar(datos, prueba.Parametros(angulo_minimo=0))
        self.assertEqual(sin_filtro.giros, [evento])
        self.assertEqual(sin_filtro.angulo, r.angulo)
        with tempfile.TemporaryDirectory() as td, patch.object(prueba, "graficar"), \
             patch.object(prueba, "EXPERIMENTOS", Path(td)), redirect_stdout(io.StringIO()), \
             patch("sys.argv", ["prueba_rotacion", "--reprocesar", str(ruta),
                                "--angulo-objetivo", "360", "--angulo-minimo", "0.5"]):
            prueba.main()
            informe, = Path(td).glob("reanalisis_*/*/informe.txt")
            texto = informe.read_text(encoding="utf-8")
            self.assertIn("Referencia manual por giro: 360°", texto)
            self.assertIn("Desplazamiento mínimo 0.5°", texto)
            self.assertNotIn("error porcentual", texto)
            with informe.with_name("eventos.csv").open() as f:
                fila, = csv.DictReader(f)
            self.assertEqual(fila["clase"], "perturbacion")
            self.assertEqual(float(fila["angulo_grados"]), evento.grados)

    def test_rechaza_referencias_y_minimos_invalidos(self):
        for valor in (-1, float("nan"), float("inf"), 0):
            with self.subTest(valor=valor), self.assertRaises(ValueError):
                prueba.Parametros(angulo_objetivo=valor)
            if valor != 0:
                with self.subTest(valor=valor), self.assertRaises(ValueError):
                    prueba.Parametros(angulo_minimo=valor)

    def test_reposo_y_hueco_de_las_cuatro_capturas(self):
        for a, b in [(3780, 6570), (3780, 6550), (3790, 6570), (3790, 6590)]:
            with self.subTest(a=a, b=b):
                datos = [muestra(t) for t in range(0, 20000, 10) if not a < t < b]
                r = prueba.analizar(datos)
                self.assertFalse(r.giros)
                self.assertIn("reposo", r.tipo)
                self.assertEqual(len(r.tramos), 2)
                self.assertEqual(r.ms[r.tramos[1][0]], b)
                self.assertAlmostEqual(r.offset[2], 0.5)
                self.assertNotIn("error porcentual", prueba.informe(r, prueba.Parametros(), "auto"))

    def test_giros_fuera_de_ventana_con_hueco_anterior(self):
        def velocidad(t):
            if 8200 <= t < 9600:
                return 100
            if 14000 <= t < 16000:
                return -95
            return 0
        datos = [muestra(t, velocidad(t)) for t in range(0, 20000, 10) if not 3790 < t < 6590]
        r = prueba.analizar(datos)
        self.assertEqual(len(r.giros), 2)
        self.assertAlmostEqual(r.giros[0].grados, 140)
        self.assertAlmostEqual(r.giros[1].grados, -190)
        self.assertEqual(r.giros[0].tramo, 2)
        self.assertIn("global", " ".join(r.alertas))

    def test_hueco_dentro_del_giro_invalida_ambos_fragmentos(self):
        datos = [muestra(t, 90 if 6000 <= t <= 8500 else 0)
                 for t in range(0, 20000, 10) if not 6600 < t < 7400]
        r = prueba.analizar(datos)
        self.assertEqual([g.grados for g in r.giros], [None, None])
        self.assertEqual(r.angulo[r.tramos[1][0]], 0)
        self.assertAlmostEqual(r.angulo[r.tramos[0][1]-1], 90 * 0.605)
        self.assertNotIn("error porcentual", prueba.informe(r, prueba.Parametros(), "auto"))

    def test_margen_afectado_por_hueco(self):
        datos = [muestra(t, 50 if 6000 <= t < 7000 else 0)
                 for t in range(0, 20000, 10) if not 7100 < t < 8000]
        self.assertIsNone(prueba.analizar(datos).giros[0].grados)

    def test_giros_separados_por_hueco_no_producen_residual(self):
        datos = [muestra(t, 60 if 6000 <= t < 9000 else -60 if 12000 <= t < 15000 else 0)
                 for t in range(0, 20000, 10) if not 10000 < t < 11000]
        r = prueba.analizar(datos)
        self.assertEqual(len(r.giros), 2)
        self.assertAlmostEqual(r.giros[0].grados, 180)
        self.assertAlmostEqual(r.giros[1].grados, -180)
        self.assertIn("Residual de ida y vuelta no disponible", prueba.informe(r, prueba.Parametros(), "auto"))

    def test_histeresis_pausa_y_umbral(self):
        def velocidad(t):
            if 6000 <= t < 8000:
                return 12 if t < 6100 else 4
            return 15 if 8200 <= t < 8500 else 0
        datos = [muestra(t, velocidad(t)) for t in range(0, 20000, 10)]
        r = prueba.analizar(datos)
        self.assertEqual(len(r.giros), 1)
        self.assertAlmostEqual(r.giros[0].grados, 13.3)
        self.assertFalse(prueba.analizar(datos, prueba.Parametros(umbral=20)).giros)
        self.assertEqual(len(prueba.analizar(datos, prueba.Parametros(pausa_ms=100)).giros), 2)

    def test_trapecios_con_intervalos_irregulares(self):
        datos = [muestra(t) for t in range(0, 6000, 10)]
        datos += [muestra(6000, 0), muestra(6011, 100), muestra(6024, 70), muestra(6036, 0)]
        datos += [muestra(t) for t in range(6046, 20000, 10)]
        g, = prueba.analizar(datos).giros
        self.assertAlmostEqual(g.grados, 50*.011 + 85*.013 + 35*.012)
        with self.assertRaises(ValueError):
            prueba.analizar(datos + [datos[-1]])

    def test_reproceso_sin_puerto_ni_escritura_sobre_el_original(self):
        with tempfile.TemporaryDirectory() as td, patch.object(prueba, "graficar"), \
             patch.object(prueba, "EXPERIMENTOS", Path(td)), redirect_stdout(io.StringIO()):
            entrada = Path(td, "datos.csv")
            original = b"".join(linea(i) for i in range(0, 20000, 10))
            entrada.write_bytes(original)
            with patch("sys.argv", ["prueba_rotacion", "--reprocesar", str(entrada)]), \
                 patch.object(prueba, "elegir_puerto", side_effect=AssertionError):
                prueba.main()
                prueba.main()
            self.assertEqual(entrada.read_bytes(), original)
            self.assertEqual(len(list(Path(td).glob("reanalisis_*/*/informe.txt"))), 2)


if __name__ == "__main__":
    unittest.main()
