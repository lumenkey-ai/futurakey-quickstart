import assert from "node:assert/strict";
import { createServer } from "node:http";
import { before, after, test } from "node:test";
import { chat, streamChat, APIError } from "../node/chat.mjs";

const key = "lk_test_mock_key";
const requests = [];
const server = createServer(async (req, res) => {
  if (req.headers.authorization !== "Bearer " + key) {
    res.writeHead(401).end();
    return;
  }
  let body = "";
  for await (const chunk of req) body += chunk;
  const payload = JSON.parse(body);
  requests.push([req.url, payload]);
  if (req.url !== "/v1/chat/completions") { res.writeHead(404).end(); return; }
  const status = { "empty-balance": 402, missing: 404, limited: 429 }[payload.model];
  if (status) { res.writeHead(status).end(); return; }
  if (payload.stream) {
    res.writeHead(200, { "Content-Type": "text/event-stream" });
    res.write('data: {"choices":[{"delta":{"role":"assistant"}}]}\n\n');
    res.write('data: {"choices":[{"delta":{"content":"Hello"}}]}\n\n');
    res.end('data: {"choices":[{"delta":{"content":" world"}}]}\n\ndata: [DONE]\n\n');
  } else {
    res.writeHead(200, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ choices: [{ message: { content: "Hello world" } }] }));
  }
});
before(async () => {
  await new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, "127.0.0.1", resolve);
  });
  process.env.FUTURAKEY_BASE_URL = "http://127.0.0.1:" + server.address().port + "/v1";
  process.env.FUTURAKEY_API_KEY = key;
});
after(async () => {
  await new Promise(resolve => server.close(resolve));
});
test("chat submits bare slug and messages", async () => {
  assert.equal(await chat("Hi", { model: "claude-sonnet-4-6:saver" }), "Hello world");
  assert.deepEqual(requests.at(-1), ["/v1/chat/completions", {
    model: "claude-sonnet-4-6:saver", messages: [{ role: "user", content: "Hi" }], stream: false
  }]);
});
test("stream yields content across SSE events", async () => {
  const parts = [];
  for await (const part of streamChat("Hi")) parts.push(part);
  assert.deepEqual(parts, ["Hello", " world"]);
  assert.equal(requests.at(-1)[1].stream, true);
});
for (const [status, model, apiKey] of [[401, "claude-sonnet-4-6", "wrong"], [402, "empty-balance", key], [404, "missing", key], [429, "limited", key]]) {
  test("HTTP " + status + " surfaces without leaking key", async () => {
    const check = e => e instanceof APIError && e.status === status && !e.message.includes(apiKey);
    await assert.rejects(chat("Hi", { model, apiKey }), check);
    await assert.rejects(async () => { for await (const part of streamChat("Hi", { model, apiKey })) {} }, check);
  });
}
test("missing key fails before fetch", async () => {
  const count = requests.length;
  await assert.rejects(chat("Hi", { apiKey: "" }), /FUTURAKEY_API_KEY/);
  assert.equal(requests.length, count);
});
