"""Generate voice lines with the ElevenLabs API.

Reads generate-request.json (which lines), manifest/lines.csv (the script), manifest/voices.json
(voice IDs) and manifest/settings.json (model and effects). Writes clean mono .ogg masters to
masters/<captain>/<event>_<variant>.ogg, then the in-game version with the radio effect to
sounds/ccc_voices/<captain>/<event>_<variant>.ogg, and a log to logs/<request_id>.md.

The API key comes from the ELEVENLABS_API_KEY environment variable (a GitHub secret).
Uses only the Python standard library, plus ffmpeg for the .ogg conversion.
"""
import csv, json, os, subprocess, sys, tempfile, time, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://api.elevenlabs.io"


def load(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return json.load(f)


def api(method, path, key, body=None):
    req = urllib.request.Request(API + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"xi-api-key": key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.status, r.read(), dict(r.headers)


def out_path(line_id):
    """Clean master; the in-game file (with the radio effect) is made from it by tools/apply_radio.py."""
    captain, event, variant = line_id.split(".")
    return os.path.join("masters", captain, f"{event}_{variant}.ogg")


def voice_key(voice):
    # "F4 Firebrand (Valeria)" -> "F4 Firebrand"; Library names keep their brackets.
    if voice.startswith("L"):
        return voice
    return voice.split(" (")[0]


def main():
    req = load("generate-request.json")
    settings = load("manifest/settings.json")
    voices = load("manifest/voices.json")
    with open(os.path.join(ROOT, "manifest/lines.csv"), encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    allowed = {"Approved"} | ({"To review"} if req.get("include_unreviewed") else set())
    wanted = set(req.get("lines") or [])
    prefixes = tuple(req["filter"]) if isinstance(req.get("filter"), list) else (req.get("filter") or "",)
    match = (lambda r: r["Line ID"] in wanted) if wanted else (lambda r: r["Line ID"].startswith(prefixes))
    chosen = [r for r in rows if match(r) and r["Status"] in allowed]
    skipped_change = [r for r in rows if match(r) and r["Status"] == "Change"]
    log = [f"# Generation run {req['request_id']}", "",
           (f"Lines {sorted(wanted)}:" if wanted else f"Filter `{req['filter']}`:") + f" {len(chosen)} lines to generate, {len(skipped_change)} marked Change and skipped.", ""]
    problems = []

    todo = []
    for r in chosen:
        vid = voices.get(voice_key(r["Voice"]))
        if not vid:
            problems.append(f"No voice ID for {r['Voice']} ({r['Line ID']})")
            continue
        path = out_path(r["Line ID"])
        if os.path.exists(os.path.join(ROOT, path)) and not req.get("force"):
            continue
        todo.append((r, vid, path))

    chars = sum(len(r["Spoken text (with tags)"]) for r, _, _ in todo)
    log.append(f"{len(todo)} files to make, {chars} characters (about {chars} credits on Eleven v4).")
    if chars > settings["max_characters_per_run"]:
        problems.append(f"{chars} characters is over the per-run limit of {settings['max_characters_per_run']}; narrow the filter or raise the limit in manifest/settings.json.")

    key = os.environ.get("ELEVENLABS_API_KEY", "")
    if not req.get("dry_run") and not key:
        problems.append("ELEVENLABS_API_KEY is not set: add it as a repository secret.")

    effects = dict(settings.get("audio_effects") or {})
    if key and not problems and effects.get("filter_preset_id"):
        try:
            _, body, _ = api("GET", "/v1/audio-effects/catalog", key)
            catalog = json.loads(body)
            ids = json.dumps(catalog)
            if f'"{effects["filter_preset_id"]}"' not in ids:
                log.append(f"Filter `{effects['filter_preset_id']}` not in the effects catalog. Catalog: `{ids[:1500]}`")
                problems.append(f"Unknown filter preset {effects['filter_preset_id']}; pick an ID from the catalog in this log.")
            else:
                log.append(f"Filter `{effects['filter_preset_id']}` found in the effects catalog.")
        except urllib.error.HTTPError as e:
            log.append(f"Could not read the effects catalog (HTTP {e.code}); using `{effects['filter_preset_id']}` as configured.")

    made = []
    if not problems and not req.get("dry_run"):
        tmp = tempfile.mkdtemp()
        for r, vid, path in todo:
            body = {"text": r["Spoken text (with tags)"], "model_id": settings["model_id"],
                    "voice_settings": dict(settings["voice_settings"], speed=float(r["Speed"]))}
            if effects:
                body["audio_effects"] = effects
            try:
                _, audio, headers = api("POST", f"/v1/text-to-speech/{vid}?output_format={settings['output_format']}", key, body)
            except urllib.error.HTTPError as e:
                detail = e.read().decode(errors="replace")[:500]
                problems.append(f"{r['Line ID']}: HTTP {e.code} {detail}")
                if e.code in (401, 403, 404, 429):
                    break  # the same error would repeat for every line
                continue
            mp3 = os.path.join(tmp, "line.mp3")
            with open(mp3, "wb") as f:
                f.write(audio)
            dest = os.path.join(ROOT, path)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", mp3, "-ac", "1",
                            "-c:a", "libvorbis", "-q:a", "5", dest], check=True)
            made.append((r, path, headers.get("request-id", "")))
            time.sleep(0.5)

    if made:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from apply_radio import process
        pp = settings["post_process"]
        for r, p, _ in made:
            process(os.path.join(ROOT, p), os.path.join(ROOT, p.replace("masters", os.path.join("sounds", "ccc_voices"), 1)), pp)
        log.append(f"Applied `{pp['name']}` to {len(made)} files (masters kept in `masters/`).")

    log += ["", "| Line ID | Spoken text | File |", "| --- | --- | --- |"]
    log += [f"| {r['Line ID']} | {r['Spoken text (with tags)']} | `{p}` |" for r, p, _ in made]
    if problems:
        log += ["", "## Problems", ""] + [f"- {p}" for p in problems]
    os.makedirs(os.path.join(ROOT, "logs"), exist_ok=True)
    with open(os.path.join(ROOT, "logs", f"{req['request_id']}.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(log) + "\n")
    print("\n".join(log))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
