"""Saves the card scans from the Arduino in a Word file, one file per day.

    python attendance_to_word.py                 finds the Arduino by itself
    python attendance_to_word.py --port COM3     uses this port
"""
import argparse
import csv
import shutil
import sys
from datetime import date, datetime
from pathlib import Path

import serial
from docx import Document
from serial.tools import list_ports

FOLDER = Path(__file__).resolve().parent
STUDENTS = FOLDER / "students.csv"  # not on GitHub, because it holds real names
EXAMPLE = FOLDER / "students.example.csv"
COLUMNS = ("No.", "Name", "Student ID", "Time")

# USB chips used on Arduino boards: Arduino, CH340, CP210x and FTDI
ARDUINO_CHIPS = {0x2341, 0x2A03, 0x1A86, 0x10C4, 0x0403}


class DaySheet:
    """The Word file of one day: a title and a table with one row per student."""

    def __init__(self, folder, day):
        self.day = day
        self.path = folder / f"Attendance {day:%Y-%m-%d}.docx"
        self.waiting = []  # rows that are not in the file yet
        rows = self.open().tables[0].rows[1:]
        self.present = {row.cells[2].text for row in rows}

    def open(self):
        if self.path.exists():
            return Document(self.path)
        document = Document()
        document.add_heading("Attendance", level=1)
        document.add_paragraph(f"{self.day:%A, %d %B %Y}")
        table = document.add_table(rows=1, cols=len(COLUMNS), style="Table Grid")
        for cell, title in zip(table.rows[0].cells, COLUMNS):
            cell.paragraphs[0].add_run(title).bold = True
        return document

    def add(self, name, student_id):
        self.present.add(student_id)
        self.waiting.append((name, student_id, f"{datetime.now():%H:%M:%S}"))
        return self.save()

    def save(self, path=None):
        """Adds the waiting rows to the file. Returns False if Word has it open."""
        try:
            document = self.open()
            table = document.tables[0]
            for row in self.waiting:
                number = str(len(table.rows))
                for cell, text in zip(table.add_row().cells, (number, *row)):
                    cell.text = text
            document.save(path or self.path)
        except PermissionError:
            return False
        self.waiting.clear()
        return True

    def close(self):
        """Saves what is left. If the file is still open in Word, saves a copy."""
        if self.waiting and not self.save():
            copy = self.path.with_stem(self.path.stem + " (copy)")
            self.save(copy)
            print(f"The file is open in Word, so the last scans are in: {copy.name}")


def clean(card):
    return "".join(card.split()).upper()


def load_students():
    """Reads students.csv every time, so new students work without a restart."""
    try:
        data = STUDENTS.read_bytes()
    except OSError:
        print(f"{STUDENTS.name} can't be read. Close it and scan again.")
        return {}
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1256")  # how Excel saves Arabic names on Windows

    lines = text.splitlines() or [""]
    separator = ";" if ";" in lines[0] else ","  # Excel may save either
    rows = csv.DictReader(lines, delimiter=separator)
    if not {"card", "name", "student_id"} <= set(rows.fieldnames or []):
        print(f"The first line of {STUDENTS.name} must be: card,name,student_id")
        return {}

    students = {}
    for row in rows:
        card = clean(row["card"] or "")
        name = (row["name"] or "").strip()
        student_id = (row["student_id"] or "").strip()
        if card:
            students[card] = (name or student_id or card, student_id or card)
    return students


def lcd_text(name, student_id):
    """The LCD shows 16 letters and no Arabic, so an Arabic name becomes the ID."""
    letters = "".join(c for c in name if " " <= c <= "~").strip()
    return (letters or student_id)[:16]


def handle_card(card, sheet):
    """Marks the student as present and returns the reply for the Arduino."""
    student = load_students().get(clean(card))
    if student is None:
        print(f"Unknown card: {card}  (add it to {STUDENTS.name})")
        return "NEW"

    name, student_id = student
    if student_id in sheet.present:
        print(f"Already marked: {name}")
        return "AGAIN " + lcd_text(name, student_id)

    saved = sheet.add(name, student_id)
    print(f"Present: {name}")
    if not saved:
        print(f"Close {sheet.path.name} in Word. The scan is saved as soon as you do.")
    return "OK " + lcd_text(name, student_id)


def find_port():
    ports = list(list_ports.comports())
    arduinos = [p.device for p in ports if p.vid in ARDUINO_CHIPS]
    if len(arduinos) == 1:
        return arduinos[0]
    print("Ports on this computer:", ", ".join(p.device for p in ports) or "none")
    sys.exit("Connect the Arduino, or name its port: python attendance_to_word.py --port COM3")


def main():
    parser = argparse.ArgumentParser(description="Save card scans in a Word file.")
    parser.add_argument("--port", help="the Arduino's port, for example COM3")
    parser.add_argument("--folder", type=Path, default=FOLDER, help="where to save the Word files")
    options = parser.parse_args()

    if not STUDENTS.exists():
        shutil.copy(EXAMPLE, STUDENTS)
        print(f"Made {STUDENTS.name}. Replace the examples in it with your students.")

    port = options.port or find_port()
    sheet = DaySheet(options.folder, date.today())
    try:
        with serial.Serial(port, 9600, timeout=1) as arduino:
            print(f"Connected to {port}. Saving to {sheet.path.name}. Press Ctrl+C to stop.")
            while True:
                line = arduino.readline().decode("ascii", "ignore").strip()
                if sheet.day != date.today():
                    sheet.close()
                    sheet = DaySheet(options.folder, date.today())
                if sheet.waiting and sheet.save():
                    print("The waiting scans are saved.")
                if line.startswith("CARD "):
                    reply = handle_card(line[5:], sheet)
                    arduino.write(reply.encode("ascii") + b"\n")
                elif line:
                    print("Arduino:", line)
    except KeyboardInterrupt:
        print("Stopped.")
    except serial.SerialException as error:
        print(f"Lost the Arduino on {port}: {error}")
    finally:
        sheet.close()


if __name__ == "__main__":
    main()
