# Model access

From Week 6, the intake agents call **Claude Haiku** through the FDE program model gateway. The gateway speaks the Anthropic Messages API, so the official SDK works unchanged with a different base URL and key.

## Get a key

1. Sign in to the FDE program site and open **Model access**.
2. Press **Get my key**. The key starts with `fdeg_` and is shown once. Rotating it revokes the old one.
3. Copy `.env.example` to `.env` and paste the key into `FDE_GATEWAY_KEY`. `.env` is git-ignored.

Never commit the key, print it, log it, or paste it into chat, issues, or pull requests. If it leaks, rotate it on the same page.

## Call it

```python
import os
import anthropic

client = anthropic.Anthropic(
    base_url=os.environ["FDE_GATEWAY_BASE_URL"],
    api_key=os.environ["FDE_GATEWAY_KEY"],
)
reply = client.messages.create(
    model="claude-haiku-4-5",
    max_tokens=512,
    messages=[{"role": "user", "content": "Extract the reference and amount from this synthetic document: ..."}],
)
```

LangChain's `ChatAnthropic` takes the same `base_url` and `api_key`.

## Limits

| Limit | Value |
| --- | --- |
| Model | Claude Haiku only |
| Output | `max_tokens` up to 1024, no streaming, no server tools |
| Input | text, plus up to five base64 images or PDFs per request, 4.5 MB body |
| Spend | a small daily cap per learner; the gateway answers `429` with `x-should-retry: false` when it is reached and resets the next day |

Handle `429` and `529` like any provider error: back off, then fall back to the local provider. Tag a request with an `x-fde-feature` header (for example `cr-006-extract`) to see it grouped in your traces.

## Tests stay offline

The suite must pass with no key and no network. Use a scripted fake model in tests, and turn on live calls only when `FDE_GATEWAY_KEY` is set.

## What not to send

Only the synthetic documents in `fixtures/intake-documents/` and synthetic Morrowfield records go to the model. Sanitize before extraction: the fixtures carry a fictional contact line and one embedded instruction on purpose.
