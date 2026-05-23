# shellcheck shell=sh
set -eu

pip_cache_dir="${PIP_CACHE_DIR:-var/cache/pip}"
uv_cache_dir="${UV_CACHE_DIR:-var/cache/uv}"

policy_cache_surface_diagnostics_enabled() {
  case "${DI_EFFECT_POLICY_CACHE_SURFACE_DIAGNOSTICS:-}" in
    1 | true | TRUE | yes | YES | on | ON) return 0 ;;
    *) return 1 ;;
  esac
}

emit_policy_cache_surface_summary() {
  if ! policy_cache_surface_diagnostics_enabled; then
    return 0
  fi
  python - <<'PY'
import json
import os
from pathlib import Path

root = Path("var/cache")
label = os.environ.get("DI_EFFECT_POLICY_CACHE_SURFACE_LABEL", "unlabeled").strip()
if not label:
    label = "unlabeled"

json_files = sorted(path for path in root.rglob("*.json") if path.is_file()) if root.exists() else []
cache_json_files = 0
bytes_total = 0
entry_total = 0
nonempty = []
unreadable = 0
for path in json_files:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        unreadable += 1
        continue
    entries = payload.get("entries") if isinstance(payload, dict) else None
    if not isinstance(entries, dict):
        continue
    cache_json_files += 1
    try:
        bytes_total += path.stat().st_size
    except OSError:
        pass
    count = len(entries)
    entry_total += count
    if count:
        nonempty.append(f"{path.as_posix()}={count}")

sample = ", ".join(nonempty[:12]) or "none"
if len(nonempty) > 12:
    sample = f"{sample}, +{len(nonempty) - 12} more"

print(
    "Policy cache surface summary "
    f"({label}): json_files={cache_json_files} entry_files={len(nonempty)} "
    f"entries={entry_total} unreadable_json={unreadable} bytes={bytes_total} "
    f"sample={sample}."
)
PY
}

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

emit_policy_cache_surface_summary
