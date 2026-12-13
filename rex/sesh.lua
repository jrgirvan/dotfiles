-- Based on Sesh's documented Rex integration. Homebrew owns this binary.
local home = os.getenv("HOME")
local sesh = "/opt/homebrew/bin/sesh"
local rex_dir = home
  .. "/Library/Application Support/com.superlogical.rex/RexServer/Versions/Current/Rex Server.app/Contents/MacOS"

rex.action({
  name = "sesh_pick",
  title = "Sesh Picker",
  run = function(ctx)
    local layer, err = rex.session.new_layer({
      session_id = ctx.session_id,
      bounds = { 0.1, 0.1, 0.8, 0.8 },
      focus = true,
      layout = rex.layout.block({
        flavor = "com.superlogical.terminal.shell",
        options = {
          command = { "env", "SESH_REX_CLIENT=" .. (ctx.client_id or ""), sesh, "picker", "--icons", "--preview" }
        }
      })
    })
    if layer == nil then error(err, 0) end
  end
})

rex.action({
  name = "sesh_last",
  title = "Sesh Last Session",
  run = function(ctx)
    local result = rex.exec({ sesh, "last" }, {
      env = {
        HOME = home,
        XDG_CONFIG_HOME = os.getenv("XDG_CONFIG_HOME") or home .. "/.config",
        PATH = "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:" .. rex_dir,
        REX_BLOCK = ctx.block_id or "rex",
        SESH_REX_CLIENT = ctx.client_id or ""
      },
      timeout = 10
    })
    if result == nil or not result.ok then error(result and result.stderr or "sesh last failed", 0) end
    return result.stdout
  end
})
