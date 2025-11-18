# Triple Newton Audio & ESP32 Project

## Overview
This repository contains a complete solution for the homework assignment **"Generate an Audio Signal in Python, Bias with RC Network, and Acquire on ESP32"**. It includes:

- **Python utilities** to generate sine waves, Bezier‑enveloped tones, and overdamped impulse waveforms, and to plot the ADC data received from the ESP32.
- **Hardware documentation** for the RC bias network that shifts the AC audio signal to a DC‑biased level suitable for the ESP32 ADC.
- **ESP32 firmware** (C) that continuously samples two ADC channels (GPIO34 & GPIO35) and streams the raw values over UART.
- **Dash/Plotly serial plotter** that visualises the time‑domain signal and its frequency spectrum in real time.

## Repository Structure
```
triple-newton/
├─ hardware/
│   └─ schematic_notes.md      # RC bias circuit description and values
├─ firmware/
│   ├─ main/
│   │   ├─ main.c               # ESP32 ADC continuous sampling code
│   │   └─ CMakeLists.txt       # Component build file
│   ├─ CMakeLists.txt           # Top‑level project CMake file
│   └─ README.md                # Firmware build & UART baud‑rate instructions
├─ python/
│   ├─ generate_audio.py        # Audio generation utilities
│   ├─ requirements.txt          # Python dependencies
│   └─ serial_plotter.py        # Dash serial plotter
└─ README.md                    # Project‑level overview and usage guide
```

## Getting Started
### 1. Prerequisites
- **Python 3.9+** with `numpy`, `soundfile`, `pyserial`, `dash`, `plotly` (see `python/requirements.txt`).
- **ESP‑IDF** installed and configured (`idf.py` in your PATH). See the ESP‑IDF [Getting Started Guide](https://docs.espressif.com/projects/esp-idf/en/latest/esp32/get-started/).
- **SoX** (for playing WAV files from the command line): `sudo apt-get install -y sox` (Linux) or install via package manager on Windows.
- **Serial port driver** for your ESP32 (e.g., CP210x, CH340). Identify the COM port (e.g., `COM3`).

### 2. Generate Audio Files (Python)
```bash
# Create a virtual environment (optional but recommended)
python -m venv venv
# Activate (PowerShell)
venv\Scripts\Activate.ps1
# Install dependencies
pip install -r python/requirements.txt

# Generate the default sine tone, a Bezier‑enveloped tone and an overdamped impulse
python python/generate_audio.py
```
The script will produce:
- `tone.wav`
- `bezier_5s.wav`
- `overdamped_impulse.wav`

You can listen to them with:
```bash
play tone.wav
play bezier_5s.wav
play overdamped_impulse.wav
```

### 3. Build & Flash ESP32 Firmware
```bash
cd firmware
idf.py set-target esp32          # or esp32s2 depending on your board
idf.py menuconfig                # adjust UART baud rate if needed (Component config → ESP System Settings → UART console baud rate)
idf.py build
idf.py -p COM3 flash             # replace COM3 with your serial port
idf.py -p COM3 monitor --baud 115200   # use the same baud you set above
```
The firmware will start printing two integers per line (ADC values for channels 6 and 7).

### 4. Run the Serial Plotter (Python)
Edit `python/serial_plotter.py` if your ESP32 appears on a different COM port or uses a different baud rate.
```bash
python python/serial_plotter.py
```
Open a browser at `http://127.0.0.1:8050` to see the live time‑domain plot and the FFT spectrum.

### 5. Experimentation
- **RC Bias Network**: Follow `hardware/schematic_notes.md` to build the circuit and connect the audio source to the ESP32 ADC.
- **Parameter Tuning**: In `firmware/main/main.c` you can modify `EXAMPLE_READ_LEN`, `SAMPLE_FREQ_HZ`, and `PRINT_RATE_HZ` to explore different sampling rates and print rates.
- **UART Baud Rate**: Change the baud in `firmware/README.md` and the corresponding `BAUD` constant in `python/serial_plotter.py`.

## Deliverables
- `tone.wav` and any additional WAV files you generated.
- Schematic notes (`hardware/schematic_notes.md`).
- Serial capture screenshots or screen recordings (run the plotter and take a screenshot of the graphs).
- A short write‑up (you can add it to this README) describing the values you tried for `EXAMPLE_READ_LEN`, `SAMPLE_FREQ_HZ`, `PRINT_RATE_HZ`, and the UART baud rate you selected.

---
*All files are ready to be committed to a GitHub repository.*
