# Proposal: strict-convergence-shape-modernization

## Why

At the start of this 2026-05-30 change, `di-effect repo check governance convergence-shape --strict`
was advisory and reported real modernization debt even though ordinary policy passed. The largest
residual family was old `NamedTuple` data shells in decision and governance code, which kept the
codebase below its Python 3.12 floor posture and prevented strict shape proof from becoming the
default policy lane.

## What Changes

- Replace residual governed `NamedTuple` data holders with canonical frozen value objects.
- Replace bare `pass` residue with precise semantics or remove unnecessary empty bodies.
- Route shared `--dry-run` command options through the command-surface owner.
- Reuse the canonical runtime shape normalizer instead of a local copy.
- Promote the policy catalog convergence-shape step to strict mode.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-lane-execution`: subject=convergence-shape; reuse=extend; change=policy catalog proof lanes
  close convergence-shape residue through strict mode instead of partial no-growth budgets; primary
  invariant=proof lanes must fail on governed structural residue before closeout; reason=advisory
  convergence-shape residuals let Python 3.12 modernization drift pass ordinary policy;
  facet:surface=cli,schema; facet:lifecycle=validation

## Non-Goals

- Migrating the entire CLI framework from Typer to Cyclopts.
- Promoting pydantic from optional integration surface to required runtime baseline.
- Rewriting unrelated rules or docs content.

## Impact

- Strict convergence-shape becomes an executable policy contract instead of an advisory inspection.
- Future structural residue in the scanned package, hook, and example surfaces is blocked by policy.
- The batch directly supports Python 3.12+ modernization without adding compatibility shells or new
  governance entities.
