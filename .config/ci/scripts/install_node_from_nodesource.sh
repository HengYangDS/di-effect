#!/bin/sh
set -eu

if ! command -v apt-get >/dev/null 2>&1; then
  echo "NodeSource bootstrap requires apt-get on Linux container runners." >&2
  exit 1
fi

if [ -n "${NODE_MAJOR:-}" ]; then
  node_major="${NODE_MAJOR}"
else
  node_major="$(cat .node-version)"
fi
node_major="${node_major#v}"

case "${node_major}" in
  '' | *[!0-9]*)
    echo "Node major version must be numeric; got '${node_major}'." >&2
    exit 1
    ;;
esac

apt_attempts="${DI_EFFECT_CI_APT_ATTEMPTS:-4}"
apt_delay_seconds="${DI_EFFECT_CI_APT_RETRY_DELAY_SECONDS:-3}"

di_effect_ci_apt_retry() {
  attempt=1
  while :; do
    if "$@"; then
      return 0
    fi
    status=$?
    if [ "${attempt}" -ge "${apt_attempts}" ]; then
      echo "Command failed after ${apt_attempts} attempt(s): $*" >&2
      return "${status}"
    fi
    echo "Command failed with status ${status}; retrying ${attempt}/${apt_attempts}: $*" >&2
    sleep "${apt_delay_seconds}"
    attempt=$((attempt + 1))
  done
}

export DEBIAN_FRONTEND=noninteractive

di_effect_ci_apt_retry apt-get update
di_effect_ci_apt_retry apt-get install -y --no-install-recommends ca-certificates curl gnupg

install -d -m 0755 /etc/apt/keyrings
mkdir -p var/tmp/ci
nodesource_key="var/tmp/ci/nodesource-repo.gpg.key"

sh .config/ci/scripts/download_file.sh \
  "https://deb.nodesource.com/gpgkey/nodesource-repo.gpg.key" \
  "${nodesource_key}"

if [ ! -s "${nodesource_key}" ]; then
  echo "NodeSource key download produced an empty file." >&2
  exit 1
fi

gpg --batch --yes --dearmor -o /etc/apt/keyrings/nodesource.gpg "${nodesource_key}"
chmod 0644 /etc/apt/keyrings/nodesource.gpg

echo "deb [signed-by=/etc/apt/keyrings/nodesource.gpg] https://deb.nodesource.com/node_${node_major}.x nodistro main" \
  >/etc/apt/sources.list.d/nodesource.list

di_effect_ci_apt_retry apt-get update
di_effect_ci_apt_retry apt-get install -y --no-install-recommends nodejs

node --version
npm --version
