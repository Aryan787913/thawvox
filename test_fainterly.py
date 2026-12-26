import base64
import json

import httpx
import numpy as np
import pytest
import sarvamai
from streamlit.testing.v1 import AppTest

import engine
import sound

DETAILS = ["Platform 5", "6:15"]


def voice(sec=3):
    n = sec * sound.RATE
    return sound.write_wav(0.1 * np.random.default_rng(1).standard_normal(n), sound.RATE)


def surviving(data, low, high):
    """How closely one pitch range still follows the clean voice, from 0 to 1."""
    parts = []
    for clip in (voice(), data):
        x, rate = sound.read_wav(clip)
        f = np.fft.rfftfreq(len(x), 1 / rate)
        spectrum = np.fft.rfft(x)
        spectrum[(f < low) | (f >= high)] = 0
        parts.append(np.fft.irfft(spectrum, len(x)))
    return abs(np.corrcoef(*parts)[0, 1])


class FakeSarvam:
    """Original wording loses details; the rewrite keeps them (unless told otherwise)."""

    def __init__(self, rewrite_text="NEW Platform 5. 6:15.", original_ok=False, sec=3):
        self.rewrite_text, self.original_ok, self.sec = rewrite_text, original_ok, sec
        self.spoken, self.calls, self.paces = "", [], []

    def __call__(self, request):
        path, body = request.url.path, request.read()
        self.calls.append(path)
        if "text-to-speech" in path:
            data = json.loads(body)
            self.spoken = data["text"]
            self.paces.append(data["pace"])
            return httpx.Response(200, json={"audios": [base64.b64encode(voice(self.sec)).decode()]})
        if "speech-to-text" in path:
            good = self.original_ok or "NEW" in self.spoken
            return httpx.Response(200, json={"transcript": "Platform 5 6:15" if good else "Platform"})
        system, user = (m["content"] for m in json.loads(body)["messages"])
        data = json.loads(user)
        if "TASK: DETAILS" in system:
            out = {"details": DETAILS}
        elif "TASK: REWRITE" in system:
            assert data["lost"]
            out = {"message": self.rewrite_text}
        else:
            out = {"rows": [[d in t for d in data["details"]] for t in data["transcripts"]]}
        text = "```json\n" + json.dumps(out) + "\n```"
        return httpx.Response(200, json={
            "id": "1", "object": "chat.completion", "created": 1, "model": "sarvam-105b",
            "choices": [{"index": 0, "finish_reason": "stop",
                         "message": {"role": "assistant", "content": text}}]})


REAL = sarvamai.SarvamAI


def client(fake):
    return REAL(api_subscription_key="x",
                httpx_client=httpx.Client(transport=httpx.MockTransport(fake)))


def go(fake):
    return engine.run(client(fake), "Platform 5 at 6:15", "Hinglish")


def test_high_sounds_go_first_and_worse_hearing_loses_more():
    clips = [sound.through_their_ears(voice(), level) for level in engine.LEVELS]
    high = [surviving(c, 2000, 3400) for c in clips]
    low = [surviving(c, 300, 800) for c in clips]
    assert high[0] > high[1] > high[2]
    assert all(h < l for h, l in zip(high, low))


def test_same_result_every_time():
    assert sound.through_their_ears(voice(), "Mild") == sound.through_their_ears(voice(), "Mild")


def test_silence_does_not_crash():
    sound.through_their_ears(sound.write_wav(np.zeros(sound.RATE), sound.RATE), "Severe")


def test_better_rewrite_is_kept_and_spoken_slower():
    fake = FakeSarvam()
    r = go(fake)
    assert (r["original"]["score"], r["best"]["score"], r["best"]["total"]) == (0, 6, 6)
    assert fake.paces == [engine.NORMAL_PACE, engine.SLOW_PACE]


def test_rewrite_that_changes_a_fact_is_rejected():
    r = go(FakeSarvam(rewrite_text="NEW Platform 9 at 6:15"))
    assert r["best"] is r["original"] and r["tried"] == engine.MAX_REWRITES


def test_clear_message_is_left_alone():
    fake = FakeSarvam(original_ok=True)
    r = go(fake)
    assert r["tried"] == 0 and len(fake.calls) == 6


def test_too_long_is_refused():
    with pytest.raises(ValueError, match="too long"):
        go(FakeSarvam(sec=31))


def open_app(monkeypatch, fake):
    monkeypatch.setenv("SARVAM_API_KEY", "x")
    monkeypatch.setattr(sarvamai, "SarvamAI", lambda **k: client(fake))
    return AppTest.from_file("app.py", default_timeout=60)


def test_app_shows_both_versions(monkeypatch):
    at = open_app(monkeypatch, FakeSarvam()).run()
    at.button[0].click().run()
    assert not at.exception and not at.error
    assert [x.value for x in at.subheader] == ["The way you said it", "Say it like this"]
    assert [m.value for m in at.metric] == ["0 of 6", "6 of 6"]


def test_app_writes_down_a_recording(monkeypatch):
    import io

    import streamlit as st
    monkeypatch.setattr(st, "audio_input", lambda *a, **k: io.BytesIO(voice()))
    at = open_app(monkeypatch, FakeSarvam(original_ok=True)).run()
    assert not at.exception and not at.error
    assert at.text_area[0].value == "Platform 5 6:15"
