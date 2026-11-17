# workbench harness repos

Manage the repos declared in a multi-repo (hub-repo) Xero Harness workspace: `add`, `remove`, `sync`.

## The hub-repo pattern

A Component that spans several repos (e.g. a UI repo, a BFF repo, an infra repo) uses a **hub
repo**: one small, neutral repo holding only the Xero Harness install and a `repos.json` manifest.
The Component's real repos are cloned in as siblings, each keeping its own `.git` and `origin`.
`xwb harness repos sync` wraps Xero Harness's own `aidlc system workspace-sync`, which clones them and
maintains a managed `.gitignore` block excluding each sibling by name.

Running `xwb harness repos add` in a directory that doesn't have a `repos.json` yet creates one,
turning that install into a hub. A hub repo is still a real Xero GitHub repo, so it still needs
IDP-cataloguing (a `cortex.yaml` under `.cortex/catalog/`) like any other.

## repos add

```bash
xwb harness repos add REPO... [--branch BRANCH] [--dir DIR]
```

Declares one or more repos in `repos.json`, creating the file the first time it's run in a
directory that doesn't have one yet. `REPO` is either:

- a bare repo name (`checkout-web`), assumed under the `xero-internal` org; or
- `ORG/NAME` (`xero-internal-actions-poc/my-repo`), where `ORG` must be `xero-internal` or
  `xero-internal-actions-poc`. Any other org is rejected.

A repo outside `xero-internal` is written with an explicit SSH `url` (see `repos.json` below);
`sync` needs nothing extra to clone it.

- **First run in a directory** (no `repos.json` yet): creates it with
  `{"org": "xero-internal", "repos": [...]}`. If the directory has tracked files outside a small
  allowlist (docs/config, `aidlc/` itself, dotfiles, and the `aidlc.settings.json`, `apm.yml` and
  `apm.lock.yaml` files that `harness init` produces), it prints a warning.
- **Repo already declared:** reported and skipped, not duplicated. Declaring a same-named repo
  from the other org is an error by default, since both would clone into the same sibling
  directory -- use `--dir` to give the second one its own.
- **`--branch`:** pins the added repo(s) to a branch; only valid when adding exactly one repo at
  a time. Omitted, sync compares against the repo's own default branch instead.
- **`--dir`:** clones the repo into `DIR` instead of a directory named after the repo (written
  as the entry's `name`, with an explicit `url`); only valid when adding exactly one repo.

## repos remove

```bash
xwb harness repos remove REPO...
```

Removes one or more repos from `repos.json`. **Never deletes the sibling directory**. Removing
a checkout from disk is `sync`'s job (see below), which requires `--force`.

`REPO` takes the same forms as `add`: a bare name always means the `xero-internal` repo of that
name, and `ORG/NAME` names a repo in either allowed org. Repos are matched by what they clone
from, not their directory, so if `repos.json` declares a same-named repo from each org (under
different directory names), `remove my-repo` removes only the `xero-internal` one.

## repos sync

```bash
xwb harness repos sync [--force] [--yes]
```

Wraps `aidlc system workspace-sync`: clones any repo declared in `repos.json` but missing on
disk, and (re)writes the managed `.gitignore` block. Output streams live as it runs.

Before it syncs, it checks the `aidlc` binary. If `aidlc` is installed but not on your `PATH`, or
isn't installed at all, it stops and tells you to run `xwb upgrade`, which runs `harness sync`, where
`PATH` problems are fixed (it asks first). If it's a different version from the one this workbench
pins, it prints a warning telling you to run `xwb upgrade`, then carries on with the sync. If you have
two copies of `aidlc` (the one on your `PATH` and another in the install folder), it warns and
carries on, telling you to uninstall the one on your `PATH`. It never changes the
binary itself.

- **`--force`:** also lets `workspace-sync` quarantine (move to a timestamped recovery
  directory, never delete outright) a checkout that's on disk but *not* declared in
  `repos.json` — e.g. after `repos remove`. Prompts for confirmation first (skippable with
  `--yes`), since this can move real, if recoverable, work.
- **Works regardless of whether you clone the hub over SSH or HTTPS.** `repos.json` always
  implies an SSH clone URL for each repo (Xero Harness's own default); if the hub's own `origin`
  remote is HTTPS, `sync` detects that and transparently rewrites the clone URLs for that one
  invocation via a scoped git config override — nothing is written to `repos.json`, and nothing
  is touched in your global git config.

## repos.json

```json
{
  "org": "xero-internal",
  "repos": [
    { "name": "checkout-web" },
    { "name": "checkout-bff", "branch": "develop" },
    { "name": "my-repo", "url": "git@github.com:xero-internal-actions-poc/my-repo.git" }
  ]
}
```

`org` is the default org every repo clones from (`git@github.com:<org>/<name>.git`); a repo's
own `url` overrides that. The underlying Xero Harness tooling supports JSONC comments but `xwb` does
not.

## Examples

```bash
xwb harness init                                   # install Xero Harness
xwb harness repos add checkout-web checkout-bff    # declare two repos, creating repos.json
xwb harness repos add checkout-web --branch dev    # pin a single repo to a branch
xwb harness repos add xero-internal-actions-poc/my-repo   # a repo from the actions-poc org
xwb harness repos add xero-internal-actions-poc/checkout-web --dir checkout-web-poc
                                                 # same-named repo, into its own directory
xwb harness repos sync                             # clone/reconcile against repos.json
xwb harness repos remove checkout-bff              # un-declare a repo (directory left alone)
xwb harness repos sync --force                     # ...then let sync quarantine it from disk
```
