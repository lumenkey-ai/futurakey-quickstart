# Coding Tool Configuration Templates for LumenKey (FuturaKey)

Set `FUTURAKEY_API_KEY` (`lk_...`) in your shell profile or secret manager before launching any coding tool. Browse all 133 live bare model slugs and USD rates at https://futurakey.net/models, and check tool-specific endpoint details at https://futurakey.net/academy.

## Claude Code

```sh
# Point ANTHROPIC_BASE_URL to the root domain (not /v1)
export ANTHROPIC_BASE_URL="https://futurakey.net"
export ANTHROPIC_AUTH_TOKEN="$FUTURAKEY_API_KEY"
export ANTHROPIC_MODEL="claude-sonnet-4-6"
```

## Cursor

1. Open **Settings -> Models -> OpenAI API Key**.
2. Paste your `FUTURAKEY_API_KEY` (`lk_...`).
3. Enable **Override OpenAI Base URL** and enter `https://futurakey.net/v1`.
4. Add bare model slugs from https://futurakey.net/models (for example `claude-sonnet-4-6` or `claude-sonnet-4-6:saver`).

## Codex CLI

Add a custom provider block to `~/.codex/config.toml`:

```toml
model = "claude-sonnet-4-6"
model_provider = "futurakey"

[model_providers.futurakey]
name = "LumenKey (FuturaKey)"
base_url = "https://futurakey.net/v1"
env_key = "FUTURAKEY_API_KEY"
wire_api = "responses"
```

## Gemini CLI

```sh
export GEMINI_API_KEY="$FUTURAKEY_API_KEY"
export GOOGLE_GEMINI_BASE_URL="https://futurakey.net"
```

For the latest endpoint paths and protocol notes, see https://futurakey.net/docs and https://futurakey.net/academy.
