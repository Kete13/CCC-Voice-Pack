"""Free test run of Kokoro (open source, Apache 2.0) for the AI personality voices.

Reads kokoro-request.json, has each voice say the text, and writes to kokoro/<request_id>/:
  <voice>_clean.ogg, <voice>_<filter>.ogg and <voice>_<filter>_radio.ogg for every filter in manifest/kokoro.json.
Runs in GitHub Actions (.github/workflows/kokoro.yml); needs kokoro, soundfile, espeak-ng and ffmpeg.
"""
import json, os, subprocess, sys
import soundfile as sf
from kokoro import KPipeline
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import apply_radio


def ogg(src, dest, af=None):
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-i", src]
    if af:
        cmd += ["-af", af]
    subprocess.run(cmd + ["-ac", "1", "-ar", "44100", "-c:a", "libvorbis", "-q:a", "5", dest], check=True)


def main():
    req = json.load(open(os.path.join(ROOT, "kokoro-request.json")))
    filters = json.load(open(os.path.join(ROOT, "manifest/kokoro.json")))["filters"]
    radio = json.load(open(os.path.join(ROOT, "manifest/settings.json")))["post_process"]
    out = os.path.join(ROOT, "kokoro", req["request_id"])
    os.makedirs(out, exist_ok=True)
    log = [f"# Kokoro test {req['request_id']}", "", f"Text: {req['text']}", ""]
    pipelines = {}
    for voice in req["voices"]:
        lang = voice[0]  # a = American English, b = British English
        pipe = pipelines.setdefault(lang, KPipeline(lang_code=lang))
        audio = np.concatenate([np.asarray(a) for _, _, a in pipe(req["text"], voice=voice)])
        wav = os.path.join(out, f"{voice}.wav")
        sf.write(wav, audio, 24000)
        ogg(wav, os.path.join(out, f"{voice}_clean.ogg"))
        for name, af in filters.items():
            dest = os.path.join(out, f"{voice}_{name}.ogg")
            ogg(wav, dest, af)
            apply_radio.process(dest, os.path.join(out, f"{voice}_{name}_radio.ogg"), radio)
        os.remove(wav)
        log.append(f"- {voice}: {len(audio) / 24000:.2f} s, clean + {', '.join(filters)} (+ radio)")
    open(os.path.join(out, "log.md"), "w").write("\n".join(log) + "\n")
    print("\n".join(log))


if __name__ == "__main__":
    main()
