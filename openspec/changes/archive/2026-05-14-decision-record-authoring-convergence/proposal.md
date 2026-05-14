# Decision Record Authoring Convergence

## Why

ADR and DEC now share one frontmatter schema, generated artifact contract, and family-symmetry gate,
but the authoring surface was still incomplete. Operators could update existing records and refresh
generated artifacts, while record creation, supersession, archive movement, boundary classification,
and real Version History validation still relied on manual memory.

That split kept ADR and DEC mechanisms asymmetric in practice even after the layout was made
symmetric.

## What Changes

In scope:

- Complete the ADR/DEC authoring command surface with `new`, `supersede`, `archive`, and `check`.
- Mechanize ADR/DEC boundary classification and Version History semantic validation.
- Make family symmetry validate README/template command and quality-gate coverage.

Out of scope:

- Changing the substance of any accepted ADR or DEC ruling.
- Publishing task or integration branches.
- Cleaning unrelated existing worktrees or branches.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=decision-record-lifecycle; reuse=extend; change=complete ADR/DEC
  authoring, boundary, family-symmetry, and Version History governance; facet:surface=docs,cli

## Impact

- Adds public `di-effect docs decision` lifecycle commands.
- Adds `di-effect docs check quality decision-boundary`.
- Replaces the previous no-op `version-history` quality check with semantic table validation.
- Updates ADR/DEC README, templates, operating model, tests, policy, and generated inventories.
