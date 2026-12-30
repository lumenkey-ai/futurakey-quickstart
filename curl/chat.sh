#!/usr/bin/env bash
set -euo pipefail
: "${FUTURAKEY_API_KEY:?Set FUTURAKEY_API_KEY}"
# Configure FUTURAKEY_BASE_URL as needed (see https://futurakey.net/docs).
base_url="${FUTURAKEY_BASE_URL:-https://futurakey.net/v1}"
curl -q --silent --show-error --fail-with-body --max-time 30 \
  "${base_url%/}/chat/completions" \
  -H "Authorization: Bearer ${FUTURAKEY_API_KEY}" \
  -H "Content-Type: application/json" \
  -d '{"model":"claude-sonnet-4-6","messages":[{"role":"user","content":"Say hello in three words."}],"stream":false}'
