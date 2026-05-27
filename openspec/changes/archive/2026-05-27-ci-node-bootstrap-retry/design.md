# Design: CI Node Bootstrap Retry

---

## Context

The failed hosted job proves the runner could start, checkout the repository, restore caches,
install Python dependencies, and execute the command plane. The failure is isolated to a remote
HTTPS dependency fetch during NodeSource setup. A retry succeeded for the same commit, which means
the repository state and job script after the key fetch were not the failing subject.

The deeper mechanism defect is not NodeSource alone. CI YAML had repeated direct downloads and
streaming pipes. That violates the evidence loop because a network failure is reported as a
downstream tool parse failure, and each CI surface owns a slightly different copy of the same
bootstrap behavior.

---

## Goals / Non-Goals

**Goals:**

- Keep CI bootstrap Linux-container local and simple.
- Share one bounded download primitive across hosted and emulator CI scripts.
- Stage external downloads before consumers read them.
- Preserve fail-closed behavior for invalid or empty downloads.
- Keep `.node-version` as the Node version authority.

**Non-Goals:**

- Do not replace NodeSource with a new provider in this batch.
- Do not add OPA/Rego, a CI wrapper framework, or a package mirror.
- Do not convert CI YAML into generated shell monoliths.
- Do not weaken gates or add exception budgets.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official new change`
  - `di-effect repo openspec official validate`
  - `di-effect repo openspec official archive`

- Repo-local extensions retained:

  - CI template projection remains owned by the repo command plane.
  - The GitLab local and `act` emulator surfaces remain proof tools, not remote CI substitutes.
  - Runtime-readiness owns the bootstrap contract because the failure is environmental and
    runner/runtime-facing rather than a docs semantic failure.

- Rejected parallel workflow:

  - A new CI framework, external registry, or policy engine is unnecessary. The missing primitive is
    a small staged download boundary that the existing CI surfaces can call.

---

## Decisions

- Extract `.config/ci/download_file.sh` as the single repo-owned external download primitive for CI
  scripts.
- Extract `.config/ci/install_node_from_nodesource.sh` as the NodeSource apt/keyring owner.
- Retry `apt-get update/install` in NodeSource setup because those steps also depend on external
  package metadata and archives.
- Keep the scripts POSIX `sh` compatible because GitLab Docker and local emulator shells are the
  runtime contract.
- Keep downloaded helper archives under `var/tmp/ci` so generated tool binaries remain under
  `var/tools/ci/bin` and temp payloads remain disposable.

---

## Risks / Trade-offs

- Risk: A real provider outage spends extra seconds retrying. Mitigation: retries are bounded and
  timeout-controlled.
- Risk: A non-empty but corrupt archive still reaches `tar` or `gzip`. Mitigation: the consumer now
  sees a stable file path and fails with the artifact name; checksum or pinning can be added in a
  separate evidence-backed change if repeated evidence justifies it.
- Risk: Script extraction adds two files. Mitigation: it removes repeated bootstrap fragments across
  hosted GitLab, generated GitLab, hosted GitHub, GitLab local, and local `act`.

---

## Migration Plan

- Add the shared download and NodeSource scripts.
- Replace raw CI YAML downloads with script calls.
- Sync generated hosted CI projections.
- Add focused tests for helper behavior and YAML shape.
- Run template sync, focused tests, OpenSpec validation, docs checks, emulator proof, and
  changed-scope policy.

---

## Open Questions

- None.
