/*
  RFID attendance system

  Arduino UNO + RC522 card reader + 16x2 I2C LCD + buzzer

  The Arduino reads a card and sends its number to the computer over USB.
  attendance_to_word.py finds the student, saves the scan in a Word file
  and sends the result back, which is shown on the LCD.
*/

#include <SPI.h>
#include <Wire.h>
#include <MFRC522.h>
#include <LiquidCrystal_I2C.h>

// Wiring
const byte SS_PIN = 10;         // RC522 SDA (SCK is 13, MISO is 12, MOSI is 11)
const byte RST_PIN = 9;         // RC522 RST
const byte BUZZER_PIN = 8;
const byte LCD_ADDRESS = 0x27;  // if the screen stays blank, try 0x3F

// Timing, in milliseconds
const unsigned long REPLY_TIMEOUT = 4000;  // how long to wait for the computer
const unsigned long MESSAGE_TIME = 2000;   // how long a result stays on the LCD

MFRC522 reader(SS_PIN, RST_PIN);
LiquidCrystal_I2C lcd(LCD_ADDRESS, 16, 2);

void showMessage(const char *line1, const char *line2) {
  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.print(line1);
  lcd.setCursor(0, 1);
  lcd.print(line2);
}

void beep(byte times, unsigned int length) {
  for (byte i = 0; i < times; i++) {
    tone(BUZZER_PIN, 2000, length);
    delay(length + 100);
  }
}

// Writes the card number as text, for example "DE AD BE EF".
void cardToText(char *text) {
  for (byte i = 0; i < reader.uid.size; i++) {
    sprintf(text + i * 3, "%02X ", reader.uid.uidByte[i]);
  }
  text[reader.uid.size * 3 - 1] = '\0';  // drop the last space
}

// Reads one line from the computer. Returns false if nothing comes in time.
bool readReply(char *reply, byte size) {
  byte length = 0;
  unsigned long start = millis();
  while (millis() - start < REPLY_TIMEOUT) {
    if (Serial.available() == 0) continue;
    char c = Serial.read();
    if (c == '\n') {
      reply[length] = '\0';
      return true;
    }
    if (length < size - 1) reply[length++] = c;
  }
  return false;
}

void setup() {
  Serial.begin(9600);
  pinMode(BUZZER_PIN, OUTPUT);
  lcd.init();
  lcd.backlight();
  SPI.begin();
  reader.PCD_Init();

  // A reader that is not connected answers only zeros or only ones.
  byte version = reader.PCD_ReadRegister(MFRC522::VersionReg);
  if (version == 0x00 || version == 0xFF) {
    showMessage("Card reader", "not found");
    Serial.println("ERROR: card reader not found, check its wiring");
    while (true) {
    }
  }

  showMessage("Scan Your", "Card");
  Serial.println("READY");
}

void loop() {
  if (!reader.PICC_IsNewCardPresent() || !reader.PICC_ReadCardSerial()) return;

  char card[31];  // up to 10 bytes, 3 characters each
  cardToText(card);
  reader.PICC_HaltA();  // ignore this card until it is taken away

  while (Serial.available()) Serial.read();  // drop old replies
  Serial.print("CARD ");
  Serial.println(card);

  char reply[24];
  if (!readReply(reply, sizeof(reply))) {
    showMessage("No answer from", "the computer");
    beep(3, 100);
  } else if (strncmp(reply, "OK ", 3) == 0) {
    showMessage("Welcome", reply + 3);
    beep(1, 150);
  } else if (strncmp(reply, "AGAIN ", 6) == 0) {
    showMessage("Already marked", reply + 6);
    beep(2, 100);
  } else {
    showMessage("Unknown card", card);
    beep(1, 800);
  }

  delay(MESSAGE_TIME);
  showMessage("Scan Your", "Card");
}
