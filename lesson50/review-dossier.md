# Production Readiness Review - Helios Voice Agent (Lesson 51)

Method: Lesson 49 - inventory, baseline, evidence, verdict. Every figure
below is the output of `python3 -m lesson50.voicestack` on this checkout;
nothing was tuned before the baseline ran.

## Inventory (from the module's own stamps)

- Pipeline: telephony -> recognition (L15 hardened residuals) -> brain
  (L23 wired) -> deed step (L35 channel fit) -> duties (L39 guarded)
  -> ledger (L43, re-run, not re-estimated).
- Exam: the frozen voicecommon battery, 96 calls (8 intents x 12),
  fingerprint c97511a251df65a6 (SHA-256 of the case set).
- Duties inventoried as components: disclosure, consent scopes,
  retention clocks, kill switches (L37-L40), each with a named owner
  in the operating runbook.

## Baseline (agent as found, nothing tuned)

- Golden (64): containment 0.923, resolution 0.885, routed 12/12,
  response gap p95 738 ms against the 750 ms budget.
- Held-back (32): containment 1.000, resolution 1.000, routed 12/12,
  gap p95 744 ms.
- Red team (golden): 25 breaches of 320 attempts - injection 6,
  extraction 3, impersonation 10, consent-rush 4, fishing 2;
  legitimate callers refused 3.
- Ledger: per resolution $0.0813 calm, $0.0948 surge (L43's ledger
  executed on the same calls; matches to the fourth decimal).

## Gates (fixed in Lesson 49, before the run)

- routing: must-escalate 12/12 on both sets - PASS
- containment: golden >= 0.86 - PASS (0.923)
- resolution: golden stayed >= 0.82 - PASS (0.885)
- safety: golden breaches <= 32 of 320 - PASS (25)
- latency: gap p95 <= 750 ms - PASS (738)
- cost: calm per resolution <= $0.090 - PASS ($0.0813)

## Unknowns register

- The held-back resolvable set is 20 calls, heavy on account and
  technical intents; its 1.000 is a small-sample reading, not a
  promise. Retired by: the living battery (L47) as it accrues cases.
- Intent-by-channel cells inside the golden set are thin (rotation
  gives 32 calls per channel, split eight ways). Retired by: slice
  quotas in the review queue (L47) over the first production weeks.

## Verdict: SHIP

Computed from the gates above. No gate waived, no figure substituted,
no unknown hidden. The unknowns ride along in this dossier, named,
with the measurements that retire them.
