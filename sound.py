"""Turns a clean voice clip into roughly what someone with hearing loss gets on a phone."""
import io
import wave

import numpy as np

RATE = 16000
FREQS = (250, 500, 1000, 2000, 3000, 4000)
# How much quieter each pitch becomes, in dB. High pitches fade first with age.
# These are illustrative curves, not anyone's hearing test.
LOSS = {
    "Mild": (15, 15, 20, 30, 40, 45),
    "Moderate": (25, 30, 35, 50, 60, 65),
    "Severe": (40, 45, 55, 70, 80, 85),
}
FLOOR_DB = -45  # anything quieter than this, compared with the voice, is lost


def read_wav(data):
    """WAV bytes -> mono float samples and sample rate."""
    with wave.open(io.BytesIO(data)) as w:
        if w.getsampwidth() != 2:
            raise ValueError("Expected 16-bit audio.")
        rate, channels = w.getframerate(), w.getnchannels()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
    x = x[: len(x) // channels * channels].reshape(-1, channels).mean(axis=1)
    return x.astype(np.float64) / 32768, rate


def write_wav(x, rate):
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm.tobytes())
    return out.getvalue()


def rms(x):
    return float(np.sqrt(np.mean(x**2))) + 1e-9


def through_their_ears(data, level):
    """Phone line, then hearing loss, then a floor that hides the faintest sounds.

    The result is turned back up to a normal volume, because the point is what
    stays unclear even when it is loud enough.
    """
    x, rate = read_wav(data)
    f = np.fft.rfftfreq(len(x), 1 / rate)
    spectrum = np.fft.rfft(x)
    spectrum[(f < 300) | (f > 3400)] = 0
    phone_level = rms(np.fft.irfft(spectrum, len(x)))
    spectrum *= 10 ** (-np.interp(f, FREQS, LOSS[level]) / 20)
    y = np.fft.irfft(spectrum, len(x))
    floor = np.random.default_rng(7).standard_normal(len(x))
    y = y + floor * phone_level * 10 ** (FLOOR_DB / 20)
    return write_wav(0.9 * y / (np.max(np.abs(y)) + 1e-9), rate)


def seconds(data):
    x, rate = read_wav(data)
    return len(x) / rate
