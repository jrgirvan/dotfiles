# Sesh auto-detects Rex from REX_BLOCK, or tmux when running inside tmux.
function sesh-sessions() {
  command sesh picker --icons --preview </dev/tty >/dev/tty
  zle reset-prompt >/dev/null 2>&1 || true
}

zle -N sesh-sessions
bindkey -M emacs '\es' sesh-sessions
bindkey -M vicmd '\es' sesh-sessions
bindkey -M viins '\es' sesh-sessions
