# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: CI External Downloads Preserve Retryable Partial Payloads

CI external download helpers MUST use one shared repository helper with a bounded attempt budget,
resumable partial payloads, low-speed protection, temp-file staging, and non-empty output validation
before downstream extraction or transform steps consume the payload.

#### Scenario: shared download helper resumes partial payloads

- GIVEN a hosted or emulator CI helper invokes `.config/ci/scripts/download_file.sh`
- AND a previous attempt left a non-empty temporary payload for the same destination
- WHEN the next attempt starts
- THEN the helper MUST attempt to resume the partial payload before restarting the download from
  zero
- AND servers that reject resume MUST fall back to a fresh download attempt
- AND only a successful non-empty payload may replace the destination path

#### Scenario: shared download helper bounds slow external transfers

- GIVEN a hosted or emulator CI helper invokes `.config/ci/scripts/download_file.sh`
- WHEN the helper calls curl
- THEN it MUST apply connection timeout, total timeout, low-speed limit, and low-speed duration
  controls derived from repository-owned environment defaults
- AND the controls MUST remain overridable by CI runner environment variables
