"""Build data/config/sounds.json from the audio files, and check them against the line script.

Each file sounds/ccc_voices/<captain>/<event>_<variant>.ogg is registered as the sound id
ccc_voice_<captain>_<event>_<variant>, so CCC can play a line by its Line ID.

Checks (exit code 1 if any fail):
- every audio file has a row in manifest/lines.csv;
- every row with audio is Approved (files for lines still under review are reported).

Also writes data/config/ccc_voice_lengths.json: each clip's length in seconds, which CCC uses to
let one voice start only when the last has a second or less left.

Run: python3 tools/build_sounds.py        (writes sounds.json and the lengths)
     python3 tools/build_sounds.py --check (only checks; for CI)
"""
import csv, json, os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ogg_seconds(path):
    """Length of an Ogg Vorbis file: the last page's granule position over the sample rate."""
    data = open(path, "rb").read()
    i = data.find(b"\x01vorbis")
    if i < 0:
        raise ValueError("not Ogg Vorbis: " + path)
    rate = struct.unpack_from("<I", data, i + 12)[0]
    j = data.rfind(b"OggS")
    granule = struct.unpack_from("<q", data, j + 6)[0]
    return granule / rate


def main():
    check_only = "--check" in sys.argv
    with open(os.path.join(ROOT, "manifest/lines.csv"), encoding="utf-8") as f:
        rows = {r["Line ID"]: r for r in csv.DictReader(f)}

    sounds, lengths, problems, notes = {}, {}, [], []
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
            lengths[f"ccc_voice_{captain}_{event}_{variant}"] = round(
                ogg_seconds(os.path.join(folder, name)), 3)

    # AI personality lines: sounds/ccc_voices/ai/<look>/<set>/<trigger>_<n>.ogg (tools/kokoro_ai.py).
    ai_ids = set()
    ai = json.load(open(os.path.join(ROOT, "manifest/ai_lines.json"), encoding="utf-8"))
    for name, v in ai["voices"].items():
        for trigger, texts in v["banks"].items():
            ai_ids |= {f"{name}/{trigger}_{i}" for i in range(len(texts))}
    for trait, v in ai["traits"].items():
        for trigger, texts in v["quirks"].items():
            ai_ids |= {f"quirk_{trait}/{trigger}_{i}" for i in range(len(texts))}
    abase = os.path.join(base, "ai")
    for look in sorted(os.listdir(abase)) if os.path.isdir(abase) else []:
        for s in sorted(os.listdir(os.path.join(abase, look))):
            folder = os.path.join(abase, look, s)
            for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
                if not name.endswith(".ogg"):
                    continue
                if f"{s}/{name[:-4]}" not in ai_ids:
                    problems.append(f"ai/{look}/{s}/{name} is not a line in manifest/ai_lines.json")
                    continue
                sid = f"ccc_voice_ai_{look}_{s}_{name[:-4]}"
                sounds[sid] = [{"file": f"sounds/ccc_voices/ai/{look}/{s}/{name}", "pitch": 1.0, "volume": 1.0}]
                lengths[sid] = round(ogg_seconds(os.path.join(folder, name)), 3)

    mbase = os.path.join(ROOT, "masters")
    for captain in sorted(os.listdir(mbase)) if os.path.isdir(mbase) else []:
        if captain == "ai" or not os.path.isdir(os.path.join(mbase, captain)):
            continue
        for name in os.listdir(os.path.join(mbase, captain)):
            if name.endswith(".ogg") and not os.path.exists(os.path.join(base, captain, name)):
                problems.append(f"masters/{captain}/{name} has no processed file: run tools/apply_radio.py")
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
        # CCC reads clip lengths from here so voices can overlap by at most a second.
        with open(os.path.join(ROOT, "data", "config", "ccc_voice_lengths.json"), "w", encoding="utf-8") as f:
            json.dump(lengths, f, indent=1, sort_keys=True)
            f.write("\n")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
