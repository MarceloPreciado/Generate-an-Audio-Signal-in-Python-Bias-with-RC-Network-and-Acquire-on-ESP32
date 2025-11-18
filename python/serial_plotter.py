# serial_plotter.py
"""Dash based serial plotter for ESP32 ADC data.

- Connects to the ESP32 over a serial port (default COM3 on Windows).
- Reads two channels of ADC data (space separated integers) line by line.
- Displays a scrolling time‑domain plot for each channel.
- Computes and shows an FFT spectrum updated every 0.25 s.
"""

import threading
import queue
import time
import sys
from collections import deque

import numpy as np
import serial
import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)

from dash import Dash, dcc, html, Input, Output
import plotly.graph_objs as go

# ------------------- Configuration -------------------
PORT = "COM3"  # Change to your ESP32 serial port
BAUD = 115200  # Must match the UART console baud set in menuconfig
N = 1024  # Number of samples displayed in the scrolling window
N_CHANNELS = 2  # Number of ADC channels expected per line
FS_PRINT_HZ = 200.0  # Approximate lines per second per channel after decimation
FFT_UPDATE_EVERY = 0.25  # Seconds between FFT updates
# ----------------------------------------------------

# Buffers for each channel
buffers = [deque([0.0] * N, maxlen=N) for _ in range(N_CHANNELS)]

# Thread‑safe queue for incoming serial lines
line_queue = queue.Queue()

# Open serial port
try:
    ser = serial.Serial(PORT, BAUD, timeout=0.1)
except Exception as e:
    sys.exit(f"Failed to open serial port {PORT}: {e}")


def serial_reader():
    """Continuously read lines from the serial port and push them to a queue."""
    while True:
        try:
            raw = ser.readline().decode(errors="ignore").strip()
            if not raw:
                continue
            line_queue.put_nowait(raw)
        except Exception:
            # Ignore occasional read errors and keep looping
            continue

# Start background thread
reader_thread = threading.Thread(target=serial_reader, daemon=True)
reader_thread.start()


def process_queue():
    """Consume all pending lines from the queue and update buffers."""
    while not line_queue.empty():
        raw = line_queue.get_nowait()
        parts = raw.split()
        if len(parts) < N_CHANNELS:
            continue  # malformed line
        try:
            vals = [float(p) for p in parts[:N_CHANNELS]]
        except ValueError:
            continue
        for buf, v in zip(buffers, vals):
            buf.append(v)

def compute_fft(y, fs):
    """Return frequency bins and magnitude in dB for a signal y sampled at fs."""
    y = np.asarray(y, dtype=float)
    y = y - y.mean()
    w = np.hanning(len(y))
    yw = y * w
    spec = np.fft.rfft(yw)
    cg = w.sum() / len(w)  # coherent gain for Hann window
    mag = np.abs(spec) / (len(y) * cg)
    mag_db = 20 * np.log10(mag + 1e-12)
    f = np.fft.rfftfreq(len(y), d=1.0 / fs)
    return f, mag_db

app = Dash(__name__)
app.layout = html.Div([
    html.H3("ESP32 Serial Plotter (Time + Frequency)"),
    html.Div([
        html.Label("Select channel for spectrum:"),
        dcc.Dropdown(
            id="ch-select",
            options=[{"label": f"Channel {i}", "value": i} for i in range(N_CHANNELS)],
            value=0,
            clearable=False,
            style={"width": "200px"},
        ),
    ], style={"marginBottom": "10px"}),
    dcc.Graph(id="time-graph"),
    dcc.Graph(id="freq-graph"),
    dcc.Interval(id="timer", interval=int(1000 / 30), n_intervals=0),  # ~30 FPS
    dcc.Interval(id="fft-timer", interval=int(FFT_UPDATE_EVERY * 1000), n_intervals=0),
])

@app.callback(Output("time-graph", "figure"), Input("timer", "n_intervals"))
def update_time(_):
    process_queue()
    x = np.arange(N) / FS_PRINT_HZ
    data = []
    for i, buf in enumerate(buffers):
        y = np.array(buf, dtype=float)
        data.append(go.Scatter(x=x, y=y, mode="lines", name=f"Ch {i}"))
    fig = go.Figure(data=data)
    fig.update_layout(margin=dict(l=40, r=10, t=30, b=40))
    fig.update_xaxes(title="Time (s)")
    fig.update_yaxes(title="ADC Code")
    return fig

@app.callback(Output("freq-graph", "figure"),
              [Input("fft-timer", "n_intervals"), Input("ch-select", "value")])
def update_fft(_, ch):
    # Ensure latest data is processed
    process_queue()
    y = np.array(buffers[ch], dtype=float)
    f, mag_db = compute_fft(y, FS_PRINT_HZ)
    peak_idx = int(np.argmax(mag_db))
    peak_f = float(f[peak_idx])
    peak_db = float(mag_db[peak_idx])
    fig = go.Figure(data=[go.Scatter(x=f, y=mag_db, mode="lines", name=f"Ch {ch}")])
    fig.update_layout(
        margin=dict(l=40, r=10, t=30, b=40),
        title=f"Spectrum (Hann) peak {peak_f:.1f} Hz ({peak_db:.1f} dB)"
    )
    fig.update_xaxes(title="Frequency (Hz)", range=[0, FS_PRINT_HZ / 2])
    fig.update_yaxes(title="Magnitude (dB)", range=[-120, 0])
    return fig

if __name__ == "__main__":
    # For Windows, use 0.0.0.0 to bind to all interfaces
    app.run_server(debug=False, host="127.0.0.1", port=8050)
