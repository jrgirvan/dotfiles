# Toggle Text Wrap Keymap

## Goal

Add a Neovim keymap that toggles text wrapping on and off, with a nicer
wrapped-line experience when wrapping is enabled.

## Keybinding

- Normal mode: `<leader>w`
- Description: `Toggle [w]rap`

## Behaviour

When invoked:

1. Flip `vim.opt.wrap`.
2. When wrapping is enabled, also enable `vim.opt.linebreak` and
   `vim.opt.breakindent` so wrapped lines break at word boundaries and keep
   visual indentation.
3. When wrapping is disabled, turn `linebreak` and `breakindent` off as well.

This keeps the toggle self-contained: one key switches between the current
"no wrap" state and a "nice wrap" state.

## Location

Add the keymap to `nvim/lua/config/keymap.lua`, near the existing toggle
keymaps (`<leader>l` for listchars, `<C-l>` for hlsearch).

## Implementation Sketch

```lua
vim.keymap.set("n", "<leader>w", function()
  local wrap = not vim.opt.wrap:get()
  vim.opt.wrap = wrap
  vim.opt.linebreak = wrap
  vim.opt.breakindent = wrap
end, { desc = "Toggle [w]rap" })
```

## Testing

1. Open Neovim.
2. Open a file with long lines.
3. Press `<leader>w` and verify wrapping is enabled (`:set wrap?` returns
   `wrap`).
4. Press `<leader>w` again and verify wrapping is disabled (`:set wrap?`
   returns `nowrap`).
