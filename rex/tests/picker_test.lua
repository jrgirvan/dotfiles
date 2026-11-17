-- Run from the dotfiles root: lua rex/tests/picker_test.lua
local home = assert(os.getenv("HOME"))
local sessions, paths, directories, selected, prompt, created, queued, warnings
local terminal = "com.superlogical.terminal"
local function reset()
  sessions = { { session_id = "s1", label = "custom label" } }
  paths = { s1 = home .. "/work/project" }
  directories = {
    [home] = { ".config", "work", "personal", "space ' dir" },
    [home .. "/work"] = { "project", ".hidden", "other" },
    [home .. "/personal"] = { "project" }
  }
  selected, prompt, created, queued, warnings = nil, nil, nil, nil, {}
end

rex = {
  call = function(method, args)
    if method == "server.status" then return { host_id = "local" } end
    if method == "session.list" then return { sessions = sessions } end
    if method == "session.create" then
      created = args
      return { session_id = "new" }
    end
    error("Unexpected call: " .. method)
  end,
  session = {
    view = function(args)
      if paths[args.session_id] == false then return nil, "closed" end
      return {
        active_window_id = "w1",
        windows = {
          {
            window_id = "w1",
            focused_block_id = args.session_id,
            layers = {
              {
                blocks = {
                  {
                    block_id = args.session_id,
                    creator_name = terminal,
                    host_id = args.session_id == "remote" and "remote" or "local"
                  }
                }
              }
            }
          }
        }
      }
    end
  },
  block = {
    call = function(_, method, args)
      if method == "process" then return { foreground = { cwd = paths[args.block_id] } } end
      assert(method == "list_dir")
      local names = directories[args.path]
      local entries = {}
      for _, name in ipairs(names or {}) do
        entries[#entries + 1] = { name = name }
      end
      return {
        status = names and "ok" or "missing",
        path = args.path,
        home = home,
        entries = entries,
        truncated = false
      }
    end
  },
  ui = {
    pick = function(args)
      prompt = args
      if type(selected) == "function" then return selected(args) end
      return selected, "cancelled"
    end
  },
  client = { queue = function(name, args) queued = { name = name, args = args } end },
  layout = { block = function(args) return { block = args } end },
  log = function(_, message) warnings[#warnings + 1] = message end
}

package.path = "rex/?.lua;" .. package.path
local picker = require("picker")
local function find(items, id)
  for _, item in ipairs(items) do
    if item.id == id then return item end
  end
end

reset()
local items = picker.collect()
assert(find(items, "s1").title == "project")
assert(find(items, "s1").subtitle:find("~/work/project", 1, true))
assert(not find(items, "dir:" .. paths.s1), "existing session must replace its directory entry")
assert(find(items, "dir:" .. home .. "/.config"), "include hidden home directories")
assert(find(items, "dir:" .. home .. "/work/.hidden"), "include hidden work directories")
assert(find(items, "dir:" .. home .. "/personal/project"), "same basename is a different project")
assert(not find(items, "dir:" .. home .. "/work/project/nested"), "do not recurse")

reset()
picker.run()
assert(prompt and not created and not queued, "cancel must not change sessions")

reset()
selected = "s1"
picker.run()
assert(not created and queued.name == "session.select" and queued.args.session_id == "s1")

reset()
selected = "dir:" .. home .. "/space ' dir"
directories[home .. "/space ' dir"] = {}
picker.run()
assert(created.label == "space ' dir")
assert(created.initial_windows[1].layout.block.options.cwd == home .. "/space ' dir")
assert(queued.args.session_id == "new")

reset()
selected = function()
  sessions[#sessions + 1] = { session_id = "s2", label = "other" }
  paths.s2 = home .. "/work/other"
  return "dir:" .. paths.s2
end
picker.run()
assert(not created and queued.args.session_id == "s2", "recheck sessions after picking")

reset()
selected = "dir:" .. home .. "/work/other"
picker.run()
assert(not created and not queued and #warnings > 0, "missing directory must not create in home")

reset()
selected = function()
  sessions = {}
  return "s1"
end
picker.run()
assert(not queued and not created, "closed sessions must not be selected")

reset()
sessions[#sessions + 1] = { session_id = "gone", label = "gone" }
paths.gone = false
items = picker.collect()
assert(find(items, "s1"), "one inaccessible session must not break the list")

reset()
directories[home .. "/personal"] = nil
items = picker.collect()
assert(find(items, "dir:" .. home .. "/work/.hidden"), "missing roots must be skipped")

reset()
sessions = { { session_id = "remote", label = "remote" }, sessions[1] }
paths.remote = paths.s1
items = picker.collect()
assert(find(items, "remote") and find(items, "s1"), "never merge distinct sessions")

reset()
for i = 1, 2100 do
  directories[home][#directories[home] + 1] = "dir" .. i
end
items = picker.collect()
assert(#items == 2000 and #warnings > 0, "respect native picker limit and warn")
print("picker tests passed")
