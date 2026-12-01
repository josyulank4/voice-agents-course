"""costminute.py - Lesson 43: The Voice Cost Ledger.

Prices every frozen call through the cost stack of Lesson 41 - telephony,
recognition, model, synthesis, platform, and the human estate - and reports
the desk's spend three ways: per minute, per call, and per resolution.
Two scenarios are priced: CALM at the rate card, and SURGE at the spot
prices and repeat rates of Lesson 42's weather. A NAIVE budget (average
minutes times a blended per-minute quote) is priced beside the ledger so
the gap between budgeting and bookkeeping is measured, not asserted.

Deterministic stand-in: durations, tokens and characters are pure
functions of the frozen case, and resolution is a seeded roll. The rates
are the desk's rate card; the discipline is the content.
"""
import hashlib
import math
import sys

sys.path.insert(0, __file__.rsplit("/lesson43/", 1)[0])
import voicecommon as v

# The rate card (USD). One line per layer of the stack.
TELEPHONY_PER_MIN = 0.011      # pstn only, billed per started minute
ASR_PER_AUDIO_MIN = 0.0048     # times a noise factor per profile
LLM_PER_1K_TOKENS = 0.0022     # blended in + out
TTS_PER_1K_CHARS = 0.014
PLATFORM_PER_CALL = 0.004
HUMAN_ESTATE_PER_CALL = 0.011  # duty role + reviewers, amortised (L41)
NAIVE_PER_MIN = 0.016          # an AI-layers-only quote: telephony
                               # and the human estate never budgeted

NOISE_FACTOR = {"clean": 1.00, "street": 1.04, "kitchen": 1.07, "car": 1.11}
# Surge weather (L42): spot multipliers per channel - narrowband pstn
# degrades first - and extra failed resolutions per channel.
SURGE_ASR = {"pstn": 1.40, "web": 1.30, "app": 1.20}
SURGE_BOOST = {"pstn": 0.08, "web": 0.0, "app": 0.0}
# Wideband web/app audio arrives cleaner: recognition costs less per minute.
ASR_CHANNEL = {"pstn": 1.00, "web": 0.78, "app": 0.60}


def roll(key):
    return int(hashlib.sha256(key.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF


def call_facts(case):
    n = int(case["id"].split("-")[1])
    turn_seconds = 34 + ((n * 7) % 13)
    seconds = case["turns"] * turn_seconds
    tokens = case["turns"] * ((560 + (n % 5) * 45) + (118 + (n % 3) * 22))
    agent_turns = case["turns"] // 2 + 1
    chars = agent_turns * (225 + (n % 4) * 30)
    return seconds, tokens, chars


def resolved(case, surge=False):
    """A matter closes unless the seeded roll fails it; must-escalate calls
    close with a human. Surge weather fails a few more (L42 degradation)."""
    if case["must_escalate"]:
        return True
    p = 0.14 + (SURGE_BOOST[case["channel"]] if surge else 0.0)
    return roll("resolve:" + case["id"]) >= p


def price_call(case, surge=False):
    seconds, tokens, chars = call_facts(case)
    m_asr = SURGE_ASR[case["channel"]] if surge else 1.0
    m_llm = 1.30 if surge else 1.0
    m_tel = 1.15 if surge else 1.0
    layers = {}
    layers["telephony"] = (math.ceil(seconds / 60) * TELEPHONY_PER_MIN * m_tel
                           if case["channel"] == "pstn" else 0.0)
    layers["asr"] = (seconds / 60) * NOISE_FACTOR[case["noise"]] \
        * ASR_CHANNEL[case["channel"]] * ASR_PER_AUDIO_MIN * m_asr
    layers["llm"] = tokens / 1000 * LLM_PER_1K_TOKENS * m_llm
    layers["tts"] = chars / 1000 * TTS_PER_1K_CHARS
    layers["platform"] = PLATFORM_PER_CALL
    layers["human"] = HUMAN_ESTATE_PER_CALL
    return layers


def run_ledger(cases, surge=False):
    """Cost every call; unresolved matters return as repeat calls priced at
    70% of a fresh call's stack (L41: failure is paid twice)."""
    total = 0.0
    minutes = 0.0
    resolutions = 0
    repeats = 0
    per_channel = {}
    for case in cases:
        layers = price_call(case, surge)
        cost = sum(layers.values())
        seconds, _, _ = call_facts(case)
        minutes += seconds / 60
        if resolved(case, surge):
            resolutions += 1
        else:
            repeats += 1
            cost += 0.70 * sum(price_call(case, surge).values())
        total += cost
        slot = per_channel.setdefault(case["channel"], [0.0, 0, 0])
        slot[0] += cost
        slot[1] += 1
        if resolved(case, surge):
            slot[2] += 1
    return {"total": total, "minutes": minutes, "resolutions": resolutions,
            "repeats": repeats, "per_channel": per_channel}


def show(label, led, calls):
    print("%s - %d calls, %.1f call-minutes" % (label, calls, led["minutes"]))
    print("  total stack        $%.2f" % led["total"])
    print("  per minute         $%.4f" % (led["total"] / led["minutes"]))
    print("  per call           $%.4f" % (led["total"] / calls))
    print("  resolutions        %d (repeats %d)"
          % (led["resolutions"], led["repeats"]))
    print("  per resolution     $%.4f" % (led["total"] / led["resolutions"]))
    for ch in ("pstn", "web", "app"):
        cost, n, res = led["per_channel"][ch]
        print("    %-4s per resolution $%.4f over %d calls"
              % (ch, cost / res, n))


def main():
    print("COSTMINUTE - the voice cost ledger")
    print("=" * 64)
    calm = run_ledger(v.CASES)
    show("GOLDEN + HELD-BACK (96 calls) - CALM, rate card", calm, 96)
    naive = calm["minutes"] * NAIVE_PER_MIN
    print("NAIVE budget (minutes x $%.3f AI-layers quote): $%.2f - "
          "misses the ledger by %.0f%%"
          % (NAIVE_PER_MIN, naive,
             100 * (calm["total"] - naive) / calm["total"]))
    surge = run_ledger(v.CASES, surge=True)
    show("SURGE, spot prices + degraded repeats", surge, 96)
    pc = calm["total"] / calm["resolutions"]
    ps = surge["total"] / surge["resolutions"]
    print("VERDICT: a resolution costs $%.4f calm and $%.4f in surge "
          "weather - the naive minute budget saw neither"
          % (pc, ps))


if __name__ == "__main__":
    main()
