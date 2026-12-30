"""Minimal OpenAI compatible chat client using only the standard library."""
import argparse
import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen

# Configure FUTURAKEY_BASE_URL as needed (see https://futurakey.net/docs).
DEFAULT_BASE_URL = "https://futurakey.net/v1"
DEFAULT_MODEL = "claude-sonnet-4-6"

ERRORS = {
    401: "Check your API key.",
    402: "Check your available balance.",
    404: "Check the exact model slug and endpoint.",
    429: "Rate limited. Wait before retrying.",
}


class APIError(RuntimeError):
    def __init__(self, status):
        self.status = status
        super().__init__(f"HTTP {status}: {ERRORS.get(status, 'Request failed.')}")


def request(path, payload=None, *, stream=False):
    key = os.environ.get("FUTURAKEY_API_KEY", "").strip()
    if not key:
        raise ValueError("Set FUTURAKEY_API_KEY")
    base = os.environ.get("FUTURAKEY_BASE_URL") or DEFAULT_BASE_URL
    headers = {"Authorization": f"Bearer {key}",
               "Accept": "text/event-stream" if stream else "application/json"}
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
    req = Request(base.rstrip("/") + path, data=data, headers=headers)
    try:
        return urlopen(req, timeout=30)
    except HTTPError as exc:
        exc.close()
        raise APIError(exc.code) from None


def chat(prompt, *, model=DEFAULT_MODEL):
    payload = {"model": model, "messages": [{"role": "user", "content": prompt}],
               "stream": False}
    with request("/chat/completions", payload) as response:
        return json.load(response)["choices"][0]["message"]["content"]


def stream_chat(prompt, *, model=DEFAULT_MODEL):
    payload = {"model": model, "messages": [{"role": "user", "content": prompt}],
               "stream": True}
    with request("/chat/completions", payload, stream=True) as response:
        event = []
        for raw in response:
            line = raw.decode("utf-8").rstrip("\r\n")
            if line.startswith("data:"):
                event.append(line[5:].lstrip(" "))
            elif not line and event:
                data = "\n".join(event)
                event.clear()
                if data == "[DONE]":
                    return
                for choice in json.loads(data).get("choices", []):
                    if choice.get("index", 0) == 0:
                        content = choice.get("delta", {}).get("content")
                        if content:
                            yield content


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prompt", nargs="?", default="Say hello in three words.")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--stream", action="store_true")
    args = parser.parse_args()
    try:
        if args.stream:
            for part in stream_chat(args.prompt, model=args.model):
                print(part, end="", flush=True)
            print()
        else:
            print(chat(args.prompt, model=args.model))
    except (APIError, ValueError) as exc:
        parser.exit(1, str(exc) + "\n")


if __name__ == "__main__":
    main()
