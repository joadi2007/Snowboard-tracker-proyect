#include <TinyGPS++.h>
#include <Wire.h>

const uint8_t MPU_ADDR = 0x68;   // dirección I2C del MPU6050
const int SDA_PIN = 21;
const int SCL_PIN = 22;

TinyGPSPlus gps;
const int GPS_RX = 17;   // el ESP32 recibe por el 17 (va al TX del GPS)
const int GPS_TX = 16;   // el ESP32 transmite por el 16 (va al RX del GPS)
unsigned long ultimoGps = 0;
unsigned long ultimoError = 0;

bool escribirRegistro(uint8_t registro, uint8_t valor) {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(registro);
  Wire.write(valor);
  return Wire.endTransmission() == 0;
}

int16_t leerInt16() {
  uint8_t alto = Wire.read();
  uint8_t bajo = Wire.read();
  return (int16_t)((alto << 8) | bajo);
}

bool leerSensor(float &ax, float &ay, float &az, float &gx, float &gy, float &gz) {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(0x3B);                    // primer registro de datos
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(MPU_ADDR, (uint8_t)14) != 14) {
    return false;                      // el sensor no respondió
  }

  ax = leerInt16() / 2048.0 * 9.81;    // ±16 g: 2048 cuentas por g
  ay = leerInt16() / 2048.0 * 9.81;
  az = leerInt16() / 2048.0 * 9.81;
  leerInt16();                         // temperatura: la leemos y la descartamos
  gx = leerInt16() / 16.4;             // ±2000 °/s: 16,4 cuentas por °/s
  gy = leerInt16() / 16.4;
  gz = leerInt16() / 16.4;
  return true;
}

void setup() {
  Serial.begin(115200);
  Serial2.begin(9600, SERIAL_8N1, GPS_RX, GPS_TX);
  if (!Wire.begin(SDA_PIN, SCL_PIN) || !Wire.setClock(400000) ||
      !escribirRegistro(0x6B, 0x00) ||  // despertar
      !escribirRegistro(0x1B, 0x18) ||  // ±2000 °/s
      !escribirRegistro(0x1C, 0x18)) {  // ±16 g
    while (true) {
      Serial.println("# ERROR: no se pudo configurar el MPU6050. Revisar y reiniciar.");
      delay(1000);
    }
  }
}

const unsigned long PERIODO_MS = 10;   // 100 muestras por segundo
unsigned long ultimo = 0;

void loop() {
  // 1) Pasarle a la librería lo que haya llegado del GPS
  while (Serial2.available() > 0) {
    gps.encode(Serial2.read());
  }

  unsigned long ahora = millis();

  // 2) IMU a 100 Hz
  if (ahora - ultimo >= PERIODO_MS) {
    ultimo = ahora;

    float ax, ay, az, gx, gy, gz;
    if (leerSensor(ax, ay, az, gx, gy, gz)) {
      Serial.print("I,");
      Serial.print(ahora / 1000.0, 3); Serial.print(",");
      Serial.print(ax, 2); Serial.print(",");
      Serial.print(ay, 2); Serial.print(",");
      Serial.print(az, 2); Serial.print(",");
      Serial.print(gx, 2); Serial.print(",");
      Serial.print(gy, 2); Serial.print(",");
      Serial.println(gz, 2);
    } else if (ahora - ultimoError >= 1000) {
      ultimoError = ahora;
      Serial.println("# ERROR: el sensor no responde");
    }
  }

  // 3) GPS a 1 Hz
  if (ahora - ultimoGps >= 1000) {
    ultimoGps = ahora;

    if (gps.location.isValid() && gps.speed.isValid() && gps.altitude.isValid() &&
        gps.location.age() < 2000 && gps.speed.age() < 2000 && gps.altitude.age() < 2000) {
      Serial.print("G,");
      Serial.print(ahora / 1000.0, 3); Serial.print(",");
      Serial.print(gps.speed.kmph(), 2); Serial.print(",");
      Serial.println(gps.altitude.meters(), 1);
    } else {
      Serial.print("# sin fix | satelites: ");
      Serial.println(gps.satellites.value());
    }
  }
}
