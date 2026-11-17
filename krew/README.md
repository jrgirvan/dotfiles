# kubectl plugins

Krew manages the plugins listed in `krew/plugins.txt`, one name per line.
Blank lines and lines starting with `#` are ignored.

The macOS bootstrap runs `scripts/krew.sh` after installing the work mise
tools. It uses `mise exec --cd "$HOME/work"` so kubectl comes from the work
configuration, and adds `${KREW_ROOT:-$HOME/.krew}/bin` to the command's PATH.
Krew itself must already be installed; missing prerequisites and failed
downloads stop setup with an error instead of being silently skipped.

Install any missing plugins from the dotfiles root:

```sh
bash scripts/krew.sh
```

Existing plugins are left untouched. Setup never upgrades or uninstalls them.
Upgrade explicitly:

```sh
PATH="${KREW_ROOT:-$HOME/.krew}/bin:$PATH" mise exec --cd "$HOME/work" -- kubectl krew upgrade
```

In an initialized work shell, this is simply `kubectl krew upgrade`.

Run the isolated setup tests (no network access or real package installs):

```sh
python3 -m unittest discover -s scripts/tests -p 'test_*.py' -v
```
