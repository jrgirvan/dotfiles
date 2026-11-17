import assert from "node:assert/strict";
import test from "node:test";
import { activeKey, buildProvider, credentialCommand } from "./sync-models.mjs";

const source = {
  settings: { baseURL: "https://gateway.example/v1" },
  models: { "@bedrock/global.anthropic.claude-sonnet-4-6": {
    name: "Claude Sonnet 4.6 - Bedrock", limit: { context: 1000000 }
  } }
};
const nativeModels = [
  { id: "claude-sonnet-4-6", provider: "anthropic", name: "Claude Sonnet 4.6",
    reasoning: true, input: ["text", "image"], contextWindow: 200000, maxTokens: 128000 },
  { id: "gpt-6-astra", provider: "openai", name: "GPT-6 Astra",
    reasoning: true, input: ["text", "image"], contextWindow: 1050000, maxTokens: 128000,
    thinkingLevelMap: { off: null, high: "high" } }
];

test("uses only the active OpenCode Portkey credential", () => {
  assert.equal(activeKey([
    { active: false, integrationID: "portkey", value: { key: "old" } },
    { active: true, integrationID: "anthropic", value: { key: "other" } },
    { active: true, integrationID: "portkey", value: { key: "current" } }
  ]), "current");
  assert.throws(() => activeKey([]));
  assert.throws(() => activeKey([{ active: true, integrationID: "portkey", value: { key: " " } }]));
});

test("preserves OpenCode names and context limits without copying credentials", () => {
  const provider = buildProvider([{ id: "@bedrock/global.anthropic.claude-sonnet-4-6" }], source, nativeModels);
  assert.equal(provider.models[0].name, "Claude Sonnet 4.6 - Bedrock");
  assert.equal(provider.models[0].contextWindow, 1000000);
  assert.deepEqual(provider.models[0].input, ["text", "image"]);
  assert.equal(provider.models[0].maxTokens, 16384);
  assert.equal(provider.apiKey, credentialCommand);
  assert.equal(provider.authHeader, true);
});

test("routes GPT models through Responses, including Bedrock deployments", () => {
  const provider = buildProvider([
    { id: "@openai/gpt-6-astra" }, { id: "@bedrock/us.openai.gpt-6-astra" }
  ], source, nativeModels);
  for (const model of provider.models) {
    assert.equal(model.api, "openai-responses");
    assert.equal(model.contextWindow, 1050000);
    assert.deepEqual(model.thinkingLevelMap, { off: null, high: "high" });
  }
});

test("omits embedding, image-generation, and moderation models", () => {
  const provider = buildProvider([
    { id: "@vertexai-us/gemini-embedding-2" },
    { id: "@openai/gpt-image-2.6-flare" },
    { id: "@openai/omni-moderation-latest" },
    { id: "@bedrock-open-weight/global.moonshotai.kimi-k3", slug: "kimi-k3" }
  ], source, nativeModels);
  assert.equal(provider.models.length, 1);
  assert.equal(provider.models[0].api, "openai-completions");
  assert.equal(provider.models[0].contextWindow, 128000);
});

test("rejects duplicate or empty catalogs", () => {
  assert.throws(() => buildProvider([], source, nativeModels));
  assert.throws(() => buildProvider([{ id: "@openai/gpt-6-astra" }, { id: "@openai/gpt-6-astra" }], source, nativeModels));
});
