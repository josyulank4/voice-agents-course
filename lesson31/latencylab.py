"""latencylab.py - Lesson 31: Profile and Cut the Latency.

Profiles the voice pipeline stage by stage over the frozen calls from
voicecommon.py, under three configurations:

  AS-BUILT  batch everywhere, tools serial - the pipeline as inherited.
  TUNED     the same batch pipeline after honest cuts (endpoint threshold,
            a trimmed brain pass, a synthesis cache). Cuts shave; they do
            not restructure.
  STREAMED  streaming recognition, the brain emitting speakable units,
            streaming synthesis, tools prefetched in parallel - the gap
            pays the first-output chain, not the sum.

Stage times are deterministic stand-ins (SHA-256 rolls per call, turn and
stage), in the open like every number in this course. The method is the
content: instrument the seams, read the percentiles per stage, let the
timestamps indict, then cut - and check the verdict at the 95th percentile
against the 750 ms budget from Lesson 29, never at the mean.

Run:  python3 -m lesson31.latencylab     (from the repository root)
"""
import hashlib
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from voicecommon import GOLDEN, HELD_BACK  # noqa: E402

STAGES = ["endpoint", "asr", "brain", "tools", "tts", "network"]
FIGURE_INTENTS = ("billing", "refund", "account")
BUDGET_P95 = 750

CHANNEL_BASE = {"pstn": 120, "web": 70, "app": 55}


def roll(case_id, turn, stage, span):
    h = hashlib.sha256(("%s:%d:%s" % (case_id, turn, stage)).encode())
    return int(h.hexdigest()[:8], 16) % span


def tool_fires(case, turn):
    return case["intent"] in FIGURE_INTENTS and roll(case["id"], turn, "toolhit", 3) == 0


def stage_time(case, turn, stage, config):
    cid = case["id"]
    if stage == "endpoint":
        return (640 if config == "AS-BUILT" else 420 if config == "TUNED" else 200) \
            + roll(cid, turn, stage, 90 if config != "STREAMED" else 60)
    if stage == "asr":
        base = 400 if config != "STREAMED" else 90
        return base + roll(cid, turn, stage, 110)
    if stage == "brain":
        base = 700 if config == "AS-BUILT" else 540 if config == "TUNED" else 170
        return base + roll(cid, turn, stage, 150 if config != "STREAMED" else 130)
    if stage == "tools":
        if not tool_fires(case, turn):
            return 0
        return (260 + roll(cid, turn, stage, 90)) if config != "STREAMED" \
            else (55 + roll(cid, turn, stage, 40))
    if stage == "tts":
        base = 290 if config == "AS-BUILT" else 225 if config == "TUNED" else 90
        return base + roll(cid, turn, stage, 100 if config != "STREAMED" else 90)
    if stage == "network":
        return CHANNEL_BASE[case["channel"]] + roll(cid, turn, stage, 60)
    raise ValueError(stage)


def turn_gap(case, turn, config):
    if config == "STREAMED":
        # The stages overlap: recognition settles while the endpoint window
        # runs, the brain composes while recognition finalises, tools
        # prefetch behind the brain, and audio rides the network as it
        # renders. The caller pays the first-output chain, not the sum.
        network_first = round(CHANNEL_BASE[case["channel"]] * 0.45) \
            + roll(case["id"], turn, "netfirst", 30)
        return max(stage_time(case, turn, "endpoint", config),
                   stage_time(case, turn, "asr", config)) \
            + stage_time(case, turn, "brain", config) \
            + max(0, stage_time(case, turn, "tools", config) - 60) \
            + stage_time(case, turn, "tts", config) \
            + network_first
    return sum(stage_time(case, turn, s, config) for s in STAGES)


def profile(cases, config):
    per_stage = {s: [] for s in STAGES}
    totals = []
    for case in cases:
        for turn in range(case["turns"]):
            for s in STAGES:
                per_stage[s].append(stage_time(case, turn, s, config))
            totals.append(turn_gap(case, turn, config))
    return per_stage, totals


def mean(xs):
    return sum(xs) / len(xs)


def p95(xs):
    ys = sorted(xs)
    return ys[max(0, math.ceil(0.95 * len(ys)) - 1)]


def show(cases, label):
    print("== %s: stage profile over %d calls ==" % (label, len(cases)))
    results = {}
    for config in ("AS-BUILT", "TUNED", "STREAMED"):
        per_stage, totals = profile(cases, config)
        results[config] = (mean(totals), p95(totals))
        print("-- %s --" % config)
        for s in STAGES:
            xs = [x for x in per_stage[s] if x > 0] or per_stage[s]
            print("  %-8s mean %5.0f ms   p95 %5.0f ms" % (s, mean(xs), p95(xs)))
        print("  %-8s mean %5.0f ms   p95 %5.0f ms" % ("TOTAL", mean(totals), p95(totals)))
    return results


def main():
    print("Latency Lab - profile the pipeline, then cut it")
    print("Budget (Lesson 29): response latency p95 <= %d ms" % BUDGET_P95)
    g = show(GOLDEN, "GOLDEN")
    print("Held-back, STREAMED only:")
    _, totals = profile(HELD_BACK, "STREAMED")
    print("  TOTAL    mean %5.0f ms   p95 %5.0f ms" % (mean(totals), p95(totals)))
    verdict = g["STREAMED"][1] <= BUDGET_P95 and g["TUNED"][1] > 2 * BUDGET_P95
    print("Verdict: cuts alone leave the p95 at %.0f ms - over twice the budget."
          % g["TUNED"][1])
    print("Streaming restructures the gap to a p95 of %.0f ms: %s."
          % (g["STREAMED"][1], "BUDGET MET" if verdict else "BUDGET MISSED"))
    print("The timestamps indicted the brain and the endpoint wait;")
    print("the network, the stage everyone blamed, was never the problem.")


if __name__ == "__main__":
    main()
