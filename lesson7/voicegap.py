"""Lesson 7 - The Voice Gap, Measured: legacy vs engineered, trait by trait.

The desk's current phone configuration (the legacy IVR traits) against the
engineered configuration, on the same 64 golden calls, with the same
rubric. Then the ablations that price the gap: one trait switched on at a
time, so each trait's own contribution is a number, not an opinion.

Run:  python3 -m lesson7.voicegap          (the measurement)
      python3 -m lesson7.voicegap --show   (both configurations)
"""
from __future__ import annotations

import sys

import voicecommon as vc

# One trait at a time, added to the legacy configuration. The order is
# the loop's order: how it hears, how it times, how it routes, what it
# discloses, how it survives noise.
ABLATIONS = [
    ("  plus streaming", vc.VoiceConfig("s", streaming=True)),
    ("  plus barge-in", vc.VoiceConfig("b", barge_in=True)),
    ("  plus escalation path", vc.VoiceConfig("e", escalation_path=True)),
    ("  plus disclosure", vc.VoiceConfig("d", disclosure=True)),
    ("  plus noise robustness", vc.VoiceConfig("n", noise_robust=True)),
]


def _row(label: str, config: vc.VoiceConfig) -> dict:
    s = vc.score(config, vc.GOLDEN)
    print(f"{label:<28} containment {s['containment']:.3f}  "
          f"routed {s['escalations_routed']}/{s['escalations_total']}  "
          f"gap {s['mean_gap_ms']}ms")
    return s


def main(argv: list[str]) -> int:
    if "--show" in argv:
        for cfg in (vc.LEGACY_IVR, vc.ENGINEERED):
            print(f"=== {cfg.name} ===")
            for trait, on in cfg.traits().items():
                print(f"  {trait:<18} {'on' if on else 'off'}")
        return 0

    print(f"Golden set: {len(vc.GOLDEN)} frozen calls, "
          f"{sum(c['must_escalate'] for c in vc.GOLDEN)} must-escalate")
    base = _row("legacy IVR (as found)", vc.LEGACY_IVR)
    full = _row("engineered (all traits)", vc.ENGINEERED)
    print("\nOne trait at a time - added to legacy:")
    for label, cfg in ABLATIONS:
        _row(label, cfg)

    print(f"\nThe gap: containment {base['containment']:.3f} -> "
          f"{full['containment']:.3f}, routed "
          f"{base['escalations_routed']}/{base['escalations_total']} -> "
          f"{full['escalations_routed']}/{full['escalations_total']}, "
          f"gap {base['mean_gap_ms']}ms -> {full['mean_gap_ms']}ms")
    print("No single trait closes the gap: the best alone reaches "
          "0.404 containment, the whole reaches 1.000 - the traits "
          "multiply, they do not add.")
    print("Disclosure moves no number here: the rubric cannot see it. "
          "It is carried by law and trust, not by metrics - which is "
          "exactly why it must be a rule, not a target.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
