#include <LiquidCrystal.h>
#include <Keypad.h>
#include <Servo.h>

LiquidCrystal lcd(12, 11, 5, 4, 3, 2);
Servo myServo;

// 4x3 matrix keypad setup
const byte ROWS = 4; 
const byte COLS = 3; 
char keys[ROWS][COLS] = {
  {'1','2','3'}, {'4','5','6'}, {'7','8','9'}, {'*','0','#'}
};
byte rowPins[ROWS] = {A0, A1, A2, A3}; 
byte colPins[COLS] = {A4, A5, 13}; 
Keypad keypad = Keypad(makeKeymap(keys), rowPins, colPins, ROWS, COLS);

const int greenLed = 8;    
const int redLed = 9;      
const int buzzer = 6;      
const int buttonPin = 7;   // physical button that starts a new scan

// Simple state machine: waiting for a scan -> entering ID -> entering PIN
enum SystemState { READY_TO_START, GETTING_ID, GETTING_PIN };
SystemState currentState = READY_TO_START;

String inputID = "";
String inputPIN = "";
String activeCardUID = "";
int localWrongAttempts = 0;

void showReadyMessage();
void askForPIN();
void triggerAlert();
void handleEmergencyExit();

void setup() {
  Serial.begin(9600);
  Serial.setTimeout(1000); 
  myServo.attach(10);
  myServo.write(0);   // gate closed at startup
  pinMode(greenLed, OUTPUT);
  pinMode(redLed, OUTPUT);
  pinMode(buzzer, OUTPUT);
  pinMode(buttonPin, INPUT_PULLUP); 
  lcd.begin(16, 2);
  showReadyMessage();
}

void loop() {
  // The host (Python) can trigger an emergency exit remotely by sending 'E'
  if (Serial.available() > 0) {
    if (Serial.peek() == 'E') { 
      Serial.read();
      handleEmergencyExit();
      return;
    }
  }

  // '#' on the keypad also triggers an emergency exit locally
  char key = keypad.getKey();
  if (key == '#') { handleEmergencyExit(); return; }

  if (currentState == READY_TO_START) {
    // Button press starts a new ID + PIN entry cycle
    if (digitalRead(buttonPin) == LOW) { 
      tone(buzzer, 1500, 100);
      currentState = GETTING_ID;
      inputID = ""; inputPIN = ""; localWrongAttempts = 0;
      lcd.clear(); lcd.print("Biotech Lab"); lcd.setCursor(0, 1); lcd.print("Enter ID: ");
      delay(400); 
    }

  } else if (currentState == GETTING_ID) {
    if (key) {
      if (key >= '0' && key <= '9') {
        // Append digit to the card ID being entered
        inputID += key; lcd.print(key); tone(buzzer, 1200, 50);
      }
      else if (key == '*') {
        // '*' confirms the ID and moves on to the PIN
        if (inputID.length() > 0) { tone(buzzer, 1500, 150); currentState = GETTING_PIN; askForPIN(); } 
      }
    }

  } else if (currentState == GETTING_PIN) {
    if (key && key >= '0' && key <= '9' && inputPIN.length() < 4) {
      inputPIN += key; lcd.print("*"); tone(buzzer, 1200, 50); 

      // Once 4 digits are entered, send the ID+PIN to the host for verification
      if (inputPIN.length() == 4) {
        delay(500);
        lcd.clear(); lcd.print("Biotech Lab"); lcd.setCursor(0, 1); lcd.print("Verifying...");
        
        activeCardUID = inputID;
        while(Serial.available() > 0) { Serial.read(); }  // clear any stale bytes first
        Serial.print("CARD:"); Serial.print(activeCardUID);
        Serial.print(",PIN:"); Serial.println(inputPIN);
        
        // Wait up to 4 seconds for the host's response
        long startTime = millis();
        while (Serial.available() == 0 && millis() - startTime < 4000) {}
        
        if (Serial.available() > 0) {
          String response = Serial.readStringUntil('\n'); response.trim();
          lcd.clear(); lcd.print("Biotech Lab"); lcd.setCursor(0, 1);
          
          if (response.indexOf('Y') >= 0) {
            // Access granted: open the gate briefly
            lcd.print("Access Granted ");
            digitalWrite(greenLed, HIGH); tone(buzzer, 1000, 200);
            myServo.write(90); delay(3000); myServo.write(0);
            digitalWrite(greenLed, LOW);
            currentState = READY_TO_START; showReadyMessage();
          } else {
            // Map the host's response code to a message on the LCD
            if (response.indexOf('B') >= 0) { lcd.print("Blocked Card!"); }
            else if (response.indexOf('U') >= 0) { lcd.print("Unknown Card!"); }
            else if (response.indexOf('L') >= 0) { lcd.print("Card Locked!"); }
            else if (response.indexOf('E') >= 0) { lcd.print("Card Expired!"); }
            else { localWrongAttempts++; lcd.print("Wrong PIN!"); }
            
            triggerAlert();
            
            // Only let the user retry the PIN on a wrong-PIN response,
            // and only up to 3 local attempts
            if (response.indexOf('W') >= 0 && localWrongAttempts < 3) {
              askForPIN();
            } else {
              delay(2000); // give the user time to read the message
              currentState = READY_TO_START;
              showReadyMessage();
            }
          }
        }
      }
    }
  }
}

void showReadyMessage() { lcd.clear(); lcd.print("Biotech Lab"); lcd.setCursor(0, 1); lcd.print("Please Scan Card"); }
void askForPIN() { inputPIN = ""; lcd.clear(); lcd.print("Biotech Lab"); lcd.setCursor(0, 1); lcd.print("Enter PIN: "); }
void triggerAlert() { digitalWrite(redLed, HIGH); tone(buzzer, 400, 800); delay(2000); digitalWrite(redLed, LOW); }

// Opens the gate immediately, bypassing ID/PIN checks
void handleEmergencyExit() {
  lcd.clear(); lcd.print("EMERGENCY EXIT!"); lcd.setCursor(0, 1); lcd.print("GATE OPENED!    ");
  digitalWrite(greenLed, HIGH); myServo.write(90);
  for(int i = 0; i < 5; i++) { tone(buzzer, 600, 200); delay(300); }
  myServo.write(0); digitalWrite(greenLed, LOW);
  currentState = READY_TO_START; showReadyMessage();
}
