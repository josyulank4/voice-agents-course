# Voice & Conversational Agents in Production — Companion Repository

The working code for Udemy Course 14. Every hands-on lesson builds in this
repository and is checkpointed with git tags: for Lesson N, `lNN-start` is the
state before the build and `lNN-finish` is the state the lesson ends in, so
you can follow along from either end.

- `voicecommon.py` — the frozen foundation: 96 call cases for the Helios
  support desk (8 intents × 12, golden 64 + held-back 32, 24 must-escalate),
  frozen by SHA-256, plus the deterministic rubric that scores a voice-agent
  configuration on containment, escalation routing, and response gap.
- `validate.py` — run `python3 validate.py` at any checkpoint; it prints one
  line per check and an overall verdict. It must say OVERALL: PASS.

Everything runs on the Python standard library, fully offline. Speech,
telephony, and model behaviour are deterministic stand-ins: the numbers are
measured and judged in the lessons, and the engineering discipline around
them — versioning, gates, latency budgets, consent, cost — is the content.
