# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Pre-commit Uses a Safe File-Scoped Fast Path

The repository pre-commit hook MUST prefer explicit file-scoped execution only when staged files do
not overlap unstaged working-tree edits, MUST narrow autofix-only retries to the auto-fixed file
set, and MUST default ordinary local commit traffic to a tracked fast-lane config with
host-preferred execution while preserving the canonical full config and Docker fallback for heavy
enforcement. When that fast-lane config is selected, the hook MUST keep hook-applied modification
detection scoped to the resolved file set instead of probing the entire repository diff surface.

#### Scenario: Ruff quality lane exposes CI-native diagnostic formats

- GIVEN hosted CI systems can consume native Ruff diagnostic formats
- WHEN the canonical Ruff quality lane runs in check mode
- THEN the lane MUST expose Ruff output-format and output-file selection through the repository
  wrapper
- AND GitHub Actions and GitLab CI environments SHOULD automatically select their native Ruff
  annotation formats for check mode without affecting Ruff format checks
- AND requested output files MUST resolve under the repository root and create their parent artifact
  directories before invoking Ruff

#### Scenario: Ruff quality lane exposes check-mode rule and fix controls

- GIVEN proof lanes need to exercise Ruff rules that are not yet safe as blocking defaults
- WHEN the canonical Ruff quality lane runs in check mode
- THEN the repository wrapper MUST expose Ruff rule selector controls for `--select`,
  `--extend-select`, and `--ignore`
- AND the wrapper MUST expose `--exit-zero` for non-blocking diagnostic collection
- AND the wrapper MUST expose `--fix` and `--unsafe-fixes` as explicit check-mode fix controls
- AND those lint-only and fix controls MUST be rejected for Ruff format mode
