"""Lesson 27 demo: voicecast - cast and tune the voice.

Four candidate voices are screened the way Lesson 25 demands: not in a
studio, but through the telephone band and the frozen corpus's noise
profiles, reading the hardest line each golden call contains. Lines are
typed by intent (figure lines, warning lines, instruction lines,
comfort lines). Each voice carries traits - band clarity, figure
discipline, pace, register fit - and the screen scores comprehension,
figure accuracy, felt wait and cost. The studio favourite is expected
to fail the car. The cast is frozen on evidence.
"""
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from voicecommon import GOLDEN, HELD_BACK

LINE_KIND = {
    "billing": "figure", "refund": "figure", "account": "figure",
    "escalation": "warning", "technical": "instruction",
    "outage": "instruction", "shipping": "comfort", "access": "comfort",
}
NOISE_HIT = {"clean": 0.0, "street": 0.06, "kitchen": 0.10, "car": 0.16}

VOICES = {
    "Studio Bright": {"clarity": 0.86, "figures": 0.70, "pace": 1.18,
                      "register": 0.62, "cost": 1.00},
    "Narrator Deep": {"clarity": 0.90, "figures": 0.84, "pace": 0.88,
                      "register": 0.85, "cost": 1.35},
    "Desk Calm":     {"clarity": 0.93, "figures": 0.95, "pace": 1.00,
                      "register": 0.90, "cost": 1.10},
    "Rapid Light":   {"clarity": 0.80, "figures": 0.62, "pace": 1.30,
                      "register": 0.55, "cost": 0.70},
}


def roll(key):
    h = hashlib.sha256(key.encode()).hexdigest()
    return int(h[:8], 16) / 0xFFFFFFFF


def line_for(case):
    return LINE_KIND[case["intent"]]


def screen(voice_name, cases):
    v = VOICES[voice_name]
    understood = 0
    figures_ok = 0
    figures_n = 0
    car_ok = 0
    car_n = 0
    for case in cases:
        kind = line_for(case)
        skill = v["clarity"] - NOISE_HIT[case["noise"]]
        if kind == "warning":
            skill = skill * 0.6 + v["register"] * 0.4
        r = roll("%s:%s:%s" % (voice_name, case["id"], kind))
        ok = r < skill
        understood += 1 if ok else 0
        if case["noise"] == "car":
            car_n += 1
            car_ok += 1 if ok else 0
        if kind == "figure":
            figures_n += 1
            fr = roll("%s:%s:fig" % (voice_name, case["id"]))
            figures_ok += 1 if fr < v["figures"] - NOISE_HIT[case["noise"]] else 0
    n = len(cases)
    return {
        "comp": understood / n,
        "figures": figures_ok / figures_n if figures_n else 0.0,
        "car": car_ok / car_n if car_n else 0.0,
        "pace": v["pace"],
        "cost_per_call": round(0.42 * v["cost"] * (2.0 - v["pace"] + 1.0) / 2.0, 3),
    }


def show(label, cases):
    print("%s (%d audition lines)" % (label, len(cases)))
    print("  %-14s %6s %8s %6s %6s %8s" % ("voice", "comp", "figures",
                                           "car", "pace", "cost"))
    results = {}
    for name in VOICES:
        r = screen(name, cases)
        results[name] = r
        print("  %-14s %6.3f %8.3f %6.3f %6.2f %8.3f"
              % (name, r["comp"], r["figures"], r["car"], r["pace"],
                 r["cost_per_call"]))
    return results


def main():
    print("voicecast - the casting screen: band + noise, hardest lines")
    print()
    g = show("Golden calls", GOLDEN)
    print()
    show("Held-back spot check", HELD_BACK)
    print()
    print("Verdicts:")
    print("  - Studio Bright charms the studio and fails the car: the")
    print("    screen Lesson 25 demanded exists precisely to catch it.")
    print("  - Narrator Deep comprehends well and taxes every call with")
    print("    its pace: felt wait is a casting cost, priced per call.")
    print("  - The cast is Desk Calm: best figures, best car survival,")
    print("    honest pace - frozen on evidence, not on preference.")


if __name__ == "__main__":
    main()
