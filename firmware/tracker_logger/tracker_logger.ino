#include <LittleFS.h>

const int PIN_LED = 2;
const int PIN_BOTON = 0;

const int FS = 100;                              // muestras por segundo del IMU
const unsigned long PERIODO_MS = 1000 / FS;      // 10 ms
const size_t MARGEN_LIBRE = 16384;               // bytes que se dejan sin usar

enum Estado { ESPERANDO, GRABANDO, LLENO };
Estado estado = ESPERANDO;

bool botonAntes = HIGH;
unsigned long ultimoCambio = 0;

File archivo;
String buffer;                    // texto acumulado antes de escribir en la flash
size_t escritos = 0;              // bytes escritos en esta sesión
size_t limiteBytes = 0;           // tope de bytes para esta sesión
bool falloEscritura = false;      // la memoria rechazó un bloque
unsigned long tInicio = 0;        // instante en que empezó la sesión
unsigned long ultimoIMU = 0;
unsigned long ultimoGPS = 0;
unsigned long maxAtraso = 0;      // mayor atraso visto, en ms
unsigned long eventosAtraso = 0;  // cuántos episodios de atraso hubo
bool memoriaLista = false;
bool confirmarBorrado = false;
unsigned long pedidoBorrado = 0;

// ---------- Botón ----------
bool botonApretado() {
  bool ahoraBoton = digitalRead(PIN_BOTON);
  unsigned long ahora = millis();
  bool evento = false;

  if (botonAntes == HIGH && ahoraBoton == LOW && ahora - ultimoCambio > 50) {
    evento = true;
    ultimoCambio = ahora;
  }
  botonAntes = ahoraBoton;
  return evento;
}

// ---------- LED ----------
void actualizarLed() {
  if (estado == GRABANDO) {
    digitalWrite(PIN_LED, HIGH);                    // fijo
  } else if (estado == LLENO) {
    digitalWrite(PIN_LED, (millis() / 100) % 2);    // parpadeo rápido
  } else {
    digitalWrite(PIN_LED, (millis() / 500) % 2);    // parpadeo lento
  }
}

// ---------- Líneas de datos (por ahora, falsas) ----------
void agregar(float valor, int decimales, bool ultimo) {
  buffer += String(valor, decimales);
  buffer += ultimo ? "\n" : ",";
}

void lineaIMU(float t) {
  float ax = random(-30, 31) / 100.0;
  float ay = random(-30, 31) / 100.0;
  float az = 9.81 + random(-30, 31) / 100.0;
  float gx = random(-20, 21) / 10.0;
  float gy = random(-20, 21) / 10.0;
  float gz = random(-20, 21) / 10.0;

  buffer += "I,";
  agregar(t, 3, false);
  agregar(ax, 2, false);
  agregar(ay, 2, false);
  agregar(az, 2, false);
  agregar(gx, 2, false);
  agregar(gy, 2, false);
  agregar(gz, 2, true);
}

void lineaGPS(float t) {
  buffer += "G,";
  agregar(t, 3, false);
  agregar(20 + random(0, 300) / 10.0, 2, false);
  agregar(1800.0 + random(-20, 21) / 10.0, 1, true);
}

// ---------- Archivos ----------
int siguienteSesion() {
  int n = 1;
  while (LittleFS.exists("/s" + String(n) + ".txt")) n++;
  return n;
}

void vaciarBuffer() {
  if (buffer.length() > 0) {
    size_t n = archivo.print(buffer);
    if (n != buffer.length()) falloEscritura = true;
    escritos += n;
    buffer = "";
  }
}

void empezarSesion() {
  size_t libre = LittleFS.totalBytes() - LittleFS.usedBytes();
  if (libre < MARGEN_LIBRE * 2) {
    Serial.println("# MEMORIA LLENA: descargá y borrá las sesiones (comando x)");
    estado = LLENO;
    return;
  }

  String nombre = "/s" + String(siguienteSesion()) + ".txt";
  archivo = LittleFS.open(nombre, FILE_WRITE);
  if (!archivo) {
    Serial.println("# ERROR: no se pudo crear el archivo");
    return;
  }

  buffer = "";
  buffer.reserve(2048);
  escritos = 0;
  limiteBytes = (libre - MARGEN_LIBRE) * 95 / 100;
  falloEscritura = false;
  maxAtraso = 0;
  eventosAtraso = 0;
  confirmarBorrado = false;
  tInicio = millis();
  ultimoIMU = tInicio;
  ultimoGPS = tInicio;
  estado = GRABANDO;
  Serial.println("# GRABANDO en " + nombre);
}

void terminarSesion(bool memoriaLlena) {
  vaciarBuffer();
  archivo.close();
  if (falloEscritura) {
    Serial.println("# ERROR de escritura: sesion incompleta");
    memoriaLlena = true;
  }
  estado = memoriaLlena ? LLENO : ESPERANDO;
  Serial.printf("# FIN de sesion: %u bytes escritos | episodios de atraso: %lu | mayor atraso: %lu ms\n",
                (unsigned)escritos, eventosAtraso, maxAtraso);
}

void listarArchivos() {
  File raiz = LittleFS.open("/");
  File f = raiz.openNextFile();
  int cantidad = 0;
  while (f) {
    Serial.printf("# %s  %u bytes\n", f.name(), (unsigned)f.size());
    cantidad++;
    f = raiz.openNextFile();
  }
  Serial.printf("# %d sesiones | usado: %u de %u bytes\n", cantidad,
                (unsigned)LittleFS.usedBytes(), (unsigned)LittleFS.totalBytes());
}

void borrarTodo() {
  LittleFS.end();
  bool borrada = LittleFS.format();
  memoriaLista = LittleFS.begin(false);
  estado = memoriaLista ? ESPERANDO : LLENO;
  Serial.println(borrada && memoriaLista ? "# memoria borrada" : "# ERROR al formatear o montar");
}

void volcarSesiones() {
  File raiz = LittleFS.open("/");
  if (!raiz) {
    Serial.println("# ERROR al abrir directorio");
    return;
  }
  // Recorrer también sesiones posteriores a un hueco de numeración.
  File f = raiz.openNextFile();
  while (f) {
    int n = 0;
    char extra;
    String nombre = f.name();
    if (nombre.startsWith("/")) nombre.remove(0, 1);
    if (!f.isDirectory() && sscanf(nombre.c_str(), "s%d.txt%c", &n, &extra) == 1 &&
        n > 0 && nombre == "s" + String(n) + ".txt") {
      size_t total = f.size();
      Serial.printf("# SESION %d\n", n);
      uint8_t bloque[256];
      size_t enviados = 0;
      while (enviados < total) {
        size_t k = f.read(bloque, sizeof(bloque));
        if (k == 0 || k > sizeof(bloque) || Serial.write(bloque, k) != k) {
          Serial.println("# ERROR durante la descarga");
          return;
        }
        enviados += k;
      }
      Serial.printf("# FIN SESION %d %u\n", n, (unsigned)total);
    }
    f.close();
    f = raiz.openNextFile();
  }
  Serial.println("# FIN");
}

void atenderComandos() {
  while (Serial.available() > 0) {
    char c = Serial.read();
    if (estado == GRABANDO || c == '\r' || c == '\n') continue;
    bool autorizado = confirmarBorrado && millis() - pedidoBorrado < 10000;
    confirmarBorrado = false;
    if (c == 'x') {
      confirmarBorrado = true;
      pedidoBorrado = millis();
      Serial.println("# ATENCION: enviar X mayuscula en 10 s para FORMATEAR LittleFS");
    } else if (c == 'X' && autorizado) {
      borrarTodo();
    } else if (!memoriaLista) {
      Serial.println("# ERROR: memoria no montada");
    } else if (c == 'l') {
      listarArchivos();
    } else if (c == 'd') {
      volcarSesiones();
    }
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_BOTON, INPUT_PULLUP);
  memoriaLista = LittleFS.begin(false);  // Nunca formatear ante un fallo de montaje.
  if (!memoriaLista) {
    estado = LLENO;
    Serial.println("# ERROR: no se pudo montar LittleFS. Revisar la particion.");
  } else {
    Serial.println("# listo, esperando (datos simulados)");
  }
  Serial.println("# comandos: l = listar, d = descargar, x = solicitar formateo");
}

void loop() {
  if (!memoriaLista) {
    atenderComandos();
    actualizarLed();
    return;
  }
  if (botonApretado()) {
    if (estado == ESPERANDO) empezarSesion();
    else if (estado == GRABANDO) terminarSesion(false);
    else if (estado == LLENO) estado = ESPERANDO;
  }

  unsigned long ahora = millis();   // se lee DESPUÉS del botón, para que tInicio no quede en el futuro

  if (estado == GRABANDO) {
    if (ahora - ultimoIMU >= PERIODO_MS) {
      unsigned long intervalo = ahora - ultimoIMU;
      unsigned long atraso = intervalo - PERIODO_MS;
      if (atraso > maxAtraso) maxAtraso = atraso;
      if (intervalo >= 2 * PERIODO_MS) eventosAtraso++;
      // Registrar el instante real sin inventar muestras durante un bloqueo.
      ultimoIMU = ahora;
      lineaIMU((ahora - tInicio) / 1000.0);
    }

    if (ahora - ultimoGPS >= 1000) {
      ultimoGPS = ahora;
      lineaGPS((ahora - tInicio) / 1000.0);
    }

    if (buffer.length() >= 1024) vaciarBuffer();

    if (falloEscritura) {
      terminarSesion(true);
    } else if (escritos >= limiteBytes) {
      Serial.println("# MEMORIA LLENA");
      terminarSesion(true);
    }
  }

  atenderComandos();
  actualizarLed();
}
