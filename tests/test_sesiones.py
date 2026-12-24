"""Desde la raíz del repo, ejecutar python3 -m unittest discover -s tests."""
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis"))
from descargar_sesion import descargar
from grabar_serial import grabar
from sesiones import guardar

IMU = b"I,1.000,0,0,9.81,0,0,0\n"
GPS = b"G,1.100,32,1800\n"


def puerto(datos):
    ser = Mock()
    ser.readline = io.BytesIO(datos).readline
    return ser


def sesion(n, datos):
    return f"# SESION {n}\n".encode() + datos + f"# FIN SESION {n} {len(datos)}\n".encode()


class Sesiones(unittest.TestCase):
    def test_descarga_multiple(self):
        ser = puerto(sesion(1, IMU + GPS) + sesion(3, IMU) + b"# FIN\r\n")
        resultado = descargar(ser)
        ser.reset_input_buffer.assert_called_once_with()
        ser.write.assert_called_once_with(b"d")
        self.assertEqual(resultado[1]["G"], ["1.100,32,1800"])
        self.assertEqual(resultado[3]["G"], [])
        self.assertEqual(resultado[3]["I"], ["1.000,0,0,9.81,0,0,0"])

    def test_sin_sesiones(self):
        self.assertEqual(descargar(puerto(b"# FIN\n")), {})

    def test_rechaza_corrupcion(self):
        bien = sesion(1, IMU)
        for datos in (bien.replace(IMU, b""), bien.replace(b"FIN SESION 1", b"FIN SESION 2"),
                      bien + bien, sesion(1, b"G,1,nan,2\n"), b"# SESION 1\n",
                      IMU, b"3 FIN\n", b"# ERROR\n", b"# SESION 1\nI,0"):
            with self.subTest(datos=datos), self.assertRaises(ValueError):
                descargar(puerto(datos + b"# FIN\n"))

    def test_corte(self):
        with self.assertRaises(TimeoutError):
            descargar(puerto(sesion(1, IMU)), espera=0.01)

    def test_conserva_anteriores(self):
        datos = {"I": ["0,0,0,9.81,0,0,0"], "G": []}
        with tempfile.TemporaryDirectory() as carpeta:
            anterior = Path(carpeta) / "sesion1_gps.csv"
            anterior.write_text("original")
            for n in (2, 3):
                rutas = guardar(datos, "sesion1", carpeta)
                self.assertEqual(rutas["I"].name, f"sesion1_{n}_imu.csv")
                self.assertEqual(rutas["G"].name, f"sesion1_{n}_gps.csv")
            self.assertEqual(anterior.read_text(), "original")
            self.assertFalse((Path(carpeta) / "sesion1_imu.csv").exists())

    def test_usb(self):
        ser = puerto(b"resto\n" + IMU + b"ilegible\n" + GPS + IMU.replace(b"1.000", b"11.000"))
        datos, malas = grabar(ser)
        ser.reset_input_buffer.assert_called_once_with()
        self.assertEqual(malas, 1)
        self.assertEqual(datos["I"], ["0.000,0,0,9.81,0,0,0"])
        self.assertEqual(datos["G"], ["0.100,32,1800"])

    def test_reinicio(self):
        with self.assertRaises(ValueError):
            grabar(puerto(b"resto\n" + IMU + IMU.replace(b"1.000", b"0.010")))
