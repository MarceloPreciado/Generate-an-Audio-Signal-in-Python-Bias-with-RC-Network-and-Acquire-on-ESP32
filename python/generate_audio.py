# generate_audio.py
"""Audio generation utilities for the homework project.

- Generates a simple sine wave tone and saves it as a WAV file.
- Provides optional Bezier envelope and overdamped impulse waveforms.
- Uses numpy and soundfile (pysoundfile).
"""

import numpy as np
import soundfile as sf

def generate_sine_wave(filename: str, frequency: float = 440.0, duration: float = 2.0,
                      amplitude: float = 0.2, sample_rate: int = 48_000) -> None:
    """Generate a sine wave and write it to a WAV file.

    Parameters
    ----------
    filename: str
        Output WAV file name.
    frequency: float, default 440.0
        Tone frequency in Hz.
    duration: float, default 2.0
        Length of the tone in seconds.
    amplitude: float, default 0.2
        Peak amplitude (0‑1 range, will be scaled to PCM_16).
    sample_rate: int, default 48_000
        Sampling rate in Hz.
    """
    t = np.arange(int(sample_rate * duration)) / sample_rate
    x = amplitude * np.sin(2 * np.pi * frequency * t).astype(np.float32)
    sf.write(filename, x, sample_rate, subtype="PCM_16")
    print(f"Wrote {filename} @ {sample_rate} Hz")

# ---------------------------------------------------------------------------
# Optional Bezier envelope tone (Listing 5 in the assignment)
# ---------------------------------------------------------------------------

def _bezier(K1, r):
    """Bezier polynomial used for the envelope.

    Parameters
    ----------
    K1: float array
        Normalised time within the segment (0‑1).
    r: tuple of six coefficients (r1 … r6).
    """
    r1, r2, r3, r4, r5, r6 = r
    K1 = np.clip(K1, 0.0, 1.0)
    return (K1 ** 5) * (r1 - r2 * K1 + r3 * K1 ** 2 - r4 * K1 ** 3 + r5 * K1 ** 4 - r6 * K1 ** 5)


def bezier_envelope(dur: float = 5.0, sample_rate: int = 48_000,
                    KF: float = 24.0, r=(252, 1050, 1800, 1575, 700, 126),
                    shift: float = 0.0, tajuste: float = 0.5):
    """Generate a Bezier‑shaped envelope.

    Returns
    -------
    env: np.ndarray
        Normalised envelope (0‑1).
    fs: int
        Sample rate (same as input).
    """
    # Time breakpoints (scaled by shift / tajuste)
    T1b, T2b, T3b, T4b, T5b, T6b = (0.1 + shift, 0.2 + shift, 1.0 + shift + tajuste,
                                    1.7 + shift + tajuste, 2.7 + shift + tajuste, 2.8 + shift + tajuste)
    base_end = T6b
    s = dur / base_end
    T1, T2, T3, T4, T5, T6 = [t * s for t in (T1b, T2b, T3b, T4b, T5b, T6b)]
    t = np.arange(int(sample_rate * dur)) / sample_rate
    y = np.full_like(t, KF * (1 - 0.25), dtype=np.float32)
    # Segment 1 – silence
    m = (t <= T1)
    y[m] = 0.0
    # Segment 2 – rise with Bezier
    m = (t > T1) & (t <= T2)
    K1 = (t[m] - T1) / (T2 - T1)
    y[m] = KF * _bezier(K1, r)
    # Segment 3 – plateau
    m = (t > T2) & (t <= T3)
    y[m] = KF
    # Segment 4 – fall with half‑amplitude Bezier
    m = (t > T3) & (t <= T4)
    K1 = (t[m] - T3) / (T4 - T3)
    y[m] = KF - KF * 0.5 * _bezier(K1, r)
    # Segment 5 – half plateau
    m = (t > T4) & (t <= T5)
    y[m] = KF * 0.5
    # Segment 6 – rise to 0.75 with Bezier
    m = (t > T5) & (t <= T6)
    K1 = (t[m] - T5) / (T6 - T5)
    y[m] = (KF * 0.5) + KF * 0.25 * _bezier(K1, r)
    # Normalise to 0‑1 range
    y = y - y.min()
    if y.max() > 0:
        y = y / y.max()
    return y.astype(np.float32), sample_rate


def render_bezier_tone(filename: str, duration: float = 5.0, f0: float = 440.0,
                       amplitude: float = 0.9, **env_kwargs) -> None:
    """Create a tone whose amplitude follows the Bezier envelope.
    """
    env, fs = bezier_envelope(dur=duration, **env_kwargs)
    t = np.arange(int(fs * duration)) / fs
    carrier = np.sin(2 * np.pi * f0 * t).astype(np.float32)
    y = (amplitude * env * carrier).astype(np.float32)
    sf.write(filename, y, fs, subtype="PCM_16")
    print(f"Wrote {filename} (Bezier envelope)")

# ---------------------------------------------------------------------------
# Overdamped impulse (Listing 6 in the assignment)
# ---------------------------------------------------------------------------

def overdamped_impulse(filename: str, fs: int = 48_000, dur: float = 3.0,
                       wn: float = 2 * np.pi * 4, zeta: float = 1.6,
                       peak: float = 0.95) -> None:
    """Generate an overdamped impulse and write it to a WAV file.
    """
    assert zeta > 1.0, "zeta must be > 1 for overdamped"
    t = np.arange(int(fs * dur)) / fs
    d = np.sqrt(zeta ** 2 - 1.0)
    s1 = -wn * (zeta - d)
    s2 = -wn * (zeta + d)
    h = (wn / (2 * d)) * (np.exp(s1 * t) - np.exp(s2 * t))
    y = h - h.mean()
    y /= (np.max(np.abs(y)) + 1e-12)
    y = (peak * y).astype(np.float32)
    sf.write(filename, y, fs, subtype="PCM_16")
    print(f"Wrote {filename} (overdamped impulse)")

if __name__ == "__main__":
    # Simple demo when run directly
    generate_sine_wave("tone.wav")
    render_bezier_tone("bezier_5s.wav", duration=5.0, f0=440.0)
    overdamped_impulse("overdamped_impulse.wav")
