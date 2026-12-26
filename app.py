"""Blareproof: make an announcement that survives the noise."""
import os

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from sarvamai import SarvamAI

import engine

load_dotenv()

SAMPLE = ("Hackathon का registration अब Room 15 में है, Room 50 में नहीं। "
          "कृपया 3:15 से पहले अपना ID card लेकर पहुँचें।")


def table(details, attempt):
    return pd.DataFrame(
        {level: ["✅ heard" if ok else "❌ lost" for ok in row]
         for level, row in zip(engine.LEVELS, attempt["rows"])},
        index=pd.Index(details, name="Detail"),
    )


def show(title, details, attempt):
    st.subheader(title)
    st.metric("Details that got through", f"{attempt['score']} of {attempt['total']}")
    st.write(attempt["text"])
    st.caption("What the crowd hears at the loudest level")
    st.audio(attempt["noisy"][-1], format="audio/wav")
    st.table(table(details, attempt))
    with st.expander("What was understood"):
        for level, heard in zip(engine.LEVELS, attempt["heard"]):
            st.write(f"**{level}:** {heard or '(nothing)'}")


def main():
    st.set_page_config(page_title="Blareproof", page_icon="📢", layout="wide")
    st.title("Blareproof")
    st.write("Test your announcement in a noisy crowd before you make it. "
             "If details get lost, Blareproof rewords it until more of them get through.")

    key = os.getenv("SARVAM_API_KEY", "")
    if not key or key == "paste_your_key_here":
        st.error("Add your SARVAM_API_KEY to the .env file, then restart the app.")
        st.stop()

    with st.form("announcement"):
        text = st.text_area("Your announcement", SAMPLE, max_chars=300)
        a, b = st.columns(2)
        language = a.selectbox("Language", list(engine.LANGUAGES))
        place = b.selectbox("Where will you say it?", list(engine.PLACES), index=1)
        go = st.form_submit_button("Test it in the noise", type="primary")

    if go:
        st.session_state.pop("result", None)
        if not text.strip():
            st.warning("Type an announcement first.")
            st.stop()
        try:
            with st.status("Starting", expanded=False) as status:
                st.session_state.result = engine.run(
                    SarvamAI(api_subscription_key=key), text.strip(), language, place,
                    progress=lambda message: status.update(label=message),
                )
                status.update(label="Done", state="complete")
        except Exception as e:
            st.error(f"Something went wrong: {e}")
            st.stop()

    result = st.session_state.get("result")
    if not result:
        return
    details, original, best = result["details"], result["original"], result["best"]

    if best is original:
        if original["score"] == original["total"]:
            st.success("Every detail got through. Try a louder place for a harder test.")
        else:
            st.warning("No rewording did better this time. Run it again or shorten the announcement.")
        show("Your announcement", details, original)
    else:
        left, right = st.columns(2)
        with left:
            show("Before", details, original)
        with right:
            show("After", details, best)
    st.download_button("Download the clean voice to play at your event", best["clean"],
                       "announcement.wav", "audio/wav")
    st.caption("The crowd is simulated and the listener is speech recognition, "
               "so treat the score as a guide, not proof of what people will hear.")


if __name__ == "__main__":
    main()
