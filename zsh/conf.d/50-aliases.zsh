# Aliases

# Editor
alias vim=nvim
alias v=nvim

# Neovim 0.11 config (kept as fallback)
alias v11='NVIM_APPNAME=nvim-old $(mise where neovim@0.11.7)/bin/nvim'

# Core utils
alias cat='bat --no-pager'
alias ls='eza --group-directories-first'

# Kubernetes
alias kubectx='kubectl-ctx'
alias kubens='kubectl-ns'
alias kubelogin='kubectl-oidc_login'
alias krew='kubectl-krew'
