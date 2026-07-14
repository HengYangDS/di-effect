# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Command-Plane Proof Execution Uses Explicit Changed-Scope Gates

Repository-local proof execution MUST run through registered command-plane tools and explicit
changed-scope sources. It MUST NOT require a standalone universal-gate command surface to plan or
execute proof sets.

#### Scenario: changed-scope proof commands retain explicit scope and policy attribution

- GIVEN an operator materializes changed-scope governance facts with
  `di-effect repo changed-scope materialize-governance-facts --working-tree-scope`
- AND runs `di-effect policy run --mode fast --governance-facts-manifest <manifest>`
- WHEN proof commands select policy and test gates from the command-plane registry
- THEN the selected changed-scope source MUST remain explicit in the command payload or
  governance-facts manifest
- AND selected proof obligations MUST remain attributable to the governing principles or policy
  contracts that selected them
- AND execution MUST fail closed when no explicit changed-scope source is available

#### Scenario: commit-root materialization excludes deleted target paths

- GIVEN commit-root changed-scope materialization resolves a target commit containing additions,
  copies, modifications, renames, type changes, and deletions
- WHEN it derives the selected target-side paths for governance-fact materialization
- THEN it MUST include only additions, copies, modifications, renames, and type changes
- AND it MUST exclude deleted paths because they are absent from the target tree
- AND remaining selected paths MUST continue through the existing activation-contract coverage
  validation without a deletion-specific exception

#### Scenario: pre-push planning retains deletions while governance facts use target paths

- GIVEN a pre-push update contains a deleted path together with target-side changes
- WHEN the hook resolves changed paths for planning and governance-fact materialization
- THEN policy and CI-template planning MUST retain the raw push path set, including deletions
- AND governance-fact materialization MUST use a target-side scope that excludes deleted paths
- AND the hook MUST fail before semantic proof when raw scope is known but target-side governance
  scope cannot be resolved
