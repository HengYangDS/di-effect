# Design: Faithfulness-first naming governance

______________________________________________________________________

## Context

The repository already converged on syntactic consistency, but not on semantic consistency.
Evidence collected under `var/evidence/2026-03-27-naming-ssot-audit/` shows:

- `docs/` is overwhelmingly kebab-case (`516` files) with a small number of structured exceptions
  such as ADR sequences, `README.md`, and one tracked `CHANGELOG.md`;
- seven prefix families (`adr`, `dec`, `aar`, `bp`, `co`, `eco`, `ir`) already behave as implicit
  catalogs, but only some still communicate clear meaning; and
- high-frequency words such as `plan`, `report`, `overview`, `baseline`, and `current` appear in
  many paths, which means naive keyword bans would create false positives and collapse legitimate
  artifact types together with real naming debt.

The real failure was not casing. The real failure was that several SSOT surfaces drifted on the
semantic rule itself: some guidance treated numbered series prefixes as a general convention, some
scripts enforced only casing, and historical filenames with `current`, `final`, `full-picture`, or
`perfect-design` kept leaking the idea that rhetorical or temporal wording was acceptable.

______________________________________________________________________

## Decisions

### Make stable object identity the primary naming rule

Filenames and change slugs must name the durable thing they identify. Lifecycle state, freshness,
ownership, and review cadence move to metadata, registries, lifecycle containers, redirects, or
stable-path contracts. This is the core prevention rule because it removes the incentive to encode
temporary editorial intent in the path.

### Register series-prefix families instead of allowing free-form proliferation

The repository keeps a machine-readable registry for the few series-prefix families that still have
real catalog meaning. Each family declares:

- the prefix token;
- the canonical roots where the prefix is meaningful;
- the meaning of the family; and
- whether the family is canonical or frozen.

This lets the repository keep existing catalog series without turning numbered prefixes into a
general naming habit.

### Treat historical debt as explicit exceptions, not as precedent

Some historical filenames cannot be renamed immediately because they are part of audit bundles,
blueprint bundles, or compatibility surfaces. Those paths are recorded as exact exceptions in
`.config/tooling/repo/semantic_naming.toml` with a reason plus the narrow tokens or patterns they
are allowed to retain. The exception list is path-scoped so frozen debt does not silently widen the
default rule.

### Enforce semantics by surface class

Different surfaces need different strictness:

- governed Markdown files: enforce forbidden unstable tokens, forbidden rhetorical shells, and
  registered series-prefix scope;
- active OpenSpec change slugs: enforce forbidden unstable tokens and rhetorical shells so change
  names stay faithful to the contract they modify; and
- script and automation filenames: block only the unambiguous opaque shells such as `planning02` and
  `p5-p6` to avoid false positives on implementation-oriented file names.

This keeps the gate precise enough to be trusted.

### Keep audit evidence separate from policy and current truth

The raw scan outputs stay under `var/evidence/2026-03-27-naming-ssot-audit/`. SSOT docs explain the
rule, policy files encode the enforcement inputs, and evidence files justify why the rule exists.
That separation prevents yet another naming truth surface from emerging.

______________________________________________________________________

## Validation

- `python -m scripts.checks.check_non_semantic_naming`
- `python -m scripts.checks.check_doc_naming`
- `python -m scripts.checks.check_doc_filename_casing`
- `python -m pytest --no-cov tests/unit/di_effect_tooling/test_semantic_naming_policy.py tests/unit/scripts/test_check_non_semantic_naming.py`
