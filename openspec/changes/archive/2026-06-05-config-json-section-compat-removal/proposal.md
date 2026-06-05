# Proposal: config-json-section-compat-removal

---

## Why

The repo has standardized CLI config sections as TOML table paths, but active config surfaces still
preserved JSON section compatibility:

- `di_effect_tooling.config.files` resolved `--config-section` against every loaded mapping,
  including JSON files.
- `doctor config` and `init` could generate JSON templates or exports nested under a config section,
  producing files that implied section-scoped JSON remained a supported invocation form.
- multiple command help surfaces still described JSON section-path compatibility.

JSON remains useful for top-level tool-native machine mappings. Keeping section-scoped JSON support
turns an old compatibility path into active behavior and keeps the CLI contract split between TOML
tables and JSON mappings.

---

## What Changes

In scope:

- Reject `--config-section` for non-TOML config files in the shared config loader.
- Keep JSON config files accepted only as top-level machine mappings.
- Reject JSON template/export generation when a config section is requested.
- Remove active CLI help wording that advertises JSON section compatibility.
- Extend residue-boundary to reject active markers that reintroduce JSON section compatibility.

Out of scope:

- Removing JSON top-level machine mapping support.
- Changing TOML table section resolution.
- Rewriting archived OpenSpec history or negative tests that preserve forbidden-surface evidence.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=canonical-config-section-format; reuse=extend; change=shared
  config loading and doctor template/export surfaces reject section-scoped JSON while preserving
  top-level JSON machine mappings; facet:surface=quality; facet:consumer=agent
- `proof-baseline`: subject=active-residue-boundary; reuse=extend; change=residue-boundary rejects
  active JSON config-section compatibility markers; facet:surface=quality; facet:consumer=agent

---

## Impact

- Affected code:

  - `di_effect_tooling.config.files`
  - `di_effect_cli.doctor.runtime.config`
  - `di_effect_cli.doctor.commands.config_command`
  - `di_effect_cli.doctor.commands.init_command`
  - active CLI config help surfaces
  - residue-boundary governance proof
  - focused config, doctor, and residue-boundary tests

- Validation:

  - focused config loader and doctor command tests
  - residue-boundary and retired-term governance proofs
  - OpenSpec validation and archive layout checks
