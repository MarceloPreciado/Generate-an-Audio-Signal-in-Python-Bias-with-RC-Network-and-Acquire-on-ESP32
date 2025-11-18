# RC Bias Network Schematic Notes

## Overview
The goal of the RC bias network is to shift a centered‑AC audio signal (±V) to a DC‑biased level suitable for the ESP32 ADC (0 V – 3.3 V). The circuit consists of a series coupling capacitor **C**, a bias resistor network (**R1**, **R2**, **Rb**) that creates a mid‑supply reference (**Vbias ≈ 1.65 V**), and a bypass capacitor **Cb** to filter high‑frequency noise.

## Component Values (typical)
- **C** (coupling capacitor): 1 µF – 10 µF (polyester or electrolytic). Chosen value 1 µF gives a high‑pass cutoff around 1.6 Hz with the effective resistance.
- **R1** = **R2** = 100 kΩ → forms a voltage divider between 3.3 V and GND, producing **Vbias ≈ 1.65 V**.
- **Rb** ≈ 100 kΩ → provides a high‑pass path together with **C**. It can be omitted if the node is directly tied to **Vbias** through the 100 kΩ divider.
- **Cb** (bypass capacitor): 0.1 µF (ceramic) from the bias node to GND to suppress high‑frequency noise.

## Schematic (textual representation)
```
PC/USB audio out ── C (1 µF) ──+───> ESP32 ADC1_CH6 (GPIO34)
                           |
                           Rb (≈100 kΩ)
                           |
                           +--- Vbias node (≈1.65 V)
                           |
                           Cb (0.1 µF) to GND

3.3 V ── R1 (100 kΩ) ──+--- Vbias node
                         |
GND ── R2 (100 kΩ) ─────+
```

## Design Notes
- **High‑pass cutoff**: `fc = 1 / (2π·R_eq·C)` where `R_eq ≈ 100 kΩ`. With `C = 1 µF`, `fc ≈ 1.6 Hz`, well below the audio band.
- **Bias voltage**: The divider creates a stable midpoint. Ensure the audio source shares ground with the ESP32.
- **Amplitude scaling**: Keep the AC amplitude small (e.g., ≤ 0.5 Vpp) so that after biasing the signal stays within the ADC range (0 – 3.3 V). Use a potentiometer or attenuator if needed.
- **Safety**: Verify with a multimeter that the bias node sits at ~1.65 V before connecting the ESP32.

## Verification Steps
1. Measure **Vbias** with a DMM; it should be close to 1.65 V.
2. Inject a known sine wave (e.g., 440 Hz, 0.2 Vpp) and observe the ADC reading on the ESP32 serial monitor.
3. Adjust **C** or **Rb** if the low‑frequency response is insufficient.
```

---
*This document is intended for inclusion in the `hardware/` folder of the project repository.*
