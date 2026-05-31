#!/bin/sh
set -eu

policy_mode="${DI_EFFECT_POLICY_MODE:-}"
if [ -z "${policy_mode}" ]; then
  if [ "${CI_PIPELINE_SOURCE:-}" = "schedule" ]; then
    policy_mode="scheduled"
  else
    policy_mode="fast"
  fi
fi
if [ "${DI_EFFECT_POLICY_CHANGED_ONLY:-1}" != "1" ]; then
  policy_mode="full"
fi

base=""
head=""
if [ -n "${CI_MERGE_REQUEST_TARGET_BRANCH_SHA:-}" ] \
  && [ "${CI_MERGE_REQUEST_TARGET_BRANCH_SHA}" != "0000000000000000000000000000000000000000" ]; then
  base="${CI_MERGE_REQUEST_TARGET_BRANCH_SHA}"
  head="${CI_COMMIT_SHA}"
elif [ -n "${CI_COMMIT_BEFORE_SHA:-}" ] \
  && [ "${CI_COMMIT_BEFORE_SHA}" != "0000000000000000000000000000000000000000" ]; then
  base="${CI_COMMIT_BEFORE_SHA}"
  head="${CI_COMMIT_SHA}"
fi

if [ -n "${base}" ] && ! git cat-file -e "${base}^{commit}" 2>/dev/null; then
  echo "Diff base ${base} is not present in the CI checkout; attempting a shallow fetch."
  if [ -n "${CI_COMMIT_REF_NAME:-}" ]; then
    git fetch --no-tags --depth=64 origin "${CI_COMMIT_REF_NAME}" >/dev/null 2>&1 || true
  fi
  git fetch --no-tags --depth=1 origin "${base}" >/dev/null 2>&1 || true
  if ! git cat-file -e "${base}^{commit}" 2>/dev/null; then
    base=""
  fi
fi

install_mermaid_browser="0"
if [ "${policy_mode}" != "fast" ] || [ -z "${base}" ]; then
  install_mermaid_browser="1"
else
  if changed_paths="$(git diff --name-only --diff-filter=ACMRT "${base}" "${head}")"; then
    if printf '%s\n' "${changed_paths}" | grep -E '^(\.config/ci/|\.config/lint/markdown/mermaid\.json|packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality\.py|packages/di-effect-tooling/src/di_effect_tooling/docs/mermaid/|packages/di-effect-tooling/src/di_effect_tooling/docs/quality/|packages/di-effect-tooling/src/di_effect_tooling/repo/policy/catalog/step_builder/context\.py|packages/di-effect-tooling/src/di_effect_tooling/repo/policy/runtime/preflight/docs\.py)' >/dev/null 2>&1; then
      install_mermaid_browser="1"
    else
      mermaid_markdown_paths="$(printf '%s\n' "${changed_paths}" | grep -E '\.(md|markdown)$' || true)"
      if [ -n "${mermaid_markdown_paths}" ]; then
        for changed_path in ${mermaid_markdown_paths}; do
          if [ -f "${changed_path}" ] && grep -Eq '^[[:space:]]*(```|~~~)[[:space:]]*mermaid([[:space:]]|$)' "${changed_path}"; then
            install_mermaid_browser="1"
            break
          fi
        done
      fi
    fi
  else
    echo "Unable to diff ${base}..${head}; installing Mermaid browser fail-closed." >&2
    install_mermaid_browser="1"
  fi
fi

if [ "${install_mermaid_browser}" != "1" ]; then
  echo "Skipping Mermaid browser bootstrap: Mermaid render is not selected for this diff."
  exit 0
fi

browser_path=""
for candidate in chromium-headless-shell chromium chromium-browser google-chrome google-chrome-stable; do
  if command -v "${candidate}" >/dev/null 2>&1; then
    browser_path="$(command -v "${candidate}")"
    break
  fi
done

if [ -z "${browser_path}" ]; then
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

  if ! command -v apt-get >/dev/null 2>&1; then
    echo "A Chromium-compatible browser is required, but apt-get is unavailable." >&2
    exit 1
  fi

  export DEBIAN_FRONTEND=noninteractive
  di_effect_ci_package_retry di_effect_ci_apt_get update
  browser_packages="${DI_EFFECT_MERMAID_BROWSER_APT_PACKAGES:-chromium-headless-shell chromium}"
  installed_browser_package=""
  for browser_package in ${browser_packages}; do
    if ! apt-cache show "${browser_package}" >/dev/null 2>&1; then
      echo "Skipping unavailable Mermaid browser package: ${browser_package}"
      continue
    fi
    if di_effect_ci_package_retry di_effect_ci_apt_get install -y --no-install-recommends "${browser_package}"; then
      installed_browser_package="${browser_package}"
      break
    fi
  done
  if [ -z "${installed_browser_package}" ]; then
    echo "Unable to install a Chromium-compatible Mermaid browser package." >&2
    exit 1
  fi
  for candidate in chromium-headless-shell chromium chromium-browser google-chrome google-chrome-stable; do
    if command -v "${candidate}" >/dev/null 2>&1; then
      browser_path="$(command -v "${candidate}")"
      break
    fi
  done
fi

if [ -z "${browser_path}" ]; then
  echo "A Chromium-compatible browser is required for Mermaid render checks." >&2
  exit 1
fi

export PUPPETEER_SKIP_DOWNLOAD=1
export PUPPETEER_EXECUTABLE_PATH="${browser_path}"
"${browser_path}" --version || true
