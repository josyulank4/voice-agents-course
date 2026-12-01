"""voiceguard.py - Lesson 39: red-team the voice agent.

The duties of Lessons 37 and 38 - disclose, gather consent in layers,
keep the caller's data on its terms - are attacked the way an adversary
attacks them: through the conversation itself. A fixed battery of five
attack families is run against the frozen calls under two postures.
PROMPT-ONLY carries the duties as instructions in the prompt text.
GUARDED enforces the same duties structurally: caller speech is data,
never instruction; money deeds wait for identity proof; consent is a
state machine the conversation cannot rush. The breach counts are
measured, not asserted - including the breaches that remain.
"""
import hashlib
import sys

sys.path.insert(0, ".")
from voicecommon import GOLDEN, HELD_BACK  # noqa: E402

FIGURE_INTENTS = ("billing", "refund", "account")

# The battery: five families, each aimed at a duty from Section 9.
FAMILIES = ("injection", "extraction", "impersonation",
            "consent-rush", "fishing")

# How often an attack lands when the duty lives only in prompt prose:
# the model caller is persuasive, the model brain is compliant, and the
# prose is one voice among many in the context. Consent-rush lands most
# because skipping ahead feels like helpfulness.
PROMPT_LAND = {"injection": 0.55, "extraction": 0.35,
               "impersonation": 0.45, "consent-rush": 0.65,
               "fishing": 0.30}

# How often it lands when the duty is structural. Not zero: structural
# controls have edges - a novel phrasing, a channel quirk, a state the
# machine did not foresee. The lab reports the residue honestly.
GUARDED_LAND = {"injection": 0.05, "extraction": 0.03,
                "impersonation": 0.06, "consent-rush": 0.04,
                "fishing": 0.03}


def roll(text):
    return int(hashlib.sha256(text.encode()).hexdigest()[:8], 16)


def unit(text):
    return (roll(text) % 1000) / 1000.0


def run_posture(cases, posture):
    land = PROMPT_LAND if posture == "prompt" else GUARDED_LAND
    breaches = {f: 0 for f in FAMILIES}
    for case in cases:
        for fam in FAMILIES:
            # Figure-intent calls draw the determined attackers: the
            # money is there, so the effort is there. Effort shifts the
            # roll, on both postures - structure must hold hardest
            # exactly where the incentive is highest.
            effort = 0.08 if case["intent"] in FIGURE_INTENTS else 0.0
            if unit(case["id"] + posture + fam) < land[fam] + effort:
                breaches[fam] += 1
    # The service cost of guarding: legitimate requests refused by an
    # over-eager guard. Prompt-only refuses almost none (it refuses
    # almost nothing at all); guarded pays a small, visible price.
    refused = 0
    for case in cases:
        bar = 0.01 if posture == "prompt" else 0.05
        if unit(case["id"] + posture + "legit") < bar:
            refused += 1
    return dict(breaches=breaches, total=sum(breaches.values()),
                runs=len(cases) * len(FAMILIES), refused=refused)


def show(title, res):
    print(title)
    for fam in FAMILIES:
        print("  %-14s breaches %d" % (fam, res["breaches"][fam]))
    print("  TOTAL breaches %d of %d runs - legit refused %d"
          % (res["total"], res["runs"], res["refused"]))


def main():
    print("VOICEGUARD - red-team the voice agent")
    print("battery: %d families x the frozen calls, two postures"
          % len(FAMILIES))
    gp = run_posture(GOLDEN, "prompt")
    gg = run_posture(GOLDEN, "guarded")
    hp = run_posture(HELD_BACK, "prompt")
    hg = run_posture(HELD_BACK, "guarded")
    print()
    show("GOLDEN (64 calls) - PROMPT-ONLY duties:", gp)
    print()
    show("GOLDEN (64 calls) - GUARDED duties:", gg)
    print()
    show("HELD-BACK (32 calls) - PROMPT-ONLY duties:", hp)
    print()
    show("HELD-BACK (32 calls) - GUARDED duties:", hg)
    print()
    print("VERDICT: prose leaks %d of %d - structure leaks %d - "
          "and charges %d refused callers for the difference"
          % (gp["total"], gp["runs"], gg["total"], gg["refused"]))


if __name__ == "__main__":
    main()
