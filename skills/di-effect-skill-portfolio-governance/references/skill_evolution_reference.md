# Skill Evolution Reference

---

## Contents

- [External Research Baseline](#external-research-baseline)
- [Terminal Skill-System Model](#terminal-skill-system-model)
- [Current Gap Model](#current-gap-model)
- [Evidence Inputs](#evidence-inputs)
- [Classification](#classification)
- [Automation Surface](#automation-surface)
- [Evidence Mining Semantics](#evidence-mining-semantics)
- [Meta Skill Semantics](#meta-skill-semantics)
- [Skill Proof Semantics](#skill-proof-semantics)
- [Relation Proof Priority](#relation-proof-priority)
- [Validation](#validation)
- [Stale Surface Scans](#stale-surface-scans)
- [Portfolio Quality Contract](#portfolio-quality-contract)
- [Quality Bar](#quality-bar)

---

## External Research Baseline

Use external research as discovery evidence, not repository truth. The external ecosystem currently
shows four useful signals:

1. Skills are converging on a portable folder contract: `SKILL.md` frontmatter and body for
   activation and instruction, plus optional references, scripts, and assets for progressive
   disclosure.
1. Mature skill guidance treats evaluation as a separate lifecycle activity: test realistic prompts,
   negative controls, generated artifacts, and post-edit behavior rather than judging a skill by
   prose quality alone.
1. High-adoption public skill catalogs optimize discovery, portability, and ecosystem coverage, but
   those same qualities increase supply-chain and routing ambiguity unless provenance and trust
   boundaries are local requirements.
1. Recent agent-skill research treats skill quality as empirical: task success, transfer,
   robustness, safety, and continual improvement must be measured because static skill files cannot
   prove downstream agent behavior by themselves.

Adopt only patterns that can be re-expressed through local SSOT surfaces. If a pattern cannot be
represented in `SKILL.md`, references, interface metadata, activation contracts, skill proofs, or
scanner rules, keep it as research context rather than a governed repository requirement.

---

## Terminal Skill-System Model

The terminal shape is not a larger instruction library. It is the Tao chain applied to agent
capability:

`Tao -> Subject -> Skill Contract -> Skill Proof -> Chronicle Evidence -> Evolve`

- `Tao` supplies judgment: one subject, one owner; local truth first; ruthless compaction.
- `Subject` is the governed task domain. Its MECE owner is the `subject` row in
  [`.config/tooling/repo/skill_activation_contracts.toml`][contract-skill-activation].
- `Skill Contract` is the minimum portable capability contract: `SKILL.md`, direct references,
  interface metadata, and declared composition.
- `Skill Proof` checks activation, non-activation, boundary, composition, conflict, and closure
  behavior without becoming a routing registry.
- `Chronicle Evidence` is retained execution truth: failed commands, repeated misses, drift rows,
  and concrete artifacts.
- `Evolve` changes only the owning SSOT, then re-runs proof and closure gates.

Everything else is an audit question, not a second ontology:

| Question                       | Owner or gate                                              |
| ------------------------------ | ---------------------------------------------------------- |
| Is there one primary owner?    | `skill_activation_contracts.toml`                          |
| Is loading lean and portable?  | `SKILL.md`, `references/`, interface metadata              |
| Is routing empirically tested? | `skill_proofs.toml`, `skill-proof`, `skill-proof-sync`     |
| Are new signals concrete?      | `skill-scan`, retained evidence, opportunity artifacts     |
| Is adoption bounded?           | provenance, trust-boundary scans, backend-neutral metadata |

The terminal loop is therefore short: observe evidence, classify the subject, patch the owning SSOT,
prove the route, and feed residual gaps back into opportunity artifacts. Do not claim perfection;
claim only the proof level the current evidence supports.

---

## Current Gap Model

The current repository can be closeout-clean while still not perfect. Use this gap model when a user
asks whether the skill system is complete:

| Gap class      | What is strong now                                      | Residual risk                                      |
| -------------- | ------------------------------------------------------- | -------------------------------------------------- |
| Structure      | Frontmatter, references, interfaces, and proof shape    | Passing shape checks can still hide weak semantics |
| Routing        | Primary ownership, composition, and proof cases         | Model routing remains probabilistic                |
| Discovery      | Evidence mining and opportunity projection              | Future tasks and ecosystem shifts are open-world   |
| Safety         | Trust-boundary scans and provenance requirements        | Malicious instructions can be semantically subtle  |
| Self-evolution | Closeout gates and task projections prevent known drift | No loop can prove it found every next skill        |

The dialectical conclusion is:

- More automation is necessary because manual review misses drift, stale commands, and repeated
  evidence patterns.
- More automation is insufficient because skills affect agent judgment, and judgment cannot be fully
  reduced to local file shape.
- The stable target is therefore not "perfect skills"; it is "bounded self-evolution with explicit
  residual risk, evidence thresholds, rollback paths, and no split authority."

When prioritizing the next improvement, prefer the smallest gap that can be turned into a local gate
or skill proof. Defer broad philosophical claims unless they change a concrete SSOT surface.

---

## Evidence Inputs

Use concrete signals before changing the skill portfolio:

- Current tracked portfolio: [`skills/README.md`](../../README.md), `skills/*/SKILL.md`,
  `skills/*/agents/interface.yaml`, and
  [`.config/tooling/repo/skill_activation_contracts.toml`][contract-skill-activation].
- Execution friction: repeated user corrections, stale command failures, missing pre-reads,
  ambiguous routing, wrong-skill triggers, routing corrections, stale or decaying skill guidance,
  and quality-gate loops.
- Runtime evidence when present: `var/tools/control_plane/events.log`,
  `var/evidence/**/assumptions.json`, test summaries, coverage summaries, and skill opportunity
  artifacts under `var/artifacts/skills/`.

---

## Classification

| Action   | Use when                                                                 | Required closure                                                             |
| -------- | ------------------------------------------------------------------------ | ---------------------------------------------------------------------------- |
| `update` | Existing skill is useful but stale, too soft, too broad, or missing flow | Patch `SKILL.md`, references, interface prompt, and activation row as needed |
| `create` | Repeated evidence shows an uncovered domain with distinct workflow       | Add skill folder, canonical interface, sidecar metadata, README entry, row   |
| `retire` | Skill is redundant, misleading, or no longer maps to tracked surfaces    | Confirm no live references need it, then remove skill, README entry, and row |
| `split`  | Skill mixes unrelated triggers or forces noisy routing                   | Keep common policy small and move domain mechanics into narrower skills/refs |

Do not retire from a single weak signal. Mark the candidate, search current references, and remove
only after the second pass confirms the workflow is obsolete.

---

## Automation Surface

Skill-opportunity automation is optional evidence, not a substitute for checking the tracked skill
files directly. Before running apply-like automation, verify the public leaf surfaces:

```bash
di-effect repo opportunity skill-proof --help
di-effect repo opportunity skill-proof-sync --help
di-effect repo opportunity skill-scan --help
di-effect repo opportunity skill-tune-weights --help
di-effect repo opportunity skill-tune-sync-policy --help
di-effect repo opportunity skill-sync --help
```

If the `opportunity` group is absent or any leaf command fails because its module mapping is stale,
stop using automation output for the current decision. Treat current active skill files and
activation contracts as primary evidence. Patch active skill guidance immediately so it no longer
presents the broken command as a normal path; patch the command registry/runtime mapping only in a
feature-delivery slice that owns the deleted or renamed module.

When the command surface resolves, use the conservative loop:

```bash
di-effect repo opportunity skill-tune-weights
di-effect repo opportunity skill-scan
di-effect repo opportunity skill-tune-sync-policy
di-effect repo opportunity skill-sync --apply --provider control_plane
```

Review `var/artifacts/skills/opportunities.md`, `opportunities.json`, and `opportunity_tasks.json`
before patching skills.

`skill-sync` task rows preserve the source opportunity and route evidence-backed meta/new-skill or
contract-gap rows back to `di-effect-skill-portfolio-governance` as `owner_skill`. Meta-skill
evidence rows should already name `di-effect-skill-portfolio-governance` in their `skill` field and
carry the bounded family in `meta_skill_kind`; do not treat meta families such as `evaluate` as
automatic skill names to create. Review retained `sources`, `meta_skill_kind`, and
`recommended_action` before choosing `update`, `create`, `retire`, `split`, or no-op.

---

## Evidence Mining Semantics

`di-effect repo opportunity skill-scan` has one local responsibility: produce deterministic
opportunity rows from the tracked skill portfolio and concrete execution evidence. Keep that scanner
as the SSOT for skill-opportunity artifacts instead of adding separate scripts or chat-local
backlogs.

The scanner reads the active skill portfolio and uses
[`.config/tooling/repo/skill_activation_contracts.toml`][contract-skill-activation] as the coverage
authority. It also projects that authority into the `coverage_matrix` section of `skill-scan`
JSON/Markdown output so subject owners and required scope coverage can be inspected without creating
a parallel routing registry. It also mines bounded evidence inputs:

- `var/evidence/**` text, Markdown, JSON, JSONL, and log files.
- `var/system/chronicle.jsonl` through a bounded recent row projection of text-bearing fields.
- `var/evidence/ci/remote-pipelines.events.jsonl` structured remote CI scheduler observations.
- `var/tools/control_plane/events.log` when present.
- `var/reports/hooks/pre-commit.events.jsonl` and `var/reports/hooks/pre-push.events.jsonl` when
  present.
- `var/artifacts/skills/history/**` historical skill-opportunity JSON snapshots.

When `di-effect repo opportunity skill-scan` writes the current JSON and Markdown reports, it also
writes one timestamped JSON snapshot under `var/artifacts/skills/history/`. `--check` remains
read-only and does not create history. Opportunity history is bounded to the most recent retained
snapshots, and evidence mining reads only that recent opportunity snapshot window. This keeps the
chronicle loop local and ignored while giving future scans a retained input that is not the live
regenerated `opportunities.*` output.

Treat append-only JSONL as a fact stream, not as a prompt-sized document or a general query store.
Scanner consumers should use canonical JSON helpers and streaming or row+byte-bounded reads,
preserving only compact source detail in opportunity rows. Approved large JSONL evidence streams
should be parsed as bounded row and byte windows, not reconstructed as whole-file text before
classification.

`skill-scan` includes a read-only evidence storage audit for JSONL streams under `var/system`,
`var/evidence`, `var/reports`, and `var/tools`, excluding cache, temp, and test residue. The audit
is not a second backlog: it records stable size classes, known stream role, query strategy, tail
sample byte limit, and recommended action in the same opportunity report. Known append-only streams
such as Chronicle, remote CI pipeline observations, hook timing events, policy timings, and MCP
events stay `bounded` when they have declared row+byte-bounded tail/stream readers, and routine
appends should not make tracked skill artifacts drift. Large unclassified `var/evidence/*.jsonl`
streams become an `evidence_existing_skill` row for `di-effect-skill-portfolio-governance` with
exact file and tail-sample sizes so the next task classifies the stream owner or adds a bounded
reader/projection before mining it further. MCP smoke event streams under
`var/tools/mcp/**/mcp_servers/events.jsonl` are part of the bounded MCP service-evidence family; do
not let routine growth of those local runtime facts create a storage projection task. Control-plane
server runtime events under `var/tools/control_plane/mcp_servers/events.jsonl` are not service
evidence by path shape alone; if that stream grows large before it has a bounded reader, compaction
rule, or projection, keep it as a portfolio-owned storage classification opportunity.

Chronicle remains the judged execution record. JSONL is still the right write-side primitive for
append-only local facts when the operation is append, stream, tail, compact, or audit. Add a query
projection such as SQLite or DuckDB only after repeated evidence shows a stable need for random
access, joins, or long-window analytics that streaming/tail helpers cannot satisfy.

If a faster JSON backend such as `orjson` is available, it must enter through the existing stdlib
optional dependency path and canonical JSON helper APIs. Do not import it directly in scanner or
Chronicle consumers, do not make it required without profiling evidence, and do not add a second
JSON parsing API.

It classifies evidence rows separately from structural portfolio drift:

| Category                  | Issue                       | Signal                                                                                                                                          | Action bias                                      |
| ------------------------- | --------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------ |
| `portfolio_contract`      | structural drift            | Missing frontmatter, stale command text, missing reference link, or interface mismatch                                                          | Patch the existing skill or contract             |
| `evidence_new_skill`      | `unmapped_skill_invocation` | Evidence mentions an unknown `$di-effect-*` / `$openspec-*` token or explicit `missing skill: <name>` marker                                    | Evaluate create/update candidate with examples   |
| `evidence_contract_gap`   | `uncovered_path_evidence`   | Two or more evidence sources mention the same repo path with no activation-contract match                                                       | Update coverage or split/create a narrower skill |
| `evidence_meta_skill`     | `meta_skill_evidence`       | Evidence concerns managing, evaluating, composing, or securing other skills; `skill` is the portfolio owner and `meta_skill_kind` is the family | Evaluate as second-order portfolio mechanism     |
| `evidence_existing_skill` | existing skill residual     | Structured evidence names a concrete residual whose primary owner already exists                                                                | Patch the existing skill, proof, or mechanism    |

Concrete text residuals can also route to existing skills when the owner is already clear. Repeated
local Vale/prose output is a `di-effect-quality-gate-triage` residual, not a reason to create a Vale
skill. GitLab project-facing gaps such as missing Wiki visibility, Unverified status, or missing
README, LICENSE, CI/CD, CHANGELOG, or CONTRIBUTING visibility route to
`di-effect-repo-infrastructure-governance`, not to a new project-surface skill.

Evidence mining is language-tolerant for the repository's operating language. It recognizes English
and Chinese markers for unknown skills, meta-skill candidates, routing misses, trigger errors,
negative controls, skill lifecycle drift, skill representation gaps, and skill safety/supply-chain
signals. Keep the taxonomy English and machine-stable (`compose`, `evaluate`, `lifecycle`,
`represent`, `safety`) even when evidence text is Chinese; the output category is the SSOT-facing
classification, not a translation layer.

The repeated-source rule is intentional: a single uncovered path mention is usually routing noise,
while two independent evidence sources justify a backlog row. Unknown namespaced `$di-effect-*` or
`$openspec-*` invocations are already explicit user or runtime intent and can surface after one
source, but they still require human validation before creating a skill. Generic shell or template
variables such as `$path`, `$provider`, and `$branch` do not count as skill invocations unless an
explicit missing-skill marker names the candidate.

Explicit missing-skill markers may use shorthand, but the scanner normalizes them before reporting
new-skill rows. If a bare name matches an existing namespaced skill, the existing canonical skill
wins and no new-skill row is emitted. If the active portfolio is fully namespaced and a bare unknown
repo-skill candidate appears, the scanner reports it under the repository `di-effect-*` namespace.
Subject-first explicit markers such as `skill gap: <name>`, `skill needed: <name>`, and
`技能缺口：<name>` follow the same extraction and normalization path. Keep this bounded to machine-shaped
candidate names; generic discovery-gap prose remains meta-skill evidence. Chronicle `note` and
`notes` fields are both valid bounded evidence carriers; treat singular `note` as another compact
text field rather than a reason to read the full Chronicle stream.

Do not feed the live `var/artifacts/skills/opportunities.*` output back into the same scan. Use
history snapshots or concrete execution evidence so the loop discovers new signals rather than
amplifying its previous output.

Do not mine generated policy artifacts such as `var/evidence/**/governance-facts-*.json`,
`manifest.json`, or `policy-gates.log` as skill evidence. They can quote activation obligations or
changed file text and would otherwise amplify scanner and proof commands into false opportunities.

Routing near-misses such as wrong-skill triggers, activation misses, and routing corrections map to
the `evaluate` meta-skill family. Skill decay signals such as stale skills, reference drift, and
command drift map to the `lifecycle` family. Keep those signals in the bounded taxonomy rather than
creating an open-ended meta-skill category for every phrasing variation.

Generic discovery-loop gaps such as "new skill discovery" or "skill self-discovery" also map to the
`evaluate` family. Do not infer an ordinary new-skill candidate unless the evidence names an
explicit missing skill. The opportunity row should preserve the matched discovery phrase as compact
source detail so follow-up tasks can distinguish a concrete discovery-loop residual from broad
skill-system commentary.

Successfully recovered remote scheduler incidents are evidence, not open skill-growth work. When a
retained remote CI row records the original stale `created` posture plus a concrete recovery action
and `recovered_status=success`, keep the fact for Chronicle-backed analysis but do not project a
live skill opportunity. Reopen only when later evidence again shows an unresolved residual.

Hook timing rows are evaluated narrowly. The scanner parses the approved hook timing files as JSONL
and treats only the latest parseable top-level budget posture in each file as current residual
evidence. A hook timing file maps to `evidence_existing_skill` for `di-effect-quality-gate-triage`
when that latest row has top-level `budget_exceeded` equal to boolean `true`, because active
feedback-loop latency is first a quality-gate selection and execution-cost residual. Earlier budget
overruns remain Chronicle facts but do not stay live as skill opportunities after a later in-budget
hook event. Hook timing rows without a top-level budget overrun stay silent, including nested
diagnostics or textual tokens.

When a live hook timing overrun includes a full-policy stage duration and retained bounded policy
timing rows contain a matching full-policy observation, preserve compact policy timing context in
the source detail. Include wall time, cache mix, executed count, and the slowest executed policy
steps so follow-up work can distinguish cache posture, broad step cost, and concentrated slow checks
without loading full JSONL history or policy logs. If no timing row matches the hook stage duration,
keep only the hook budget detail rather than attaching stale policy timing evidence.

If the matched policy timing row also contains slow cache-hit steps, preserve them as bounded
`slowest_cached` detail. A cache hit that spends seconds in fingerprint or preflight probes is
diagnostic overhead evidence, not proof that the feedback loop is already optimized.

Do not route hook timing residuals to the skill-portfolio meta-skill owner unless the same retained
source independently names a skill routing, proof, lifecycle, representation, safety, or explicit
meta-skill issue. Timing budget evidence alone should harden the existing quality-gate workflow
before creating, splitting, or renaming skills.

Remote CI scheduler rows are also evaluated narrowly. The scanner parses
`var/evidence/ci/remote-pipelines.events.jsonl` as JSONL and treats only the last parseable remote
CI observation in file order as unresolved residual evidence. A row maps to
`evidence_existing_skill` for `di-effect-ci-runtime-parity-diagnosis` only when it reports
`scheduler_residual`, `manual_retry_required`, `retry_required`, `retry_attempted`, or a stuck
`created` / `waiting_for_resource` state. Clean observations that appear after residual rows in file
order close those residuals in the same file. Stale GitLab `created` observations should include
assignment facts such as `created_job_count`, `null_runner_job_count`, and
`null_queued_duration_job_count` plus stuck age or an explicit residual boolean; those facts remain
source detail for the existing CI runtime parity skill instead of creating a separate scheduler
skill.

---

## Meta Skill Semantics

Meta skills are second-order workflow contracts. They do not primarily operate on a product domain;
they operate on the skill system itself. Keep them rare and explicit because a bad meta skill can
distort routing across the whole portfolio.

Classify meta-skill evidence into one of these MECE families before creating or changing a skill:

| Family      | Signal                                                                  | Typical closure                                                    |
| ----------- | ----------------------------------------------------------------------- | ------------------------------------------------------------------ |
| `compose`   | Agents struggle to choose, order, or combine multiple applicable skills | Add composition rules, conflict resolution, or a narrow router     |
| `evaluate`  | Skill behavior cannot be forward-tested or measured repeatably          | Add proof prompts, negative controls, expected pre-reads, or gates |
| `lifecycle` | Skills need split, merge, retire, migrate, or version decisions         | Patch lifecycle policy, archive path, or split/retire checklist    |
| `represent` | Skills need structured inventory, schema, manifest, or metadata         | Extend machine-readable contracts without duplicating prose truth  |
| `safety`    | Skill loading, trust, injection, or supply-chain concerns appear        | Add trust boundaries, source provenance, or unsafe-reference gates |

Use `meta skill: <name>` only for an explicit second-order candidate. If the evidence says “create a
database skill,” that is ordinary `evidence_new_skill`; if it says “create a skill evaluator,” it is
`evidence_meta_skill`.

Do not let meta skills become catch-alls. A retained meta skill must still name its trigger,
authority order, non-goals, validation path, and stop conditions.

---

## External Skill Provenance

Treat external skill adoption as a supply-chain boundary, not ordinary documentation. If a skill
instructs agents to install, import, or adopt third-party skills, marketplace entries, GitHub repo
paths, or `$CODEX_HOME/skills` content, the same skill must define the trust boundary: provenance,
trusted-source review, pinned revision, approval path, checksum, or allowlist.

`di-effect repo opportunity skill-scan` emits `external_skill_without_trust_boundary` when a skill
mentions external skill sources without the trust boundary terms above. Keep this structural scan
separate from evidence-backed `evidence_meta_skill` safety candidates: the former fixes unsafe
tracked guidance, while the latter proposes new second-order safety work from retained evidence.

---

## Interface Sidecar Metadata

`skills/<skill>/agents/interface.yaml` is the host-facing skill interface, and
`skills/<skill>/agents/interface.yaml.meta.toml` is its tracked machine-doc sidecar. Keep the
sidecar next to the interface file, and keep `schema_ref` pointed at
`resources/schema/docos/skill-interface.schema.json` so DocOS and skill opportunity checks agree on
the schema authority.

`di-effect repo opportunity skill-scan` emits `missing_interface_meta` when the sidecar is absent
and `interface_meta_schema_mismatch` when `schema_ref` points elsewhere. This is a structural
tracked-skill issue, not an evidence-backed candidate: fix the sidecar in the same slice as the
interface change.

---

## Skill Proof Semantics

`.config/tooling/repo/skill_proofs.toml` is the single skill-proof ledger for retained skills. It is
not a routing registry and must not duplicate the activation coverage SSOT in
[`.config/tooling/repo/skill_activation_contracts.toml`][contract-skill-activation]. Use it when a
skill has second-order impact, repeated routing ambiguity, high-risk boundaries, or evidence that
trigger accuracy needs repeatable proof.

Keep each proof suite MECE and keyed by its owning skill:

| Case kind                | Meaning                                                      | Required proof                                   |
| ------------------------ | ------------------------------------------------------------ | ------------------------------------------------ |
| `positive_activation`    | A realistic prompt should activate the skill                 | `expected_skills` includes the suite skill       |
| `negative_activation`    | A neighboring prompt should not activate the skill           | `forbidden_skills` includes the suite skill      |
| `boundary_activation`    | A prompt sits near another skill or workflow boundary        | Expected or forbidden skills name the boundary   |
| `composition_activation` | A prompt should activate one primary skill plus support      | `expected_primary_skill` names the suite skill   |
| `conflict_resolution`    | A prompt could route wrongly and must choose a primary owner | `expected_primary_skill` names the suite skill   |
| `closure_validation`     | A skill edit has deterministic commands or evidence to close | `validation_commands` names the closure commands |

When a proof suite exists, the positive, negative, boundary, and closure case kinds are mandatory.
`skill-scan` emits a `proof_missing_required_case_kind` opportunity for an incomplete suite, and
`di-effect repo opportunity skill-proof --fail-on-findings` treats the same gap as a failing
closeout finding. This makes lifecycle coverage a machine gate rather than a documentation
convention.

Composition and conflict cases stay in the suite owned by the expected primary skill. Do not create
separate relationship files unless the behavior becomes too large for a single proof ledger.

The suite may also name `expected_pre_reads`, `stop_conditions`, and `acceptance` statements when
they clarify the proof surface. Keep those fields behavioral; do not copy full `SKILL.md` prose into
the proof ledger.

`di-effect repo opportunity skill-scan` validates proof suites when they are present and requires a
suite when active skill guidance talks about meta skills, skill evaluation, trigger accuracy,
negative controls, or forward tests. This keeps high-blast-radius skill governance testable without
forcing every small domain skill to carry a premature harness.

`di-effect repo opportunity skill-proof` is the static runner for present proof suites. It writes
`var/artifacts/skills/proof_report.json` and `var/artifacts/skills/proof_report.md`, resolves
declared validation commands against the public command plane, checks referenced skills and pre-read
paths, and reports pass/warn/fail case status without executing prompt text or arbitrary commands.
Use `--fail-on-findings` in closeout gates so failing findings become a non-zero command outcome.

The same report includes portfolio coverage rows for every tracked skill. `covered` means a proof
suite exists, `required` means skill text contains skill-proof guidance that must be covered,
`recommended` means activation contracts show high-impact governed scope, and `optional` means no
current static signal requires a harness. Treat recommended rows as the prioritized backlog for
future proof suites; they are warnings, not closeout blockers.

`di-effect repo opportunity skill-proof-sync` projects only `proof_coverage_required` and
`proof_coverage_recommended` coverage findings plus relation proof findings from the latest
skill-proof JSON report into `var/artifacts/skills/proof_tasks.json`. Run `skill-proof` first so the
projection uses current coverage and relation evidence. Keep this separate from `skill-sync`:
structural skill drift and evidence-backed new-skill candidates come from `opportunities.json`,
while proof backlog comes from `proof_report.json`.

---

## Relation Proof Priority

`may_coactivate`, `supports`, and `excludes` remain activation-contract relations. Skill proofs are
only behavioral evidence that a declared relation has been exercised.

Use these proof priorities:

| Priority      | Relation surface                         | Closeout behavior                                          |
| ------------- | ---------------------------------------- | ---------------------------------------------------------- |
| `required`    | Declared `supports` or `excludes`        | Missing proof emits `proof_relation_uncovered` warning     |
| `recommended` | High-risk declared `may_coactivate` pair | Missing proof emits `proof_relation_recommended` warning   |
| `optional`    | Other declared `may_coactivate` pairs    | Listed for visibility without creating proof backlog noise |

High-risk `may_coactivate` classification is derived from the activation-contract rows, not a side
registry. A pair becomes recommended when either condition is true:

- Both endpoints share all broad risk factors: coordination or guard broadcast, broad validation
  blast radius, and governance path scope.
- The endpoints have overlapping activation `path_globs`, such as a broad subtree path and a child
  subtree path that can match the same changed file.

Path-overlap priority is intentionally conservative. It does not replace routing judgment or the
activation contract; it marks same-file coactivation as a proof-worthy relation because primary and
supporting ownership must be demonstrated before closeout.

Composition cases prove `may_coactivate` from the primary/supporting pair and prove `supports` from
the supporting skill to the primary skill. Conflict cases prove `excludes` for the selected primary
skill. Keep those cases in the primary owner's suite so relation proof stays DRY and the activation
contract remains the SSOT.

---

## Validation

Run the smallest checks that prove the touched surfaces:

```bash
di-effect control-plane check skill-activation --working-tree-scope
di-effect repo opportunity skill-proof --check --fail-on-findings
di-effect control-plane check backend
di-effect docs check fast
di-effect docs check governance naming
di-effect docs check governance registry-validation
```

Use `skill-activation` for routing and stale globs, `backend` for canonical agent-facing surfaces,
and docs checks for Markdown/reference edits. Prefer `docs check fast` only when it imports cleanly;
otherwise use reachable governance checks and record the fast-doc command-plane blocker.

---

## Stale Surface Scans

Prefer the productized governance gates before ad hoc `rg` scans when editing skill text, activation
contracts, command examples, or role/profile references:

```bash
di-effect repo check policy command-literals --changed-only
di-effect repo check governance work-tracking-convergence
di-effect control-plane check skill-activation --working-tree-scope
```

Use focused scans only as supplemental discovery when a new stale token is not yet covered by a
gate:

```bash
rg -n "quick_validate|python\\s+-m\\s+scripts|workflow/execution|repo/skill_discovery|repo/opportunity/cli/skill" skills .config/tooling/repo/skill_activation_contracts.toml
rg -n "agentic-team-legacy|external-tracker-provider|di_effect_tooling\\.mcp|bootstrap-agentic-workspace" skills .config/tooling docs/operations
rg -n "seat|fixed|1 human \\+ 1 coordinator \\+ 6|6 core|2 expansion" skills docs/operations .config/tooling/control_plane/team
```

Finding a token is not automatically a bug: archived docs and historical diagnostics may retain old
terms. Active skills, activation contracts, runbooks, and bootstrap guides must not present stale
surfaces as current instructions.

---

## Portfolio Quality Contract

Every retained skill should have these properties:

| Property             | Required proof                                                                     |
| -------------------- | ---------------------------------------------------------------------------------- |
| Distinct trigger     | Frontmatter names the task shape and excludes neighboring skills where needed      |
| Authority order      | Body says which repo surfaces or upstream CLIs win when guidance conflicts         |
| Lean loading         | `SKILL.md` carries only core workflow; detailed mechanics sit in references        |
| Reference navigation | `## References` links each bundled reference or declares `No bundled references`   |
| Validation path      | At least one deterministic command or explicit blocker path proves the surface     |
| Stop conditions      | The skill says when to pause, reroute, repair commands, or retire the workflow     |
| Interface alignment  | Frontmatter name, trigger description, and default prompt share one skill identity |
| Activation coverage  | Contract row has tracked globs, pre-reads, phase rules, and closure artifacts      |

Do not optimize wording before these properties are true.

---

## Quality Bar

- Frontmatter descriptions stay trigger-focused and concise.
- `SKILL.md` carries the core workflow; detailed mechanics live in references.
- Every `SKILL.md` has an explicit `## References` section.
- If `references/` exists, every bundled reference is linked from `SKILL.md` and stays one level
  below the directory.
- If `references/` does not exist, the skill states `No bundled references` and names the live
  authority source instead.
- Reference files over 100 lines include `## Contents` near the top.
- Frontmatter `name` matches the skill directory, `description` includes `Use when` trigger
  guidance, and the canonical interface prompt starts `default_prompt` with `Use $<skill-name>`.
- Command examples must be public `di-effect ...` surfaces and must match current `--help`.
- Activation `path_globs` must match tracked paths; no row should point at deleted packages.
- Interface prompts must match the updated workflow.
- New skills need a distinct trigger, a repeatable workflow, and a validation path.
- Retirement decisions need a second pass over live references, activation contracts, interface
  prompts, and runbook mentions.

[contract-skill-activation]: ../../../.config/tooling/repo/skill_activation_contracts.toml
