# Design: Mine Skill Opportunity Evidence

---

## Context

Skill governance already validates structural contracts: identity, references, interface prompts,
and activation rows. The missing path was evidence discovery: repeated execution friction could
suggest a new skill or activation update, but the scanner did not mine retained evidence for those
signals.

---

## Decisions

- Keep structural skill scanning in `skill_scan.py`.
- Add `skill_evidence.py` as the separate evidence-mining owner so portfolio drift and runtime
  evidence remain MECE.
- Reuse `load_contract_payload` and `match_skill_names` instead of duplicating activation matching
  rules. This keeps `.config/tooling/repo/skill_activation_contracts.toml` as the SSOT.
- Read only bounded local evidence inputs: `var/evidence/**`, `var/tools/control_plane/events.log`,
  and `var/artifacts/skills/history/**`.
- Ignore live `var/artifacts/skills/opportunities.*` output so a scan does not feed its own rows
  back into itself.
- Require two evidence sources for uncovered path rows, but allow one unknown `$skill` row because
  an explicit skill invocation is already direct intent.

---

## Alternatives Considered

- Add a second backlog script. Rejected because it would create another skill-opportunity truth
  source.
- Put evidence mining into `skill_scan.py`. Rejected after review because it made the per-skill
  structural scanner own runtime evidence collection.
- Automatically create skills from candidate rows. Rejected because evidence rows need human review
  for trigger boundaries, validation prompts, and retirement/split decisions.

---

## Validation

- Unit tests cover unknown skill invocation mining and repeated uncovered path evidence.
- `di-effect repo opportunity skill-scan --check` proves the current repository remains clean.
- Skill activation and backend checks prove the changed code and skill docs route through tracked
  skills.
