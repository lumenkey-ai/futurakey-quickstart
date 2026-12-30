import { pathToFileURL } from "node:url";

// Configure FUTURAKEY_BASE_URL as needed (see https://futurakey.net/docs).
const DEFAULT_BASE_URL = "https://futurakey.net/v1";
const DEFAULT_MODEL = "claude-sonnet-4-6";
const errors = {
  401: "Check your API key.",
  402: "Check your available balance.",
  404: "Check the exact model slug and endpoint.",
  429: "Rate limited. Wait before retrying.",
};

export class APIError extends Error {
  constructor(status) {
    super(`HTTP ${status}: ${errors[status] ?? "Request failed."}`);
    this.name = "APIError";
    this.status = status;
  }
}

async function request(prompt, stream, {
  model = DEFAULT_MODEL,
  apiKey = process.env.FUTURAKEY_API_KEY,
  baseURL = process.env.FUTURAKEY_BASE_URL || DEFAULT_BASE_URL,
} = {}) {
  if (!apiKey?.trim()) throw new Error("Set FUTURAKEY_API_KEY");
  const response = await fetch(baseURL.replace(/\/+$/, "") + "/chat/completions", {
    method: "POST",
    redirect: "error",
    headers: {
      "Authorization": "Bearer " + apiKey.trim(),
      "Content-Type": "application/json",
      "Accept": stream ? "text/event-stream" : "application/json",
    },
    body: JSON.stringify({ model, messages: [{ role: "user", content: prompt }], stream }),
    signal: AbortSignal.timeout(30000),
  });
  if (!response.ok) {
    await response.body?.cancel();
    throw new APIError(response.status);
  }
  return response;
}

export async function chat(prompt, options) {
  const response = await request(prompt, false, options);
  return (await response.json()).choices[0].message.content;
}

export async function* streamChat(prompt, options) {
  const response = await request(prompt, true, options);
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  let event = [];
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += value;
      let newline;
      while ((newline = buffer.indexOf("\n")) !== -1) {
        const line = buffer.slice(0, newline).replace(/\r$/, "");
        buffer = buffer.slice(newline + 1);
        if (line.startsWith("data:")) event.push(line.slice(5).replace(/^ /, ""));
        else if (line === "" && event.length) {
          const data = event.join("\n");
          event = [];
          if (data === "[DONE]") return;
          for (const choice of JSON.parse(data).choices ?? []) {
            if ((choice.index ?? 0) === 0 && choice.delta?.content) {
              yield choice.delta.content;
            }
          }
        }
      }
    }
  } finally {
    await reader.cancel();
    reader.releaseLock();
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const args = process.argv.slice(2);
  const streaming = args.includes("--stream");
  const prompt = args.filter(arg => arg !== "--stream").join(" ") || "Say hello in three words.";
  try {
    if (streaming) {
      for await (const part of streamChat(prompt)) process.stdout.write(part);
      console.log();
    } else console.log(await chat(prompt));
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
