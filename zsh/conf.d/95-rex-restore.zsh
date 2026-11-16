# Restore only during shell startup, never by injecting input into a live pane.
[[ -o interactive && -n "$REX_SESSION" && -n "$REX_BLOCK" ]] || return
[[ -z "${REX_WORKSPACE_DISABLE:-}" ]] || return

autoload -Uz add-zsh-hook

_rex_restore_workspace() {
  add-zsh-hook -d precmd _rex_restore_workspace
  local config_dir="${XDG_CONFIG_HOME:-$HOME/.config}/rex"
  local plan restore_cwd
  local -a restore_command
  (( $+commands[rex] && $+commands[jq] && $+commands[python3] )) || return
  [[ -f "$config_dir/restore.lua" ]] || return
  plan=$(command rex --autostart=false do -s "$REX_SESSION" -b "$REX_BLOCK" "$config_dir/restore.lua") || return
  restore_cwd=$(command jq -er '.cwd // empty' <<< "$plan") || return 0
  restore_command=("${(@f)$(command jq -er '.command[]' <<< "$plan")}")
  case "${restore_command[1]}" in
    nvim|vim|lazyjj|lazygit|btop|htop|top|opencode|claude) ;;
    *) return 1 ;;
  esac
  if [[ ! -d "$restore_cwd" ]] || ! whence -p -- "${restore_command[1]}" >/dev/null; then
    print -u2 -- "Rex: cannot reopen ${restore_command[1]} in $restore_cwd"
    return
  fi
  builtin cd -- "$restore_cwd" || return
  command "${restore_command[@]}"
}

add-zsh-hook precmd _rex_restore_workspace
