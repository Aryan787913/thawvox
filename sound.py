"""Turns a clean voice clip into what a crowd would hear from a loudspeaker."""
import io
import wave

import numpy as np

RATE = 16000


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


def power(x):
    return float(np.mean(x**2)) + 1e-12


def loudspeaker(x, rate):
    """Cheap horn speaker (300-3400 Hz) in an echoing space."""
    spectrum = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / rate)
    spectrum[(f < 300) | (f > 3400)] = 0
    y = np.fft.irfft(spectrum, len(x))
    out = y.copy()
    for delay, gain in ((0.05, 0.35), (0.11, 0.22), (0.19, 0.12)):
        d = int(delay * rate)
        if d < len(y):
            out[d:] += gain * y[:-d]
    return out


def crowd(x, rate, seed=7):
    """Babble made from many reversed, shifted copies of the voice itself.

    It has the same tone as speech but contains no real words, and the same
    seed always gives the same crowd pattern.
    """
    rng = np.random.default_rng(seed)
    babble = np.zeros(len(x))
    for _ in range(14):
        babble += rng.uniform(0.5, 1) * np.roll(x[::-1], rng.integers(len(x)))
    rumble = np.cumsum(rng.standard_normal(len(x)))
    rumble -= np.convolve(rumble, np.ones(801) / 801, mode="same")
    return babble / np.sqrt(power(babble)) + 0.25 * rumble / np.sqrt(power(rumble))


def in_the_crowd(data, snr_db):
    """Play a clean WAV through the speaker with a crowd `-snr_db` dB louder."""
    x, rate = read_wav(data)
    voice = loudspeaker(x, rate)
    noise = crowd(x, rate)
    noise *= np.sqrt(power(voice) / power(noise) / 10 ** (snr_db / 10))
    mix = voice + noise
    return write_wav(0.9 * mix / np.max(np.abs(mix)), rate)


def seconds(data):
    x, rate = read_wav(data)
    return len(x) / rate
