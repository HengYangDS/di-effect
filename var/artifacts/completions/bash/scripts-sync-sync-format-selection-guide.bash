_scripts_sync_sync_format_selection_guide_completion() {
    local IFS=$'\n'
    local response=''
    local completion=''
    local type=''
    local value=''

    response="$(
        env \
            COMP_WORDS="${COMP_WORDS[*]}" \
            COMP_CWORD="${COMP_CWORD}" \
            _SCRIPTS_SYNC_SYNC_FORMAT_SELECTION_GUIDE_COMPLETE=bash_complete \
            "$1"
    )"

    for completion in $response; do
        IFS=',' read -r type value <<<"$completion"

        if [[ "$type" == 'dir' ]]; then
            COMPREPLY=()
            compopt -o dirnames
        elif [[ "$type" == 'file' ]]; then
            COMPREPLY=()
            compopt -o default
        elif [[ "$type" == 'plain' ]]; then
            COMPREPLY+=("$value")
        fi
    done

    return 0
}

_scripts_sync_sync_format_selection_guide_completion_setup() {
    complete -o nosort -F _scripts_sync_sync_format_selection_guide_completion scripts-sync-sync-format-selection-guide
}

_scripts_sync_sync_format_selection_guide_completion_setup
