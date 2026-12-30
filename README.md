# LumenKey (FuturaKey) Quickstart

Official quickstart examples for **[LumenKey (FuturaKey)](https://futurakey.net/?utm_source=github&utm_medium=community&utm_campaign=lk_os_202612_starter_kits&utm_content=readme_quickstart)**, the unified multimodal AI API gateway operated by **Futurakey Technologies LLC** (`https://futurakey.net`).

Call **133 live USD-priced models** (77 `STREAM` text LLMs and 56 `ASYNC_JOB` image, video, and audio models) through one OpenAI-compatible API key (`lk_...`) and one prepaid balance.

- **Website:** https://futurakey.net
- **Live Model Catalog & USD Pricing:** https://futurakey.net/models
- **API Documentation:** https://futurakey.net/docs
- **Coding Tool Guides (Claude Code, Cursor, Codex):** https://futurakey.net/academy

*(LumenKey / FuturaKey at `futurakey.net` is a developer AI API gateway and is not affiliated with any mechanical keyboard or hardware brand.)*

## 60-Second Quickstart

Requires Python 3.9+, Node.js 20+, or cURL. No third-party SDK installation is required to run these examples.

Create an API key (`lk_...`) in your [FuturaKey dashboard](https://futurakey.net/?utm_source=github&utm_medium=community&utm_campaign=lk_os_202612_starter_kits&utm_content=readme_quickstart), export it in your shell, and run a test call:

```sh
export FUTURAKEY_API_KEY="lk_your_key_here"
export FUTURAKEY_BASE_URL="https://futurakey.net/v1" # Check https://futurakey.net/docs for the latest endpoint URL
python3 python/chat.py "Say hello in three words."
```

## Python

```python
from python.chat import chat, stream_chat

print(chat("Say hello.", model="claude-sonnet-4-6"))
for text in stream_chat("Say hello.", model="claude-sonnet-4-6:saver"):
    print(text, end="", flush=True)
print()
```

## TypeScript / Node.js

Standard `fetch` in Node.js 20+:

```typescript
const baseURL = process.env.FUTURAKEY_BASE_URL || "https://futurakey.net/v1";
const apiKey = process.env.FUTURAKEY_API_KEY;
if (!apiKey) throw new Error("Set FUTURAKEY_API_KEY");

const response = await fetch(baseURL.replace(/\/+$/, "") + "/chat/completions", {
  method: "POST",
  headers: {
    Authorization: `Bearer ${apiKey}`,
    "Content-Type": "application/json"
  },
  body: JSON.stringify({
    model: "claude-sonnet-4-6",
    messages: [{ role: "user", content: "Say hello." }],
    stream: false
  })
});
if (!response.ok) throw new Error(`HTTP ${response.status}`);
console.log((await response.json()).choices[0].message.content);
```

Runnable JavaScript:

```sh
node node/chat.mjs "Say hello."
node node/chat.mjs --stream "Say hello."
```

## cURL

```sh
./curl/chat.sh
# Or call the endpoint directly:
curl --fail-with-body "${FUTURAKEY_BASE_URL:-https://futurakey.net/v1}/chat/completions" \
  -H "Authorization: Bearer $FUTURAKEY_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"claude-sonnet-4-6","messages":[{"role":"user","content":"Say hello."}],"stream":false}'
```

## Async Video, Image, and Audio Jobs

FuturaKey unifies 56 `ASYNC_JOB` endpoints (Seedance, Wan, Kling, Veo, Hailuo, MiniMax, PixVerse, Seedream, Flux, GPT Image, and Suno) under a submit-and-poll workflow. Check https://futurakey.net/docs/api/generation for model-specific parameters.

```python
from python.async_media import submit, job_status
import time

job_id = submit("A slow camera pan over a mountain lake", model="kling-3.0")
for attempt in range(120):
    job = job_status(job_id)
    if job["status"] == "succeeded":
        print(job["output"])
        break
    if job["status"] not in ("queued", "pending", "running"):
        raise RuntimeError("Job failed or returned an unknown state")
    time.sleep(3)
else:
    raise TimeoutError("Polling limit reached")
```

## Model Slugs

LumenKey (FuturaKey) uses bare model slugs without vendor prefixes, such as `claude-sonnet-4-6`, `claude-sonnet-4-6:saver`, `kling-3.0`, `veo-3.1-fast`, `flux-2-pro`, and `suno`. Browse all 133 live models and USD rates at https://futurakey.net/models.

## Coding Tools

See [examples/coding-tools.md](examples/coding-tools.md) for Claude Code, Cursor, Codex, and Gemini CLI setup templates.

## Common Error Codes

| Status | Meaning | Typical fix |
| :--- | :--- | :--- |
| `401` | Invalid or missing API key | Check your `lk_...` key and `Authorization: Bearer` header. |
| `402` | Insufficient prepaid balance | Top up your USD balance in the dashboard. |
| `404` | Unknown model slug or route | Verify the exact bare slug at https://futurakey.net/models and `/v1` path. |
| `429` | Rate limit reached | Wait and retry with exponential backoff. |

## Local Tests

```sh
python3 -m unittest discover -s tests -v
node --test tests/test_node.mjs
```

All tests run locally against mock HTTP servers on `127.0.0.1` with a dummy key (`lk_test_mock_key`). No external network access or real API key is required.

## Privacy & License

- **Privacy Policy:** https://futurakey.net/privacy
- **Terms of Service:** https://futurakey.net/terms
- **License:** [MIT](LICENSE)
