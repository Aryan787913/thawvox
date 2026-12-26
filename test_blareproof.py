import base64
import json

import httpx
import numpy as np
import pytest
import sarvamai
from streamlit.testing.v1 import AppTest

import engine
import sound

DETAILS = ["Room 15", "3:15"]


def voice(sec=3):
    t = np.arange(sec * sound.RATE) / sound.RATE
    return sound.write_wav(
        0.1 * np.random.default_rng(1).standard_normal(len(t)) * (np.sin(6 * t) > 0), sound.RATE)


class FakeSarvam:
    """Original wording loses details; the rewrite keeps them (unless told otherwise)."""

    def __init__(self, rewrite_text="NEW Room 15, one five. 3:15.", original_ok=False, sec=3):
        self.rewrite_text, self.original_ok, self.sec = rewrite_text, original_ok, sec
        self.spoken, self.calls = "", []

    def __call__(self, request):
        path, body = request.url.path, request.read()
        self.calls.append(path)
        if "text-to-speech" in path:
            self.spoken = json.loads(body)["text"]
            return httpx.Response(200, json={"audios": [base64.b64encode(voice(self.sec)).decode()]})
        if "speech-to-text" in path:
            good = self.original_ok or "NEW" in self.spoken
            return httpx.Response(200, json={"transcript": "Room 15 3:15" if good else "Room 50"})
        system, user = (m["content"] for m in json.loads(body)["messages"])
        data = json.loads(user)
        if "TASK: DETAILS" in system:
            out = {"details": DETAILS}
        elif "TASK: REWRITE" in system:
            assert data["lost"]
            out = {"announcement": self.rewrite_text}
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
    return engine.run(client(fake), "Room 15 at 3:15", "Hinglish", "Packed college hall")


def test_noise_hits_the_requested_level():
    x, rate = sound.read_wav(voice())
    v = sound.loudspeaker(x, rate)
    for snr in (5, -10):
        mix, _ = sound.read_wav(sound.in_the_crowd(voice(), snr))
        scale = np.dot(mix, v) / np.dot(v, v)
        got = 10 * np.log10(sound.power(scale * v) / sound.power(mix - scale * v))
        assert got == pytest.approx(snr, abs=1.5)


def test_same_noise_every_time():
    assert sound.in_the_crowd(voice(), -5) == sound.in_the_crowd(voice(), -5)


def test_better_rewrite_is_kept():
    r = go(FakeSarvam())
    assert (r["original"]["score"], r["best"]["score"], r["best"]["total"]) == (0, 6, 6)


def test_rewrite_that_changes_a_fact_is_rejected():
    r = go(FakeSarvam(rewrite_text="NEW Room 50 at 3:15"))
    assert r["best"] is r["original"] and r["tried"] == engine.MAX_REWRITES


def test_clear_announcement_is_left_alone():
    fake = FakeSarvam(original_ok=True)
    r = go(fake)
    assert r["tried"] == 0 and len(fake.calls) == 6


def test_too_long_is_refused():
    with pytest.raises(ValueError, match="too long"):
        go(FakeSarvam(sec=31))


def test_app_shows_before_and_after(monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "x")
    fake = FakeSarvam()
    monkeypatch.setattr(sarvamai, "SarvamAI", lambda **k: client(fake))
    at = AppTest.from_file("app.py", default_timeout=60).run()
    at.button[0].click().run()
    assert not at.exception and not at.error
    assert [s.value for s in at.subheader] == ["Before", "After"]
    assert [m.value for m in at.metric] == ["0 of 6", "6 of 6"]
