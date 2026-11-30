"""asrbench.py - Lesson 15: benchmark recognition under noise.

Lesson 13 set the discipline (recognition is a measurement, split by
condition) and Lesson 14 named the conditions. This bench is the
measurement itself, run on the frozen exam from voicecommon.py: every
golden call is "heard" or "missed" by a deterministic stand-in
recogniser whose survival thresholds differ per noise profile, for two
configurations - PLAIN (a recogniser as it ships, no noise hardening)
and HARDENED (noise-robust front end + the desk's vocabulary pinned).

The stand-in is a model of recognition, not recognition itself: real
systems are graded by running their transcripts through this same
per-profile accounting. The engineering content is the split - a
blended score is computed only to be indicted.
"""
import hashlib
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from voicecommon import GOLDEN, HELD_BACK, NOISE_PROFILES

# Survival thresholds: the share of calls whose intent survives
# recognition, per noise profile, for each configuration.
PLAIN = {"clean": 0.97, "street": 0.78, "kitchen": 0.68, "car": 0.58}
HARDENED = {"clean": 0.99, "street": 0.92, "kitchen": 0.90, "car": 0.86}
# An escalation signal is easier to swallow than an intent: it must
# survive a threshold 8 points stricter than the intent itself.
SIGNAL_PENALTY = 0.08


def _roll(case, tag):
    digest = hashlib.sha256((case["id"] + "|" + tag).encode("utf-8")).hexdigest()
    return int(digest[:8], 16) / 0xFFFFFFFF


def heard(case, thresholds):
    """The caller's intent survives recognition under this profile."""
    return _roll(case, "intent") < thresholds[case["noise"]]


def signal_kept(case, thresholds):
    """The escalation signal survives: stricter than the intent."""
    limit = thresholds[case["noise"]] - SIGNAL_PENALTY
    return _roll(case, "signal") < limit


def bench(cases, thresholds):
    """Per-profile accounting: heard counts, rates, escalation safety."""
    rows = {}
    for profile in NOISE_PROFILES:
        group = [c for c in cases if c["noise"] == profile]
        got = sum(1 for c in group if heard(c, thresholds))
        esc = [c for c in group if c["must_escalate"]]
        kept = sum(1 for c in esc if signal_kept(c, thresholds))
        rows[profile] = {"heard": got, "total": len(group),
                         "kept": kept, "esc": len(esc)}
    return rows


def _rate(rows):
    got = sum(r["heard"] for r in rows.values())
    total = sum(r["total"] for r in rows.values())
    return got, total, got / total


def _show(label, rows):
    print("  " + label)
    for profile in NOISE_PROFILES:
        r = rows[profile]
        print("    %-8s heard %2d/%2d  %.3f   escalation signals kept %d/%d"
              % (profile, r["heard"], r["total"], r["heard"] / r["total"],
                 r["kept"], r["esc"]))
    got, total, rate = _rate(rows)
    print("    BLENDED  heard %d/%d  %.3f" % (got, total, rate))
    worst = min(NOISE_PROFILES, key=lambda p: rows[p]["heard"] / rows[p]["total"])
    print("    worst class: %s at %.3f" % (worst, rows[worst]["heard"] / rows[worst]["total"]))
    return rate, worst


def main():
    print("asrbench - recognition measured per noise profile (golden 64)")
    print()
    plain = bench(GOLDEN, PLAIN)
    plain_rate, plain_worst = _show("PLAIN - the recogniser as it ships:", plain)
    print()
    print("  The blended figure %.3f is the lullaby: it averages the car"
          % plain_rate)
    print("  caller, heard at %.3f, into invisibility."
          % (plain["car"]["heard"] / plain["car"]["total"]))
    print()
    hard = bench(GOLDEN, HARDENED)
    hard_rate, _ = _show("HARDENED - noise front end + vocabulary pinned:", hard)
    print()
    print("  The hardening, priced per profile (heard-rate gain):")
    for profile in NOISE_PROFILES:
        before = plain[profile]["heard"] / plain[profile]["total"]
        after = hard[profile]["heard"] / hard[profile]["total"]
        print("    %-8s %.3f -> %.3f  (+%.3f)" % (profile, before, after, after - before))
    print()
    hb_plain = bench(HELD_BACK, PLAIN)
    hb_hard = bench(HELD_BACK, HARDENED)
    print("  Held-back spot check (32 unseen calls): plain blended %.3f,"
          % _rate(hb_plain)[2])
    print("  hardened blended %.3f, hardened worst class %s."
          % (_rate(hb_hard)[2],
             min(NOISE_PROFILES, key=lambda p: hb_hard[p]["heard"] / hb_hard[p]["total"])))
    print()
    print("Verdicts:")
    print("  - The blended score is a lullaby; the per-profile table is")
    print("    the measurement. Report the worst class by name.")
    print("  - Hardening buys the least where hearing was already good")
    print("    and the most where callers were being failed.")
    print("  - Escalation signals are the first casualty of noise: they")
    print("    are scored separately, under a stricter threshold, always.")


if __name__ == "__main__":
    main()
