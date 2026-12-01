#include <Wire.h>

void setup() {
  Serial.begin(115200);
  Wire.begin(21, 22);
  delay(1000);
  Serial.println("Escaneando bus I2C...");
}

void loop() {
  int encontrados = 0;

  for (uint8_t dir = 1; dir < 127; dir++) {
    Wire.beginTransmission(dir);
    if (Wire.endTransmission() == 0) {
      Serial.print("Dispositivo en 0x");
      Serial.println(dir, HEX);
      encontrados++;
    }
  }

  if (encontrados == 0) {
    Serial.println("No se encontró ningún dispositivo");
  }
  delay(3000);
}