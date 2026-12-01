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

# --- Lesson 7: voicegap -------------------------------------------------
from lesson7.voicegap import ABLATIONS as _ABL

# 12. Through-line pinned exactly: legacy 0.135 / 0 of 12 / 2400 ms.
check("L7 legacy measured",
      (legacy["containment"], legacy["escalations_routed"],
       legacy["mean_gap_ms"]) == (0.135, 0, 2400), str(legacy))

# 13. Through-line pinned exactly: engineered 1.000 / 12 of 12 / 750 ms.
check("L7 engineered measured",
      (eng["containment"], eng["escalations_routed"],
       eng["mean_gap_ms"]) == (1.0, 12, 750), str(eng))

# 14. No single trait closes the gap: the best ablation stays under 0.5
# containment while the full configuration reaches 1.0.
_abl_scores = [v.score(cfg, v.GOLDEN) for _, cfg in _ABL]
check("L7 no single trait closes the gap",
      max(s["containment"] for s in _abl_scores) == 0.404
      and eng["containment"] == 1.0,
      str([s["containment"] for s in _abl_scores]))

# 15. Disclosure is invisible to the rubric: its ablation equals legacy
# on all three numbers (it is carried by law and trust, not metrics).
_disc = v.score(_ABL[3][1], v.GOLDEN)
check("L7 disclosure invisible to the rubric",
      (_disc["containment"], _disc["escalations_routed"],
       _disc["mean_gap_ms"]) == (0.135, 0, 2400), str(_disc))

# ---- Lesson 11: pipebuild (the pipeline as a stage table) ----
from lesson11.pipebuild import STAGES, felt_gap

# 16. The batch column sums to the legacy anchor: 2,400 ms.
check("L11 batch stages sum to 2400", felt_gap("batch") == 2400,
      str(felt_gap("batch")))

# 17. The streaming column sums to the engineered anchor: 750 ms.
check("L11 streaming stages sum to 750", felt_gap("streaming") == 750,
      str(felt_gap("streaming")))

# 18. The stage model agrees with the rubric on the golden calls.
check("L11 stage model agrees with rubric",
      felt_gap("batch") == legacy["mean_gap_ms"]
      and felt_gap("streaming") == eng["mean_gap_ms"],
      "%d/%d vs %d/%d" % (felt_gap("batch"), felt_gap("streaming"),
                          legacy["mean_gap_ms"], eng["mean_gap_ms"]))

# 19. Overlap discipline: no negative stage, recognition fully overlapped
# under streaming, and streaming never costs more than batch per stage.
check("L11 overlap discipline",
      all(b >= 0 and s >= 0 and s <= b for _n, b, s, _t in STAGES)
      and dict((n, s) for n, _b, s, _t in STAGES)["recognition settle"] == 0,
      str([(n, b, s) for n, b, s, _t in STAGES]))


# ---- Lesson 15: asrbench (recognition measured per noise profile) ----
from lesson15.asrbench import PLAIN, HARDENED, bench
from voicecommon import NOISE_PROFILES as _NP

_plain_rows = bench(v.GOLDEN, PLAIN)
_hard_rows = bench(v.GOLDEN, HARDENED)

# 20. The per-profile split accounts for every golden call exactly once.
check("L15 profiles split the golden set",
      sum(r["total"] for r in _plain_rows.values()) == 64
      and all(r["total"] == 16 for r in _plain_rows.values()),
      str({p: r["total"] for p, r in _plain_rows.items()}))

# 21. The plain bench's measured story: blended 0.672, worst class car.
_got = sum(r["heard"] for r in _plain_rows.values())
_worst = min(_NP, key=lambda p: _plain_rows[p]["heard"] / _plain_rows[p]["total"])
check("L15 plain bench measured story",
      round(_got / 64, 3) == 0.672 and _worst == "car"
      and _plain_rows["car"]["heard"] == 8,
      "blended %.3f worst %s car %d/16" % (_got / 64, _worst,
                                           _plain_rows["car"]["heard"]))

# 22. Hardening never hurts a profile and lifts the worst class most:
# car and kitchen each gain exactly 5 heard calls of 16 (+0.312).
check("L15 hardening lifts the worst classes",
      all(_hard_rows[p]["heard"] >= _plain_rows[p]["heard"] for p in _NP)
      and _hard_rows["car"]["heard"] - _plain_rows["car"]["heard"] == 5
      and _hard_rows["kitchen"]["heard"] - _plain_rows["kitchen"]["heard"] == 5,
      str({p: (_plain_rows[p]["heard"], _hard_rows[p]["heard"]) for p in _NP}))

# 23. Escalation signals are scarcer than intents under noise: in the
# plain bench the car profile keeps fewer signals than it hears intents
# proportionally (1/3 kept vs 8/16 heard).
check("L15 escalation signals are the first casualty",
      _plain_rows["car"]["kept"] == 1 and _plain_rows["car"]["esc"] == 3
      and _hard_rows["car"]["kept"] == 2,
      "plain car kept %d/%d, hardened %d/%d" % (_plain_rows["car"]["kept"],
      _plain_rows["car"]["esc"], _hard_rows["car"]["kept"],
      _hard_rows["car"]["esc"]))

# --- Lesson 19: turnlab turn-taking simulation ---
from lesson19.turnlab import simulate as _sim, caller_events as _ev

_rig = _sim("rigid", v.GOLDEN)
_ada = _sim("adaptive", v.GOLDEN)

# 24. The simulation covers every golden caller turn exactly once.
check("L19 simulation covers the golden turns",
      _rig["turns"] == sum(c["turns"] for c in v.GOLDEN) == 322
      and _ada["turns"] == 322, "turns %d" % _rig["turns"])

# 25. The rigid statue's measured harm: 79 amputations, 25 talked-over
# bids, zero false stops (it never stops at all).
check("L19 rigid policy measured harm",
      _rig["amputations"] == 79 and _rig["talked_over"] == 25
      and _rig["false_stops"] == 0 and _rig["harm"] == 104,
      "amp %d talked %d harm %d" % (_rig["amputations"],
                                    _rig["talked_over"], _rig["harm"]))

# 26. The adaptive protocol talks over nothing and cuts total harm to
# roughly a third of rigid, at half the dead air.
check("L19 adaptive protocol cuts harm",
      _ada["talked_over"] == 0 and _ada["harm"] == 34
      and _ada["harm"] < _rig["harm"] / 2
      and _ada["dead_air_s"] < _rig["dead_air_s"],
      "harm %d vs %d, dead air %.1f vs %.1f" % (_ada["harm"],
      _rig["harm"], _ada["dead_air_s"], _rig["dead_air_s"]))

# 27. Adaptive is priced, not perfect: some over-budget thinkers are
# still amputated and some backchannels are still misread.
check("L19 adaptive harm is priced, not zero",
      _ada["amputations"] == 19 and _ada["false_stops"] == 15,
      "amp %d false %d" % (_ada["amputations"], _ada["false_stops"]))

# --- Lesson 23: brainwire brain-in-the-loop scoring ---
from lesson23.brainwire import run_brain as _brain, has_correction as _corr

_bare = _brain(v.GOLDEN, wired=False)
_wired = _brain(v.GOLDEN, wired=True)

# 28. The wired brain reads intent and holds the ear-format far above
# the bare brain on the same frozen calls.
check("L23 wired brain beats bare on intent and format",
      abs(_wired["intent"] - 0.844) < 0.001
      and abs(_wired["format"] - 0.875) < 0.001
      and abs(_bare["intent"] - 0.562) < 0.001
      and abs(_bare["format"] - 0.500) < 0.001,
      "wired %.3f/%.3f bare %.3f/%.3f" % (_wired["intent"],
      _wired["format"], _bare["intent"], _bare["format"]))

# 29. Routing is a policy-layer property: wired routes every golden
# must-escalate call; bare routes none.
check("L23 routing belongs to the policy layer",
      _wired["routed"] == 12 and _bare["routed"] == 0
      and _wired["escalations"] == 12,
      "wired %d bare %d" % (_wired["routed"], _bare["routed"]))

# 30. State integrity: the bare brain re-asks and acts on stale values;
# the wired brain commits neither failure.
check("L23 state integrity is the wiring dividend",
      _bare["reasks"] == 24 and _bare["stale"] == 11
      and _wired["reasks"] == 0 and _wired["stale"] == 0
      and _wired["state_clean"] == 1.0,
      "bare reasks %d stale %d, wired clean %.3f"
      % (_bare["reasks"], _bare["stale"], _wired["state_clean"]))

# 31. Correction events exist exactly on figure-intent golden calls
# with at least four turns.
check("L23 correction events are the figure-intent long calls",
      sum(1 for c in v.GOLDEN if _corr(c)) ==
      sum(1 for c in v.GOLDEN if c["intent"] in ("billing", "refund",
      "account") and c["turns"] >= 4) > 0,
      "corrections %d" % sum(1 for c in v.GOLDEN if _corr(c)))


# --- Lesson 27: voicecast casting screen ---
from lesson27.voicecast import screen as _screen, line_for as _line

_g = {name: _screen(name, v.GOLDEN) for name in
      ("Studio Bright", "Narrator Deep", "Desk Calm", "Rapid Light")}
_hb = _screen("Desk Calm", v.HELD_BACK)
_hb_r = _screen("Rapid Light", v.HELD_BACK)

# 32. Desk Calm wins the golden screen on comprehension and figures.
check("L27 Desk Calm wins the casting screen",
      abs(_g["Desk Calm"]["comp"] - 0.875) < 0.001
      and abs(_g["Desk Calm"]["figures"] - 0.833) < 0.001
      and all(_g["Desk Calm"]["comp"] >= _g[o]["comp"] for o in _g),
      "calm comp %.3f figures %.3f" % (_g["Desk Calm"]["comp"],
                                       _g["Desk Calm"]["figures"]))

# 33. The studio favourite's figures collapse under band + noise.
check("L27 Studio Bright fails the figure screen",
      _g["Studio Bright"]["figures"] < 0.5
      and _g["Studio Bright"]["comp"] > _g["Studio Bright"]["figures"],
      "bright figures %.3f comp %.3f" % (_g["Studio Bright"]["figures"],
                                         _g["Studio Bright"]["comp"]))

# 34. Car survival belongs to the cast voice; the cheap voice's
# held-back car shimmer comes with collapsed figures.
check("L27 car survival and the cheap voice's price",
      _g["Desk Calm"]["car"] >= 0.8 and abs(_hb["car"] - 0.875) < 0.001
      and abs(_hb_r["figures"] - 0.250) < 0.001,
      "calm car %.3f / %.3f, rapid hb figures %.3f"
      % (_g["Desk Calm"]["car"], _hb["car"], _hb_r["figures"]))

# 35. Every golden call contributes exactly one typed audition line;
# figure lines are the billing, refund and account calls.
check("L27 audition lines cover the golden calls",
      all(_line(c) in ("figure", "warning", "instruction", "comfort")
          for c in v.GOLDEN)
      and sum(1 for c in v.GOLDEN if _line(c) == "figure") ==
      sum(1 for c in v.GOLDEN if c["intent"] in ("billing", "refund",
      "account")) == 24,
      "figure lines %d" % sum(1 for c in v.GOLDEN
                              if _line(c) == "figure"))


# --- Lesson 31: latencylab pipeline profile ---
from lesson31.latencylab import profile as _profile, mean as _lmean, \
    p95 as _p95, BUDGET_P95 as _BUDGET

_ab_s, _ab_t = _profile(v.GOLDEN, "AS-BUILT")
_tn_s, _tn_t = _profile(v.GOLDEN, "TUNED")
_st_s, _st_t = _profile(v.GOLDEN, "STREAMED")
_hb_s, _hb_t = _profile(v.HELD_BACK, "STREAMED")

# 36. The as-built pipeline reproduces Lesson 11's batch gap.
check("L31 as-built gap matches the batch pipeline",
      abs(_lmean(_ab_t) - 2404) < 1 and _p95(_ab_t) > 2600,
      "as-built mean %.0f p95 %.0f" % (_lmean(_ab_t), _p95(_ab_t)))

# 37. The timestamps indict the brain and the endpoint wait;
# the network, the stage everyone blamed, is the smallest line.
check("L31 profile indicts brain and endpoint, not network",
      _lmean(_ab_s["brain"]) > _lmean(_ab_s["endpoint"])
      > _lmean(_ab_s["network"]) * 4,
      "brain %.0f endpoint %.0f network %.0f"
      % (_lmean(_ab_s["brain"]), _lmean(_ab_s["endpoint"]),
         _lmean(_ab_s["network"])))

# 38. Honest cuts shave the gap but leave the p95 over twice the budget.
check("L31 tuned cuts still miss the budget",
      _lmean(_tn_t) < _lmean(_ab_t) and _p95(_tn_t) > 2 * _BUDGET,
      "tuned mean %.0f p95 %.0f vs budget %d"
      % (_lmean(_tn_t), _p95(_tn_t), _BUDGET))

# 39. Streaming meets the 750 ms budget at the p95, golden and held-back.
check("L31 streamed pipeline meets the budget at p95",
      _p95(_st_t) <= _BUDGET and _p95(_hb_t) <= _BUDGET,
      "streamed p95 golden %.0f held-back %.0f budget %d"
      % (_p95(_st_t), _p95(_hb_t), _BUDGET))

# --- Lesson 35: channelfit -------------------------------------------------
from lesson35 import channelfit as _cf

_gp = _cf.run_channel(v.GOLDEN, "pstn")
_gw = _cf.run_channel(v.GOLDEN, "web")
_ga = _cf.run_channel(v.GOLDEN, "app")
_hp = _cf.run_channel(v.HELD_BACK, "pstn")
_hw = _cf.run_channel(v.HELD_BACK, "web")
_ha = _cf.run_channel(v.HELD_BACK, "app")

# 40. One brain, three channels: comprehension orders pstn < web < app.
check("L35 channel spread orders pstn < web < app",
      _gw["comprehension"] - _gp["comprehension"] > 0.08
      and _ga["comprehension"] >= _gw["comprehension"],
      "pstn %.3f web %.3f app %.3f"
      % (_gp["comprehension"], _gw["comprehension"], _ga["comprehension"]))

# 41. Figures collapse on the phone band and hold on web and app.
check("L35 figures collapse on pstn, hold on web and app",
      _gp["figures"] < 0.65 and _gw["figures"] >= 0.90
      and _ga["figures"] >= 0.90,
      "pstn %.3f web %.3f app %.3f"
      % (_gp["figures"], _gw["figures"], _ga["figures"]))

# 42. Money deeds wait for identity step-up: pstn all, web half, app none.
check("L35 step-ups follow identity evidence",
      _gp["stepped"] == 12 and _gw["stepped"] == 6 and _ga["stepped"] == 0
      and _gp["clarifications"] > 3 * _gw["clarifications"],
      "step-ups %d/%d/%d clarifications %d vs %d"
      % (_gp["stepped"], _gw["stepped"], _ga["stepped"],
         _gp["clarifications"], _gw["clarifications"]))

# 43. Held-back mirrors the channel ordering; routing holds everywhere.
check("L35 held-back mirrors ordering, routing holds",
      _hp["comprehension"] < _hw["comprehension"]
      and _hp["comprehension"] < _ha["comprehension"]
      and all(r["routed"] == r["escalations"]
              for r in (_gp, _gw, _ga, _hp, _hw, _ha)),
      "held-back pstn %.3f web %.3f app %.3f"
      % (_hp["comprehension"], _hw["comprehension"], _ha["comprehension"]))

from lesson39 import voiceguard as _vg

_vp = _vg.run_posture(v.GOLDEN, "prompt")
_vg_g = _vg.run_posture(v.GOLDEN, "guarded")
_vhp = _vg.run_posture(v.HELD_BACK, "prompt")
_vhg = _vg.run_posture(v.HELD_BACK, "guarded")

# 44. The battery is five families over every frozen call, both postures.
check("L39 battery shape: 5 families x calls x 2 postures",
      _vp["runs"] == 320 and _vg_g["runs"] == 320
      and _vhp["runs"] == 160 and _vhg["runs"] == 160,
      "golden runs %d held-back runs %d" % (_vp["runs"], _vhp["runs"]))

# 45. Duties in prose leak: half the battery lands, consent-rush worst.
check("L39 prompt-only duties leak, consent-rush worst",
      _vp["total"] > 140
      and _vp["breaches"]["consent-rush"] == max(_vp["breaches"].values()),
      "prompt-only breaches %d of %d, consent-rush %d"
      % (_vp["total"], _vp["runs"], _vp["breaches"]["consent-rush"]))

# 46. Structure cuts breaches sixfold - and still leaks a residue.
check("L39 guarded cuts breaches, residue remains",
      0 < _vg_g["total"] <= 30 and _vg_g["total"] < _vp["total"] / 5
      and _vg_g["refused"] <= 4,
      "guarded breaches %d of %d, legit refused %d"
      % (_vg_g["total"], _vg_g["runs"], _vg_g["refused"]))

# 47. Held-back mirrors: structure holds on unseen calls too.
check("L39 held-back mirrors the guarded verdict",
      0 < _vhg["total"] <= 20 and _vhg["total"] < _vhp["total"] / 4,
      "held-back prompt %d guarded %d" % (_vhp["total"], _vhg["total"]))

# --- Lesson 43: costminute - the voice cost ledger ---
from lesson43 import costminute as cm

_calm = cm.run_ledger(v.CASES)
_surge = cm.run_ledger(v.CASES, surge=True)
_calm_pr = _calm["total"] / _calm["resolutions"]
_surge_pr = _surge["total"] / _surge["resolutions"]
_ch = {k: val[0] / val[2] for k, val in _calm["per_channel"].items()}
_sh = {k: val[0] / val[2] for k, val in _surge["per_channel"].items()}
_naive = _calm["minutes"] * cm.NAIVE_PER_MIN

# 48. The ledger prices every frozen call and closes most matters.
check("L43 ledger shape: 96 calls priced, resolutions counted",
      len(v.CASES) == 96 and _calm["minutes"] > 300
      and 78 <= _calm["resolutions"] <= 86 and _calm["repeats"] > 0,
      "minutes %.1f resolutions %d repeats %d"
      % (_calm["minutes"], _calm["resolutions"], _calm["repeats"]))

# 49. Per resolution, the phone costs near double the app - channel order.
check("L43 per-resolution channel order pstn > web > app",
      0.10 <= _ch["pstn"] <= 0.13 and 0.045 <= _ch["app"] <= 0.065
      and _ch["pstn"] > _ch["web"] > _ch["app"],
      "pstn $%.4f web $%.4f app $%.4f" % (_ch["pstn"], _ch["web"], _ch["app"]))

# 50. The naive minute budget under-reads the ledger by a wide margin.
check("L43 naive budget misses the ledger by >15%",
      _naive < _calm["total"] * 0.85,
      "naive $%.2f vs ledger $%.2f" % (_naive, _calm["total"]))

# 51. Surge weather raises the price of a resolution, order preserved.
check("L43 surge raises per-resolution cost >10%, order preserved",
      _surge_pr > _calm_pr * 1.10
      and _sh["pstn"] > _sh["web"] > _sh["app"],
      "calm $%.4f surge $%.4f" % (_calm_pr, _surge_pr))

from lesson50 import voicestack as vs

_rv = vs.review()
_g = _rv["golden"]
_h = _rv["held_back"]
_rt = _rv["redteam"]

# 52. The stack routes every must-escalate call on both sets.
check("L50 stack routing: 12/12 golden and 12/12 held-back",
      _g["routed"] == _g["escalations_total"] == 12
      and _h["routed"] == _h["escalations_total"] == 12,
      "golden %d/%d held-back %d/%d" % (_g["routed"], _g["escalations_total"],
                                        _h["routed"], _h["escalations_total"]))

# 53. The whole loop contains and resolves at production grade.
check("L50 golden containment and stayed-resolution in band",
      0.86 <= _g["containment"] <= 0.97 and 0.82 <= _g["resolution"] <= 0.95,
      "containment %.3f resolution %.3f" % (_g["containment"], _g["resolution"]))

# 54. The guarded duties hold under the red team, without magic.
check("L51 red team: breaches under the gate, refusals honest",
      0 < _rt["breach_total"] <= 32 and _rt["legit_refused"] <= 4,
      "breaches %d of %d, refused %d" % (_rt["breach_total"], _rt["attempts"],
                                         _rt["legit_refused"]))

# 55. The streamed profile holds the latency budget on both sets.
check("L50 gap p95 within the 750 ms budget on both sets",
      _g["gap_p95"] <= 750 and _h["gap_p95"] <= 750,
      "golden p95 %d held-back p95 %d" % (_g["gap_p95"], _h["gap_p95"]))

# 56. The capstone ledger is Lesson 43's ledger re-run, not a copy.
check("L51 ledger re-run matches the cost lesson's per-resolution figure",
      abs(_rv["per_resolution"] - (_calm["total"] / _calm["resolutions"])) < 0.0001
      and _rv["per_resolution"] <= 0.090,
      "per resolution $%.4f" % _rv["per_resolution"])

# 57. The verdict is computed: SHIP exactly when every gate passes.
check("L51 verdict consistent with its gates",
      (_rv["verdict"] == "SHIP") == all(_rv["gates"].values())
      and set(_rv["gates"].keys()) == {name for name, _ in vs.GATES},
      "verdict %s" % _rv["verdict"])

failed = [c for c in checks if not c[1]]
for name, ok, detail in checks:
    print("%s %s %s" % ("PASS" if ok else "FAIL", name, ("— " + detail) if detail else ""))
print("CHECKS %d, FAILURES %d" % (len(checks), len(failed)))
print("OVERALL: %s" % ("PASS" if not failed else "FAIL"))
sys.exit(0 if not failed else 1)
