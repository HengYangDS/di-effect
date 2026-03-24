# Delta for Governance

---

## ADDED Requirements

### Requirement: Large Refactors Stay Within Recoverable Gate Scope

Large-scale repository refactors MUST be executed in batches that keep changed-only validation recoverable and auditable.

#### Scenario: Large documentation refactor exceeds autonomy budget

- GIVEN a large repository refactor that touches hundreds of files
- WHEN contributors plan the rollout
- THEN they MUST batch the work into semantic commits that stay within the active governance budget
- AND they MUST re-run the changed-only policy lane between batches to verify recovery progress

### Requirement: Blueprint Status Claims Match Verified Gate State

Blueprint status documents MUST reflect the latest verified gate outcome instead of stale success claims.

#### Scenario: Gate regression invalidates a status document

- GIVEN a blueprint status document that previously reported all gates green
- AND subsequent repository changes cause policy failures
- WHEN the regression is confirmed
- THEN the affected blueprint documents MUST be updated with the regression and recovery record
- AND they MUST not continue to claim an all-green state until the gate is verified again

### Requirement: Changed-Only Gate Scope Survives Argv Limits

Changed-only policy execution MUST preserve the actual changed-file scope for governed checks even when inline CLI argv expansion is too large to pass directly.

#### Scenario: BOM and line-ending check exceeds inline argv budget

- GIVEN a changed-only policy run with many changed files
- AND `check_bom.py` cannot receive the full target list as inline argv entries
- WHEN `run_policy.py` dispatches the BOM and line-ending gate
- THEN it MUST reuse the changed-files manifest contract to pass the real changed scope to the check
- AND the check MUST not degrade to a full-repository scan
