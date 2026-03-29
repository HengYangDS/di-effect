# OpenSpec Workflow Reference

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

- Default project-local schema:
  [`openspec/schemas/di-effect-spec-driven/`](../../../openspec/schemas/di-effect-spec-driven/)

- Shared tracked action skills: [`skills/openspec-propose/`](../../openspec-propose/SKILL.md),
  [`skills/openspec-apply-change/`](../../openspec-apply-change/SKILL.md),
  [`skills/openspec-archive-change/`](../../openspec-archive-change/SKILL.md),
  [`skills/openspec-explore/`](../../openspec-explore/SKILL.md)

- Repo-owned cross-agent workflow skill:
  [`skills/di-effect-openspec-workflow/`](../SKILL.md)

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
python -m scripts.checks.check_spec_deltas
python -m scripts.checks.check_openspec_change_completeness
python -m scripts.checks.check_openspec_taxonomy_overview
python -m scripts.maintenance.generate_openspec_routing_signals
python -m scripts.checks.check_openspec_artifact_paths
python -m scripts.maintenance.normalize_openspec_archive_layout --check
```

---

## Repo-Local Closeout Wrapper

```bash
python -m scripts.maintenance.archive_openspec_change <slug> --yes
```

Use this only as a thin composition layer: it runs official `openspec archive` first and then
reuses the existing archive cleanup routines so archived `tasks.md` state and archive paths stay
canonical.

Routing-signal generation is interpretation-only. Live `openspec/specs/<capability>/design.md`
boundary docs may publish optional historical aliases to normalize archived route history, but
those aliases remain archived-only advisory metadata. Do not create a second remapping registry,
do not rewrite archived proposals to current labels, and keep entries with no `via=` metadata
visible as explicit coverage gaps.

Run focused unit tests when validator behavior changes:

```bash
python -m pytest \
  tests/unit/scripts/test_check_spec_deltas.py \
  tests/unit/scripts/test_check_openspec_change_completeness.py
```

---

## Capability Promotion Test

Promote a candidate sub-capability into a new top-level live capability only when all
three conditions hold:

1. It has independent normative requirements.
1. It has a distinct proof or validation surface.
1. It changes on a separable cadence or has a separable owner.

If any condition fails, keep the concern inside the existing parent capability and
document the boundary in `design.md`.

---

## Closure Checklist

1. Proposal capability declarations match delta spec folders.
1. `tasks.md` checkboxes reflect the real state.
1. Live capability boundaries are still MECE.
1. Published taxonomy overview is in sync with live boundary docs.
1. Archive layout is canonical.
1. Official CLI validation and repo-local validators pass.
