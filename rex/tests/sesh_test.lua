-- Run from the dotfiles root: lua rex/tests/sesh_test.lua
local actions, bindings = {}, {}
local layer, execution
rex = {
  action = function(action) actions[action.name] = action.run end,
  bind = function(key, action) bindings[key] = action end,
  mode = function() end,
  layout = { block = function(spec) return spec end },
  session = {
    new_layer = function(spec)
      layer = spec
      return {}
    end
  },
  exec = function(command, options)
    execution = { command = command, options = options }
    return { ok = true, stdout = "ok" }
  end
}
package.path = "rex/?.lua;" .. package.path
dofile("rex/init.lua")
assert(bindings["ctrl+a>f"] == "sesh_pick")
assert(bindings["ctrl+a>shift+f"] == "sesh_pick")
assert(bindings["ctrl+a>shift+l"] == "sesh_last")
local ctx = { session_id = "session:test", block_id = "block:test", client_id = "client:test" }
actions.sesh_pick(ctx)
assert(layer.session_id == ctx.session_id and layer.focus)
assert(layer.bounds[1] == 0.1 and layer.bounds[3] == 0.8)
local command = layer.layout.options.command
assert(command[2] == "SESH_REX_CLIENT=client:test")
assert(command[3] == "/opt/homebrew/bin/sesh" and command[4] == "picker")
assert(command[5] == "--icons" and command[6] == "--preview")
assert(actions.sesh_last(ctx) == "ok")
assert(execution.command[2] == "last")
assert(execution.options.env.REX_BLOCK == ctx.block_id)
assert(execution.options.env.SESH_REX_CLIENT == ctx.client_id)
rex.exec = function() return { ok = false, stderr = "Remote Control disabled" } end
local ok, err = pcall(actions.sesh_last, ctx)
assert(not ok and tostring(err):find("Remote Control disabled", 1, true))
rex.session.new_layer = function() return nil, "layer failed" end
ok, err = pcall(actions.sesh_pick, ctx)
assert(not ok and tostring(err):find("layer failed", 1, true))
print("sesh integration tests passed")
