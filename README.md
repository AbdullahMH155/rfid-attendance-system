# RFID attendance system

Students tap a card, and their name, ID and arrival time are saved in a Word file.

![The reader waiting for a card](docs/prototype.jpg)

Team project at King Abdulaziz University.

## How it works

1. The RC522 reader reads the card, and the Arduino sends its number to the computer over USB.
2. `attendance_to_word.py` finds the student in `students.csv` and adds a row to that day's Word file.
3. The LCD shows the result and the buzzer beeps.

| On the LCD | Sound | Meaning |
|---|---|---|
| Welcome + name | One short beep | Saved |
| Already marked + name | Two short beeps | This student is already in today's file |
| Unknown card + card number | One long beep | The card is not in `students.csv` |
| No answer from the computer | Three short beeps | The Python program is not running |

Each day gets its own file:

![The Word file](docs/word-file.png)

## Parts and wiring

| Part | Arduino UNO |
|---|---|
| RC522 card reader | SDA to 10, SCK to 13, MOSI to 11, MISO to 12, RST to 9, GND to GND, **3.3V to 3.3V** (5V can damage it) |
| 16x2 LCD with I2C board | SDA to A4, SCL to A5, VCC to 5V, GND to GND |
| Buzzer | + to 8, − to GND |

![The parts in their box](docs/in-the-box.jpg)

## Run it

1. In the Arduino IDE, install the libraries **MFRC522** and **LiquidCrystal I2C** from the Library Manager.
2. Open `attendance/attendance.ino`, choose Arduino UNO and its port, and upload.
3. Close the Serial Monitor. Only one program can use the port at a time.
4. With Python 3.9 or newer, run:

   ```bash
   pip install -r requirements.txt
   python attendance_to_word.py
   ```

5. The first run makes a file called `students.csv`. Put your students in it. To find a card's number, scan it: the program prints it. New students work right away, without a restart.

If the LCD stays blank, change `LCD_ADDRESS` in the sketch from `0x27` to `0x3F`. If the program can't find the Arduino, add its port, for example `--port COM3`.

You can open the Word file during class. While it is open, new scans wait, and they are saved as soon as you close it.

## About this version

The first sketch was lost, so the code was written again in December 2026 for the same hardware. It was tested in a simulator with a virtual card reader and LCD, but not on the real board yet.
