# Archived Rex session pickers

Replaced by Sesh; these files are not loaded by Rex.

Preserved together: native picker, floating fzf prototype, Lua bookmarks,
four-visit session history, and their tests. The bookmarks were migrated into
`sesh/sesh.toml`. Existing `~/.cache/rex/session-history.json` is untouched.

The tests are historical reference, not part of the active suite. They assume
the original module locations under `rex/` and the old actions in `rex/init.lua`.
To revive this implementation, restore those paths and action registrations.
