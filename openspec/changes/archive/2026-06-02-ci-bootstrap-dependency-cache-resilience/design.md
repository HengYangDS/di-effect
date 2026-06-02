# Design

## Owner Boundary

The change stays inside `.config/ci/scripts/` and the generated hosted CI template surface. Those
files already own hosted and emulator bootstrap behavior. Adding a custom runner image, a second
template source, or a prose-only runbook would split the proof lane instead of hardening it.

## Failure Shape

The hosted runner starts from `python:3.12-slim`. That image does not guarantee `git`, CA certs, or
Node. The previous GitLab global bootstrap ran:

```sh
apt-get update
apt-get install -y --no-install-recommends ${missing_packages}
```

directly in YAML. Debian `apt-get update` can return success while warning that index files failed
to download. The following install then fails with `Unable to locate package git`.

Node was worse: Node-consuming jobs installed Node through NodeSource apt on every job, and the 37
MB `.deb` download was not covered by the repo dependency cache. A cold or unstable network made
unrelated docs/precommit/architecture lanes fail before their repo proof started.

## Mechanism

The new `install_system_packages.sh` helper:

1. accepts package names as arguments;
1. applies a bounded retry budget across apt/apk/microdnf;
1. runs apt update through a strict wrapper that treats `Failed to fetch` and
   `Some index files failed` warnings as retryable failures;
1. installs apt packages with bounded acquisition retries and timeouts.

The Node installer now:

1. resolves Node major from `.node-version` unless `NODE_MAJOR` overrides it;
1. downloads `SHASUMS256.txt` from the official Node distribution path;
1. resolves the Linux arm64/x64 `.tar.gz` binary archive for that major;
1. stores the archive under `var/cache/node`;
1. verifies the archive with `sha256sum -c`;
1. extracts it under `var/tools/ci/node`;
1. links `node`, `npm`, and `npx` into `var/tools/ci/bin`, with `/usr/local/bin` links when the
   container is root and the path is writable;
1. falls back to NodeSource apt only when the binary-cache path cannot provide the requested major.

Hosted GitLab dependency cache now persists `var/cache/node`, and the existing cache-surface helper
seeds that directory with a visible sentinel alongside pip and uv.

## Proof

- Unit tests assert that GitLab hosted and emulator surfaces use the shared package installer
  instead of raw apt update/install.
- Unit tests assert that the Node installer uses official archive cache, checksum verification, and
  stable CI bin links before NodeSource fallback.
- Template sync proves `.gitlab-ci.yml` remains generated from the hosted template.
- Remote GitLab pipelines are the final proof because the defect was exposed only on hosted runner
  bootstrap.
