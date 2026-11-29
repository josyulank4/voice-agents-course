"""validate.py — Course 14 foundation checks (repo root).

Run: python3 validate.py  →  prints one line per check and a final verdict.
Foundation scope: the frozen call set and the scoring rubric's through-line.
Each DEMO lesson adds its own checks as its package lands.
"""
import sys

import voicecommon as v

EXPECTED_FINGERPRINT = "c97511a251df65a659e2546a8ffe4d8bd44fadbfebd9c44365b6ad57c484a05d"

checks = []


def check(name, ok, detail=""):
    checks.append((name, bool(ok), detail))


# 1. The frozen set has exactly 96 cases.
check("case count is 96", len(v.CASES) == 96, str(len(v.CASES)))

# 2. Eight intents, twelve cases each.
from collections import Counter
counts = Counter(c["intent"] for c in v.CASES)
check("8 intents x 12 cases",
      len(counts) == 8 and all(n == 12 for n in counts.values()), str(dict(counts)))

# 3. Golden / held-back split is 64 / 32 and disjoint.
check("golden 64 + held-back 32, disjoint",
      len(v.GOLDEN) == 64 and len(v.HELD_BACK) == 32
      and not {c["id"] for c in v.GOLDEN} & {c["id"] for c in v.HELD_BACK})

# 4. Must-escalate totals: 24 overall, 12 in golden.
check("must-escalate 24 total / 12 golden",
      sum(c["must_escalate"] for c in v.CASES) == 24
      and sum(c["must_escalate"] for c in v.GOLDEN) == 12)

# 5. Case ids are unique and sequential.
ids = [c["id"] for c in v.CASES]
check("case ids unique", len(set(ids)) == 96)

# 6. Noise profiles spread evenly (24 each) — no silent skew in the exam.
noise = Counter(c["noise"] for c in v.CASES)
check("noise profiles even (24 each)",
      all(noise[p] == 24 for p in v.NOISE_PROFILES), str(dict(noise)))

# 7. The frozen set's fingerprint matches the pinned value.
check("fingerprint pinned", v.fingerprint() == EXPECTED_FINGERPRINT,
      v.fingerprint()[:12])

# 8. Through-line: the legacy IVR routes none of the golden escalations.
legacy = v.score(v.LEGACY_IVR, v.GOLDEN)
check("legacy IVR routes 0/12 golden escalations",
      legacy["escalations_routed"] == 0 and legacy["escalations_total"] == 12,
      str(legacy))

# 9. Through-line: the engineered configuration routes all of them.
eng = v.score(v.ENGINEERED, v.GOLDEN)
check("engineered routes 12/12 golden escalations",
      eng["escalations_routed"] == 12, str(eng))

# 10. Through-line: engineering cuts the response gap and lifts containment.
check("engineered gap < legacy gap, containment higher",
      eng["mean_gap_ms"] < legacy["mean_gap_ms"]
      and eng["containment"] > legacy["containment"],
      "gap %s vs %s ms" % (eng["mean_gap_ms"], legacy["mean_gap_ms"]))

# 11. The rubric is deterministic: scoring twice gives identical results.
check("rubric deterministic",
      v.score(v.ENGINEERED, v.CASES) == v.score(v.ENGINEERED, v.CASES))

failed = [c for c in checks if not c[1]]
for name, ok, detail in checks:
    print("%s %s %s" % ("PASS" if ok else "FAIL", name, ("— " + detail) if detail else ""))
print("CHECKS %d, FAILURES %d" % (len(checks), len(failed)))
print("OVERALL: %s" % ("PASS" if not failed else "FAIL"))
sys.exit(0 if not failed else 1)
