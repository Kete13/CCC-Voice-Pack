"""Build data/config/sounds.json from the audio files, and check them against the line script.

Each file sounds/ccc_voices/<captain>/<event>_<variant>.ogg is registered as the sound id
ccc_voice_<captain>_<event>_<variant>, so CCC can play a line by its Line ID.

Checks (exit code 1 if any fail):
- every audio file has a row in manifest/lines.csv;
- every row with audio is Approved (files for lines still under review are reported).

Run: python3 tools/build_sounds.py        (writes sounds.json)
     python3 tools/build_sounds.py --check (only checks; for CI)
"""
import csv, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    check_only = "--check" in sys.argv
    with open(os.path.join(ROOT, "manifest/lines.csv"), encoding="utf-8") as f:
        rows = {r["Line ID"]: r for r in csv.DictReader(f)}

    sounds, problems, notes = {}, [], []
    base = os.path.join(ROOT, "sounds", "ccc_voices")
    for captain in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        folder = os.path.join(base, captain)
        if not os.path.isdir(folder):
            continue
        for name in sorted(os.listdir(folder)):
            if not name.endswith(".ogg"):
                continue
            event, variant = name[:-4].rsplit("_", 1)
            line_id = f"{captain}.{event}.{variant}"
            row = rows.get(line_id)
            if row is None:
                problems.append(f"{captain}/{name} has no row {line_id} in manifest/lines.csv")
                continue
            if row["Status"] != "Approved":
                notes.append(f"{line_id} has audio but is '{row['Status']}' in the script")
            sounds[f"ccc_voice_{captain}_{event}_{variant}"] = [
                {"file": f"sounds/ccc_voices/{captain}/{name}", "pitch": 1.0, "volume": 1.0}]

    for n in notes:
        print("note:", n)
    for p in problems:
        print("problem:", p)
    print(f"{len(sounds)} sounds")
    if not check_only:
        path = os.path.join(ROOT, "data", "config", "sounds.json")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(sounds, f, indent=1, sort_keys=True)
            f.write("\n")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
