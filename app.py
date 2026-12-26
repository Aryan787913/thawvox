"""Fainterly: hear your call the way they hear it, then say it so they catch it."""
import hashlib
import os

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from sarvamai import SarvamAI

import engine
import sound

load_dotenv()

SAMPLE = ("दादी, मैं शनिवार को शाम 6:15 की train से आ रहा हूँ। "
          "Platform 5 पर मिलना और मेरी नीली file साथ लाना।")


def table(details, attempt):
    return pd.DataFrame(
        {level: ["✅ caught" if ok else "❌ lost" for ok in row]
         for level, row in zip(engine.LEVELS, attempt["rows"])},
        index=pd.Index(details, name="Detail"),
    )


def show(title, details, attempt):
    st.subheader(title)
    st.metric("Details they would catch", f"{attempt['score']} of {attempt['total']}")
    st.write(attempt["text"])
    st.caption("What they hear with moderate hearing loss")
    st.audio(attempt["muffled"][1], format="audio/wav")
    st.table(table(details, attempt))
    with st.expander("What was understood"):
        for level, heard in zip(engine.LEVELS, attempt["heard"]):
            st.write(f"**{level}:** {heard or '(nothing)'}")


def main():
    st.set_page_config(page_title="Fainterly", page_icon="👂", layout="wide")
    st.title("Fainterly")
    st.write("Hear your call the way a parent or grandparent with hearing loss hears it. "
             "Then get clearer words, so they catch what matters without you shouting.")

    key = os.getenv("SARVAM_API_KEY", "")
    if not key or key == "paste_your_key_here":
        st.error("Add your SARVAM_API_KEY to the .env file, then restart the app.")
        st.stop()
    client = SarvamAI(api_subscription_key=key)
    s = st.session_state
    s.setdefault("message", SAMPLE)

    language = st.selectbox("Language", list(engine.LANGUAGES))
    clip = st.audio_input("Say your message (optional, under 30 seconds)")
    if clip:
        wav = clip.getvalue()
        fingerprint = hashlib.sha256(wav + language.encode()).hexdigest()
        if s.get("clip") != fingerprint:
            s.clip = fingerprint
            if sound.seconds(wav) > engine.MAX_SECONDS:
                st.warning("Please keep it under 30 seconds and record again.")
            else:
                try:
                    code, mode, _ = engine.LANGUAGES[language]
                    with st.spinner("Writing down what you said"):
                        s.message = engine.listen(client, wav, code, mode)[:300]
                except Exception as e:
                    st.error(f"Could not read the recording: {e}")
        st.caption("Your own voice, as they hear it with moderate hearing loss")
        st.audio(sound.through_their_ears(wav, "Moderate"), format="audio/wav")

    text = st.text_area("Your message", key="message", max_chars=300)
    if st.button("Check what they would hear", type="primary"):
        s.pop("result", None)
        if not text.strip():
            st.warning("Say or type a message first.")
            st.stop()
        try:
            with st.status("Starting", expanded=False) as status:
                s.result = engine.run(client, text.strip(), language,
                                      progress=lambda message: status.update(label=message))
                status.update(label="Done", state="complete")
        except Exception as e:
            st.error(f"Something went wrong: {e}")
            st.stop()

    result = s.get("result")
    if not result:
        return
    details, original, best = result["details"], result["original"], result["best"]

    if best is original:
        if original["score"] == original["total"]:
            st.success("They would catch every detail. Say it slowly and you are set.")
        else:
            st.warning("No rewording did better this time. Try a shorter message.")
        show("Your message", details, original)
    else:
        left, right = st.columns(2)
        with left:
            show("The way you said it", details, original)
        with right:
            show("Say it like this", details, best)
    st.info("On the call: speak slowly, do not shout, and ask them to say the plan back to you.")
    st.download_button("Download the clear version as a voice message", best["clean"],
                       "message.wav", "audio/wav")
    st.caption("This is a rough simulation, and the listener is speech recognition. It is not a "
               "hearing test. If someone struggles to hear, suggest a check-up.")


if __name__ == "__main__":
    main()
