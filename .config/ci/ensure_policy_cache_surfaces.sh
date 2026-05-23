# shellcheck shell=sh
set -eu

pip_cache_dir="${PIP_CACHE_DIR:-var/cache/pip}"
uv_cache_dir="${UV_CACHE_DIR:-var/cache/uv}"

mkdir -p \
  "${pip_cache_dir}" \
  "${uv_cache_dir}" \
  var/cache \
  var/cache/docs \
  var/cache/quality \
  var/cache/repo

if command -v chown >/dev/null 2>&1; then
  chown -R "$(id -u):$(id -g)" "${pip_cache_dir}" "${uv_cache_dir}" var/cache 2>/dev/null || true
fi

: >"${pip_cache_dir}/gitlab-cache.keep"
: >"${uv_cache_dir}/gitlab-cache.keep"
: >var/cache/docs/hosted-policy-cache.keep
: >var/cache/quality/hosted-policy-cache.keep
: >var/cache/repo/hosted-policy-cache.keep

init_fingerprint_cache() {
  cache_path="$1"
  cache_version="$2"
  if [ ! -f "${cache_path}" ]; then
    printf '{\n  "version": %s,\n  "entries": {}\n}\n' "${cache_version}" >"${cache_path}"
  fi
}

init_fingerprint_cache var/cache/artifact_path_markers.json 1
init_fingerprint_cache var/cache/bom.json 1
init_fingerprint_cache var/cache/cli_config.json 1
init_fingerprint_cache var/cache/cli_completions.json 1
init_fingerprint_cache var/cache/cli_framework.json 1
init_fingerprint_cache var/cache/cli_plugins.json 1
init_fingerprint_cache var/cache/cli_smoke.json 2
init_fingerprint_cache var/cache/cli_commands.json 1
init_fingerprint_cache var/cache/cli_docstrings.json 1
init_fingerprint_cache var/cache/cli_inventory.json 1
init_fingerprint_cache var/cache/markdownlint.json 1
init_fingerprint_cache var/cache/module_layout.json 2
init_fingerprint_cache var/cache/plugin_manifest_schema.json 1
init_fingerprint_cache var/cache/strict_audits.json 1
