# Changelog

## 0.1.0 (unreleased)

- Captain voices for all 63 captains: 29 lines each (1,827 in all), with the damaged-radio effect. Most lines are still "To review" in the sheet; listen before release.

- Every captain who shares a voice has its own pitch (speed unchanged), so the 58 captains on shared voices can be told apart: women from 0.88 to 1.12, men from 0.88 to 1.10. The Ninth Throne's Valeria lines match Valeria and its Aurelian lines match Aurelian. The 5 captains with a voice of their own are unchanged.

- AI personality voices: 234 lines (four temperament sets and eight traits' quirks) in five looks (female, male, robotic, animalistic, other), made with Kokoro and the damaged-radio effect. Needs CCC with AI chatter voicing (CCC PR #258).

- Death lines: two per captain (126 in the sheet, to review), said when a captain's ship is destroyed. Their audio is cut off and ends in a static burst (`death_tail`). Needs CCC with the death chatter event.

- Repository set up: voice line script (`manifest/lines.csv`), voice IDs, generation settings and the GitHub Actions pipeline that generates lines with ElevenLabs.
- First test audio: Seraphine Marr's 27 combat chatter lines (F4 Firebrand voice). Free-plan audio, for testing only.
- Damaged-radio effect on every line (`tools/apply_radio.py`); clean takes kept in `masters/`.
- Sound registration in `data/config/sounds.json`, built from the audio files. Not yet played by CCC: the playback hook in CCC comes later.
