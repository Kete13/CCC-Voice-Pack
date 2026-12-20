# Changelog

## 0.1.0 (unreleased)

- Repository set up: voice line script (`manifest/lines.csv`), voice IDs, generation settings and the GitHub Actions pipeline that generates lines with ElevenLabs.
- First test audio: Seraphine Marr's 27 combat chatter lines (F4 Firebrand voice). Free-plan audio, for testing only.
- Damaged-radio effect on every line (`tools/apply_radio.py`); clean takes kept in `masters/`.
- Sound registration in `data/config/sounds.json`, built from the audio files. Not yet played by CCC: the playback hook in CCC comes later.
