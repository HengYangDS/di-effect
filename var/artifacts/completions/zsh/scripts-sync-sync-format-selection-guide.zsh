# shellcheck shell=bash disable=SC2154
#compdef scripts-sync-sync-format-selection-guide

_scripts_sync_sync_format_selection_guide_completion() {
    local -a completions
    local -a completions_with_descriptions
    local response=''
    local type=''
    local key=''
    local descr=''

    response="$(
        env \
            COMP_WORDS="${words[*]}" \
            COMP_CWORD="$((CURRENT - 1))" \
            _SCRIPTS_SYNC_SYNC_FORMAT_SELECTION_GUIDE_COMPLETE=zsh_complete \
            scripts-sync-sync-format-selection-guide
    )"

    while IFS= read -r type && IFS= read -r key && IFS= read -r descr; do
        if [[ "$type" == 'plain' ]]; then
            if [[ "$descr" == '_' ]]; then
                completions+=("$key")
            else
                completions_with_descriptions+=("$key:$descr")
            fi
        elif [[ "$type" == 'dir' ]]; then
            _path_files -/
        elif [[ "$type" == 'file' ]]; then
            _path_files -f
        fi
    done <<<"$response"

    if [[ "${#completions_with_descriptions[@]}" -gt 0 ]]; then
        _describe -V unsorted completions_with_descriptions -U
    fi

    if [[ "${#completions[@]}" -gt 0 ]]; then
        compadd -U -V unsorted -a completions
    fi
}

if command -v compdef >/dev/null 2>&1; then
    compdef _scripts_sync_sync_format_selection_guide_completion scripts-sync-sync-format-selection-guide
fi
