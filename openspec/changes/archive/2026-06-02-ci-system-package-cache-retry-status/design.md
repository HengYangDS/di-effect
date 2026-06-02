# Design

## Failure Shape

The previous helper correctly centralized apt/apk/microdnf bootstrap, but its retry wrapper read
`$?` after the `if "$@"; then ... fi` compound completed. In POSIX shell that can erase the failed
command status, which is why the remote trace printed `Command failed with status 0` after
`di_effect_ci_apt_update_strict` had rejected apt warning output.

The hosted runner also starts many slim-image jobs at once. Without repo-local apt cache paths, each
job performs a cold index fetch from Debian. A transient package-index outage can therefore fail
several independent proof lanes before repo validation starts.

## Mechanism

The shared system-package helper now:

1. captures failed command status inside the `else` branch of the retry condition;
1. stores apt list state under `var/cache/apt/lists`;
1. stores apt archives under `var/cache/apt/archives`;
1. prepares the apt cache directories before update and install;
1. treats apt fetch/index warnings as fail-closed when no restored lists exist;
1. allows package install to proceed after warning output only when a restored apt list cache is
   present.

Hosted GitLab dependency cache persists `var/cache/apt` alongside pip, uv, and Node archive caches.
The cache-surface initializer creates visible sentinels so GitLab cache upload does not warn on
empty cache directories.

## Proof

- Text contract tests assert the apt cache env, apt Dir overrides, and cache sentinel surface.
- Subprocess tests execute the shell helper with fake `apt-get` and `id` commands:

  - cold apt warning exits before install;
  - warm apt list cache permits install after warning output.

- Template sync proves `.gitlab-ci.yml` remains generated from the hosted template.
- Remote GitLab pipelines remain the final proof because the failure only appears inside hosted
  slim-image bootstrap.
