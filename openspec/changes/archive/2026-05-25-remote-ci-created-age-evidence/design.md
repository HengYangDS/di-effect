# Design: Remote CI Created Age Evidence

---

## Context

The remote CI evidence parser intentionally does not classify every `created` status as a residual,
because an immediately-created pipeline is normal. The missing middle is timestamp evidence: if an
observation includes the provider creation time and an observation time at least 300 seconds after
creation, the scanner can derive the same stuck-age fact without requiring manual `age_seconds`
calculation.

---

## Decisions

- Keep `var/evidence/ci/remote-pipelines.events.jsonl` as the only remote scheduler evidence file.
- Keep the existing 300 second residual threshold.
- Parse ISO-8601 timestamps from `created_at` and the first available observation field among
  `observed_at`, `checked_at`, and `detected_at`.
- Treat timezone-naive parsed timestamps as UTC for deterministic local evidence.
- Preserve explicit `age_seconds` or `stuck_seconds` when present; only emit a derived `age_seconds`
  source-detail value when no explicit age field exists.

---

## Rejected Options

- **Route every `created` row:** rejected because it turns normal just-created pipelines into false
  opportunities.
- **Require humans to compute seconds:** rejected because it loses provider-native timestamp facts
  and makes the evidence loop depend on chat memory.
- **Create a new CI scheduler skill:** rejected because the existing CI runtime parity skill already
  owns remote scheduler residuals.

---

## Validation

- Focused unit tests for remote CI evidence mining.
- `skill-scan` against retained evidence.
- `skill-proof` for existing proof posture.
- OpenSpec validate, archive-layout, live-spec-diff, spec-deltas, docs fast, and changed-scope
  policy.
