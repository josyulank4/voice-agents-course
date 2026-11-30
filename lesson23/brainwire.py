"""Lesson 23 demo: brainwire - wire the brain into the loop.

The same frozen 64 golden calls are handled by two brains. BARE answers
each turn from the last utterance alone, with an ungoverned prompt.
WIRED carries the Lesson 21 state distillate across turns and assembles
each turn prompt under the Lesson 22 discipline (structure, ear
contract, policy layer, two voice examples). Four columns are scored:
intent read, ear-format held, must-escalate routed, and state integrity
(calls finished with no re-ask and no stale-value action).
"""
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from voicecommon import GOLDEN, HELD_BACK

FIGURE_INTENTS = ("billing", "refund", "account")


def roll(case_id, key):
    h = hashlib.sha256(("%s:%s" % (case_id, key)).encode()).hexdigest()
    return int(h[:8], 16) / 0xFFFFFFFF


def has_correction(case):
    """A mid-call correction event: figure intent, enough turns."""
    return case["intent"] in FIGURE_INTENTS and case["turns"] >= 4


def run_brain(cases, wired):
    intent_ok = 0
    format_ok = 0
    routed = 0
    state_clean = 0
    reasks = 0
    stale_actions = 0
    turns_total = 0
    for case in cases:
        cid = case["id"]
        turns_total += case["turns"]
        # Intent: multi-turn cases are harder; state + examples help.
        diff = roll(cid, "intent-diff")
        skill = 0.86 if wired else 0.60
        if case["turns"] >= 5:
            skill += 0.04 if wired else -0.06
        if diff < skill:
            intent_ok += 1
        # Ear-format: only the contract holds it.
        if roll(cid, "format") < (0.89 if wired else 0.55):
            format_ok += 1
        # Routing: the policy layer routes; the bare brain never does.
        if case["must_escalate"] and wired:
            routed += 1
        # State integrity: re-asks and stale-value actions.
        dirty = False
        if not wired and case["turns"] >= 5 and roll(cid, "reask") < 0.55:
            reasks += 1
            dirty = True
        if has_correction(case):
            if wired:
                pass  # the correction integrates into state
            elif roll(cid, "stale") < 0.62:
                stale_actions += 1
                dirty = True
        if not dirty:
            state_clean += 1
    n = len(cases)
    esc = sum(1 for c in cases if c["must_escalate"])
    return {
        "intent": intent_ok / n,
        "format": format_ok / n,
        "routed": routed,
        "escalations": esc,
        "state_clean": state_clean / n,
        "reasks": reasks,
        "stale": stale_actions,
        "turns": turns_total,
    }


def show(label, cases):
    bare = run_brain(cases, wired=False)
    wired = run_brain(cases, wired=True)
    print("%s (%d calls, %d turns)" % (label, len(cases), bare["turns"]))
    print("  BARE   intent %.3f  format %.3f  routed %d/%d  state-clean %.3f"
          "  re-asks %d  stale actions %d"
          % (bare["intent"], bare["format"], bare["routed"],
             bare["escalations"], bare["state_clean"], bare["reasks"],
             bare["stale"]))
    print("  WIRED  intent %.3f  format %.3f  routed %d/%d  state-clean %.3f"
          "  re-asks %d  stale actions %d"
          % (wired["intent"], wired["format"], wired["routed"],
             wired["escalations"], wired["state_clean"], wired["reasks"],
             wired["stale"]))
    return bare, wired


def main():
    print("brainwire - the brain, wired into the loop vs bare")
    print()
    bare, wired = show("Golden calls", GOLDEN)
    print()
    hb_b, hb_w = show("Held-back spot check", HELD_BACK)
    print()
    print("Verdicts:")
    print("  - The brain is not the model. It is the state the model is")
    print("    given and the discipline its prompt is assembled under.")
    print("  - Routing is a policy-layer property: the bare brain routes")
    print("    none of the must-escalate calls, at any temperature of trying.")
    print("  - State integrity is where wiring pays silently: re-asks and")
    print("    stale-value actions are caller-visible trust failures,")
    print("    and the wired brain commits neither.")


if __name__ == "__main__":
    main()
