# shellcheck shell=sh
set -eu

pip_cache_dir="${PIP_CACHE_DIR:-var/cache/pip}"
uv_cache_dir="${UV_CACHE_DIR:-var/cache/uv}"
node_cache_dir="${DI_EFFECT_CI_NODE_CACHE_DIR:-var/cache/node}"
shellcheck_cache_dir="${DI_EFFECT_CI_SHELLCHECK_CACHE_DIR:-var/cache/shellcheck}"
apt_cache_dir="${DI_EFFECT_CI_APT_CACHE_DIR:-var/cache/apt}"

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
import hashlib
import json
import os
import sys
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
entry_digest_parts = []
agent_cached_fingerprint = ""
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
    rel = path.as_posix()
    for key, value in sorted(entries.items()):
        fingerprint = ""
        output_digest = "none"
        if isinstance(value, dict):
            raw_fingerprint = value.get("fingerprint")
            if isinstance(raw_fingerprint, str):
                fingerprint = raw_fingerprint
            if "outputs" in value:
                output_payload = json.dumps(
                    value.get("outputs"),
                    sort_keys=True,
                    separators=(",", ":"),
                    default=str,
                )
                output_digest = hashlib.sha256(output_payload.encode("utf-8")).hexdigest()
        entry_digest_parts.append(f"{rel}\0{key}\0{fingerprint}\0{output_digest}")
    if rel == "var/cache/repo/agent_directives.json":
        cached = entries.get("agent-directives")
        if isinstance(cached, dict) and isinstance(cached.get("fingerprint"), str):
            agent_cached_fingerprint = str(cached["fingerprint"])

sample = ", ".join(nonempty[:12]) or "none"
if len(nonempty) > 12:
    sample = f"{sample}, +{len(nonempty) - 12} more"
entry_digest = (
    hashlib.sha256("\n".join(entry_digest_parts).encode("utf-8")).hexdigest()
    if entry_digest_parts
    else "none"
)

print(
    "Policy cache surface summary "
    f"({label}): json_files={cache_json_files} entry_files={len(nonempty)} "
    f"entries={entry_total} unreadable_json={unreadable} bytes={bytes_total} "
    f"entry_digest={entry_digest} sample={sample}."
)

def _current_agent_directives_fingerprint():
    repo_root = Path.cwd()
    for rel in (
        "packages/di-effect-core/src",
        "packages/di-effect-stdlib/src",
        "packages/di-effect-tooling/src",
        "packages/di-effect-cli/src",
    ):
        src_path = repo_root / rel
        if src_path.is_dir():
            sys.path.insert(0, str(src_path))
    try:
        from di_effect_tooling.repo.policy.checks.surfaces.governance.directives import (
            fingerprint as agent_directives,
        )
    except Exception as exc:
        return "", f"import_unavailable:{exc.__class__.__name__}"
    try:
        fingerprint = agent_directives.compute_agent_directives_fingerprint(repo_root)
    except Exception as exc:
        return "", f"fingerprint_unavailable:{exc.__class__.__name__}"
    if not fingerprint:
        return "", "fingerprint_missing"
    return str(fingerprint), "ok"


agent_current_fingerprint, current_reason = _current_agent_directives_fingerprint()
if current_reason != "ok":
    match = "unknown"
    reason = current_reason
elif not agent_cached_fingerprint:
    match = "no"
    reason = "cached_key_missing"
elif agent_cached_fingerprint == agent_current_fingerprint:
    match = "yes"
    reason = "match"
else:
    match = "no"
    reason = "fingerprint_mismatch"

print(
    "Policy cache fingerprint summary "
    f"({label}): key=agent-directives path=var/cache/repo/agent_directives.json "
    f"cached={agent_cached_fingerprint or 'none'} "
    f"current={agent_current_fingerprint or 'none'} match={match} reason={reason}."
)
PY
}

mkdir -p \
  "${pip_cache_dir}" \
  "${uv_cache_dir}" \
  "${node_cache_dir}" \
  "${shellcheck_cache_dir}" \
  "${apt_cache_dir}/archives/partial" \
  "${apt_cache_dir}/lists/partial" \
  var/cache \
  var/cache/docs \
  var/cache/quality \
  var/cache/repo

if command -v chown >/dev/null 2>&1; then
  chown -R "$(id -u):$(id -g)" "${pip_cache_dir}" "${uv_cache_dir}" "${node_cache_dir}" "${shellcheck_cache_dir}" "${apt_cache_dir}" var/cache 2>/dev/null || true
fi

: >"${pip_cache_dir}/gitlab-cache.keep"
: >"${uv_cache_dir}/gitlab-cache.keep"
: >"${node_cache_dir}/gitlab-cache.keep"
: >"${shellcheck_cache_dir}/gitlab-cache.keep"
: >"${apt_cache_dir}/gitlab-cache.keep"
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
