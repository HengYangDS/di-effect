# Proposal: Govern naming by faithfulness-first semantics

______________________________________________________________________

## Intent

Reduce naming debt by making filenames and change slugs describe the stable thing they identify
instead of editorial posture, temporary state, or frozen historical rhetoric.

______________________________________________________________________

## Scope

In scope:

- audit governed Markdown files, active OpenSpec change slugs, and script filename shells for
  naming that is semantically misleading, opaque, or historically overloaded;
- codify a shared semantic naming policy for forbidden unstable tokens, forbidden rhetorical
  shells, registered series-prefix families, and path-scoped historical exceptions;
- enforce that policy through a repository gate and align SSOT guidance with the same naming rule;
  and
- publish a repository audit summary that explains root causes, residual debt, and the prevention
  and treatment model.

Out of scope:

- a repo-wide rename blast across frozen historical documents;
- changing document body wording when the filename contract is already semantically faithful; and
- creating new ad hoc series-prefix families outside the tracked policy registration flow.

______________________________________________________________________

## Approach

Make faithfulness to object identity the primary naming rule. Separate stable names from lifecycle
metadata, register the few series families that still carry real catalog meaning, and quarantine
historical debt behind explicit path exceptions rather than allowing legacy names to keep acting as
precedent.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: change=govern governed Markdown names, active OpenSpec change slugs, and
  historical naming exceptions through a shared faithfulness-first semantic naming policy;
  facet:surface=docs,openspec,scripts

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [.config/tooling/repo/semantic_naming.toml](../../../../.config/tooling/repo/semantic_naming.toml)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/semantic_naming_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/semantic_naming_policy.py)
  - [scripts/checks/check_non_semantic_naming.py](../../../../scripts/checks/check_non_semantic_naming.py)
  - [tests/unit/di_effect_tooling/test_semantic_naming_policy.py](../../../../tests/unit/di_effect_tooling/test_semantic_naming_policy.py)
  - [tests/unit/scripts/test_check_non_semantic_naming.py](../../../../tests/unit/scripts/test_check_non_semantic_naming.py)
  - [docs/guides/reference/repo-layout.md](../../../../docs/guides/reference/repo-layout.md)
  - [docs/guides/design/design-style-guide.md](../../../../docs/guides/design/design-style-guide.md)
  - [docs/operations/notice.md](../../../../docs/operations/notice.md)
  - `var/evidence/2026-03-27-naming-ssot-audit/audit-summary.md`

- Interfaces, migrations, or operational risks:

  - New naming debt now fails through a tracked gate instead of relying on reviewer memory.
  - Frozen historical filenames remain available only through explicit path exceptions.
  - Future renames should use redirects and stable-path contracts instead of copying legacy shells
    into new defaults.

______________________________________________________________________

## Affected Specs

- [openspec/specs/document-lifecycle/spec.md](../../../specs/document-lifecycle/spec.md)
