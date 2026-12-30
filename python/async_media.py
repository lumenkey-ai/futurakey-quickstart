"""Illustrative async media contract, verified against the local Mock only."""
import argparse
import json
import time
from urllib.parse import quote

if __package__:
    from .chat import APIError, request
else:
    from chat import APIError, request

# Check https://futurakey.net/docs/api/generation for model-specific payload
# schema with the production contract before any live media submission.
CREATE_PATH = "/generations"


class JobFailed(RuntimeError):
    pass


def submit(prompt, *, model="kling-3.0"):
    with request(CREATE_PATH, {"model": model, "prompt": prompt}) as response:
        return json.load(response)["id"]


def job_status(job_id):
    with request(CREATE_PATH + "/" + quote(job_id, safe="")) as response:
        return json.load(response)


def generate(prompt, *, model="kling-3.0", poll_interval=3, max_polls=120):
    if poll_interval < 0 or max_polls < 1:
        raise ValueError("Use a nonnegative interval and at least one poll")
    job_id = submit(prompt, model=model)
    for attempt in range(max_polls):
        if attempt:
            time.sleep(poll_interval)
        result = job_status(job_id)
        state = result["status"]
        if state == "succeeded":
            return result
        if state in ("failed", "cancelled", "canceled"):
            raise JobFailed(f"Job ended with status {state}")
        if state not in ("queued", "pending", "running"):
            raise JobFailed("Unknown job status; verify the API schema")
    raise TimeoutError("Polling limit reached; the remote job may still be running")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prompt")
    parser.add_argument("--model", default="kling-3.0")
    parser.add_argument("--poll-interval", type=float, default=3)
    parser.add_argument("--max-polls", type=int, default=120)
    parser.add_argument("--confirm-contract", action="store_true",
                        help="Confirm the live endpoint and schema have been verified")
    args = parser.parse_args()
    if not args.confirm_contract:
        parser.error("Mock contract only. Verify production schema before using --confirm-contract.")
    try:
        print(json.dumps(generate(args.prompt, model=args.model,
                                  poll_interval=args.poll_interval,
                                  max_polls=args.max_polls), indent=2))
    except (APIError, ValueError, JobFailed, TimeoutError) as exc:
        parser.exit(1, str(exc) + "\n")


if __name__ == "__main__":
    main()
