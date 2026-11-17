#!/usr/bin/env node
import { execFileSync } from "node:child_process";
import { existsSync, readFileSync, realpathSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const directory = dirname(fileURLToPath(import.meta.url));
export const credentialCommand = "!opencode auth export portkey | python3 -c 'import json,sys; entries=json.load(sys.stdin); active=[e for e in entries if e.get(\"active\") and e.get(\"integrationID\")==\"portkey\"]; assert len(active)==1, \"Expected one active Portkey credential\"; print(active[0][\"value\"][\"key\"])'";

export function activeKey(entries) {
  const active = entries.filter((entry) => entry.active && entry.integrationID === "portkey");
  if (active.length !== 1 || !active[0].value?.key?.trim()) {
    throw new Error("Expected one active, non-empty OpenCode Portkey API key");
  }
  return active[0].value.key;
}

function normalizedId(id) {
  return id.split("/").at(-1).toLowerCase()
    .replace(/^(global\.|us\.|in\.)/, "")
    .replace(/^(anthropic\.|moonshotai\.|openai\.|zai\.)/, "")
    .replace(/@(\d{8})$/, "-$1")
    .replace(/-v\d+(?::\d+)?$/, "");
}

export function buildProvider(entries, source, nativeModels) {
  const hosts = {
    "azure-open-weight": "Azure", "azure-openai": "Azure", bedrock: "Bedrock",
    "bedrock-open-weight": "Bedrock", "vertex-ai-claude-models": "Vertex",
    "vertexai-us": "Vertex", "vertexai-preview": "Vertex", openai: "OpenAI"
  };
  const models = entries.filter(({ id }) => !/embed|gpt-image|moderation/i.test(id)).map(({ id, slug }) => {
    const host = id.slice(1).split("/")[0];
    const preferred = host.startsWith("bedrock") ? "amazon-bedrock"
      : host === "azure-openai" ? "azure"
      : host.startsWith("vertex") ? (id.includes("claude") ? "anthropic" : "google-vertex")
      : "openai";
    const candidates = nativeModels.filter((model) => normalizedId(model.id) === normalizedId(id));
    const native = candidates.find((model) => model.provider === preferred) ?? candidates[0];
    const previous = source.models?.[id];
    const responses = /(?:^|\.)gpt-/.test(id.split("/").at(-1));
    const model = {
      id,
      name: previous?.name ?? `${native?.name ?? slug ?? id.split("/").at(-1)} - ${hosts[host] ?? host}`,
      api: responses ? "openai-responses" : "openai-completions",
      reasoning: native?.reasoning ?? false,
      input: native?.input ?? ["text"],
      contextWindow: previous?.limit?.context ?? native?.contextWindow ?? 128000,
      maxTokens: Math.min(native?.maxTokens ?? 16384, 16384)
    };
    if (responses && native?.thinkingLevelMap) model.thinkingLevelMap = native.thinkingLevelMap;
    if (!responses) model.compat = { maxTokensField: "max_tokens" };
    return model;
  }).sort((a, b) => a.id.localeCompare(b.id));
  if (!models.length || new Set(models.map((model) => model.id)).size !== models.length) {
    throw new Error("Gateway returned an empty or duplicate chat-model catalog");
  }
  return {
    name: "Portkey (Xero)", baseUrl: source.settings.baseURL,
    api: "openai-completions", apiKey: credentialCommand, authHeader: true, models
  };
}

async function nativeCatalog() {
  // Resolve the catalog from the installed Pi rather than hard-coding a mise version.
  const executable = realpathSync(execFileSync("which", ["pi"], { encoding: "utf8" }).trim());
  const require = createRequire(executable);
  const packageDirectory = require.resolve.paths("@earendil-works/pi-ai")
    .map((path) => join(path, "@earendil-works/pi-ai"))
    .find((path) => existsSync(join(path, "dist/models.generated.js")));
  if (!packageDirectory) throw new Error("Cannot find the installed Pi model catalog");
  const { MODELS } = await import(pathToFileURL(join(packageDirectory, "dist/models.generated.js")));
  return Object.values(MODELS).flatMap((provider) => Object.values(provider));
}

async function main() {
  const source = JSON.parse(readFileSync(join(directory, "../opencode/opencode.json"), "utf8")).providers.portkey;
  let exported;
  try {
    exported = execFileSync("opencode", ["auth", "export", "portkey"], {
      encoding: "utf8", stdio: ["ignore", "pipe", "pipe"]
    });
  } catch {
    throw new Error("Could not export OpenCode's active Portkey credential");
  }
  const key = activeKey(JSON.parse(exported));
  const entries = [];
  let expectedTotal;
  for (let offset = 0; ; offset += 100) {
    const response = await fetch(`${source.settings.baseURL}/models?limit=100&offset=${offset}`, {
      headers: { "x-portkey-api-key": key, "x-portkey-fetch-integrated-models": "true" },
      signal: AbortSignal.timeout(30000)
    });
    if (!response.ok) throw new Error(`Portkey catalog request failed: HTTP ${response.status}`);
    const page = await response.json();
    if (Number.isInteger(page.total)) expectedTotal = page.total;
    if (!Array.isArray(page.data)) throw new Error("Invalid gateway catalog response");
    if (!page.data.length) {
      if (entries.length && entries.length < page.total) throw new Error("Incomplete gateway catalog");
      break;
    }
    entries.push(...page.data);
    if (entries.length >= (page.total ?? Infinity) || page.data.length < 100) break;
  }
  if (expectedTotal !== undefined && entries.length < expectedTotal) {
    throw new Error("Incomplete gateway catalog; existing models.json left unchanged");
  }
  const provider = buildProvider(entries, source, await nativeCatalog());
  const output = join(directory, "models.json");
  const config = existsSync(output) ? JSON.parse(readFileSync(output, "utf8")) : {};
  config.$schema = "https://pi.dev/schemas/models.schema.json";
  config.providers = { ...config.providers, portkey: provider };
  writeFileSync(output, `${JSON.stringify(config, null, 2)}\n`);
  console.log(`Updated ${output}: ${provider.models.length} chat models (${entries.length - provider.models.length} non-chat models omitted).`);
}

if (process.argv[1] && fileURLToPath(import.meta.url) === realpathSync(process.argv[1])) {
  main().catch((error) => {
    console.error(error.message);
    process.exitCode = 1;
  });
}
