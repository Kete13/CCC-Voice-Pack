# Agent instructions: CCC Voice Pack

These apply to the whole repository. Also read the shared notes in the Second-brain repo (`projects/ccc.md`, `starsector-modding.md`) and CCC's own `AGENTS.md`.

## What this is

- Optional voice acting for **Captains, Crews & Consciousness** (mod id `legendary_hero_hulls`). This mod is `ccc_voice_pack`, author **Kete**, `gameVersion` `0.98.5a-RC8`.
- It holds audio, a sound list and the pipeline that makes the audio. It has no Java; playback will come from a hook in CCC.
- `tools/BUILD.md` describes every step.

## Spending credits

- **Never start a generation run unless the maintainer has said which lines to do.** A run starts whenever `generate-request.json` changes on `main`, so only commit that file for an approved run. Editing anything else is safe.
- Before a run, say how many characters it will use (about one credit each on Eleven v4).
- Prefer a `dry_run` first after changing settings, voices or the pipeline.
- Never put the API key anywhere but the `ELEVENLABS_API_KEY` repository secret, and never ask for it in chat.

## The line script

- The master is the CCC voice lines sheet on claude.ai; `manifest/lines.csv` is a copy. Change the sheet, then re-sync (export as .xlsx, `tools/sheet_to_csv.py`). Also update the copy in CCC (`documentation/voice/CCC_voice_lines.csv`, through a PR there).
- Column C must match the line text in CCC's `CaptainChatter.java` exactly: the pack matches audio to lines by it. A reworded line needs the same change in CCC.
- Never change a Line ID: it is the audio file's name and its sound id.

## Workflow

- One change per branch, then a pull request. The maintainer merges, after listening to any new audio.
- Propose version bumps (`mod_info.json`, `CCC-Voice-Pack.version`, `CHANGELOG.md`); don't apply them silently.
- `masters/` holds the clean takes; never edit or delete them. The game files in `sounds/ccc_voices/` are made from them by `tools/apply_radio.py` (the damaged-radio effect).
- After merging audio, run `tools/build_sounds.py` and commit `data/config/sounds.json`.
- Free-plan audio is for testing only: say so in PRs, and regenerate it on a paid plan before release.
- Don't claim anything was tested in the game unless it was. Give an in-game check for changes the game will load.
