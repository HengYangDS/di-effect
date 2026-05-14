# Delta for control-plane-coordination

---

## ADDED Requirements

### Requirement: Coordination Carriers Stay Context-Bounded

Control-plane coordination carriers MUST bound high-cardinality projections while preserving enough
metadata for operators to see when data was truncated.

#### Scenario: new Chronicle rows preview high-cardinality references

- GIVEN a Chronicle projection contains more reference values than the configured preview limit
- WHEN the projection writes `inscription_refs` or `paths`
- THEN the row MUST store only a bounded preview for that field
- AND it MUST store the full field count
- AND it MUST mark the field as truncated

#### Scenario: legacy Chronicle rows compact during loading

- GIVEN an existing Chronicle file contains legacy rows with unbounded `inscription_refs` or `paths`
- WHEN a control-plane read surface loads Chronicle rows
- THEN the returned row MUST contain bounded previews for those fields
- AND it MUST preserve full count and truncation metadata
- AND loading MUST NOT physically rewrite the Chronicle file

#### Scenario: generated board renders bounded file previews

- GIVEN a task contract contains many file paths
- WHEN generated board task views render the task
- THEN the board MUST render a bounded file preview
- AND it MUST NOT inline the full high-cardinality file list into the board carrier

### Requirement: Chronicle Physical Compaction Is Explicit And Recoverable

Physical Chronicle compaction MUST be an explicit control-plane operation that supports dry-run
inspection and archives the original file before rewriting it.

#### Scenario: dry-run reports compaction impact without rewriting

- GIVEN the shared Chronicle file contains rows that can be compacted
- WHEN an operator runs `di-effect control-plane compact --dry-run --json`
- THEN the command MUST report row counts, changed row counts, truncation counts, original bytes,
  compacted bytes, and bytes saved
- AND it MUST NOT rewrite the Chronicle file

#### Scenario: compaction archives the original before rewrite

- GIVEN the shared Chronicle file contains rows that can be compacted
- WHEN an operator runs `di-effect control-plane compact`
- THEN the command MUST write an archive copy of the original Chronicle file
- AND it MUST replace the live Chronicle with compacted rows only after the archive write succeeds

#### Scenario: compaction summary tolerates partial runtime payloads

- GIVEN the compaction runtime returns a non-mapping result or omits optional numeric summary fields
- WHEN an operator runs `di-effect control-plane compact` in plain terminal mode
- THEN the command MUST render default status and count values without failing
- AND JSON mode MUST continue to emit the raw compaction result

### Requirement: Mutating Coordination Fails Closed On Unsafe Worktree Context

Control-plane mutation readiness MUST fail closed when shared worktree context is unsafe for local
coordination mutation.

#### Scenario: peer dirty worktree blocks mutation readiness

- GIVEN a non-current linked worktree has uncommitted tracked, untracked, or staged changes
- WHEN mutating control-plane readiness is evaluated
- THEN readiness MUST report `peer_dirty_worktree`
- AND mutation MUST be blocked until the peer worktree is resolved

#### Scenario: current worktree mutation-disabled marker blocks mutation readiness

- GIVEN the current checkout contains `var/tools/control_plane/MUTATION_DISABLED.json`
- WHEN mutating control-plane readiness is evaluated
- THEN readiness MUST report `current_worktree_mutation_disabled`
- AND mutation MUST be blocked until the marker is intentionally resolved

### Requirement: Task Worktree Bootstrap Failure Disables Local Mutation

Task worktree bootstrap MUST persist a mutation-disabled marker when post-create setup fails after a
worktree has been created.

#### Scenario: post-create failure writes mutation-disabled marker

- GIVEN task worktree creation reaches the post-create setup phase
- AND the post-create setup fails
- WHEN the create command reports the failure
- THEN it MUST write `var/tools/control_plane/MUTATION_DISABLED.json` in the created worktree
- AND the marker MUST include enough failure detail for readiness and remediation surfaces
- AND the recovery command MUST be derived through the task-worktree post-create owner helper

### Requirement: Stale Presence Does Not Create Live Coordination Edges

File-backed agent presence older than the stale-presence retention threshold MUST be archived before
live coordination awareness is computed.

#### Scenario: stale presence is archived and excluded from live state

- GIVEN a file-backed presence record is older than the stale-presence retention threshold
- WHEN presence state is loaded for coordination awareness
- THEN the stale presence file MUST move under `presence/archive/`
- AND it MUST NOT create a live coordination edge
- AND the archived record MUST remain available for recovery or audit
