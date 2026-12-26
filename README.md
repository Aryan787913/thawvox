# Fainterly

Hear your call the way a parent or grandparent with hearing loss hears it, then say
it so they catch it.

Calls home get shorter when every sentence ends in "what?". Repeating it louder rarely
helps, because age-related hearing loss takes away the high, soft sounds that make words
clear. Fainterly shows which details of your message would be lost and finds wording
that gets more of them through.

Built for the Sarvam Year-End Hackathon, December 2026. Track: Call Family More.

## How it works

1. **Saaras v4** writes down your spoken message, or you type it.
2. **Sarvam-105B** picks out the details they must catch, such as day, time and place.
3. **Bulbul v3** speaks the message.
4. Python passes it through a phone line and three levels of simulated hearing loss.
5. **Saaras v4** listens to each version, and **Sarvam-105B** marks what survived.
6. **Sarvam-105B** rewords the message, and it takes the same test at a slower pace. The
   new wording is kept only if every fact is unchanged and more details get through.

Works in Hinglish, Hindi, Marathi and English.

## Run it

On Windows, copy `.env.example` to `.env`, put your Sarvam API key in it, and
double-click `START.bat`. Otherwise:

    pip install -r requirements.txt
    cp .env.example .env
    streamlit run app.py

Never commit `.env`. Run the tests with `python -m pytest`; they use fake Sarvam replies
and need no key.

## Limits

- This is not a hearing test or a medical device. The hearing-loss curves are
  illustrative, and real hearing differs from person to person.
- The listener is speech recognition, not a person, so the score is a guide.
- The new wording is also spoken more slowly, so part of any gain can come from pace.
- One check uses 6 to 20 Sarvam API calls, plus one if you record your message.

## Why rewording

Advice for families and doctors is to speak slowly, not shout, and rephrase instead of
repeating: [MedlinePlus](https://medlineplus.gov/ency/patientinstructions/000361.htm),
[Practical tips, J Palliat Med 2015](https://pmc.ncbi.nlm.nih.gov/articles/PMC4518876/table/T1).
