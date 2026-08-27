// A plain V2 definition avoids requiring the legacy @opencode-ai/plugin package.
export default {
  id: "gateway-patch",
  async setup(ctx) {
    await ctx.session.hook("http.request", async (event) => {
      if (!event.request.body) return

      // Read a clone: the provider still needs the original one-shot body.
      let body
      try {
        body = await event.request.clone().json()
      } catch {
        return
      }
      if (!body || typeof body !== "object" || Array.isArray(body)) return

      let modified = false

      // Rename max_tokens for newer models.
      if (body.max_tokens !== undefined) {
        body.max_completion_tokens = body.max_tokens
        delete body.max_tokens
        modified = true
      }

      // Remove parameters incompatible with the gateway.
      if (body.reasoningSummary !== undefined) {
        delete body.reasoningSummary
        modified = true
      }
      if (body.reasoning_effort !== undefined) {
        delete body.reasoning_effort
        modified = true
      }

      if (modified) {
        event.request = new Request(event.request, { body: JSON.stringify(body) })
      }
    }, { providerID: "portkey" })
  }
}
