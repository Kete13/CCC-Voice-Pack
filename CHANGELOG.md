# Changelog

## 0.1.0 - 23 December 2026

First release. Needs Captains, Crews & Consciousness 0.84.0 or later, which plays the recordings. Without this mod CCC chatter stays text only.

- Captain voices for all 63 captains: 29 lines each (1,827 clips), recorded with ElevenLabs and given the damaged-radio effect. Voices play for captains on your side only.
- Every captain who shares a voice has its own pitch (speed unchanged), so the 58 captains on shared voices can be told apart: women from 0.88 to 1.12, men from 0.88 to 1.10. The Ninth Throne's Valeria lines match Valeria and its Aurelian lines match Aurelian. The 5 captains with a voice of their own are unchanged.
- Death lines: two per captain, said when a captain's ship is destroyed. The audio is cut off and ends in a static burst.
- AI personality voices: 254 lines (four temperament sets with last words for each, plus eight traits' quirks) in five looks (female, male, robotic, animalistic, other), made with Kokoro and the damaged-radio effect.
- Sound registration in `data/config/sounds.json` and clip lengths in `data/config/ccc_voice_lengths.json`, built from the audio files.
