#!/bin/bash
# Install missing kubectl plugins; upgrades are explicitly managed with Krew.
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MANIFEST="$SCRIPT_DIR/../krew/plugins.txt"
KREW_ROOT="${KREW_ROOT:-$HOME/.krew}"
export KREW_ROOT

if ! command -v mise &>/dev/null; then
  echo "ERROR: mise is required. Run scripts/setup.sh to install work tools first." >&2
  exit 1
fi

if [[ ! -x "$KREW_ROOT/bin/kubectl-krew" ]]; then
  echo "ERROR: Krew is required at $KREW_ROOT/bin/kubectl-krew." >&2
  echo "Install Krew first: https://krew.sigs.k8s.io/docs/user-guide/setup/install/" >&2
  exit 1
fi

plugins=()
while IFS= read -r plugin || [[ -n "$plugin" ]]; do
  case "$plugin" in
    ''|'#'*) continue ;;
  esac
  if [[ ! "$plugin" =~ ^[a-z0-9][a-z0-9-]*$ ]]; then
    echo "ERROR: Invalid plugin name in $MANIFEST: $plugin" >&2
    exit 1
  fi
  plugins+=("$plugin")
done < "$MANIFEST"

run_krew() {
  PATH="$KREW_ROOT/bin:$PATH" mise exec --cd "$HOME/work" -- kubectl krew "$@"
}

echo "==> Installing missing kubectl Krew plugins..."
if installed_plugins="$(run_krew list)"; then
  for plugin in "${plugins[@]}"; do
    if grep -Fxq -- "$plugin" <<< "$installed_plugins"; then
      echo "    $plugin already installed"
      continue
    fi
    if run_krew install "$plugin"; then
      installed_plugins="${installed_plugins}"$'\n'"$plugin"
    else
      status=$?
      echo "ERROR: Failed to install Krew plugin: $plugin" >&2
      exit "$status"
    fi
  done
else
  status=$?
  echo "ERROR: Could not list installed Krew plugins." >&2
  exit "$status"
fi
