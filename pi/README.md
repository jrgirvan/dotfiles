# Pi: Xero Portkey gateway

`models.json` adds Portkey alongside Pi's existing providers. It does not change
Pi's default model or replace the Claude bridge.

## Local configuration

The config is stored under XDG and exposed at Pi's required default location:

```text
~/.config/pi -> ~/dotfiles/pi
~/.pi/agent/models.json -> ~/.config/pi/models.json
```

On another machine, create those links only if the destination paths are absent;
merge any existing `models.json` rather than overwriting it. The dotfiles root's
`stow .` also provides `~/.config/pi`.

Authentication runs `opencode auth export portkey` and selects its active API key
at request time. No credential is stored here, and the legacy OpenCode
`auth.json` file is not used. OpenCode, Python 3, and an active Portkey login must
be available on PATH in the environment that launches Pi.

Use `/model` and search for `portkey`. Opening the picker reloads `models.json`.
For example:

```sh
pi --provider portkey --model '@bedrock-open-weight/global.moonshotai.kimi-k3'
```

## Refresh the model list

```sh
node ~/dotfiles/pi/sync-models.mjs
```

The refresh reads the gateway URL from `opencode/opencode.json`, fetches the live
Portkey catalog, and updates only Pi's Portkey provider. It does not edit
OpenCode's configuration or restart its service. It preserves other providers
already in this `models.json`.

- Exact gateway model IDs are retained; embeddings, image generation, and
  moderation models are omitted from the chat picker.
- Existing OpenCode display names and configured context limits are preserved.
  Newly listed models use metadata from the installed Pi catalog, with a
  128,000-token/text-only/non-reasoning fallback for unknown models.
- Output is capped at 16,384 tokens per response. These are client limits, not
  claims about the gateway's maximum output or verified context capacities.
- GPT deployments use Responses; other models use Chat Completions. Gateway
  smoke checks covered OpenAI and Bedrock Astra via Responses, plus Kimi K3,
  Claude Sonnet 4.6, and Gemini 4 Neon via Chat Completions. Every individual
  deployment has not been tested.
- Pricing is not supplied by the gateway catalog, so no upstream pricing is
  copied. Pi's zero cost estimates do **not** mean these models are free.

The refresh currently reads the installed Pi package's generated catalog for
metadata; if Pi changes that layout, it fails without replacing `models.json`.

## Checks

```sh
node --test ~/dotfiles/pi/test-sync-models.mjs
pi --offline --no-extensions --no-mcp --list-models portkey
```
