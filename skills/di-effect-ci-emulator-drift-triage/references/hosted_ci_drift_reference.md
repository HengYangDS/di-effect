# Hosted CI Drift Reference

---

## Closeout Gate Order

Run these gates in this order for hosted CI bootstrap or emulator drift fixes:

```bash
di-effect docs format markdown --check <changed-markdown-files>
di-effect docs check content markdown-line-breaks --no-cache <changed-markdown-files>
di-effect ci gitlab-local --pipeline-file .config/ci/gitlab-ci.local.yml --job ci_fast
di-effect ci act --job ci-fast
di-effect ci templates sync --target github,gitlab --check --require-present
di-effect docs sync registry --check
di-effect docs artifacts control --check
di-effect docs auto-blocks --check
di-effect docs normalize markdown reference-breaks --check <changed-markdown-files>
di-effect repo check portability py36 --changed-only
di-effect test changed --working-tree-scope --fallback none --fast --no-coverage --no-cov-fail
```

Run focused tests only after the first failing gate has been classified and the shared mechanism has
been patched.

Use the changed Markdown paths for `<changed-markdown-files>`. If this check reports paths, run
`di-effect docs format markdown` or `di-effect docs normalize markdown line-breaks` on the reported
paths before rerunning emulators.

## Failure Record

Capture these fields before changing strategy:

- Command and exit code.
- First failing emulator step or policy/test node.
- Interpreter path evidence, especially `python=...` from command-plane or MCP smoke output.
- Whether the workspace is a copied checkout, synthetic git baseline, or primary/task worktree.
- For GitLab local: the relevant `.gitlab-ci-local/output/<job>.log` excerpts.
- For GitHub `act`: the failing step output and the exact `act` workflow/job.
- Next smallest rerun command and why it proves the mechanism.

## Root-Cause Patterns

Prefer mechanism fixes for these patterns:

| Symptom                                                          | Mechanism to inspect                                                                |
| ---------------------------------------------------------------- | ----------------------------------------------------------------------------------- |
| Empty changed scope in emulator                                  | Host governance facts transport and copied workspace baseline                       |
| MCP dependency missing in hosted Python                          | MCP smoke client re-exec and repo-local MCP venv selection                          |
| MCP smoke `deadline exceeded` after venv re-exec                 | Outer smoke deadline must include init, list-tools, and tool-call time              |
| Startup `sitecustomize` noise during pip or venv bootstrap       | Optional startup hook imports and dependency timing                                 |
| Hosted gitleaks says no hook exists in stage `manual`            | Align full pre-commit config selection, templates, and local CLI stage              |
| Hosted policy passes, then `var/tmp/ci/bin/di-effect` is missing | Keep CI command-plane bootstrap and helper binaries under stable `var/tools/ci/bin` |
| Test fails only in `act` checkout                                | Thin git history, `HEAD~1` assumptions, or host-specific optional deps              |
| Generated docs/policy drift late in CI                           | Command-plane sync/check for generated artifacts                                    |
| Hosted docs reports auto blocks out of date                      | Run `di-effect docs auto-blocks` and keep `--check` in local closeout               |
| Hosted docs reports reference-break normalization                | Run `di-effect docs normalize markdown reference-breaks` before closeout            |
| Py36 gate catches new test syntax                                | Use typing-compatible annotations in governed paths                                 |

Remote verification is separate from local emulator proof. It requires an allowed submit branch
push; do not publish task or integration branches.
