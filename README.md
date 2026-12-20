# CCC Voice Pack

Optional voice acting for [Captains, Crews & Consciousness](https://github.com/Kete13/Captains-Crews-Consciousness). Work in progress: this repo currently holds the line script and the pipeline that generates the audio. The mod itself, and the CCC hook that plays the lines, come later.

## How it works

1. **The script.** `manifest/lines.csv` holds every combat chatter line from CCC's `CaptainChatter.java`, with the voice, audio tags, speed and review status for each. It's built by `tools/extract.py` and `tools/build_script.py`, and reviewed in the CCC voice lines sheet.
2. **The voices.** `manifest/voices.json` maps each voice (F1–F5, M1–M5, L1–L5) to its ElevenLabs voice ID. `manifest/settings.json` sets the model (Eleven v4), voice settings and the shared cheap-mic effect.
3. **A run.** Committing a change to `generate-request.json` starts the **Generate voice lines** workflow. It generates the matching lines with the ElevenLabs API, converts them to mono `.ogg`, and pushes the audio and a log to a branch named `audio/<request_id>` (`-failed` on errors) for review.
4. **Review.** Listen to the branch's files, mark lines Approved or Change in the sheet, then merge the branch.

Files are named `sounds/ccc_voices/<index>_<captain>/<event>_<variant>.ogg`, matching each line's Line ID.

## Setup

- Repository secret `ELEVENLABS_API_KEY`: an ElevenLabs API key restricted to Text to Speech, with a credit limit.
- Audio made on the ElevenLabs free plan is for testing only: it's non-commercial and needs attribution. Regenerate on a paid plan before release.
