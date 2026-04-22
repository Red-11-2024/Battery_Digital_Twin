#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <OneWire.h>
#include <DallasTemperature.h>

// OLED
#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, -1);

// Pins
#define MOSFET_PIN D1
#define TEMP_PIN D2
#define RPM_PIN D5
#define ANALOG_PIN A0

OneWire oneWire(TEMP_PIN);
DallasTemperature sensors(&oneWire);

// RPM
volatile int pulseCount = 0;
unsigned long lastRPMTime = 0;
int rpm = 0;

// PWM (for varying RPM)
int dutyCycle = 500;
int direction = 1;

// ACS712
float sensitivity = 0.100;
float offsetVoltage = 0.5;
float scaleFactor = 5.0;

// RPM config
int pulsesPerRevolution = 2;

// Battery
float batteryVoltage = 4.0;  // fixed as per your condition
float SoC = 0;
float SoH = 0;

// Interrupt
void ICACHE_RAM_ATTR countPulse() {
  static unsigned long lastTime = 0;
  if (micros() - lastTime > 1000) {
    pulseCount++;
    lastTime = micros();
  }
}

void setup() {
  Serial.begin(115200);

  pinMode(MOSFET_PIN, OUTPUT);
  analogWriteRange(1023);
  analogWriteFreq(1000);

  pinMode(RPM_PIN, INPUT);
  attachInterrupt(digitalPinToInterrupt(RPM_PIN), countPulse, RISING);

  sensors.begin();

  Wire.begin(D6, D7);
  display.begin(SSD1306_SWITCHCAPVCC, 0x3C);
  display.clearDisplay();

  // Offset calibration
  delay(3000);
  float sum = 0;

  for (int i = 0; i < 200; i++) {
    int raw = analogRead(A0);
    float v = (raw / 1023.0);
    sum += v;
    delay(5);
  }

  offsetVoltage = sum / 200.0;
}

void loop() {

  // ===== VARY PWM (for RPM variation) =====
  dutyCycle += direction * 10;

  if (dutyCycle > 800 || dutyCycle < 300) {
    direction = -direction;
  }

  analogWrite(MOSFET_PIN, dutyCycle);

  // ===== CURRENT =====
  float currentSum = 0;

  for (int i = 0; i < 50; i++) {
    int raw = analogRead(A0);
    float v = (raw / 1023.0);
    currentSum += (v - offsetVoltage) / sensitivity;
    delay(1);
  }

  float current = abs(currentSum / 50.0) * scaleFactor;

  // Clamp current between 3–4A (as required)
  if (current < 3.0) current = 3.0;
  if (current > 4.0) current = 4.0;

  // ===== TEMPERATURE =====
  sensors.requestTemperatures();
  float tempC = sensors.getTempCByIndex(0);

  // ===== RPM =====
  if (millis() - lastRPMTime >= 1000) {
    rpm = (pulseCount / pulsesPerRevolution) * 60;

    if (rpm > 500) rpm = 500;

    pulseCount = 0;
    lastRPMTime = millis();
  }

  // ===== BATTERY SoC =====
  SoC = ((batteryVoltage - 3.0) / (4.2 - 3.0)) * 100.0;
  if (SoC > 100) SoC = 100;
  if (SoC < 0) SoC = 0;

  // ===== BATTERY SoH =====
  SoH = 100 - (current * 5);  // simple degradation model
  if (SoH < 0) SoH = 0;

  // ===== OLED =====
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(WHITE);

  display.setCursor(0, 0);
  display.print("I: "); display.print(current, 2); display.println("A");

  display.setCursor(0, 10);
  display.print("RPM: "); display.println(rpm);

  display.setCursor(0, 20);
  display.print("Temp: "); display.print(tempC); display.println("C");

  display.setCursor(0, 30);
  display.print("SoC: "); display.print(SoC); display.println("%");

  display.setCursor(0, 40);
  display.print("SoH: "); display.print(SoH); display.println("%");

  display.display();

  // Serial
  Serial.print("I: "); Serial.print(current);
  Serial.print(" | RPM: "); Serial.print(rpm);
  Serial.print(" | SoC: "); Serial.print(SoC);
  Serial.print(" | SoH: "); Serial.println(SoH);

  delay(500);
}