# Rules System

Purpose: define the repository rule kernel, authority order, entrypoints, and mutation discipline.
Rules are an execution interface over higher-authority facts; they are not a second policy store.

---

## First Principles

- Rules compile authority into behavior. A rule is valid only when it changes loading, mutation,
  validation, closeout, or escalation.
- Tao owns judgment, compression, and boundary. Rules are executable projections of Tao, never a
  peer constitution.
- SSOT/ADR/config/manifest payloads own facts. Rules own activation order, stop conditions, and how
  agents obey those facts.
- One concern has one rule home. If two rule files say the same thing, keep the stronger operational
  form and replace the other with a pointer.
- Headings are authority boundaries: H1 names the file contract, H2 names governed rule surfaces, H3
  names local subcases, and H4+ means the surface is carrying too much hierarchy.
- Machine-readable authority beats prose. Link to JSON, TOML, schema, registry, or runbook payloads
  instead of restating their contents.
- Link text is part of the rule interface. Use labels that identify the target role, such as
  `Authority`, `Evidence`, `Stop`, `schema`, `registry`, `runbook`, `implementation`, or `proof`;
  never hide a rule dependency behind generic `source` or `reference` link text. The generic-label
  and suggested-role inputs are governed by the
  [native Markdown policy](../.config/tooling/repo/doc_native_markdown.toml).
- Missing or deleted baseline artifacts mean zero accepted debt. Do not recreate baseline,
  allowlist, exemption, or compatibility-shim surfaces from rules.

---

## Tao Alignment

Rules obey the Tao chain:

```text
tao -> subject -> contract -> ir -> transition -> inscription -> chronicle -> evolve
```

- Resolve the governed subject and owner before creating a new surface.
- Mutate only canonical owner truth or an approved realization of that owner truth.
- Use `OpenSpec` inside the transition layer; do not promote it into a peer kernel anchor.
- Treat Chronicle/evidence as the record of what happened, and normative sources as the record of
  what was intended.
- When evidence and intent disagree, treat the disagreement as a governed defect and compact the
  lower layer.
- Apply the same rule kernel to both rails: system governance and `di-effect` capability delivery.

---

## Authority Order

<!-- DOC-AUTO: rules_authority_order -->

| Order | Authority          | Resolution                                                                                                                        |
| ----- | ------------------ | --------------------------------------------------------------------------------------------------------------------------------- |
| 1     | Tao source         | [Tao source text](../system/tao.md)                                                                                               |
| 2     | SSOT and decisions | [Docs Index](../docs/README.md), [ADR Index](../docs/decisions/adr/adr-index.md), [DEC Index](../docs/decisions/dec/dec-index.md) |
| 3     | Machine policy     | [Doc metadata](../docs/_meta/), [Repo policy](../.config/tooling/repo/), tracked schemas/manifests                                |
| 4     | Rules              | [Rules System](README.md)                                                                                                         |
| 5     | Local conventions  | package, tool, or team-local notes                                                                                                |

<!-- /DOC-AUTO -->

If authorities conflict, obey the highest authority and fix the lower projection in the same change
when it is in scope.

---

## Rule Kernel

Every durable rule must answer this record:

<!-- DOC-AUTO: rules_rule_kernel -->

| Field     | Requirement                                                                   |
| --------- | ----------------------------------------------------------------------------- |
| Authority | Link to the SSOT, ADR/DEC, schema, TOML, JSON, or runbook that owns the fact. |
| Trigger   | State the exact event that activates the rule.                                |
| Action    | State the required behavior in imperative form.                               |
| Evidence  | Name the command, file, artifact, or gate proving compliance.                 |
| Stop      | Name the failure condition that blocks mutation, closeout, or projection.     |

<!-- /DOC-AUTO -->

Delete or demote any rule that cannot fill this record. Convert repeated misses into a schema,
policy check, directive payload, or runbook gate before adding more prose.

Reference links inside rules follow the same record: the visible label must say which field or role
the target satisfies. A link labeled only `source` or `reference` is not an executable rule
reference.

---

## Coverage Contract

Rules are complete enough only when every governed repo surface can answer:

<!-- DOC-AUTO: rules_coverage_contract -->

| Axis       | Required Resolution                                                                     |
| ---------- | --------------------------------------------------------------------------------------- |
| Subject    | Which semantic subject owns this file, command, doc, package, skill, tool, or artifact? |
| Contract   | Which SSOT, ADR/DEC, schema, TOML, JSON, manifest, or runbook defines its obligations?  |
| Transition | Which OpenSpec/worktree/control-plane path mutates it?                                  |
| Evidence   | Which gate, artifact, event, or Chronicle record proves the transition?                 |
| Stop       | Which condition blocks mutation, projection, closeout, or publication?                  |

<!-- /DOC-AUTO -->

The machine owner also types each row with `contract_kinds`, `transition_kind`, `evidence_kinds`,
and `stop_kind`. These tokens are not prose labels; they are the closed coverage taxonomy in
[`surface_roles.toml`][registry-surface-roles].

Surface matrix: this table is a checked projection of
[`.config/tooling/repo/meta/surface_roles.toml`][registry-surface-roles]. Update that ontology owner
first; then update this table as its human execution view.

<!-- repoos:surface-coverage:start -->

| Surface                                                                                     | Subject            | Contract                                                                                          | Transition                                                            | Evidence                                                                                                                                                              | Stop                                                                                  |
| ------------------------------------------------------------------------------------------- | ------------------ | ------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| .                                                                                           | repo.policy        | README.md; .config/tooling/repo/root_artifacts.toml                                               | root control edit -> root-artifact gate -> docs gate                  | di-effect repo check artifacts root; di-effect docs check fast                                                                                                        | root artifact drift, unowned bootstrap change, or root control file escaping policy   |
| .aiassistant                                                                                | repo.collaboration | AGENTS.md; rules/agents/agents.md                                                                 | host guidance projection edit -> guide contract check                 | di-effect control-plane check guide                                                                                                                                   | host wrapper root becoming truth, stale projection, or parallel agent guidance        |
| .gitlab                                                                                     | repo.proof         | .gitlab/merge_request_templates/Default.md; .config/tooling/repo/gitlab_branch_governance.toml    | remote review template edit -> GitLab branch governance gate          | di-effect repo branch gitlab-governance                                                                                                                               | remote review projection drift, branch-role conflict, or unsupported publication path |
| .gitlab-ci-local                                                                            | repo.proof         | .config/ci/README.md; .config/tooling/repo/ci_template_consistency.toml                           | local CI emulator state edit -> CI template or pipeline proof         | di-effect ci templates sync --check; di-effect ci pipeline --mode full                                                                                                | local CI state becoming truth, stale emulator contract, or unproved pipeline mutation |
| system                                                                                      | repo.kernel        | system/tao.md; system/routing.toml                                                                | OpenSpec change -> task/\* worktree -> control-plane closeout         | di-effect repo ontology generate --check; di-effect control-plane check guide                                                                                         | kernel truth conflict, missing Tao alignment, or unowned routing change               |
| openspec                                                                                    | repo.openspec      | openspec/changes/README.md; openspec/config.yaml                                                  | openspec/changes -> task/\* worktree -> archive or closeout           | openspec validate --strict; di-effect repo openspec check spec-deltas                                                                                                 | change lifecycle drift, missing spec delta, or unarchived completed transition        |
| openspec/specs                                                                              | repo.capability    | openspec/specs/README.md; openspec/specs/families.toml                                            | openspec/specs -> proposal delta -> proof gate                        | openspec validate --strict; di-effect repo openspec check capability-profiles                                                                                         | capability truth drift, duplicate family ownership, or missing requirement delta      |
| docs/decisions/adr/accepted                                                                 | repo.docs          | docs/decisions/adr/adr-index.md; docs/README.md                                                   | ADR proposal -> accepted decision -> generated index                  | di-effect docs check fast; di-effect docs artifacts control --check                                                                                                   | decision conflict, stale index, or architecture change without accepted ADR           |
| docs/decisions/dec/accepted                                                                 | repo.policy        | docs/decisions/dec/dec-index.md; docs/README.md                                                   | DEC proposal -> accepted decision -> generated index                  | di-effect docs check fast; di-effect docs artifacts control --check                                                                                                   | process decision conflict, stale index, or policy change without accepted DEC         |
| .config                                                                                     | repo.policy        | .config/README.md; .config/tooling/repo/config_layout.toml                                        | .config owner edit -> policy check -> artifact projection             | di-effect repo check config layout; di-effect docs artifacts control --check                                                                                          | unowned machine policy, malformed config, or config/docs projection drift             |
| .config/tooling/repo                                                                        | repo.policy        | .config/tooling/repo/README.md; .config/tooling/repo/meta/surface_roles.toml                      | policy TOML edit -> repo policy gate -> generated control view        | di-effect repo check governance agent-directives; di-effect repo ontology generate --check                                                                            | second policy owner, prose-only exception, or missing policy gate                     |
| .config/tooling/repo/meta                                                                   | repo.policy        | .config/tooling/repo/meta/README.md; .config/tooling/repo/meta/surface_roles.toml                 | repo ontology edit -> strict ontology validation -> compiled views    | di-effect repo ontology generate --check                                                                                                                              | missing surface coverage, invalid plane, or derived view drift                        |
| docs/\_meta                                                                                 | repo.docs          | docs/\_meta/contracts.toml; docs/\_meta/registry.toml                                             | DocOS metadata edit -> docs artifact control                          | di-effect docs artifacts control --check; di-effect docs check fast                                                                                                   | metadata drift, generated catalog mismatch, or docs-domain control escaping scope     |
| rules                                                                                       | repo.kernel        | rules/README.md; .config/tooling/repo/agent_guide_contract.toml                                   | rule interface edit -> guide contract check -> guideline bundle       | di-effect control-plane check guide; di-effect docs bundle-guidelines --check                                                                                         | parallel rule truth, missing contract field, or prose-only exception                  |
| AGENTS.md                                                                                   | repo.collaboration | AGENTS.md; .config/tooling/repo/agent_guide_contract.toml                                         | host entrypoint edit -> guide contract check                          | di-effect control-plane check guide                                                                                                                                   | host wrapper root becoming truth, stale canonical surface, or branch-role drift       |
| .github                                                                                     | repo.proof         | .github/CODEOWNERS; .config/tooling/repo/ci_template_consistency.toml                             | remote review policy edit -> CI/template consistency gate             | di-effect ci templates sync --check; di-effect docs check fast                                                                                                        | remote projection drift, owner mismatch, or unsupported branch role                   |
| .gitlab-ci.yml                                                                              | repo.proof         | .gitlab-ci.yml; .config/tooling/repo/ci_template_consistency.toml                                 | CI projection edit -> hosted/local CI validation                      | di-effect ci templates sync --check                                                                                                                                   | CI template drift, noncanonical job surface, or unproved pipeline mutation            |
| .githooks                                                                                   | repo.runtime       | .githooks/README.md; .config/tooling/repo/execution_boundary.toml                                 | hook runtime edit -> hook policy gate -> scoped proof                 | di-effect repo check boundaries execution; di-effect test run --no-coverage --no-report -- tests/unit/di_effect_tooling/repo/hooks -q -o addopts=''                   | alias shell, private boundary leak, or hook behavior without focused proof            |
| packages                                                                                    | repo.capability    | packages/README.md; .config/tooling/repo/module_dependency_contracts.toml                         | package edit -> changed-scope policy -> tests                         | di-effect repo check dependencies module-contracts; di-effect test run                                                                                                | public contract drift, duplicate owner module, or missing focused proof               |
| packages/di-effect-tooling/src/di_effect_tooling/repo/commands                              | repo.runtime       | .config/tooling/repo/command_literals.toml; docs/guides/reference/runbook-registry.md             | command action edit -> command registry projection -> runbook proof   | di-effect repo check policy command-literals; di-effect docs check fast                                                                                               | noncanonical public invocation, direct-module guidance, or stale registry             |
| packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/acceptance/problem_triggered | repo.proof         | .config/tooling/repo/action_profile_contracts.toml; docs/guides/reference/autonomous-execution.md | acceptance action edit -> action profile contract -> focused tests    | di-effect repo check governance action-profile-contracts; di-effect test run --no-coverage --no-report -- tests/unit/di_effect_tooling/repo/autonomy -q -o addopts='' | acceptance action without profile contract or missing problem-triggered proof         |
| packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/snapshots/daily         | repo.runtime       | .config/tooling/repo/action_profile_contracts.toml; docs/guides/reference/runbook-registry.md     | workflow action edit -> action profile contract -> runtime proof      | di-effect repo check governance action-profile-contracts; di-effect test run --no-coverage --no-report -- tests/unit/di_effect_tooling/repo/runtime -q -o addopts=''  | runtime action without profile contract, stale schedule semantics, or missing proof   |
| docs                                                                                        | repo.docs          | docs/README.md; docs/\_meta/registry.toml                                                         | doc edit -> registry/catalog sync -> docs gate                        | di-effect docs check fast; di-effect docs artifacts control --check                                                                                                   | unregistered doc, stale generated index, or docs replacing policy owner               |
| docs/\_generated                                                                            | repo.docs          | .config/tooling/repo/artifacts.toml; .config/tooling/repo/meta/projection_contracts.toml          | canonical input edit -> artifact generator -> check projection        | di-effect docs artifacts control --check; di-effect repo ontology generate --check                                                                                    | manual generated-view edit, stale projection, or generated view treated as truth      |
| skills                                                                                      | repo.collaboration | skills/README.md; .config/tooling/repo/skill_activation_contracts.toml                            | skill/interface edit -> skill activation check -> changed-scope proof | di-effect control-plane check skill-activation --working-tree-scope                                                                                                   | untracked skill authority, stale interface, or missing activation obligations         |
| examples                                                                                    | repo.capability    | examples/README.md; docs/README.md                                                                | example edit -> docs/example proof -> changed-scope gate              | di-effect docs check fast; di-effect test run                                                                                                                         | example-only API truth, stale sample, or untested runnable path                       |
| tools                                                                                       | repo.runtime       | tools/README.md; .config/tooling/repo/tool_stack_registry.toml                                    | tool shell edit -> tool-stack registry gate -> runtime proof          | di-effect repo check runtime tool-stack-drift; di-effect docs check fast                                                                                              | unregistered tool shell, host-specific truth, or missing runtime proof                |
| tools/mcp                                                                                   | repo.mcp           | tools/mcp/README.md; .config/tooling/repo/skill_activation_contracts.toml                         | MCP bridge edit -> MCP render/smoke gate -> docs projection           | di-effect repo check mcp render; di-effect control-plane check guide                                                                                                  | MCP profile drift, local host secret leak, or bridge behavior without smoke proof     |
| resources                                                                                   | repo.capability    | resources/README.md; .config/tooling/repo/resource_rules.toml                                     | resource edit -> resource schema gate -> registry projection          | di-effect resources check; di-effect resources locations; di-effect resources uris                                                                                    | unregistered resource, schema drift, or resource pack becoming code owner             |
| tests                                                                                       | repo.proof         | tests/README.md; .config/tooling/repo/diff_coverage.toml                                          | proof edit -> focused pytest/policy gate -> closeout evidence         | di-effect test run; di-effect repo check quality diff-coverage                                                                                                        | missing focused proof, hidden waiver, or test-only behavior change                    |
| var                                                                                         | repo.runtime       | var/system/chronicle.jsonl; .config/tooling/repo/artifacts.toml                                   | runtime event/artifact emission -> Chronicle/evidence record          | var/system/chronicle.jsonl; var/evidence/; var/reports/; var/artifacts/                                                                                               | manual state truth, missing evidence lineage, or generated state committed as owner   |

<!-- repoos:surface-coverage:end -->

If a surface cannot resolve across these five axes, add or fix the SSOT/machine owner before adding
more prose rules.

---

## Header Grammar

<!-- DOC-AUTO: rules_header_grammar -->

| Level | Meaning                         | Stop                                                                         |
| ----- | ------------------------------- | ---------------------------------------------------------------------------- |
| H1    | One file-level contract         | Multiple H1s or H1 used as narrative decoration                              |
| H2    | Governed rule surface           | H2 that repeats another file's owner or mixes unrelated concerns             |
| H3    | Local subcase inside one H2     | H3 used to hide a second rule owner                                          |
| H4+   | Not allowed in tracked rules    | Split, flatten to bullets/tables, or move reference data to a reference page |
| Table | Closed taxonomy or decision map | Free-form table that duplicates TOML, JSON, schema, or runbook truth         |

<!-- /DOC-AUTO -->

Use the shallowest structure that preserves the contract. A heading is justified only when it
changes activation, ownership, stop behavior, or reference lookup.

---

## Placement Taxonomy

<!-- DOC-AUTO: rules_placement_taxonomy -->

| Surface                                 | Owns                                                                                                | Must Not Own                                           |
| --------------------------------------- | --------------------------------------------------------------------------------------------------- | ------------------------------------------------------ |
| [Agent Guide](agents/agents.md)         | agent entrypoint, protocol taxonomy, worktree discipline, autonomy, coordination, active directives | architecture facts, command registries, package policy |
| [Development Guidelines](guidelines.md) | engineering decision interface and stable thresholds                                                | volatile commands, generated inventories, version pins |
| [Guidelines Index](guidelines/)         | engineering decision surfaces, rationale, compact examples, reference pages                         | duplicate SSOT policy or historical migration plans    |
| [Lint Policy Rules](lint/README.md)     | lint schemas and custom prose rules                                                                 | tracked debt baselines or tool configs                 |
| [Docs Index](../docs/README.md)         | SSOT policy, runbooks, ADR/DEC rationale, registries                                                | chat-local operating defaults                          |
| [Repo policy](../.config/tooling/repo/) | machine-enforced repo policy facts                                                                  | explanatory prose-only rules                           |

<!-- /DOC-AUTO -->

The lowercase root activation filename is prohibited. The neutral host activation entrypoint is
[Agent Entry Points](../AGENTS.md), and the rules-based agent entrypoint lives in
[Agent Guide](agents/agents.md).

---

## Entry Points

<!-- DOC-AUTO: rules_entry_points -->

| Audience      | Entrypoint                              |
| ------------- | --------------------------------------- |
| Agents        | [Agent Guide](agents/agents.md)         |
| Hosts/tooling | [Agent Entry Points](../AGENTS.md)      |
| Humans        | [Development Guidelines](guidelines.md) |
| Lint/CI       | [Lint Policy Rules](lint/README.md)     |

<!-- /DOC-AUTO -->

---

## Coordination

- Control-plane coordination is the standard protocol; see
  [Agent Coordination](agents/protocol/coordination.md).
- Coordination runtime state lives under `var/tools/control_plane/`.
- Active directive metadata is projected through
  [agent manifest](../docs/_meta/agent_manifest.json); do not treat host-specific wrapper roots as
  coordination authority.

---

## Change Discipline

1. Classify the change: agent protocol, engineering decision rule, lint schema/style, or SSOT
   projection.
1. Update the machine or SSOT owner first when the change alters policy facts, thresholds, governed
   paths, commands, or public contracts.
1. Update rules only as the execution interface: loading order, trigger, action, evidence, and stop
   condition.
1. Remove parallel wording from every lower-authority file touched by the change.
1. Run the narrow rule-surface gates: guideline link checks, bundle check when guideline content
   changes, agent-guide contract checks when agent entrypoints change, directive checks when
   directives change, and lint/schema checks when [Lint Policy Rules](lint/README.md) changes.

Do not land rule changes that create a second source of truth, expand an exception budget, or make a
retired surface look supported.

[registry-surface-roles]: ../.config/tooling/repo/meta/surface_roles.toml
