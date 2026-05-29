#!/bin/sh
set -eu

if command -v shellcheck >/dev/null 2>&1; then
  shellcheck --version
  exit 0
fi

attempts="${DI_EFFECT_CI_PACKAGE_ATTEMPTS:-4}"
delay_seconds="${DI_EFFECT_CI_PACKAGE_RETRY_DELAY_SECONDS:-3}"

di_effect_ci_package_retry() {
  attempt=1
  while :; do
    if "$@"; then
      return 0
    fi
    command_status=$?
    if [ "${attempt}" -ge "${attempts}" ]; then
      echo "Command failed after ${attempts} attempt(s): $*" >&2
      return "${command_status}"
    fi
    echo "Command failed with status ${command_status}; retrying ${attempt}/${attempts}: $*" >&2
    sleep "${delay_seconds}"
    attempt=$((attempt + 1))
  done
}

di_effect_ci_apt_get() {
  if [ "$(id -u)" = "0" ]; then
    apt-get "$@"
    return $?
  fi
  sudo apt-get "$@"
}

if command -v apt-get >/dev/null 2>&1; then
  export DEBIAN_FRONTEND=noninteractive
  di_effect_ci_package_retry di_effect_ci_apt_get update
  di_effect_ci_package_retry di_effect_ci_apt_get install -y --no-install-recommends shellcheck
elif command -v apk >/dev/null 2>&1; then
  di_effect_ci_package_retry apk add --no-cache shellcheck
else
  echo "ShellCheck is required but no supported package manager was found." >&2
  exit 1
fi

if ! command -v shellcheck >/dev/null 2>&1; then
  echo "ShellCheck installation completed without providing shellcheck on PATH." >&2
  exit 1
fi

shellcheck --version
