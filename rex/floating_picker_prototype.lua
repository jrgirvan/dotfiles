-- Throwaway prototype: compare a centered fzf pane with the native picker.
local picker = require("picker")
local M = {}
-- Nerd Fonts: nf-fa-bookmark, nf-dev-tmux, nf-fa-folder.
local icons = { star = "", terminal = "", folder = "" }

local select_project = [[
local session_id = require("picker").select_id(rex.args.choice)
require("session_history").record_switch({session_id = rex.args.source}, session_id)
]]

local run_fzf = [[
fzf_bin=$(command -v fzf) || fzf_bin="$HOME/.local/share/mise/shims/fzf"
rex_bin=$(command -v rex) || rex_bin="$HOME/Library/Application Support/com.superlogical.rex/RexServer/Versions/Current/Rex Server.app/Contents/MacOS/rex"
fail() { printf '%s\nPress Enter to close.\n' "$1"; read -r unused; exit 1; }
[ -x "$fzf_bin" ] && [ -x "$rex_bin" ] || fail 'The floating picker could not find fzf or rex.'
unset FZF_DEFAULT_OPTS FZF_DEFAULT_OPTS_FILE
tab=$(printf '\t')
choice=$(printf '%s\n' "$1" | "$fzf_bin" --delimiter="$tab" --with-nth=2.. --accept-nth=1 \
  --layout=reverse --prompt='Project > ' --header='Enter: open  ·  Esc: cancel' --no-multi)
case $? in
  0) ;;
  1|130) exit 0 ;;
  *) fail 'fzf failed to start.' ;;
esac
[ -n "$choice" ] || exit 0
printf '%s\n' "package.path = rex.args.modules .. ';' .. package.path; $5" | \
  "$rex_bin" --autostart=false -C "$2" do --all - "source=$3" "modules=$4" "choice=$choice" \
  || fail 'Rex could not switch sessions.'
]]

function M.run(ctx)
  if not ctx.session_id or not ctx.client_id or ctx.server then return end
  local items = picker.collect()
  local rows = {}
  for _, item in ipairs(items) do
    if not item.id:find("%c") then
      local display = (item.title .. "  ·  " .. item.subtitle):gsub("%c", " ")
      rows[#rows + 1] = item.id .. "\t" .. (icons[item.icon] or " ") .. "  " .. display
    end
  end
  if #rows == 0 then return end
  local config = os.getenv("XDG_CONFIG_HOME") or os.getenv("HOME") .. "/.config"
  -- Center a 72% × 64% layer using Rex's fractional [x, y, width, height] bounds.
  local _, err = rex.session.new_layer({
    session_id = ctx.session_id,
    bounds = { 0.14, 0.18, 0.72, 0.64 },
    focus = true,
    layout = rex.layout.block({
      flavor = "com.superlogical.terminal.shell",
      options = {
        shell = "none",
        command = {
          "/bin/sh",
          "-c",
          run_fzf,
          "rex-floating-picker",
          table.concat(rows, "\n"),
          ctx.client_id,
          ctx.session_id,
          config .. "/rex/?.lua",
          select_project
        }
      }
    })
  })
  if err then error(err, 0) end
end

return M
