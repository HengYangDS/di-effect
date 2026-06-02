# Design

## Failure Shape

The previous change made apt warnings fail closed on cold cache, which was correct, but it did not
remove the larger dependency: every default hosted GitLab job still started from `python:3.12-slim`
and then needed Debian apt before it could even verify the checkout. When the runner had no warm apt
list cache and `deb.debian.org` was unreachable, proof lanes failed before repo-owned tests, docs,
or policy code could run.

The portability jobs passed because they already use `python:${PYTHON_VERSION}` rather than the slim
default image. That contrast shows the fix belongs in hosted bootstrap semantics, not in the Python
runtime policy.

## Mechanism

The hosted GitLab default image moves from `python:3.12-slim` to `python:3.12`. This keeps Python
3.12 as the active runtime floor while providing the minimum system tools expected by the shared
bootstrap: `git`, `curl`, `bash`, and CA certificates. The system-package helper remains available
for missing packages and emulator paths, but default hosted jobs should not need it for checkout
readiness.

Secondary helpers are adjusted to avoid reintroducing unconditional apt calls:

1. Node binary bootstrap checks for missing `curl`, CA certificates, and `gpg` before invoking the
   system-package helper.
1. ShellCheck bootstrap prefers the official Linux release archive, cached under
   `var/cache/shellcheck`, and links the binary into the stable CI bin path plus `/usr/local/bin`
   when possible.
1. Mermaid browser bootstrap remains diff-aware, but generic `.config/ci` changes no longer force
   Chromium apt installation unless Mermaid rendering configuration, implementation, or Mermaid
   Markdown content is actually selected.

## Proof

- CI surface tests assert the hosted GitLab default image, dependency cache paths, ShellCheck binary
  cache, Node conditional system-package bootstrap, and Mermaid browser selection behavior.
- Template sync proves `.gitlab-ci.yml` remains generated from the hosted template.
- ShellCheck verifies modified shell helpers.
- Remote GitLab pipelines remain the final proof because the original failure is hosted-runner
  network/bootstrap behavior.
