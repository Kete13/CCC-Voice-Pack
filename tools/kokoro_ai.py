"""Make the AI personality voice lines with Kokoro (free; runs in GitHub Actions).

Lines come from manifest/ai_lines.json, a copy of CCC's data/config/kete_ai_voices.json, so the order of each list
gives the line numbers CCC asks for. Voices and effects are "chosen" in manifest/kokoro.json: one per look.

For every look and line:
  masters/ai/<look>/<set>/<trigger>_<n>.ogg            the clean Kokoro take
  sounds/ccc_voices/ai/<look>/<set>/<trigger>_<n>.ogg  the look's effect, then the damaged-radio effect (in game)
<set> is the temperament (reckless, aggressive, steady, cautious) or quirk_<trait>. Existing files are kept unless
the request says force. With --process-only, no speech is made: the game files are rebuilt from the masters, free.

The CCC sound id is ccc_voice_ai_<look>_<set>_<trigger>_<n> (tools/build_sounds.py registers it).
"""
import json, os, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import apply_radio


def lines():
    """(set, trigger, n, text) for every AI line, in CCC's order."""
    d = json.load(open(os.path.join(ROOT, "manifest/ai_lines.json"), encoding="utf-8"))
    out = []
    for name, v in d["voices"].items():
        for trigger, texts in v["banks"].items():
            out += [(name, trigger, i, t) for i, t in enumerate(texts)]
    for trait, v in d["traits"].items():
        for trigger, texts in v["quirks"].items():
            out += [("quirk_" + trait, trigger, i, t) for i, t in enumerate(texts)]
    return out


def chosen():
    k = json.load(open(os.path.join(ROOT, "manifest/kokoro.json")))
    return {look: c for look, c in k["chosen"].items() if isinstance(c, dict)}, k["looks"]


def paths(look, s, trigger, n):
    rel = f"ai/{look}/{s}/{trigger}_{n}.ogg"
    return os.path.join(ROOT, "masters", rel), os.path.join(ROOT, "sounds", "ccc_voices", rel)


def to_ogg(src, dest, af=None):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-i", src]
    if af:
        cmd += ["-af", af]
    subprocess.run(cmd + ["-ac", "1", "-ar", "44100", "-c:a", "libvorbis", "-q:a", "5", dest], check=True)


def game_file(master, dest, effect, radio, tmp):
    """The look's effect, then damaged radio. The effect is applied at Kokoro's 24 kHz, as it was tuned."""
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", master, "-ac", "1", "-af", "aresample=24000," + effect, "-ar", "24000", tmp], check=True)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    apply_radio.process(tmp, dest, radio)


def main():
    process_only = "--process-only" in sys.argv
    req = json.load(open(os.path.join(ROOT, "kokoro-request.json")))
    force = bool(req.get("force"))
    only = set(req.get("looks") or [])
    voices, effects = chosen()
    radio = json.load(open(os.path.join(ROOT, "manifest/settings.json")))["post_process"]
    todo = lines()
    os.makedirs(os.path.join(ROOT, "logs"), exist_ok=True)
    log = [f"# AI voices {req.get('request_id', 'process-only')}", "", f"{len(todo)} lines per look.", ""]
    tmp = os.path.join(ROOT, "_tmp.wav")
    pipelines = {}
    made = processed = 0
    t0 = time.time()
    for look, c in voices.items():
        if only and look not in only:
            continue
        effect = effects[c["effect"]]
        n_look = 0
        for s, trigger, n, text in todo:
            master, dest = paths(look, s, trigger, n)
            if not process_only and (force or not os.path.exists(master)):
                import numpy as np
                import soundfile as sf
                from kokoro import KPipeline
                lang = c["voice"][0]
                pipe = pipelines.setdefault(lang, KPipeline(lang_code=lang, repo_id="hexgrad/Kokoro-82M"))
                audio = np.concatenate([np.asarray(a) for _, _, a in pipe(text, voice=c["voice"])])
                sf.write(tmp, audio, 24000)
                to_ogg(tmp, master)
                made += 1
                n_look += 1
            if os.path.exists(master) and (force or process_only or not os.path.exists(dest)):
                game_file(master, dest, effect, radio, tmp)
                processed += 1
        log.append(f"- {look}: {c['voice']} with {c['effect']}, {n_look} new takes")
        print(log[-1], f"({time.time() - t0:.0f} s)", flush=True)
    if os.path.exists(tmp):
        os.remove(tmp)
    log += ["", f"{made} takes made, {processed} game files written, {time.time() - t0:.0f} s."]
    name = req.get("request_id", "ai-process-only")
    open(os.path.join(ROOT, "logs", f"{name}.md"), "w").write("\n".join(log) + "\n")
    print("\n".join(log[-1:]))


if __name__ == "__main__":
    main()
