import { Plugin } from "@opencode/plugin/tui"
import { createEffect } from "solid-js"
import { mkdirSync, renameSync, unlinkSync, writeFileSync } from "node:fs"
import { homedir } from "node:os"
import { join } from "node:path"

// TUI-local, not a server plugin: a shared OpenCode server cannot identify panes.
// https://opencode.ai/v2/docs/build/plugins/cli#routes-and-tabs
export default Plugin.define({
  id: "rex.workspace",
  setup(context) {
    const block = process.env.REX_BLOCK?.match(/^block:([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})$/i)?.[1]
    if (!block) return
    const directory = join(process.env.XDG_STATE_HOME || join(homedir(), ".local/state"), "rex-workspace", "identities")
    const path = join(directory, `${block}.json`)

    return context.ui.slot({
      append: "app",
      render: () => {
        createEffect(() => {
          const route = context.ui.router.current()
          try {
            if (route.type !== "session") {
              try { unlinkSync(path) } catch (error) {
                if ((error as NodeJS.ErrnoException).code !== "ENOENT") throw error
              }
              return
            }
            if (!/^ses_[\w-]{1,196}$/.test(route.sessionID)) return
            mkdirSync(directory, { recursive: true, mode: 0o700 })
            const temporary = `${path}.${process.pid}.tmp`
            writeFileSync(temporary, JSON.stringify({ app: "opencode", pid: process.pid, session_id: route.sessionID }), { mode: 0o600 })
            renameSync(temporary, path)
          } catch (error) {
            // Persistence must never break the agent UI or issue a model request.
            console.error("Rex workspace: could not record active conversation", error)
          }
        })
        return null
      },
    })
  },
})
