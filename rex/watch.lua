local config_dir = assert(debug.getinfo(1, "S").source:match("^@?(.+)/[^/]+$"))
local workspace = dofile(config_dir .. "/workspace.lua")

local function snapshot()
  local status = rex.call("server.status")
  if not status or status.instance_id ~= rex.args.instance then rex.stop() end
  workspace.snapshot(status)
end

snapshot()
rex.every(2, snapshot)
