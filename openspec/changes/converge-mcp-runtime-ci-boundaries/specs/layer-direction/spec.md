# Layer Direction Specification Delta

---

## MODIFIED Requirements

### Requirement: Assembly-internal import direction uses module dependency contracts

Governed same-assembly helper surfaces MUST expose wrapper or config-owned entrypoints when MCP,
reporting, or repo-env callers need helper behavior that lives outside their own module scope.

#### Scenario: MCP CLI crosses helper boundaries through declared runtime wrappers

- GIVEN `di-effect-tooling.mcp.cli` needs checkout-root, repo PYTHONPATH, or work-provider runtime
  probe helpers
- WHEN repository policy evaluates the same-assembly imports
- THEN those imports MUST resolve through declared `mcp.runtime` helper modules
- AND `di-effect-tooling.mcp.cli` MUST NOT import disallowed repo or work-tracking modules
  directly

#### Scenario: report helpers consume config-owned MCP client paths

- GIVEN governed CLI report builders need default MCP client config paths
- WHEN repository policy evaluates the same-assembly imports
- THEN those helpers MUST resolve through a declared config-owned helper surface
- AND report helpers MUST NOT depend on `mcp.runtime` only to obtain path defaults

#### Scenario: repo env helpers target a governed worktree catalog

- GIVEN repo env helpers need parsed git worktree rows
- WHEN repository policy evaluates the same-assembly imports
- THEN the target worktree helper MUST belong to an explicit module dependency scope
- AND the support-to-worktree edge MUST be declared in the module dependency contracts

#### Scenario: compatibility callers keep stable wrapper exports after helper refactors

- GIVEN compat validation imports `scripts.run.run_policy`,
  `di_effect_tooling.mcp.runtime.clients`, or `di_effect_stdlib.logging.core`
- WHEN runtime or config helpers move behind narrower governed wrapper surfaces
- THEN those legacy module surfaces MUST continue to expose the compatibility names that governed
  callers and tests still target
- AND the re-exported names MUST preserve environment override constants and typing fallbacks needed
  by the supported compat lanes
- AND the wrapper/import shape used to preserve those names MUST still satisfy repository public
  import contracts and static-analysis policy gates
- AND changed helper modules that stay within those governed surfaces MUST retain policy-complete
  signature/docstring metadata so hosted changed-only lint gates continue to pass after follow-on
  formatting or cleanup commits
