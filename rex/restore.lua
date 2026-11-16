local config_dir = assert(debug.getinfo(1, "S").source:match("^@?(.+)/[^/]+$"))
local workspace = dofile(config_dir .. "/workspace.lua")
local status = assert(rex.call("server.status"))
local mode = rex.args.mode or "restore"

if mode == "snapshot" then return { tracked = workspace.snapshot(status) } end

if mode == "start" then
  workspace.start(status, config_dir)
  return { started = true }
end

assert(mode == "restore", "unknown workspace mode")
workspace.start(status, config_dir)
return workspace.restore(status, rex.session_id, rex.block_id)
