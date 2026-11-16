-- Rex owns layouts; this module only remembers safe interactive apps.
-- https://www.superlogical.com/rex/docs/reference/lua.md
local M = {}
local terminal = "com.superlogical.terminal"
local writer_pid
local root = (os.getenv("XDG_STATE_HOME") or os.getenv("HOME") .. "/.local/state") .. "/rex-workspace"
local apps = {
  nvim = "nvim",
  vim = "vim",
  lazyjj = "lazyjj",
  lazygit = "lazygit",
  btop = "btop",
  htop = "htop",
  top = "top",
  opencode = "opencode",
  ["opencode.exe"] = "opencode",
  claude = "claude"
}

local function block_key(block_id)
  if type(block_id) ~= "string" then return nil end
  local key = block_id:match("^block:(%x%x%x%x%x%x%x%x%-%x%x%x%x%-%x%x%x%x%-%x%x%x%x%-%x%x%x%x%x%x%x%x%x%x%x%x)$")
  return key
end

local function read_json(path)
  local file = io.open(path, "r")
  if not file then return nil end
  local text = file:read(16385)
  file:close()
  if not text or #text > 16384 then return nil end
  local value = rex.json.decode(text)
  if type(value) == "table" then return value end
end

local function prepare()
  local result = assert(rex.exec({ "mkdir", "-p", "-m", "700", root, root .. "/apps", root .. "/identities" }))
  assert(result.ok, result.stderr)
end

local function write_json(path, value)
  if not writer_pid then
    local result = assert(rex.exec({ "python3", "-c", "import os; print(os.getppid())" }))
    assert(result.ok, result.stderr)
    writer_pid = assert(result.stdout:match("^%d+"))
  end
  local temporary = path .. "." .. writer_pid .. ".tmp"
  local file = assert(io.open(temporary, "w"))
  assert(file:write(assert(rex.json.encode(value))))
  assert(file:close())
  assert(os.rename(temporary, path))
end

local function valid_cwd(cwd) return type(cwd) == "string" and cwd:sub(1, 1) == "/" and not cwd:find("[%z\r\n]") end

local function valid_session(app, id)
  if type(id) ~= "string" or #id > 200 then return false end
  if app == "opencode" then return id:match("^ses_[%w_-]+$") ~= nil end
  if app == "claude" then
    return id:match("^%x%x%x%x%x%x%x%x%-%x%x%x%x%-%x%x%x%x%-%x%x%x%x%-%x%x%x%x%x%x%x%x%x%x%x%x$") ~= nil
  end
  return false
end

function M.snapshot(status)
  prepare()
  assert(status.host_id, "persistent local server required")
  local sessions = assert(rex.call("session.list"))
  local count = 0
  for _, session in ipairs(sessions.sessions or {}) do
    rex.session.attach({ session_id = session.session_id })
    local blocks = rex.session.list_blocks({ session_id = session.session_id })
    for _, block in ipairs(blocks and blocks.blocks or {}) do
      local key = block_key(block.block_id)
      if key and block.creator_name == terminal and block.host_id == status.host_id then
        local process = rex.block.call(terminal, "process", {
          session_id = session.session_id,
          block_id = block.block_id
        })
        local foreground = process and process.foreground
        local app = foreground and apps[foreground.name]
        local path = root .. "/apps/" .. key .. ".json"
        if app and valid_cwd(foreground.cwd) then
          local entry = {
            block_id = block.block_id,
            session_id = session.session_id,
            host_id = status.host_id,
            instance_id = status.instance_id,
            app = app,
            cwd = foreground.cwd,
            pid = foreground.pid
          }
          write_json(path, entry)
          count = count + 1
        elseif process then
          local entry = read_json(path)
          -- Restored shells must not erase the previous server's pending apps.
          if entry and entry.block_id == block.block_id and entry.instance_id == status.instance_id then
            assert(os.remove(path))
          end
        end
      end
    end
  end
  return count
end

function M.restore(status, session_id, block_id)
  local key = block_key(block_id)
  if not key then return {} end
  local path = root .. "/apps/" .. key .. ".json"
  local entry = read_json(path)
  if
    not entry
    or entry.block_id ~= block_id
    or entry.session_id ~= session_id
    or not status.host_id
    or entry.host_id ~= status.host_id
    or type(entry.instance_id) ~= "string"
    or entry.instance_id == status.instance_id
    or not apps[entry.app]
    or not valid_cwd(entry.cwd)
  then
    return {}
  end
  -- Consume before launching: sourcing the hook again cannot duplicate an app.
  assert(os.remove(path))
  local command = { apps[entry.app] }
  -- Read the last UI selection, including switches after the last polling tick.
  local identity = read_json(root .. "/identities/" .. key .. ".json")
  if
    identity
    and identity.app == entry.app
    and type(entry.pid) == "number"
    and entry.pid > 0
    and entry.pid % 1 == 0
    and identity.pid == entry.pid
    and valid_session(entry.app, identity.session_id)
  then
    command[2] = entry.app == "opencode" and "--session" or "--resume"
    command[3] = identity.session_id
  end
  return { command = command, cwd = entry.cwd }
end

function M.start(status, config_dir)
  prepare()
  for _, listener in ipairs(status.listeners or {}) do
    if listener.primary and listener.transport == "unix" then
      assert(rex.exec.start({
        "python3",
        config_dir .. "/runtime.py",
        "watch",
        listener.endpoint,
        status.instance_id,
        config_dir .. "/watch.lua"
      }, { detach = true, stdout = false, stderr = false }))
      return
    end
  end
  error("workspace restore requires a local Unix-socket server")
end

return M
