# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Governance Proof Lanes Preserve Semantics While Pruning Runtime Cost

Repository governance proof lanes that process many independent files MUST be able to use
machine-scaled process chunking, cached runtime setup, and conservative content prefilters when
those optimizations preserve stable diagnostics, cache controls, and command entrypoints.

#### Scenario: full file-local proof lanes use dynamic host-scaled chunks

- GIVEN a full governance proof lane has many independent file-local checks to run
- WHEN the host supports the required process start method and the target set is large enough to
  amortize process-pool overhead
- THEN the lane MAY split work into ordered process-owned chunks sized from the current machine
- AND it MUST cap worker count by the selected file count and support an explicit environment
  override for that lane
- AND it MUST fall back to serial execution for small target sets or unsupported process contexts

#### Scenario: startup-bound subprocess proof lanes may use mixed worker sizing

- GIVEN a full governance proof lane spends meaningful wall time starting short-lived subprocesses
- WHEN the host has enough CPU capacity and the target set is larger than the medium-scope threshold
- THEN the lane MAY choose a dynamic default worker count above CPU-minus-reserve sizing
- AND the default MUST remain capped by target count
- AND an explicit lane environment override MUST still take precedence
- AND small and medium target sets MUST keep conservative worker caps

#### Scenario: cached runtime setup preserves diagnostics

- GIVEN a proof lane repeatedly formats or analyzes files through an expensive runtime dependency
- WHEN the dependency imports or configuration can be reused safely inside the same process
- THEN the lane MAY cache those runtime handles and configuration reads
- AND changed configuration files MUST invalidate cached options through path or stat-derived cache
  tokens
- AND diagnostics and formatted output MUST remain equivalent to the uncached path

#### Scenario: content prefilters only skip impossible matches

- GIVEN a governance scanner applies expensive line-level checks
- WHEN a file contains none of the rule-specific trigger tokens required for any possible issue
- THEN the scanner MAY skip deeper line-level pattern matching for that file
- AND the prefilter MUST be conservative enough that files containing possible diagnostics still
  flow into the existing rule logic
