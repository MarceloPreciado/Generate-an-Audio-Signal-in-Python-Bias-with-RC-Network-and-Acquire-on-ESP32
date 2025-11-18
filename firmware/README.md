# ESP32 Firmware README

## Overview
This project implements continuous ADC sampling on the ESP32 (or ESP32‑S2) and streams the raw ADC values for two channels (GPIO34 → ADC1_CH6 and GPIO35 → ADC1_CH7) over the UART console.

## Changing the UART Console Baud Rate
The UART console baud rate is configured in the ESP‑IDF `menuconfig` under:
```
Component config → ESP System Settings → UART console baud rate
```
Select the desired baud (e.g., 115200, 230400, 460800, 921600). After changing the setting:
1. Save the configuration and exit `menuconfig`.
2. Re‑build the firmware:
   ```
   idf.py build
   ```
3. Flash the new binary to the ESP32:
   ```
   idf.py -p /dev/ttyUSB0 flash
   ```
4. Update the Python serial plotter (`python/serial_plotter.py`) to use the same baud rate. Locate the line:
   ```python
   BAUD = 115200
   ```
   and replace `115200` with the value you set in `menuconfig`.

## Building & Flashing
```bash
# From the project root (triple-newton folder)
idf.py set-target esp32   # or esp32s2 depending on your board
idf.py menuconfig          # adjust settings, including UART baud
idf.py build
idf.py -p /dev/ttyUSB0 flash
idf.py -p /dev/ttyUSB0 monitor --baud <your_baud>
```

## Running the Python Plotter
```bash
python -m venv venv
source venv/Scripts/activate   # Windows PowerShell
pip install -r python/requirements.txt
python python/serial_plotter.py
```
Make sure the `PORT` variable matches the serial port of your ESP32 (e.g., `COM3` on Windows).

---
*This README is intended for the `firmware/` folder of the repository.*
