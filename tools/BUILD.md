# Building the voice pack

The voice pack has no Java and no jar: it is audio files, a sound list and `mod_info.json`. "Building" means generating audio and refreshing the sound list.

## 1. Update the line script

The master is the CCC voice lines sheet on claude.ai. To refresh the copy here:

1. Export the sheet as .xlsx.
2. `python3 tools/sheet_to_csv.py <export.xlsx> manifest/lines.csv`

The same CSV is copied to CCC as `documentation/voice/CCC_voice_lines.csv`.

To rebuild the script from scratch from CCC's code (this loses review edits, so normally don't):

```sh
python3 tools/extract.py <CCC>/src/legendaryhulls/CaptainChatter.java manifest/ccc_lines.json
python3 tools/build_script.py manifest/ccc_lines.json manifest/lines.csv
```

## 2. Generate audio

1. Put each voice's ElevenLabs ID in `manifest/voices.json`.
2. Edit `generate-request.json`: a new `request_id`, a `filter` (the start of the Line IDs to make, e.g. `14_seraphine_marr`), `include_unreviewed` (normally false, so only Approved lines), `force` (true remakes files that exist) and `dry_run` (true checks the key and effects and counts characters, without spending credits).
3. Commit and push it to `main`. That starts the **Generate voice lines** workflow (`.github/workflows/generate.yml`), which needs the `ELEVENLABS_API_KEY` repository secret.
4. Each line is saved twice: the clean take in `masters/`, and the in-game version with the radio effect (`post_process` in `manifest/settings.json`) in `sounds/ccc_voices/`. The audio and a log arrive on branch `audio/<request_id>` (`-failed` if something went wrong). Listen, then merge.

Each run is capped by `max_characters_per_run` in `manifest/settings.json`, and by the credit limit on the API key.

## 3. Change the radio effect

Edit `post_process` in `manifest/settings.json`, then run `python3 tools/apply_radio.py` to rebuild every game file from the masters. No credits are used.

Captains who share a voice are told apart by `captain_pitch` in `post_process`: a pitch shift (not speed) per captain folder, such as `"47_valeria": 0.88`. Change it and re-run `python3 tools/apply_radio.py <captain folder>`.

Death lines (`death_0.ogg`, `death_1.ogg`) also get `death_tail`: the last moment of speech is trimmed (`trim_end` seconds) and the signal dies in a static burst (`static`), so the line always ends mid-word.

## 4. Refresh the sound list

After audio is merged:

```sh
python3 tools/build_sounds.py
```

This also writes `data/config/ccc_voice_lengths.json` (each clip's length in seconds, read from the Ogg file), which CCC uses so one voice can start only when the last has a second or less left. This writes `data/config/sounds.json` (sound id `ccc_voice_<captain>_<event>_<variant>` for every file) and reports files with no line in the script, or for lines not yet Approved. `--check` only checks.

## 5. Release

- Bump `version` in `mod_info.json` and `CCC-Voice-Pack.version`, and add a `CHANGELOG.md` entry.
- Regenerate any audio made on the ElevenLabs free plan on a paid plan first: free-plan audio is non-commercial and needs attribution.
- GitHub release with `CCC-Voice-Pack-<version>.zip` (the mod folder: `mod_info.json`, `CCC-Voice-Pack.version`, `data/`, `sounds/`; leave out `masters/`, `manifest/`, `tools/` and `logs/`). Version Checker can only read the `.version` file once the repo is public.

## AI personality voices (Kokoro, free)

AI core lines come from `manifest/ai_lines.json`, a copy of CCC's `data/config/kete_ai_voices.json` (copy it again when CCC's lines change). Each look has one Kokoro voice and effect, `chosen` in `manifest/kokoro.json`.

1. Set `kokoro-request.json` to `{"request_id": "<new id>", "ai_lines": true}` (add `"force": true` to remake existing takes, `"looks": [...]` for some looks only) and push it to main. The Kokoro workflow makes `masters/ai/<look>/<set>/<trigger>_<n>.ogg` (clean) and `sounds/ccc_voices/ai/...` (look effect, then damaged radio) and pushes them to `audio/kokoro-<id>`.
2. To change an effect only: edit `manifest/kokoro.json`, then run `python3 tools/kokoro_ai.py --process-only` locally (needs ffmpeg, not Kokoro).
3. Run `python3 tools/build_sounds.py`: AI sounds are `ccc_voice_ai_<look>_<set>_<trigger>_<n>`.
