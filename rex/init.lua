-- Tmux shortcuts, with a native project/session picker on prefix+f.
local picker = require("picker")
local session_history = require("session_history")
local floating_picker = require("floating_picker_prototype")
rex.action({
  name = "project_picker",
  title = "Open Project or Session…",
  run = function(ctx) session_history.record_switch(ctx, picker.run()) end
})
rex.action({
  name = "floating_project_picker",
  title = "Open Floating Project Picker…",
  run = floating_picker.run
})
rex.action({
  name = "last_session",
  title = "Toggle Last Project Session",
  run = session_history.last_session
})
rex.bind("ctrl+a>ctrl+a", "pane.send_key", { key = "ctrl+a" })
rex.bind("ctrl+a>f", "project_picker")
rex.bind("ctrl+a>shift+f", "floating_project_picker")
rex.bind("ctrl+a>r", "client.config.reload")

-- Native copy mode owns Vim motions, visual selection, yank and search keys.
rex.bind("ctrl+a>[", "pane.copy_mode.enter")

-- Explicit repeat mode replaces tmux's timed repeat behavior.
rex.mode("repeat", { exclusive = true })
rex.bind("ctrl+a>shift+r", "client.mode.enter", { name = "repeat" })
rex.bind("repeat/enter", "client.mode.exit")
rex.bind("repeat/escape", "client.mode.exit")

rex.bind("ctrl+a>v", "pane.split", { direction = "right" })
rex.bind("repeat/v", "pane.split", { direction = "right" })
rex.bind("ctrl+a>s", "pane.split", { direction = "down" })
rex.bind("repeat/s", "pane.split", { direction = "down" })
-- b breaks the pane into a new tab; m picks an existing destination tab.
rex.bind("ctrl+a>b", "pane.move_to_new_tab")
rex.bind("ctrl+a>m", "pane.move_to_tab")
rex.bind("ctrl+a>ctrl+h", "pane.resize", { direction = "left" })
rex.bind("repeat/ctrl+h", "pane.resize", { direction = "left" })
rex.bind("ctrl+a>ctrl+j", "pane.resize", { direction = "down" })
rex.bind("repeat/ctrl+j", "pane.resize", { direction = "down" })
rex.bind("ctrl+a>ctrl+k", "pane.resize", { direction = "up" })
rex.bind("repeat/ctrl+k", "pane.resize", { direction = "up" })
rex.bind("ctrl+a>ctrl+l", "pane.resize", { direction = "right" })
rex.bind("repeat/ctrl+l", "pane.resize", { direction = "right" })
rex.bind("ctrl+a>h", "pane.focus", { direction = "left" })
rex.bind("repeat/h", "pane.focus", { direction = "left" })
rex.bind("ctrl+a>j", "pane.focus", { direction = "down" })
rex.bind("repeat/j", "pane.focus", { direction = "down" })
rex.bind("ctrl+a>k", "pane.focus", { direction = "up" })
rex.bind("repeat/k", "pane.focus", { direction = "up" })
rex.bind("ctrl+a>l", "pane.focus", { direction = "right" })
rex.bind("repeat/l", "pane.focus", { direction = "right" })

rex.bind("ctrl+0", "client.tab.goto", { index = 0 })
rex.bind("ctrl+1", "client.tab.goto", { index = 1 })
rex.bind("ctrl+2", "client.tab.goto", { index = 2 })
rex.bind("ctrl+3", "client.tab.goto", { index = 3 })
rex.bind("ctrl+4", "client.tab.goto", { index = 4 })
rex.bind("ctrl+5", "client.tab.goto", { index = 5 })
rex.bind("ctrl+6", "client.tab.goto", { index = 6 })
rex.bind("ctrl+7", "client.tab.goto", { index = 7 })
rex.bind("ctrl+8", "client.tab.goto", { index = 8 })
rex.bind("ctrl+9", "client.tab.goto", { index = 9 })

-- Non-overlapping shortcuts from the supplied Herdr translation.
rex.bind("ctrl+a>w", "session.switch")
rex.bind("ctrl+a>shift+l", "last_session")
rex.mode("resize", { exclusive = true })
rex.bind("resize/enter", "client.mode.exit")
rex.bind("resize/escape", "client.mode.exit")
rex.bind("ctrl+a>ctrl+r", "client.mode.enter", { name = "resize" })
rex.bind("resize/left", "pane.resize", { direction = "left" })
rex.bind("resize/down", "pane.resize", { direction = "down" })
rex.bind("resize/up", "pane.resize", { direction = "up" })
rex.bind("resize/right", "pane.resize", { direction = "right" })
rex.bind("ctrl+up", "session.previous")
rex.bind("ctrl+down", "session.next")
rex.bind("ctrl+a>c", "client.tab.new")
rex.bind("ctrl+a>,", "client.tab.rename")
rex.bind("ctrl+a>shift+7", "client.tab.close")
rex.bind("ctrl+a>n", "client.tab.next")
rex.bind("ctrl+right", "client.tab.next")
rex.bind("ctrl+a>p", "client.tab.previous")
rex.bind("ctrl+left", "client.tab.previous")
rex.bind("ctrl+a>1", "client.tab.goto", { index = 1 })
rex.bind("ctrl+a>2", "client.tab.goto", { index = 2 })
rex.bind("ctrl+a>3", "client.tab.goto", { index = 3 })
rex.bind("ctrl+a>4", "client.tab.goto", { index = 4 })
rex.bind("ctrl+a>5", "client.tab.goto", { index = 5 })
rex.bind("ctrl+a>6", "client.tab.goto", { index = 6 })
rex.bind("ctrl+a>7", "client.tab.goto", { index = 7 })
rex.bind("ctrl+a>8", "client.tab.goto", { index = 8 })
rex.bind("ctrl+a>9", "client.tab.goto", { index = 9 })
rex.bind("ctrl+a>z", "pane.zoom")
rex.bind("ctrl+a>x", "pane.close")
