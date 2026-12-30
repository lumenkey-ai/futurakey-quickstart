import json
import os
import subprocess
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from python.chat import APIError, chat, stream_chat
from python.async_media import generate, JobFailed

KEY = "lk_test_mock_key"
ROOT = Path(__file__).resolve().parents[1]


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, code, body, content_type="application/json"):
        payload = body.encode() if isinstance(body, str) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def authorized(self):
        if self.headers.get("Authorization") != "Bearer " + KEY:
            self.reply(401, {"error": {"message": "invalid key"}})
            return False
        return True

    def do_POST(self):
        if not self.authorized():
            return
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.requests.append(("POST", self.path, body))
        if self.path == "/v1/chat/completions":
            model = body["model"]
            if model in {"empty-balance", "missing", "limited"}:
                code = {"empty-balance": 402, "missing": 404, "limited": 429}[model]
                self.reply(code, {"error": {"message": "mock error"}})
            elif body.get("stream"):
                self.reply(200, 'data: {"choices":[{"delta":{"role":"assistant"}}]}\n\n'
                           'data: {"choices":[{"delta":{"content":"Hello"}}]}\n\n'
                           'data: {"choices":[{"delta":{"content":" world"}}]}\n\n'
                           'data: [DONE]\n\n', "text/event-stream")
            else:
                self.reply(200, {"choices": [{"message": {"content": "Hello world"}}]})
        elif self.path == "/v1/generations":
            self.reply(200, {"id": "job-123"})
        else:
            self.reply(404, {"error": {"message": "unknown route"}})

    def do_GET(self):
        if not self.authorized():
            return
        self.server.requests.append(("GET", self.path, None))
        if self.path != "/v1/generations/job-123":
            self.reply(404, {})
            return
        status = self.server.statuses.pop(0) if self.server.statuses else "running"
        self.reply(200, {"id": "job-123", "status": status, "output": ["mock-result"]})


class QuickstartTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = "http://127.0.0.1:%d/v1" % cls.server.server_port

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def setUp(self):
        self.server.requests = []
        self.server.statuses = []
        self.env = patch.dict(os.environ, {
            "FUTURAKEY_API_KEY": KEY,
            "FUTURAKEY_BASE_URL": self.base,
            "NO_PROXY": "127.0.0.1",
            "no_proxy": "127.0.0.1",
        })
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_chat_uses_bare_slug_and_messages(self):
        self.assertEqual(chat("Hi", model="claude-sonnet-4-6:saver"), "Hello world")
        self.assertEqual(self.server.requests, [("POST", "/v1/chat/completions", {
            "model": "claude-sonnet-4-6:saver",
            "messages": [{"role": "user", "content": "Hi"}], "stream": False
        })])

    def test_stream_yields_only_content(self):
        self.assertEqual(list(stream_chat("Hi")), ["Hello", " world"])
        self.assertTrue(self.server.requests[0][2]["stream"])

    def test_media_video_and_image_polling(self):
        for model in ("kling-3.0", "flux-2-pro"):
            with self.subTest(model=model):
                self.server.requests = []
                self.server.statuses = ["queued", "running", "succeeded"]
                result = generate("A blue sky", model=model, poll_interval=0, max_polls=3)
                self.assertEqual(result["output"], ["mock-result"])
                self.assertEqual(self.server.requests, [
                    ("POST", "/v1/generations", {"model": model, "prompt": "A blue sky"}),
                    *[("GET", "/v1/generations/job-123", None)] * 3,
                ])

    def test_failed_job_stops(self):
        self.server.statuses = ["failed"]
        with self.assertRaises(JobFailed):
            generate("Hi", poll_interval=0, max_polls=3)
        self.assertEqual(len(self.server.requests), 2)

    def test_poll_limit(self):
        with self.assertRaises(TimeoutError):
            generate("Hi", poll_interval=0, max_polls=2)
        self.assertEqual(len(self.server.requests), 3)

    def test_401_402_404_429(self):
        for status, model, key in [(401, "claude-sonnet-4-6", "wrong"),
                                   (402, "empty-balance", KEY),
                                   (404, "missing", KEY), (429, "limited", KEY)]:
            with self.subTest(status=status), patch.dict(os.environ, {"FUTURAKEY_API_KEY": key}):
                for call in (lambda: chat("Hi", model=model),
                             lambda: list(stream_chat("Hi", model=model))):
                    with self.assertRaises(APIError) as caught:
                        call()
                    self.assertEqual(caught.exception.status, status)
                    self.assertNotIn(key, str(caught.exception))

    def test_media_401(self):
        with patch.dict(os.environ, {"FUTURAKEY_API_KEY": "wrong"}):
            with self.assertRaises(APIError) as caught:
                generate("Hi", poll_interval=0)
            self.assertEqual(caught.exception.status, 401)

    def test_missing_key_stops_before_request(self):
        with patch.dict(os.environ, {"FUTURAKEY_API_KEY": ""}):
            with self.assertRaises(ValueError):
                chat("Hi")
        self.assertEqual(self.server.requests, [])

    def test_curl_script(self):
        result = subprocess.run(["bash", str(ROOT / "curl/chat.sh")], capture_output=True,
                                text=True, check=True, timeout=10)
        self.assertEqual(json.loads(result.stdout)["choices"][0]["message"]["content"],
                         "Hello world")
        self.assertEqual(self.server.requests[0][2]["model"], "claude-sonnet-4-6")


if __name__ == "__main__":
    unittest.main()
