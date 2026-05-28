## MODIFIED Requirements

### Requirement: Kernel Convergence Slices Use Blocking Changed-Scope Proof

Kernel convergence slices MUST run changed-scope and closeout blocking proof for encoding, markdown,
package deployment, package metadata, strict Python quality, and governed residue before broader
structural folding continues.

#### Scenario: strict Python modernization blocks convergence closeout

- GIVEN a kernel-convergence slice touches governed Python code
- AND the strict Ruff lane reports a Python 3.12-safe modernization residual such as `UP032`
- WHEN `di-effect policy run --profile kernel-convergence-closure` runs
- THEN the closure proof MUST fail before the batch is considered converged
- AND maintainers MUST apply the canonical Python modernization before retrying closure
