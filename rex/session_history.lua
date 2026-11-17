local M = {}
local cache = os.getenv("XDG_CACHE_HOME")
local directory = (cache and cache:sub(1, 1) == "/" and cache or os.getenv("HOME") .. "/.cache") .. "/rex"
local path = directory .. "/session-history.json"
local limit = 4

local function valid_id(id) return type(id) == "string" and id:match("^session:[%x%-]+$") ~= nil end

local function read_history()
  local file = io.open(path, "r")
  if not file then return {} end
  local content = file:read(4097)
  file:close()
  if not content or #content > 4096 then return {} end
  local visits = rex.json.decode(content)
  if type(visits) ~= "table" then return {} end
  for index = 1, math.min(#visits, limit) do
    if not valid_id(visits[index]) then return {} end
  end
  for index = #visits, limit + 1, -1 do
    visits[index] = nil
  end
  return visits
end

local function prepend(visits, id)
  if not valid_id(id) or visits[1] == id then return false end
  table.insert(visits, 1, id)
  visits[limit + 1] = nil
  return true
end

local function warn(message) rex.log("warn", "Session history: " .. message) end

local function save(visits)
  local content, err = rex.json.encode(visits)
  if not content then return warn(tostring(err)) end
  local result = rex.exec({ "/usr/bin/mktemp", path .. ".XXXXXX" })
  if not result or not result.ok then
    local created = rex.exec({ "/bin/mkdir", "-p", "-m", "700", directory })
    if created and created.ok then result = rex.exec({ "/usr/bin/mktemp", path .. ".XXXXXX" }) end
  end
  if not result or not result.ok then return warn("could not create a cache file") end

  local temporary = result.stdout:gsub("\n$", "")
  local file = io.open(temporary, "w")
  if file then
    local written = file:write(content, "\n")
    local closed = file:close()
    if written and closed and os.rename(temporary, path) then return end
  end
  os.remove(temporary)
  warn("could not save the cache file")
end

function M.record_switch(ctx, destination)
  if ctx.server or not valid_id(destination) then return end
  local visits = read_history()
  local current_added = prepend(visits, ctx.session_id)
  local destination_added = prepend(visits, destination)
  if current_added or destination_added then save(visits) end
end

-- Rex supplies the current session on entry; session.select runs after the Lua action returns.
-- https://www.superlogical.com/rex/docs/customize/actions.md#the-run-function
function M.last_session(ctx)
  local current = ctx.session_id
  if ctx.server or not valid_id(current) then return end
  local visits = read_history()
  local current_added = prepend(visits, current)
  if #visits > 1 then
    local result, err = rex.call("session.list")
    if not result then return warn(tostring(err)) end
    local live = {}
    for _, session in ipairs(result.sessions or {}) do
      live[session.session_id] = true
    end
    for index = 2, #visits do
      local previous = visits[index]
      if previous ~= current and live[previous] then
        rex.client.queue("session.select", { session_id = previous })
        prepend(visits, previous)
        return save(visits)
      end
    end
  end
  if current_added then save(visits) end
end

return M
