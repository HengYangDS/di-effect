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

#### Scenario: large command-plane smoke lanes use dynamic batch worker sizing

- GIVEN a full CLI smoke proof lane has many command-plane entries to probe
- WHEN the host has enough CPU capacity and the target set is larger than the medium-scope threshold
- THEN the lane MAY choose a dynamic default worker count from current CPU capacity, reserved host
  capacity, a large-scope worker cap, and the selected entry count
- AND the default MUST remain capped by target count
- AND an explicit lane environment override MUST still take precedence
- AND small and medium target sets MUST keep conservative worker caps

#### Scenario: command-plane smoke probes may reuse worker runtimes

- GIVEN a CLI smoke proof lane checks multiple command-plane entries without a per-entry timeout
- WHEN the lane can group command-plane help probes into worker chunks
- THEN it MAY initialize the command-plane runtime once per worker process and run multiple probes
  in that process
- AND non-command-plane entries and timeout-bound runs MUST keep isolated subprocess execution
- AND the worker MUST preserve probe isolation by restoring cwd and environment state around each
  command and by capturing both text output and binary stream buffer writes
- AND batch worker errors MUST fall back to isolated entry checks without changing ordered result
  collation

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

#### Scenario: AST prefilters only skip impossible imports, private access, or authority usage

- GIVEN a governance scanner parses Python files only to inspect imports or private attribute access
- OR it parses Python files only to inspect canonical authority wrapper usage
- WHEN a file does not contain the syntax token family required for any possible diagnostic
- THEN the scanner MAY skip AST parsing for that file
- AND the token family MUST be broad enough to include every supported diagnostic form
- AND files containing possible diagnostics MUST still flow into the existing AST rule logic

#### Scenario: repeated module and ownership lookups are indexed per scan

- GIVEN a governance scanner repeatedly resolves package ownership, module scope, or imported target
  module metadata for many files
- WHEN the lookup inputs are stable for a single scanner invocation
- THEN the scanner MAY build a per-run lookup index or cache for those inputs
- AND the cache MUST preserve existing diagnostics and policy allowlist semantics
- AND changed files, explicit path scopes, and full scans MUST all use the same lookup semantics

#### Scenario: full pydoclint directory scans use package-batched execution

- GIVEN a pydoclint proof lane receives broad directory targets for a full scan
- WHEN scoped target caching is not eligible for those original directory targets
- THEN the lane MAY expand the directories into concrete Python file targets for execution
- AND it SHOULD batch those files by package so host-scaled workers can run independent pydoclint
  subprocesses
- AND cache eligibility MUST still be decided from the original targets before expansion
