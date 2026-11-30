"""Lesson 11 - Build the Voice Pipeline: the loop as code, batch vs streaming.

Lesson 9 walked the loop (capture, recognise, think, speak) and Lesson 10
priced the two shapes it can take. This module builds both shapes as one
stage table and charges each stage its cost AFTER the caller stops
speaking - the only cost the caller ever feels. Batch pays every stage in
sequence. Streaming overlaps them: recognition settles during the speech
itself, thought speculates on partial transcripts, and synthesis starts
on the first decided sentence.

The stage budgets are the Helios desk's measured stage costs, and they
are pinned to the course rubric: the batch column sums to the legacy
configuration's gap and the streaming column to the engineered one's, so
the pipeline model and the Lesson 7 rubric must agree - and do.

Run:  python3 -m lesson11.pipebuild          (the measurement)
      python3 -m lesson11.pipebuild --show   (the stage table)
"""
from __future__ import annotations

import sys

import voicecommon as vc

# (stage, batch ms after the caller stops, streaming ms after the caller
# stops, what the streaming shape does to the stage)
STAGES = [
    ("endpoint wait", 800, 300,
     "partials expose the pause early; the wait is tuned, not endured"),
    ("recognition settle", 500, 0,
     "partials are consumed during speech; nothing is left to settle"),
    ("think", 700, 250,
     "speculation on partials does most of the deciding before the stop"),
    ("first audio", 400, 200,
     "synthesis starts on the first decided sentence, not the full reply"),
]


def felt_gap(mode: str) -> int:
    """The caller's felt gap for one pipe shape: the sum of the stage
    costs that remain after the caller stops speaking."""
    idx = 1 if mode == "batch" else 2
    return sum(row[idx] for row in STAGES)


def _table() -> None:
    print("stage                  batch   streaming")
    for name, batch, streaming, _note in STAGES:
        print(f"{name:<22} {batch:>5}   {streaming:>9}")
    print(f"{'FELT GAP':<22} {felt_gap('batch'):>5}   {felt_gap('streaming'):>9}")
    print()
    for name, _b, _s, note in STAGES:
        print(f"  {name}: {note}")


def main() -> int:
    if "--show" in sys.argv:
        _table()
        return 0
    _table()
    print()
    legacy = vc.score(vc.LEGACY_IVR, vc.GOLDEN)
    engineered = vc.score(vc.ENGINEERED, vc.GOLDEN)
    print(f"rubric, golden calls:  legacy gap {legacy['mean_gap_ms']} ms   "
          f"engineered gap {engineered['mean_gap_ms']} ms")
    agree = (felt_gap("batch") == legacy["mean_gap_ms"]
             and felt_gap("streaming") == engineered["mean_gap_ms"])
    print(f"stage model agrees with the rubric: {'YES' if agree else 'NO'}")
    held = vc.score(vc.ENGINEERED, vc.HELD_BACK)
    print(f"held-back spot check:  engineered gap {held['mean_gap_ms']} ms "
          f"on the 32 unseen calls (config-level, as designed)")
    saved = felt_gap("batch") - felt_gap("streaming")
    print(f"the overlap buys back {saved} ms of every turn - "
          "arrangement, not faster stages")
    return 0 if agree else 1


if __name__ == "__main__":
    raise SystemExit(main())
