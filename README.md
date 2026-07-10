# 🧬 Biotech Lab Access Control System (Proteus Edition)

A smart access control system designed and simulated in **Proteus** using **Arduino Uno**, with a **Python Flask server**, **SQLite database**, and a web-based dashboard.

This project demonstrates a two-factor authentication process in a simulated laboratory environment. Since Proteus does not support RFID simulation, a push button and manual ID entry are used to emulate the card scanning process while preserving the original authentication logic.

---

## ✨ Features

- Two-factor authentication (User ID + PIN)
- Arduino Uno simulation in Proteus
- Virtual Serial Port communication (com0com)
- Python Flask backend
- SQLite database
- Web-based management dashboard
- Access logging
- User management
- Emergency exit mode
- Servo motor gate simulation
- LCD user interface
- LED and buzzer notifications

---

## 🛠 Technologies Used

### Hardware Simulation

- Arduino Uno
- Proteus Design Suite
- LCD 16x2
- 4x3 Keypad
- Servo Motor
- LEDs
- Buzzer
- Push Button
- COMPIM (Virtual COM Port)

### Software

- Python
- Flask
- SQLite
- HTML
- CSS
- JavaScript

### Communication

- Serial Communication
- Virtual COM Port (com0com)

---

# 📷 System Architecture

```
             User
               │
               ▼
      Push Button (Card Scan)
               │
               ▼
          Arduino Uno
               │
     Virtual Serial Port
               │
               ▼
        Python Flask Server
               │
        Authentication
               │
               ▼
         SQLite Database
               │
               ▼
      Web Dashboard Interface
```

---

# 🔐 Authentication Process

```
Press Button
      │
      ▼
Enter User ID
      │
      ▼
Enter PIN
      │
      ▼
Send Data to Python
      │
      ▼
Check SQLite Database
      │
      ▼
Authentication?
   ┌────┴────┐
   │         │
 Granted   Denied
   │         │
 Servo     Alarm
```

---

## 📂 Project Structure

```
Biotech-Lab-Access-Control-System-Proteus
│
├── Arduino/
│   └── Arduino.ino
│
├── Python/
│   ├── main_server.py
│   ├── database_setup.py
│   ├── dashboard.py
│   └── biotech_lab.db
│
├── Proteus/
│   └── Project.pdsprj
│
├── Images/
│
├── Report/
│
└── README.md
```

---

# ⚙️ Hardware Components

| Component | Purpose |
|-----------|----------|
| Arduino Uno | Main controller |
| LCD 16x2 | User interface |
| Keypad | PIN entry |
| Push Button | RFID simulation |
| Servo Motor | Gate control |
| Red LED | Access denied |
| Green LED | Access granted |
| Buzzer | Audio notification |
| COMPIM | Virtual Serial communication |

---

# 🚀 How It Works

1. Press the push button to start authentication.
2. Enter the User ID.
3. Enter the 4-digit PIN.
4. Arduino sends the data to the Python server.
5. The server validates the credentials using SQLite.
6. The result is returned to Arduino.
7. Access is granted or denied.
8. The event is logged in the database and displayed on the dashboard.

---

# 📊 Dashboard

The dashboard provides:

- User management
- Access history
- Authentication logs
- User status
- Database monitoring

---

# 💡 Why This Version Exists

This project is the **Proteus simulation version** of the Biotech Lab Access Control System.

During the early stages of development, global internet access limitations prevented the use of the ESP32 Wi-Fi simulation environment. Therefore, the entire authentication logic was first implemented using **Arduino Uno**, **Proteus**, and **Virtual Serial Communication**.

Afterwards, the same architecture was extended into a complete IoT implementation using **ESP32**, **RFID**, and **Wi-Fi**.

Both versions share the same authentication logic while demonstrating different implementation approaches.

---

# 🔄 Related Project

The full IoT implementation is available here:

➡️ **Biotech-Lab-Access-Control-System**

(ESP32 • RFID • Wi-Fi • Flask • SQLite • Dashboard)

---

# 👩‍💻 Author

**Khatereh Salehi Tabar**

Computer Engineering Student

Embedded Systems Course Project

---

# 📄 License

This project is developed for educational purposes.
