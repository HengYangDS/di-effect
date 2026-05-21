# Design: Add Skill Provenance Gate

---

## Context

The skill system now has strong local structure checks for frontmatter, references, interfaces,
activation contracts, eval contracts, and evidence-backed candidates. Third-party skill adoption is
different: the risky text is an instruction to import another instruction bundle, so the local skill
must explain why that source is trusted before an agent follows it.

---

## Goals / Non-Goals

**Goals:**

- Catch tracked skill guidance that mentions external skill sources without a provenance or trust
  boundary.
- Keep the gate deterministic, local, and narrow.
- Preserve the MECE split between structural tracked-skill drift and evidence-backed meta-skill
  safety candidates.

**Non-Goals:**

- Build a marketplace registry.
- Verify external repositories.
- Execute installation commands or network fetches.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - The existing `agent-surface-contracts` capability owns skill opportunity scanning and tracked
    skill guidance invariants.

- Repo-local extensions retained:

  - `skill-scan` remains the structural local scanner for tracked skill guidance.
  - Retained evidence mining remains responsible for second-order meta-skill safety candidates.

- Rejected parallel workflow:

  - A separate provenance scanner was rejected because the signal is local tracked skill text and
    belongs with existing structural skill opportunities.

---

## Decisions

- Detect only explicit external skill-source phrases such as third-party skills, external skills,
  skill marketplace, GitHub repo path, installable skill, and `$CODEX_HOME/skills`.
- Accept trust-boundary terms such as provenance, trusted source, pinned revision, review, approval,
  checksum, or allowlist.
- Emit one structural row, `external_skill_without_trust_boundary`, with severity 35.
- Do not scan arbitrary `GitHub` or `source` words so CI guidance and code-source references remain
  outside the skill-supply-chain gate.

---

## Risks / Trade-offs

- Phrase matching can miss novel wording. Mitigation: the evidence-backed meta-skill safety lane can
  still surface repeated misses, and token lists can evolve when concrete evidence appears.
- Trust-boundary terms are necessary but not sufficient for actual safety review. Mitigation: this
  gate blocks missing boundaries; it does not claim external source verification.

---

## Migration Plan

- Add the local phrase-based scan and opportunity weight.
- Add focused unit coverage for unsafe and safe external skill wording.
- Update skill-evolution guidance and OpenSpec.
- Run skill, docs, OpenSpec, layout, import, and policy gates before archive.

---

## Open Questions

- None.
