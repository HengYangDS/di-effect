# Delta for runtime-readiness

---

## ADDED Requirements

### Requirement: CI Runtime Bootstrap Downloads Are Bounded And Staged

Hosted and local-emulator CI bootstrap scripts MUST route external HTTPS downloads through a
repo-owned staged download boundary before package key import, archive extraction, or executable
use.

#### Scenario: transient NodeSource key fetch is retried before GPG dearmor

- GIVEN hosted GitLab or a local CI emulator needs Node/npm from the tracked `.node-version`
- WHEN the NodeSource key download fails transiently or returns an empty body
- THEN CI bootstrap MUST retry the key download with bounded attempt and timeout controls
- AND it MUST write the downloaded key to a staged file
- AND it MUST verify the staged key is non-empty before invoking GPG dearmor
- AND CI YAML MUST NOT stream `curl` output directly into `gpg`

#### Scenario: helper binary downloads are staged before extraction or use

- GIVEN hosted CI needs helper binaries such as actionlint, Taplo, shfmt, or gitleaks
- WHEN CI fetches those external release artifacts
- THEN it MUST use the repo-owned CI download helper with bounded attempt and timeout controls
- AND it MUST stage archives or binaries to a file before `tar`, `gzip`, `chmod`, or executable use
- AND CI YAML MUST NOT stream `curl` output directly into `tar` or `gzip`
