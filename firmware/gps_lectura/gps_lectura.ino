#include <TinyGPS++.h>

TinyGPSPlus gps;

const int GPS_RX = 17;   // el ESP32 recibe por el 17 (va al TX del GPS)
const int GPS_TX = 16;   // el ESP32 transmite por el 16 (va al RX del GPS)

unsigned long ultimoEnvio = 0;

void setup() {
  Serial.begin(115200);
  Serial2.begin(9600, SERIAL_8N1, GPS_RX, GPS_TX);
  Serial.println("# GPS iniciado");
}

void loop() {
  while (Serial2.available() > 0) {
    gps.encode(Serial2.read());
  }

  if (millis() - ultimoEnvio >= 1000) {
    ultimoEnvio = millis();

    if (gps.location.isValid() && gps.speed.isValid() && gps.altitude.isValid()) {
      Serial.print(millis() / 1000.0, 3); Serial.print(",");
      Serial.print(gps.speed.kmph(), 2);  Serial.print(",");
      Serial.println(gps.altitude.meters(), 1);
    } else {
      Serial.print("# sin fix | satelites: ");
      Serial.print(gps.satellites.value());
      Serial.print(" | caracteres recibidos: ");
      Serial.println(gps.charsProcessed());
    }
  }
}