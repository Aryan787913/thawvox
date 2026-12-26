# Thawvox

A spoken mock interview for freshers who know the answer but freeze in English.
Answer in Hinglish, Hindi, Marathi or English. Get a score, one thing to fix, an
English version of your answer, and a follow-up question based on what you said.

Built for the Sarvam Year-End Hackathon, December 2026.

## How it uses Sarvam

| Step | Model |
| --- | --- |
| Turns the spoken answer into text, including mixed Hindi and English | Saaras v4 |
| Scores the answer and writes the follow-up question | Sarvam-105B |
| Speaks each question aloud | Bulbul v3 |

## Run it

    pip install -r requirements.txt
    cp .env.example .env      # Windows: copy .env.example .env
    streamlit run app.py

Put your Sarvam API key in `.env`. Never commit that file.
Each answer can be up to 30 seconds.
