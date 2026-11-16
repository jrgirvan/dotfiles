import { afterEach, expect, mock, test } from "bun:test"
import { mkdtempSync, readFileSync, existsSync } from "node:fs"
import { join } from "node:path"
import { tmpdir } from "node:os"
const Solid = await import(join(process.env.REX_TEST_NODE_MODULES!, "solid-js/dist/solid.js"))

mock.module("solid-js", () => Solid)
mock.module("@opencode/plugin/tui", () => ({ Plugin: { define: (definition: unknown) => definition } }))

const { default: plugin } = await import("../../opencode/plugins/rex-workspace/tui")
const originalEnv = { ...process.env }
const cleanups: (() => void)[] = []

afterEach(() => {
  cleanups.splice(0).forEach((cleanup) => cleanup())
  process.env = { ...originalEnv }
})

test("two panes in the same project keep independent IDs and track conversation switches", async () => {
  const root = mkdtempSync(join(process.env.REX_TEST_TMPDIR || join(tmpdir(), "opencode"), "rx-identities-"))
  process.env.XDG_STATE_HOME = root
  const blockA = "01234567-89ab-cdef-0123-456789abcde1"
  const blockB = "01234567-89ab-cdef-0123-456789abcde2"
  const path = (block: string) => join(root, "rex-workspace", "identities", `${block}.json`)

  const mount = (block: string, sessionID: string) => {
    process.env.REX_BLOCK = `block:${block}`
    let update!: (route: { type: string; sessionID?: string }) => void
    Solid.createRoot((dispose) => {
      cleanups.push(dispose)
      const [route, setRoute] = Solid.createSignal({ type: "session", sessionID })
      update = setRoute
      plugin.setup({
        ui: {
          router: { current: route },
          slot: ({ render }: { render: () => unknown }) => { render(); return () => {} },
        },
      } as Parameters<typeof plugin.setup>[0])
    })
    return update
  }

  const updateA = mount(blockA, "ses_alpha")
  mount(blockB, "ses_beta")
  await Promise.resolve()
  expect(JSON.parse(readFileSync(path(blockA), "utf8"))).toEqual({ app: "opencode", pid: process.pid, session_id: "ses_alpha" })
  expect(JSON.parse(readFileSync(path(blockB), "utf8"))).toEqual({ app: "opencode", pid: process.pid, session_id: "ses_beta" })
  updateA({ type: "session", sessionID: "ses_gamma" })
  expect(JSON.parse(readFileSync(path(blockA), "utf8")).session_id).toBe("ses_gamma")
  expect(JSON.parse(readFileSync(path(blockB), "utf8")).session_id).toBe("ses_beta")
  updateA({ type: "home" })
  expect(existsSync(path(blockA))).toBe(false)
})

test("outside Rex the plugin installs no effects or files", () => {
  delete process.env.REX_BLOCK
  const result = plugin.setup({} as Parameters<typeof plugin.setup>[0])
  expect(result).toBeUndefined()
})
