# OpenSpec Governance Reference

---

## Contents

- [Canonical Surfaces](#canonical-surfaces)
- [Official Commands](#official-commands)
- [Repo-Local Validation](#repo-local-validation)
- [Archive Closeout](#archive-closeout)
- [Capability Promotion Test](#capability-promotion-test)
- [Closure Checklist](#closure-checklist)

---

## Canonical Surfaces

- Live current truth: [`openspec/specs/`](../../../openspec/specs/README.md)
  (`openspec/specs/<capability>/spec.md`)
- Optional boundary map: [`openspec/specs/`](../../../openspec/specs/README.md)
  (`openspec/specs/<capability>/design.md`)
- Active change: [`openspec/changes/`](../../../openspec/changes/README.md)
  (`openspec/changes/<slug>/`)
- Archive: [`openspec/changes/archive/`](../../../openspec/changes/archive/)
  (`openspec/changes/archive/<date-slug>/`)
- Default project-local schema: [`openspec/schemas/di-effect-spec-driven/`][schema-openspec-driven]
- Shared tracked action skills:
  [`skills/openspec-change-propose/`](../../openspec-change-propose/SKILL.md),
  [`skills/openspec-change-apply/`](../../openspec-change-apply/SKILL.md),
  [`skills/openspec-change-archive/`](../../openspec-change-archive/SKILL.md),
  [`skills/openspec-change-explore/`](../../openspec-change-explore/SKILL.md)
- Repo-owned cross-agent workflow skill: [`skills/di-effect-openspec-governance/`](../SKILL.md)

---

## Official Commands

```bash
openspec list --json
openspec status --change <slug> --json
openspec instructions proposal --change <slug> --json
openspec instructions specs --change <slug> --json
openspec instructions design --change <slug> --json
openspec instructions tasks --change <slug> --json
openspec instructions apply --change <slug> --json
openspec schema which di-effect-spec-driven
openspec schema validate di-effect-spec-driven
openspec validate <slug>
openspec validate --all --strict
openspec archive <slug> --yes
openspec update --force
```

---

## Repo-Local Validation

```bash
di-effect repo openspec check spec-deltas
di-effect repo openspec check change-completeness
di-effect repo openspec taxonomy check
di-effect repo openspec routing-signals
di-effect repo openspec check artifact-paths
di-effect repo openspec archive-layout --check
```

---

## Archive Closeout

```bash
openspec archive <slug> --yes
di-effect repo openspec official archive <slug> --yes
di-effect repo openspec archive-layout --check
```

Use official `openspec archive` semantics first. The repo-local `official` command is only a
command-plane delegation surface for the same CLI, and `archive-layout --check` validates the
resulting archive shape.

Routing-signal generation is interpretation-only. Live `openspec/specs/<capability>/design.md`
boundary docs may publish optional historical aliases to normalize archived route history, but those
aliases remain archived-only advisory metadata. Do not create a second remapping registry, do not
rewrite archived proposals to current labels, and keep entries with no `via=` metadata visible as
explicit coverage gaps.

Run focused unit tests when validator behavior changes:

```bash
python -m pytest \
  tests/unit/di_effect_tooling/repo/openspec_spec/cli/test_openspec_commands.py -k spec_deltas \
  tests/unit/di_effect_tooling/repo/openspec_spec/cli/test_openspec_commands.py -k change_completeness
```

---

## Capability Promotion Test

Promote a candidate sub-capability into a new top-level live capability only when all three
conditions hold:

1. It has independent normative requirements.
1. It has a distinct proof or validation surface.
1. It changes on a separable cadence or has a separable owner.

If any condition fails, keep the concern inside the existing parent capability and document the
boundary in `design.md`.

---

## Closure Checklist

1. Proposal capability declarations match delta spec folders.
1. `tasks.md` checkboxes reflect the real state.
1. Live capability boundaries are still MECE.
1. Published taxonomy overview is in sync with live boundary docs.
1. Archive layout is canonical.
1. Official CLI validation and repo-local validators pass.

[schema-openspec-driven]: ../../../openspec/schemas/di-effect-spec-driven/
