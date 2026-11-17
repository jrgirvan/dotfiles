require("mdkite").setup({})

vim.keymap.set("n", "<leader>mp", "<cmd>MdKite toggle<cr>", { desc = "Markdown: Toggle preview" })
vim.keymap.set("n", "<leader>mr", "<cmd>MdKite refresh<cr>", { desc = "Markdown: Refresh preview" })
vim.keymap.set("n", "<leader>ms", "<cmd>MdKite stop<cr>", { desc = "Markdown: Stop preview" })
