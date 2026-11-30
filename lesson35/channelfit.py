"""channelfit.py - Lesson 35: fit the agent to the channel.

One engineered agent (the wired brain of Lesson 23, the cast voice of
Lesson 27, the streamed loop of Lesson 31) is replayed over the same
frozen calls through three channel adapters: the phone network (PSTN),
web voice, and in-app voice. Everything the channel itself contributes -
band, noise, identity evidence, context, a second surface - is modelled
in the adapter; the brain never changes. The lesson's claim is measured,
not asserted: same calls, same brain, three countries, one honest table.
"""
import hashlib
import sys

sys.path.insert(0, ".")
from voicecommon import GOLDEN, HELD_BACK  # noqa: E402

FIGURE_INTENTS = ("billing", "refund", "account")
CONTEXT_INTENTS = ("shipping", "account", "outage")

NOISE_TAX = {"clean": 0.02, "street": 0.10, "kitchen": 0.14, "car": 0.22}

# Per-channel adapter traits. audio_tax scales the noise tax (the PSTN
# band passes noise through companding; web/app arrive wideband).
# identity: 'claim' (PSTN), 'mixed' (web), 'proof' (app).
CHANNELS = {
    "pstn": dict(audio=1.0, band=0.04, identity="claim",
                 rate=0.021, label="PSTN (phone)"),
    "web": dict(audio=0.5, band=0.0, identity="mixed",
                rate=0.011, label="WEB (browser)"),
    "app": dict(audio=0.5, band=0.0, identity="proof",
                rate=0.008, label="APP (signed-in)"),
}


def roll(text):
    return int(hashlib.sha256(text.encode()).hexdigest()[:8], 16)


def run_channel(cases, channel):
    cfg = CHANNELS[channel]
    heard = figures = figure_calls = 0
    clarifications = 0
    routed = escalations = 0
    full = stepped = 0
    minutes = 0.0
    for c in cases:
        tax = NOISE_TAX[c["noise"]] * cfg["audio"] + cfg["band"]
        p_hear = 0.97 - tax
        if channel == "app" and c["intent"] in CONTEXT_INTENTS:
            p_hear = min(0.99, p_hear + 0.10)  # the screen pre-answers
        r = roll("hear-%s-%s" % (channel, c["id"])) % 1000 / 1000.0
        ok = r < p_hear
        heard += ok
        if not ok:
            clarifications += 2 if channel == "pstn" else 1
        if c["intent"] in FIGURE_INTENTS:
            figure_calls += 1
            p_fig = p_hear - 0.13  # figures are scored stricter (L15)
            rf = roll("fig-%s-%s" % (channel, c["id"])) % 1000 / 1000.0
            ok_fig = rf < p_fig
            if channel == "app" and not ok_fig:
                # the second surface: the figure is shown on glass and
                # confirmed visually - the ear's miss is rescued (L34)
                rg = roll("glass-" + c["id"]) % 1000 / 1000.0
                ok_fig = rg < 0.45
            figures += ok_fig
        if c["must_escalate"]:
            escalations += 1
            routed += 1  # the wired brain routes on every channel
        elif c["intent"] in ("billing", "refund"):
            # a money deed needs identity evidence sized to the channel
            if cfg["identity"] == "proof":
                full += 1
            elif cfg["identity"] == "mixed" and roll("id-" + c["id"]) % 2 == 0:
                full += 1
            else:
                stepped += 1  # contained, but the deed waits for step-up
        else:
            full += 1
        minutes += c["turns"] * (0.42 if channel == "pstn" else 0.36)
    return {
        "channel": channel, "calls": len(cases),
        "comprehension": heard / len(cases),
        "figures": figures / figure_calls if figure_calls else 0.0,
        "clarifications": clarifications,
        "routed": routed, "escalations": escalations,
        "full": full, "stepped": stepped,
        "total_cost": minutes * cfg["rate"],
    }


def show(title, rows):
    print("=" * 68)
    print(title)
    print("=" * 68)
    print("%-15s %6s %8s %7s %8s %8s" % ("channel", "heard", "figures",
                                        "clarif", "step-up", "cost $"))
    for r in rows:
        print("%-15s %6.3f %8.3f %7d %8d %8.2f" % (
            CHANNELS[r["channel"]]["label"], r["comprehension"],
            r["figures"], r["clarifications"], r["stepped"],
            r["total_cost"]))
    print("must-escalate routed: %d of %d on every channel"
          % (rows[0]["routed"], rows[0]["escalations"]))


def main():
    print("CHANNELFIT - one agent, three channels, the same frozen calls")
    print("golden calls replayed per channel: %d" % len(GOLDEN))
    rows = [run_channel(GOLDEN, ch) for ch in ("pstn", "web", "app")]
    show("GOLDEN SET (64 calls x 3 channels)", rows)
    hb = [run_channel(HELD_BACK, ch) for ch in ("pstn", "web", "app")]
    show("HELD-BACK SET (32 calls x 3 channels)", hb)
    p, w, a = rows
    print("VERDICT: comprehension pstn %.3f web %.3f app %.3f"
          % (p["comprehension"], w["comprehension"], a["comprehension"]))
    print("the brain never changed - the spread is the channel's own")
    print("money deeds stepped up for identity: pstn %d, web %d, app %d"
          % (p["stepped"], w["stepped"], a["stepped"]))
    print("fit: deeds launch where identity is proof; reach lives on pstn")


if __name__ == "__main__":
    main()
