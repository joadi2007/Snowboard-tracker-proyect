#include <Wire.h>

const uint8_t MPU_ADDR = 0x68;   // dirección I2C del MPU6050
const int SDA_PIN = 21;
const int SCL_PIN = 22;

void escribirRegistro(uint8_t registro, uint8_t valor) {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(registro);
  Wire.write(valor);
  Wire.endTransmission();
}

int16_t leerInt16() {
  uint8_t alto = Wire.read();
  uint8_t bajo = Wire.read();
  return (int16_t)((alto << 8) | bajo);
}

bool leerSensor(float &ax, float &ay, float &az, float &gx, float &gy, float &gz) {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(0x3B);                    // primer registro de datos
  Wire.endTransmission(false);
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
  Wire.begin(SDA_PIN, SCL_PIN);

  escribirRegistro(0x6B, 0x00);   // PWR_MGMT_1: despertar el sensor
  escribirRegistro(0x1B, 0x18);   // GYRO_CONFIG: rango ±2000 °/s
  escribirRegistro(0x1C, 0x18);   // ACCEL_CONFIG: rango ±16 g  
}

const unsigned long PERIODO_MS = 10;   // 100 muestras por segundo
unsigned long ultimo = 0;

void loop() {
  unsigned long ahora = millis();
  if (ahora - ultimo < PERIODO_MS) return;
  ultimo = ahora;

  float ax, ay, az, gx, gy, gz;
  if (!leerSensor(ax, ay, az, gx, gy, gz)) {
    Serial.println("ERROR: el sensor no responde");
    delay(500);
    return;
  }

  Serial.print(ahora / 1000.0, 3); Serial.print(",");
  Serial.print(ax, 2); Serial.print(",");
  Serial.print(ay, 2); Serial.print(",");
  Serial.print(az, 2); Serial.print(",");
  Serial.print(gx, 2); Serial.print(",");
  Serial.print(gy, 2); Serial.print(",");
  Serial.println(gz, 2);
}