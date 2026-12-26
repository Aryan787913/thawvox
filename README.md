# Blareproof

Test an announcement in a noisy crowd before you make it.

A volunteer says "Room 15" into a bad speaker and half the hall hears "Room 50".
Blareproof plays your announcement through a simulated loudspeaker and crowd, checks
which details were lost, and rewords it until more of them get through.

Built for the Sarvam Year-End Hackathon, December 2026.

## How it works

1. **Sarvam-105B** picks out the details people must catch, such as room, time and item.
2. **Bulbul v3** speaks the announcement.
3. Python adds a cheap loudspeaker, echo and crowd noise at three levels.
4. **Saaras v4** listens to each noisy version.
5. **Sarvam-105B** grades which details survived and rewords the announcement.
6. The new wording takes the same test. It is kept only if every fact is unchanged
   and more details get through.

Works in Hinglish, Hindi, Marathi and English.

## Run it

    pip install -r requirements.txt
    cp .env.example .env      # Windows: copy .env.example .env
    streamlit run app.py

Put your Sarvam API key in `.env`. Never commit that file.

Run the tests with `python -m pytest`. They use fake Sarvam replies and need no key.

## Limits

- The crowd is simulated, and the listener is speech recognition, not people.
  The score is a guide.
- One test uses 6 to 20 Sarvam API calls.
- Announcements can be up to 300 characters and 30 seconds of speech.

## Related research

[Human Speech Perception in Noise: Can Large Language Models Paraphrase to Improve
It?](https://arxiv.org/abs/2408.04029) studies the same idea with human listeners.
