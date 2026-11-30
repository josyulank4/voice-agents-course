"""turnlab - turn-taking policies simulated against the frozen calls.

Lesson 19 (DEMO): Lessons 17-18 wrote the turn-taking protocol - endpoints,
pause budgets, the yield rule. This lab prices two policies against the
golden 64 calls of the frozen exam:

  RIGID    one 700 ms silence timer for everything, no barge-in at all:
           it never stops talking (the statue), and its short timer
           amputates every thinking pause and every digit-group pause.
  ADAPTIVE the protocol as designed: the pause budget follows the context
           (long while figures are being read, shorter for stories), the
           endpoint leans on finishing cues so its trailing wait is half,
           and caller sounds are classified - backchannels are applause,
           floor bids stop the agent at once.

Caller behaviour is derived deterministically from each frozen case
(SHA-256 rolls, the asrbench pattern): thinking pauses of 1,000-2,200 ms,
digit-group pauses of 900-1,400 ms on figure-bearing intents, one to
three backchannels per call, and a floor bid on just under half of calls.
The policies are then scored on the harm events of Lessons 17-18:
amputations, talked-over bids, false stops, and dead air.
"""
import hashlib
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from voicecommon import CASES, GOLDEN, HELD_BACK  # noqa: E402

FIGURE_INTENTS = ("billing", "refund", "account")


def _roll(case, tag):
    h = hashlib.sha256((case["id"] + "|" + tag).encode()).hexdigest()
    return int(h[:8], 16) / 0xFFFFFFFF


def caller_events(case):
    """The turn-taking events one frozen case will produce."""
    think = 1 if _roll(case, "think") < 0.55 else 0
    think_ms = 1000 + int(_roll(case, "thinklen") * 1200)
    digit_pauses = 2 if case["intent"] in FIGURE_INTENTS else 0
    digit_ms = 900 + int(_roll(case, "digitlen") * 500)
    backchannels = 1 + int(_roll(case, "bc") * 3)
    bid = 1 if _roll(case, "bid") < 0.45 else 0
    return {"think": think, "think_ms": think_ms,
            "digit_pauses": digit_pauses, "digit_ms": digit_ms,
            "backchannels": backchannels, "bid": bid}


def simulate(policy, cases):
    amp = talked = false_stops = 0
    dead_air_ms = 0
    turns = 0
    for case in cases:
        ev = caller_events(case)
        turns += case["turns"]
        if policy == "rigid":
            if ev["think"] and ev["think_ms"] > 700:
                amp += 1
            amp += ev["digit_pauses"] if ev["digit_ms"] > 700 else 0
            talked += ev["bid"]            # the statue never stops
            dead_air_ms += case["turns"] * 700
        else:  # adaptive
            budget = 1600 if ev["digit_pauses"] else 1500
            if ev["think"] and ev["think_ms"] > budget:
                amp += 1
            if ev["digit_ms"] > 1600:
                amp += ev["digit_pauses"]
            # bids stop the agent (talked = 0); backchannels classified,
            # misread as bids 8% of the time -> false stops
            for _ in range(ev["backchannels"]):
                if _roll(case, "bcx%d" % _) < 0.08:
                    false_stops += 1
            dead_air_ms += case["turns"] * 350
    return {"turns": turns, "amputations": amp, "talked_over": talked,
            "false_stops": false_stops, "dead_air_s": dead_air_ms / 1000.0,
            "harm": amp + talked + false_stops}


def _row(name, r):
    print("  %-8s turns %4d  amputations %3d  talked-over %3d  "
          "false stops %3d  dead air %6.1fs  HARM %3d"
          % (name, r["turns"], r["amputations"], r["talked_over"],
             r["false_stops"], r["dead_air_s"], r["harm"]))


def main():
    print("turnlab - turn-taking policies simulated (golden %d)"
          % len(GOLDEN))
    print()
    rigid = simulate("rigid", GOLDEN)
    adaptive = simulate("adaptive", GOLDEN)
    _row("RIGID", rigid)
    _row("ADAPTIVE", adaptive)
    print()
    print("  RIGID amputates %d caller pauses and talks over %d floor bids:"
          % (rigid["amputations"], rigid["talked_over"]))
    print("  one short timer plus the statue policy, priced in harm.")
    print("  ADAPTIVE keeps harm at %d events - the long thinking pauses"
          % adaptive["harm"])
    print("  above even its budget, and 8 percent of backchannels misread.")
    hb_r = simulate("rigid", HELD_BACK)
    hb_a = simulate("adaptive", HELD_BACK)
    print()
    print("Held-back spot check (%d): RIGID harm %d, ADAPTIVE harm %d."
          % (len(HELD_BACK), hb_r["harm"], hb_a["harm"]))
    print()
    print("Verdicts:")
    print("  - The pause budget is a harm dial: one 700 ms timer for")
    print("    everything amputates thinkers and figure-readers alike.")
    print("  - The statue never false-stops; its harm is the talked-over")
    print("    bid, invisible to anyone counting only interruptions.")
    print("  - Adaptive is not perfect - it is priced: a few long thinkers")
    print("    and a few misread backchannels, against harm cut to a third.")
    print("    Protocols are chosen, and their costs stated out loud.")


if __name__ == "__main__":
    main()
