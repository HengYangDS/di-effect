---
name: di-effect-skill-portfolio-governance
description: Govern the tracked di-effect skill portfolio, activation contracts, and skill proofs from concrete execution evidence. Use when improving skills, fixing stale skill guidance, deciding whether to create/update/retire a skill, or hardening activation routing, subject ownership, composition, skill proof coverage, and interface metadata.
---

# DI Effect Skill Portfolio Governance

---

## Overview

Use this skill to turn repeated execution friction into small, validated skill changes without
leaving stale commands, missing interfaces, or ambiguous activation contracts behind.

---

## Workflow

1. Establish the current portfolio.
1. Read [`skills/README.md`](../README.md), touched `SKILL.md` files, their canonical interface
   surfaces under `skills/<skill>/agents/interface.yaml`, and
   [`.config/tooling/repo/skill_activation_contracts.toml`][contract-skill-activation] plus
   [`.config/tooling/repo/skill_proofs.toml`][ledger-skill-proofs].
1. Collect concrete evidence.
1. Use repeated misses, stale commands, gate failures, coordination friction, and
   `var/evidence/**/assumptions.json` as signals.
1. If the skill-opportunity command surface resolves, run it through `di-effect ... --help` first,
   then use `skill-scan`, `skill-proof`, `skill-proof-sync`, `skill-tune-*`, and `skill-sync`
   outputs as supporting evidence. Treat `skill-scan` as the canonical local scanner for both
   portfolio-contract drift and runtime evidence signals.
1. If the command surface is absent or its module mapping fails, do not follow stale aliases; record
   the exact blocker, patch active skill guidance immediately, and patch the command registry only
   in a feature-delivery slice that owns the deleted/renamed module.
1. Classify each candidate.
1. When the user asks whether skills, meta skills, or self-evolution are perfect or complete, first
   frame the terminal skill-system model and current gaps before proposing edits.
1. `update`: patch the existing skill body, interface prompt, reference, or activation row.
1. `create`: use the `skill-creator` process and add the activation contract row in the same slice.
1. `retire`: remove only after a second evidence pass confirms the skill is redundant or misleading.
1. Validate the changed portfolio.
1. Run `di-effect repo opportunity skill-proof --check --fail-on-findings` after editing
   `skill_proofs.toml` or skill proof semantics.
1. Run `di-effect control-plane check skill-activation --working-tree-scope`.
1. Run `di-effect control-plane check backend` when `agents/interface.yaml` surfaces change.
1. Run stale-command scans for touched skill text and verify command examples with `--help` when the
   command surface is reachable.
1. Run targeted markdown/doc checks for modified `SKILL.md` or reference files when the docs command
   plane imports cleanly.
1. Close with routing evidence.
1. Report which skills changed, which stale guidance was removed, and which activation paths now
   match more precisely.

---

## Decision Rules

- Fix factual errors and stale commands before polishing wording.
- Do not preserve a skill just because it exists; keep it only if it has a distinct trigger,
  repeatable workflow, and validation path.
- Prefer updating a narrow reference file over bloating `SKILL.md` when detailed mechanics are not
  needed on every activation.
- Keep `## References` explicit in every skill. Link each bundled `references/*` file from
  `SKILL.md`, or declare `No bundled references` when the skill intentionally stays inline-only.
- Treat repeated domain signals without a mapped skill as `create` candidates only after evidence
  appears in more than one run or source.
- Do not auto-retire skills in one pass; mark the candidate, look for current references and
  activation coverage, then remove in a separate closure slice.
- Keep skill edits small and testable; avoid broad multi-domain monolithic skills.
- Keep frontmatter descriptions trigger-focused; move long command matrices into references.
- Activation contract globs must match tracked paths and must not point at removed packages.
- Interface prompts must reflect the current `SKILL.md`; update `agents/interface.yaml` in the same
  change when the trigger or default execution path changes.
- Interface sidecars must travel with `agents/interface.yaml`; keep
  `agents/interface.yaml.meta.toml` present and pointed at
  `resources/schema/docos/skill-interface.schema.json`.
- Frontmatter `name` must match the skill directory, frontmatter `description` must carry explicit
  `Use when` trigger guidance, and interface `default_prompt` must start with `Use $<skill-name>`.
- A retained skill must answer: distinct trigger, authority order, minimum pre-reads, stop
  conditions, validation command, and closure evidence.
- Treat `.config/tooling/repo/skill_activation_contracts.toml` as the SSOT for coverage. Evidence
  mining can propose updates or new skills, but it must not create a parallel routing registry.
- Treat `subject` ownership in `.config/tooling/repo/skill_activation_contracts.toml` as the
  portfolio MECE boundary. Every active subject needs exactly one primary skill owner; supporting
  and action skills must be declared through composition fields instead of implicit overlap.
- Treat `may_coactivate`, `supports`, and `excludes` as the only active composition contract. Do not
  encode composition in prose, interface prompts, or proof cases without updating the activation
  contract in the same slice.
- Treat `.config/tooling/repo/skill_proofs.toml` as the single skill-proof ledger for retained
  skills. It validates activation fit, negative controls, boundary routing, allowed composition,
  conflict resolution, and closure commands; it does not replace `SKILL.md`,
  `agents/interface.yaml`, or activation coverage contracts.
- Keep skill proof suites keyed by the owning skill. Composition and conflict cases belong under the
  expected primary skill, not under a separate relationship directory or prose-only rule.
- When a skill proof suite exists, it must include `positive_activation`, `negative_activation`,
  `boundary_activation`, and `closure_validation`; missing lifecycle kinds are closeout-blocking
  proof findings.
- Treat `skill-proof-sync` as the task projection for proof coverage backlog rows. It reads the
  `skill-proof` report and must not rescan skills or duplicate activation-contract classification.
  Use the same projection for recommended high-risk relation proof rows.
- Keep classifications MECE: structural skill drift, evidence-backed new-skill candidates, and
  evidence-backed coverage gaps are separate opportunity categories. Treat meta-skill evidence as a
  separate second-order category, not as an ordinary domain-skill create request.
- Treat Chinese and English execution notes as equal evidence inputs. Normalize them into the same
  stable opportunity taxonomy rather than creating language-specific skill categories or prose-only
  backlogs.
- Treat large JSONL evidence files as append-only fact streams first. Use `skill-scan` storage audit
  output to decide whether a bounded reader, compaction rule, or query projection is warranted
  before adding a new storage engine, parser dependency, or skill.
- Treat terminal skill-system analysis as bounded governance, not a license to create a monolithic
  meta skill. Map the question through Tao, subject, contract, proof, chronicle, and evolution; then
  name the smallest SSOT or gate that should change.
- Do not call the portfolio perfect. A skill system can be closeout-clean for current gates while
  still retaining open-world gaps in future task discovery, semantic attacks, prompt-routing
  nondeterminism, and external ecosystem drift.
- Use external skill research and high-adoption GitHub projects as discovery input only. Translate
  any adopted pattern into the local SSOT surfaces: `SKILL.md`, references, interface metadata,
  activation contracts, skill proofs, and scanner rules.
- A meta skill is justified only when evidence concerns managing other skills: composition,
  evaluation, lifecycle, representation, or safety. Otherwise classify it as an ordinary skill or
  contract update.
- If a skill tells agents to install, import, or adopt third-party or external skills, it must name
  provenance, trusted-source review, pinned revisions, approval, or equivalent trust boundary.
- Meta-skill or skill-evaluation guidance must have skill proof coverage so the portfolio can prove
  the trigger, non-trigger, boundary, and closure behavior it expects from agents.
- Reference files over 100 lines must include `## Contents` near the top and stay one level below
  `references/`.
- If a public command listed by a skill fails to import, remove it from the default path or mark it
  as `--help`-gated with a validated fallback; do not present it as a normal instruction.

---

## Stop Conditions

- A skill has no distinct trigger after comparison with neighboring skills.
- The only workflow path depends on a command that cannot resolve in the current worktree.
- Activation contracts cannot prove coverage without repo-wide catch-all globs.
- Interface metadata promises a default path that the `SKILL.md` no longer supports.

---

## References

- Mechanism details and commands:
  [references/skill_evolution_reference.md](references/skill_evolution_reference.md)

[contract-skill-activation]: ../../.config/tooling/repo/skill_activation_contracts.toml
[ledger-skill-proofs]: ../../.config/tooling/repo/skill_proofs.toml
