"""Make the in-game audio from the clean masters.

masters/<captain>/<event>_<variant>.ogg  ->  sounds/ccc_voices/<captain>/<event>_<variant>.ogg

The effect (settings.json "post_process") is applied with ffmpeg. The masters are never changed,
so the effect can be changed and everything re-processed for free.

Run: python3 tools/apply_radio.py            (all masters)
     python3 tools/apply_radio.py 14_seraphine_marr 06_nyx_serrano   (some captains)
"""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def process(src, dest, pp):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    graph = (f"[0]{pp['voice_filter']}[v];{pp['noise']}[n];"
             f"[v][n]amix=inputs=2:duration=first:normalize=0,{pp['loudness']}[out]")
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
