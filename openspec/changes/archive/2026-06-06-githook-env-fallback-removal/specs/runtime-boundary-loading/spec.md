## MODIFIED Requirements

### Requirement: Repo Runtime Scripts Delegate Through Package-Owned Canonical Surfaces

Repo runtime, proof, and hook entrypoints that need reusable behavior MUST load that behavior from
package-owned canonical surfaces under `di_effect_tooling.repo` instead of importing other scripts
as shared library modules or re-implementing duplicated policy logic inline.

#### Scenario: hook runtime env and text helpers use canonical package owners

- GIVEN git hook runtime modules need process-env merging, tools env-file resolution, or commit
  message text-line reading
- WHEN those modules resolve the helper behavior after the hook entrypoint has bootstrapped repo
  import paths
- THEN they MUST import the canonical package-owned helpers directly from
  `di_effect_tooling.repo.env` or `di_effect_stdlib.io.text`
- AND they MUST NOT preserve a `.githooks/_hook/repo/env.py` fallback implementation or forwarding
  shell
