#!/bin/sh
set -e

QUIET="${QUIET:-0}"
DRY_RUN="${DRY_RUN:-0}"

log() {
  if [ "$QUIET" -eq 0 ]; then
    printf '%s\n' "$*"
  fi
}

current_branch=$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "")
case "$current_branch" in
  dev|master|main)
    ;;
  *)
    exit 0
    ;;
esac

# Keep remote-tracking refs tidy (especially after server-side deletes).
if [ "$DRY_RUN" -eq 1 ]; then
  log "DRY_RUN=1: skipping fetch --prune; remote refs may be stale."
else
  git fetch --prune --prune-tags --quiet
fi

# Delete local merged branches (except protected).
protected='^(dev|master|main)$'
merged_local=$(git branch --merged | sed 's/^[* ]*//' | grep -Ev "$protected" || true)
if [ -n "$merged_local" ]; then
  if [ "$DRY_RUN" -eq 1 ]; then
    log "Local branches to delete:"
    log "$merged_local"
  else
    echo "$merged_local" | while IFS= read -r branch; do
      if [ -n "$branch" ]; then
        git branch -d "$branch" >/dev/null 2>&1 || true
      fi
    done
    log "Deleted local branches:"
    log "$merged_local"
  fi
fi

# Delete merged remote branches under agents/* (safe, ephemeral).
merged_agents=$(git branch -r --merged | sed 's/^[* ]*//' | grep '^origin/agents/' || true)
if [ -n "$merged_agents" ]; then
  if [ "$DRY_RUN" -eq 1 ]; then
    log "Remote branches to delete (origin/agents/*):"
    log "$merged_agents"
  else
    echo "$merged_agents" | while IFS= read -r branch; do
      if [ -n "$branch" ]; then
        git push origin --delete "${branch#origin/}" >/dev/null 2>&1 || true
      fi
    done
    log "Deleted remote branches (origin/agents/*):"
    log "$merged_agents"
  fi
fi

# Run lightweight maintenance when needed.
git maintenance run --auto --quiet >/dev/null 2>&1 || true
