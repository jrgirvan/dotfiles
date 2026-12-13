-- Native project/session picker. No terminal input or session renaming.
local M = {}
local terminal = "com.superlogical.terminal"
local home = assert(os.getenv("HOME")):gsub("/+$", "")
local bookmarks = require("bookmarks")
local bookmark_targets, bookmark_items = {}, {}

local function basename(path) return path:match("([^/]+)/*$") or path end

local function display_path(path)
  if path == home then return "~" end
  if path:sub(1, #home + 1) == home .. "/" then return "~" .. path:sub(#home + 1) end
  return path
end

local function warn(message) rex.log("warn", "Project picker: " .. message) end

for _, bookmark in ipairs(bookmarks) do
  local path = bookmark.path:gsub("^~/", function() return home .. "/" end):gsub("/+$", "")
  if path == "" then path = "/" end
  local id = "bookmark:" .. path
  if path:sub(1, 1) == "/" and not bookmark_targets[id] then
    bookmark_targets[id] = { path = path, name = bookmark.name }
    bookmark_items[#bookmark_items + 1] = {
      id = id,
      title = bookmark.name,
      subtitle = display_path(path),
      detail = "Bookmark",
      icon = "star"
    }
  end
end

local function session_info(session)
  local view = rex.session.view({ session_id = session.session_id })
  if not view then return end
  local blocks = {}
  for _, window in ipairs(view.windows or {}) do
    for _, layer in ipairs(window.layers or {}) do
      for _, block in ipairs(layer.blocks or {}) do
        if block.creator_name == terminal then
          local entry = { session_id = session.session_id, block_id = block.block_id, host_id = block.host_id }
          if window.window_id == view.active_window_id and block.block_id == window.focused_block_id then
            table.insert(blocks, 1, entry)
          else
            blocks[#blocks + 1] = entry
          end
        end
      end
    end
  end
  return blocks
end

function M.collect(sessions_only)
  local status = assert(rex.call("server.status"))
  local sessions = assert(rex.call("session.list"))
  local items, targets, represented = {}, {}, {}
  if not sessions_only then
    for _, item in ipairs(bookmark_items) do
      items[#items + 1] = item
      targets[item.id] = bookmark_targets[item.id]
    end
  end
  local local_block
  for _, session in ipairs(sessions.sessions or {}) do
    local blocks = session_info(session)
    local path, host_id
    for _, block in ipairs(blocks or {}) do
      if status.host_id and block.host_id == status.host_id then local_block = local_block or block end
      if not path then
        local process = rex.block.call(terminal, "process", {
          session_id = block.session_id,
          block_id = block.block_id
        })
        local cwd = process and process.foreground and process.foreground.cwd
        if type(cwd) == "string" and cwd:sub(1, 1) == "/" then
          path, host_id = cwd:gsub("/+$", ""), block.host_id
          if path == "" then path = "/" end
        end
      end
    end
    items[#items + 1] = {
      id = session.session_id,
      title = path and basename(path) or session.label,
      subtitle = path and (display_path(path) .. " — " .. session.label) or session.label,
      detail = "Session",
      icon = "terminal"
    }
    targets[session.session_id] = { session_id = session.session_id }
    if path and status.host_id and host_id == status.host_id then represented[path] = session.session_id end
  end
  if sessions_only then return items, targets, local_block, represented end
  local folders = {}
  if local_block then
    for _, root in ipairs({ home, home .. "/personal", home .. "/work" }) do
      local listing = rex.block.call(terminal, "list_dir", {
        session_id = local_block.session_id,
        block_id = local_block.block_id,
        path = root
      })
      if listing and listing.status == "ok" then
        for _, entry in ipairs(listing.entries or {}) do
          local path = listing.path .. "/" .. entry.name
          if not represented[path] and not bookmark_targets["bookmark:" .. path] and not targets["dir:" .. path] then
            local id = "dir:" .. path
            folders[#folders + 1] = {
              id = id,
              title = entry.name,
              subtitle = display_path(path),
              detail = "Directory",
              icon = "folder"
            }
            targets[id] = { path = path }
          end
        end
        if listing.truncated then warn("directory listing truncated: " .. display_path(root)) end
      elseif not listing or listing.status ~= "missing" then
        warn("could not list " .. display_path(root))
      end
    end
  else
    warn("no local terminal available to list directories")
  end
  table.sort(folders, function(a, b) return a.subtitle < b.subtitle end)
  for _, folder in ipairs(folders) do
    items[#items + 1] = folder
  end
  if #items > 2000 then
    warn("showing the first 2000 entries")
    while #items > 2000 do
      table.remove(items)
    end
  end
  return items, targets, local_block, represented
end

function M.select(target)
  -- The picker can be open while sessions close, open, or change directory.
  local _, current_targets, local_block, represented = M.collect(true)
  local session_id = target.session_id or represented[target.path]
  if session_id and not current_targets[session_id] then
    warn("that session has closed; open the picker again")
    return
  end
  if not session_id then
    if not local_block then return end
    local directory = rex.block.call(terminal, "list_dir", {
      session_id = local_block.session_id,
      block_id = local_block.block_id,
      path = target.path,
      limit = 1
    })
    if not directory or directory.status ~= "ok" then
      warn("directory is no longer accessible: " .. display_path(target.path))
      return
    end
    local created, err = rex.call("session.create", {
      label = (target.name or basename(target.path)):sub(1, 128),
      initial_windows = {
        {
          window_label = "Terminal",
          layout = rex.layout.block({ flavor = terminal .. ".shell", options = { cwd = target.path } })
        }
      }
    })
    if not created then
      warn("could not create session: " .. tostring(err))
      return
    end
    session_id = created.session_id
  end
  rex.client.queue("session.select", { session_id = session_id })
  return session_id
end

function M.select_id(id)
  local target = bookmark_targets[id]
  if target then return M.select(target) end
  if id:sub(1, 4) == "dir:" then return M.select({ path = id:sub(5) }) end
  if id:sub(1, 8) == "session:" then return M.select({ session_id = id }) end
end

function M.run()
  local items, targets = M.collect()
  local choice, why, detail = rex.ui.pick({
    title = "Open project or session",
    placeholder = "Filter sessions and directories…",
    items = items
  })
  if not choice then
    if why ~= "cancelled" then warn((why or "failed") .. ": " .. (detail or "no selection")) end
    return
  end
  local target = targets[choice]
  if target then return M.select(target) end
end

return M
