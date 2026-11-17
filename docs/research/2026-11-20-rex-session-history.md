# Rex session selection and recent-session history

## Question

Can a Lua hook observe every session selection (sidebar, native switcher, custom
picker), query the currently selected session, and save four recent visits for
an index-2 toggle?

The requested history is a list of visits, not unique sessions. For example,
`[B, A, B, A]` is valid. Ignore a selection already at index 1. No history
implementation or persistent watcher was installed during this investigation.

## Installed versions

- Connected macOS app: build **2062**, commit
  `4788a89201d67b23dc986b28c9896b21072a1cf2`, snapshot channel. Source:
  `rex -C CLIENT do client.update.status --json`.
- Running server and bundled server: **0.1.0-preview.21**, API **18**, commit
  `202b1b3fc0219883112258a8d0f9f95e2d47daa9`. Sources:
  `rex api call server.version` and
  `"/Applications/Rex Beta.app/Contents/Helpers/Rex Server.rex/Contents/MacOS/rex" version`.

## Findings

### Client-scoped Lua is not an app UI runtime

`client.set_script` is a server method that loads scripts for the calling
connection. It cannot target another client with `client_id`. The scripts form
a keymap layer; this is not evidence of a Lua runtime inside Rex.app.

An isolated CLI-connection capability probe found only `queue` on `rex.client`.
It found `rex.on` as a function, but no `rex.after` or `rex.every`. Registering
`client_changed` there and changing that CLI connection's own label did not
produce an observed callback in the probe. This does not prove that every kind
of client-scoped script event is unsupported.

The probe affected only its short-lived CLI connection, not the app's scripts
or keymap. Its intentional errors returned capability information in diagnostics.

Sources:

- [client.set_script](https://www.superlogical.com/rex/docs/reference/api#clientset_script)
- [Lua execution environments](https://www.superlogical.com/rex/docs/reference/lua#where-each-function-works)
- [Lua events](https://www.superlogical.com/rex/docs/automate/lua-events)
- Installed `rex api describe client.set_script --json`.

### No authoritative selection notification found in the tested event stream

The user exercised sidebar selection, Cmd+K, and the custom picker while
`rex events --all --json` was running. Observed events were terminal process,
size, title, and program-status changes. There was no non-block selection
notification. These incidental terminal events are not reliable selection hooks.

Remote `session.select` calls produced `client_performed`. The installed
`client.perform` schema explicitly says this event is emitted when a remote
request completes. Its observed payload held the action name, requester,
target client ID, and outcome, but not the destination session ID. It is not
a general notification that every sidebar or keyboard action ran.

Sources:

- [Events](https://www.superlogical.com/rex/docs/reference/events)
- [client.perform](https://www.superlogical.com/rex/docs/reference/api#clientperform)
- Installed `rex api describe client.perform --json`.
- Live metadata-only event-stream tests on app 2062/server API 18.

### The app does expose a current-session query through AppleScript

The installed app's native scripting dictionary declares:

- Application `current session`: the session shown by the window used last,
  or missing value if none (lines 76–78).
- Session `id`: the session identifier (lines 83–85).
- Session `host name` and `remote` (lines 87–91).

Source: `/Applications/Rex Beta.app/Contents/Resources/Rex.sdef`.

This is a first-party scripting property, not screen scraping. It establishes
an interface for an authoritative query, but the query has not been executed
or verified against actual switches during this investigation. macOS Automation
permission may be required. The dictionary does not declare a selection-change
subscription. A polling watcher would be a different design from the requested
single event hook and would need approval before implementation.

The server API's `client.inspect` describes attached session IDs, not the
session currently displayed. `ctx.session_id` is action/caller context, and
`session.bootstrap.selected_session` is the server's bootstrap choice. Neither
should be substituted for an authoritative query of the app's visible session.

Sources:

- Installed `Rex.sdef` above.
- [client.inspect](https://www.superlogical.com/rex/docs/reference/api#clientinspect)
- [session.bootstrap](https://www.superlogical.com/rex/docs/reference/api#sessionbootstrap)
- [Action context](https://www.superlogical.com/rex/docs/reference/lua#rexaction-)

### Native session-history actions and server support

The app advertises `session.recent` and `session.back`, but direct invocations
return that the action is unavailable. This persisted after successfully
requesting selection of two existing sessions. Registered keybindings and
advertised action metadata do not establish that the action can execute.

Current official docs describe a Snapshot-only `focus_history.reverse` server
method. The running server's method list lacks it, and the installed app bundles
the same preview server. This is a potential explanation for the native history
failure, not a verified dependency between those client actions and that method.

Sources:

- [Mac session actions](https://www.superlogical.com/rex/docs/reference/mac-actions#session)
- [focus_history.reverse](https://www.superlogical.com/rex/docs/reference/api#focus_historyreverse)
- Installed `rex api list`, app action list, direct invocation results, and
  running/bundled version outputs.

## Current conclusion

The visit-list logic is straightforward. The requested all-path event hook has
not been found or verified. An authoritative current-session property exists in
the app's AppleScript dictionary, opening a possible polling-based alternative.
Do not silently replace the requested event-driven behavior with incidental
terminal-event heuristics or polling.
