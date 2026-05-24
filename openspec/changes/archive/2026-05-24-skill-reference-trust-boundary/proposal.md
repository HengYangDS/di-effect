# Proposal: Skill Reference Trust Boundary

---

## Why

Tracked skills keep detailed operational guidance in bundled references for progressive disclosure.
The skill opportunity scanner already rejects external skill adoption guidance in `SKILL.md` when it
does not name a provenance or trust boundary, but a detailed `references/*.md` file can carry the
same instruction without being checked.

That creates a split authority: the short skill body is protected, while the deeper instruction
surface can still tell agents to install or adopt external skills without pinned-source, review, or
approval language.

---

## What Changes

In scope:

- Extend skill opportunity discovery so external-skill trust-boundary checks scan `SKILL.md` and
  bundled `references/*.md`.
- Report the concrete file that contains the missing boundary.
- Add focused tests that prove reference-only external skill guidance is rejected and accepted when
  trust language is present.

Out of scope:

- Creating a new skill or a new skill-proof registry.
- Changing activation routing, subject ownership, or the current skill directory layout.
- Installing, importing, or auditing third-party skills.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-opportunity-discovery; reuse=extend; change=external
  skill provenance checks apply to bundled skill references as well as `SKILL.md`;
  facet:surface=skills

---

## Impact

- Affected code/tests:

  - `di-effect repo opportunity skill-scan`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_scan.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_command.py`

- Interfaces, migrations, or operational risks:

  - No CLI option changes.
  - Existing clean portfolios remain clean unless a bundled skill reference contains external skill
    adoption guidance without provenance, trusted-source review, pinned revision, approval,
    checksum, or allowlist language.
