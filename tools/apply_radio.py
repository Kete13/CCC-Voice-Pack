"""Make the in-game audio from the clean masters.

masters/<captain>/<event>_<variant>.ogg  ->  sounds/ccc_voices/<captain>/<event>_<variant>.ogg

The effect (settings.json "post_process") is applied with ffmpeg; death lines also get its "death_tail". The masters are never changed,
so the effect can be changed and everything re-processed for free.

Run: python3 tools/apply_radio.py            (all masters)
     python3 tools/apply_radio.py 14_seraphine_marr 06_nyx_serrano   (some captains)
"""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True, check=True).stdout.strip()
    return float(out)


_VOICES = None


def line_voice(folder, stem):
    """The first word of a line's voice in manifest/lines.csv (such as F4), for a captain with lines in two voices."""
    global _VOICES
    if _VOICES is None:
        import csv
        _VOICES = {}
        with open(os.path.join(ROOT, "manifest", "lines.csv"), encoding="utf-8") as f:
            for r in csv.DictReader(f):
                cap, event, variant = r["Line ID"].split(".")
                _VOICES[(cap, f"{event}_{variant}")] = r["Voice"].split(" ")[0]
    return _VOICES.get((folder, stem))


def process(src, dest, pp):
    """A captain listed in "captain_pitch" is shifted in pitch, not speed. Death lines (death_<n>.ogg) also get the "death_tail": the last moment of speech is cut off and the
    signal dies in a burst of static, so the line ends mid-word however the voice delivered it."""
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    pre = "aformat=sample_fmts=fltp"
    folder = os.path.basename(os.path.dirname(dest))
    pitch = (pp.get("captain_pitch") or {}).get(folder)
    if isinstance(pitch, dict):
        pitch = pitch.get(line_voice(folder, os.path.basename(dest)[:-4]))
    if isinstance(pitch, (int, float)) and pitch != 1:
        # Pitch only: the rate change raises or lowers pitch and speed, atempo puts the speed back.
        pre += f",aresample=44100,asetrate={44100 * pitch:.0f},aresample=44100,atempo={1 / pitch:.5f}"
    graph = (f"[0]{pre},{pp['voice_filter']}[v];{pp['noise']}[n];"
             f"[v][n]amix=inputs=2:duration=first:normalize=0,{pp['loudness']}[out]")
    tail = pp.get("death_tail")
    if tail and os.path.basename(dest).startswith("death_"):
        end = max(0.3, duration(src) - tail["trim_end"])
        graph = (f"[0]{pre},atrim=end={end:.3f},{pp['voice_filter']}[v];{pp['noise']}[n];"
                 f"[v][n]amix=inputs=2:duration=first:normalize=0,{pp['loudness']}[speech];"
                 f"{tail['static']}[st];[speech][st]concat=n=2:v=0:a=1[out]")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-filter_complex", graph,
                    "-map", "[out]", "-ac", "1", "-ar", "44100", "-c:a", "libvorbis", "-q:a", "5", dest], check=True)


def main(only):
    pp = json.load(open(os.path.join(ROOT, "manifest/settings.json")))["post_process"]
    base = os.path.join(ROOT, "masters")
    n = 0
    for captain in sorted(d for d in os.listdir(base) if os.path.isdir(os.path.join(base, d))):
        if only and captain not in only:
            continue
        for name in sorted(os.listdir(os.path.join(base, captain))):
            if name.endswith(".ogg"):
                process(os.path.join(base, captain, name), os.path.join(ROOT, "sounds", "ccc_voices", captain, name), pp)
                n += 1
    print(f"{n} files processed with {pp['name']}")


if __name__ == "__main__":
    main(set(sys.argv[1:]))
