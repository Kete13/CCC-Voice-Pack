"""Build the CCC voice line script (CSV) from lines.json (extracted from CaptainChatter.LINES).

Each row: one chatter line, with the voice that speaks it, a suggested ElevenLabs v4 audio tag,
a speed, and a review status. The exact line text is kept separately from the spoken text, so the
voice pack can match audio to lines by their text.
"""
import csv, json, re, sys

EVENTS = ["deploy", "kill", "bigkill", "hurt", "low", "overload", "allylost", "victory", "death"]
EVENT_LABEL = {"deploy": "Deploy", "kill": "Kill", "bigkill": "Big kill", "hurt": "Hurt",
               "low": "Low hull", "overload": "Overload", "allylost": "Ally lost", "victory": "Victory", "death": "Death"}

# Register -> audio tag per event (empty = no tag). Order follows EVENTS.
R = {
 "calm":       ["calmly", "", "satisfied", "steadily", "strained", "urgently", "quietly", "relieved"],
 "warm":       ["warmly", "softly", "relieved", "concerned", "urgently", "worried", "sadly", "warmly"],
 "dry":        ["dryly", "dryly", "amused", "dryly", "strained", "irritated", "quietly", "dryly"],
 "fierce":     ["confidently", "laughs", "triumphant", "angrily", "defiant", "frustrated", "angrily", "triumphant"],
 "formal":     ["formally", "coolly", "satisfied", "indignant", "gravely", "annoyed", "solemnly", "proudly"],
 "anxious":    ["nervously", "relieved", "excited", "panicked", "panicked", "nervously", "shaken", "relieved"],
 "cold":       ["coldly", "coldly", "satisfied", "coldly", "tense", "irritated", "flatly", "coldly"],
 "sly":        ["amused", "whispers", "amused", "tense", "tense", "annoyed", "quietly", "whispers"],
 "flat":       ["evenly", "flatly", "satisfied", "evenly", "tense", "quickly", "quietly", "evenly"],
 "excited":    ["excited", "laughs", "excited", "startled", "urgently", "frustrated", "shocked", "excited"],
 "weary":      ["tired", "quietly", "sighs", "wearily", "strained", "sighs", "sadly", "tired"],
 "fervent":    ["fervently", "fervently", "triumphant", "defiant", "fervently", "frustrated", "solemnly", "fervently"],
 "showman":    ["grandly", "laughs", "grandly", "indignant", "dramatically", "annoyed", "solemnly", "grandly"],
 "cocky":      ["confidently", "laughs", "laughs", "annoyed", "defiant", "frustrated", "angrily", "smug"],
 "intense":    ["focused", "coldly", "satisfied", "tense", "defiant", "frustrated", "angrily", "satisfied"],
 "charming":   ["cheerfully", "chuckles", "laughs", "annoyed", "nervously", "sighs", "sadly", "cheerfully"],
 "jokey":      ["playfully", "laughs", "laughs", "sarcastically", "laughs nervously", "sighs", "quietly", "laughs"],
 "gallows":    ["playfully", "laughs", "laughs", "sarcastically", "laughs nervously", "sighs", "shaken", "relieved"],
 "blunt":      ["bluntly", "flatly", "satisfied", "annoyed", "defiant", "frustrated", "angrily", "bluntly"],
 "fretful":    ["briskly", "relieved", "pleased", "worried", "worried", "flustered", "sadly", "relieved"],
 "reflective": ["thoughtfully", "softly", "thoughtfully", "calmly", "strained", "calmly", "sadly", "thoughtfully"],
 "imperious":  ["commanding", "triumphant", "laughs", "furious", "defiant", "impatiently", "angrily", "triumphant"],
 "pompous":    ["formally", "satisfied", "smugly", "indignantly", "nervously", "indignantly", "solemnly", "smugly"],
 "command":    ["firmly", "flatly", "firmly", "urgently", "urgently", "tense", "quietly", "quietly"],
 "hesitant":   ["hesitantly", "quietly", "relieved", "nervously", "strained", "sighs", "sadly", "quietly"],
}
# Death lines reuse each register's low-hull tag.
for _tags in R.values():
    _tags.append(_tags[4])

# index: (voice, register, speed). Voice IDs: F1-F5 and M1-M5 designed, L1-L5 Library.
CAST = {
 0: ("F1 Old Guard", "warm", 0.95),   1: ("F5 Quicksilver", "sly", 0.9),
 2: ("M1 Grafter", "dry", 1.0),       3: ("F3 Carer", "warm", 1.0),
 4: ("M3 Steady Hand", "warm", 1.0),  5: ("M2 Patrician", "formal", 0.9),
 6: ("F5 Quicksilver", "cocky", 1.1), 7: ("F4 Firebrand", "intense", 1.05),
 8: ("M3 Steady Hand", "cold", 0.95), 9: ("M3 Steady Hand", "calm", 0.9),
 10: ("F3 Carer", "warm", 0.95),      11: ("M5 Rogue", "charming", 1.0),
 12: ("M2 Patrician", "formal", 0.95), 13: ("M4 Boffin", "flat", 1.05),
 14: ("F4 Firebrand", "showman", 0.95), 15: ("F3 Carer", "intense", 1.0),
 16: ("M2 Patrician", "formal", 0.95), 17: ("F3 Carer", "warm", 0.9),
 18: ("F4 Firebrand", "jokey", 1.05), 19: ("M4 Boffin", "excited", 1.1),
 20: ("F2 Command", "flat", 1.0),     21: ("F5 Quicksilver", "anxious", 1.15),
 22: ("M4 Boffin", "flat", 1.15),     23: ("M1 Grafter", "dry", 1.0),
 24: ("M4 Boffin", "hesitant", 0.9),  25: ("F4 Firebrand", "fierce", 1.05),
 26: ("M1 Grafter", "dry", 1.0),      27: ("F2 Command", "flat", 1.05),
 28: ("F3 Carer", "fervent", 0.95),   29: ("M2 Patrician", "cold", 0.95),
 30: ("F5 Quicksilver", "flat", 1.1), 31: ("M5 Rogue", "cold", 1.0),
 32: ("L3 Library (Harker)", "formal", 0.85), 33: ("F2 Command", "blunt", 1.05),
 34: ("M3 Steady Hand", "calm", 0.95), 35: ("F1 Old Guard", "dry", 1.0),
 36: ("M1 Grafter", "flat", 1.0),     37: ("L2 Library (Jett)", "excited", 1.15),
 38: ("F1 Old Guard", "fretful", 1.05), 39: ("F3 Carer", "reflective", 0.9),
 40: ("L4 Library (ECHO-7)", "flat", 0.95), 41: ("M3 Steady Hand", "calm", 0.9),
 42: ("F4 Firebrand", "sly", 1.0),    43: ("M3 Steady Hand", "calm", 0.9),
 44: ("F5 Quicksilver", "gallows", 1.05), 45: ("F2 Command", "calm", 0.95),
 46: ("F1 Old Guard", "calm", 0.9),   47: ("F4 Firebrand", "imperious", 1.05),
 48: ("M2 Patrician", "pompous", 0.95), 50: ("F4 Firebrand", "cocky", 1.05),
 51: ("M1 Grafter", "dry", 1.0),      52: ("F2 Command", "command", 1.0),
 53: ("F1 Old Guard", "weary", 0.9),  54: ("M3 Steady Hand", "calm", 0.9),
 55: ("F5 Quicksilver", "flat", 1.1), 56: ("F3 Carer", "warm", 1.0),
 57: ("M5 Rogue", "fretful", 1.1),    58: ("F2 Command", "flat", 1.05),
 59: ("F1 Old Guard", "warm", 1.0),   60: ("F2 Command", "formal", 0.95),
 61: ("L5 Library (Montoya)", "showman", 1.0), 62: ("F1 Old Guard", "dry", 0.9),
}

# The Ninth Throne (49) is a duet: each line is spoken by Valeria (V) or Aurelian (A).
THRONE = {"deploy": "AVAV", "kill": "AVAVA", "bigkill": "VAV", "hurt": "AVA",
          "low": "VAV", "overload": "AVA", "allylost": "AVV", "victory": "AVA"}
THRONE_CAST = {"V": CAST[47], "A": CAST[48]}

# Hand-tuned lines: key -> (spoken text, note).
OVERRIDES = {
 "01.deploy.1": ("[amused] I have them in my sights... [whispers] This won't be quick. But it will be lethal.",
                 "Your wording from chat; differs slightly from the CCC text, so update one to match"),
}

def slug(name):
    name = re.sub(r"'[^']*'", "", name)  # drop nicknames such as 'The Red Viper'
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")

def main(src, out):
    d = json.load(open(src, encoding="utf-8"))
    rows = []
    for (idx, name), events in zip(d["names"], d["lines"]):
        for e, variants in enumerate(events):
            ev = EVENTS[e]
            for v, text in enumerate(variants):
                if idx == 49:
                    who = THRONE[ev][v]
                    voice, reg, speed = THRONE_CAST[who]
                    voice += " (Valeria)" if who == "V" else " (Aurelian)"
                else:
                    voice, reg, speed = CAST[idx]
                tag = R[reg][e]
                spoken = f"[{tag}] {text}" if tag else text
                note = ""
                key = f"{idx:02d}.{ev}.{v}"
                if key in OVERRIDES:
                    spoken, note = OVERRIDES[key]
                rows.append({
                    "Captain": name.replace(" 'The Red Viper'", "").replace(" 'The Black Baron'", ""),
                    "Event": EVENT_LABEL[ev],
                    "Line (exact, from CCC)": text,
                    "Spoken text (with tags)": spoken,
                    "Status": "To review",
                    "Notes": note,
                    "Voice": voice,
                    "Speed": f"{speed:.2f}",
                    "Line ID": f"{idx:02d}_{slug(name)}.{ev}.{v}",
                })
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    print(len(rows), "rows")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
