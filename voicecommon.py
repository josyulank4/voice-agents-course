"""voicecommon.py — the frozen foundation for Course 14, Voice & Conversational
Agents in Production.

One support desk (Helios, the desk from Courses 12 and 13) takes its first
phone calls. This module freezes the exam every lesson is graded against:
96 call cases, 8 intents x 12, each with a noise profile and a channel, and
the rule for which calls a voice agent must hand to a human. Speech,
telephony and model behaviour elsewhere in the course are deterministic
stand-ins built on this set; the engineering discipline is the content.
"""
import hashlib
import json

INTENTS = ["billing", "outage", "access", "refund",
           "shipping", "technical", "account", "escalation"]

NOISE_PROFILES = ["clean", "street", "kitchen", "car"]
CHANNELS = ["pstn", "web", "app"]


def _must_escalate(intent, i):
    """A call must reach a human when the caller asks for escalation, or on
    every second billing/refund call (money plus emotion is the desk's rule)."""
    return intent == "escalation" or (intent in ("billing", "refund") and i % 2 == 1)


def _build_cases():
    cases = []
    n = 0
    for k, intent in enumerate(INTENTS):
        for i in range(12):
            n += 1
            cases.append({
                "id": "call-%03d" % n,
                "intent": intent,
                "noise": NOISE_PROFILES[(n + k) % 4],
                "channel": CHANNELS[n % 3],
                "must_escalate": _must_escalate(intent, i),
                "turns": 3 + (n % 5),
            })
    return cases


CASES = _build_cases()
GOLDEN = CASES[:64]
HELD_BACK = CASES[64:]


def fingerprint():
    payload = json.dumps(CASES, sort_keys=True).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


class VoiceConfig:
    """The traits of one voice-agent configuration, judged by the rubric."""

    def __init__(self, name, streaming=False, barge_in=False,
                 escalation_path=False, disclosure=False, noise_robust=False):
        self.name = name
        self.streaming = streaming
        self.barge_in = barge_in
        self.escalation_path = escalation_path
        self.disclosure = disclosure
        self.noise_robust = noise_robust

    def traits(self):
        return {
            "streaming": self.streaming,
            "barge_in": self.barge_in,
            "escalation_path": self.escalation_path,
            "disclosure": self.disclosure,
            "noise_robust": self.noise_robust,
        }


def score(config, cases):
    """Deterministic rubric. Returns containment (share of non-escalation
    cases resolved without a human), escalations routed of total, and the
    mean response gap in milliseconds."""
    resolvable = [c for c in cases if not c["must_escalate"]]
    resolved = 0
    for c in resolvable:
        understood = config.noise_robust or c["noise"] == "clean"
        if understood and config.streaming:
            resolved += 1
        elif understood and c["turns"] <= 4:
            resolved += 1
    routed = 0
    total_esc = 0
    for c in cases:
        if c["must_escalate"]:
            total_esc += 1
            if config.escalation_path:
                routed += 1
    gap = 2400
    if config.streaming:
        gap -= 1200
    if config.barge_in:
        gap -= 250
    if config.noise_robust:
        gap -= 200
    return {
        "containment": round(resolved / len(resolvable), 3) if resolvable else 0.0,
        "escalations_routed": routed,
        "escalations_total": total_esc,
        "mean_gap_ms": gap,
    }


LEGACY_IVR = VoiceConfig("legacy-ivr")
ENGINEERED = VoiceConfig("engineered", streaming=True, barge_in=True,
                         escalation_path=True, disclosure=True,
                         noise_robust=True)
