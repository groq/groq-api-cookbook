# Use Groq from a local OpenAI-compatible gateway without copying provider keys into every agent

**Community tutorial | InfinityKeys 3.13.5 | December 26, 2026**

Disclosure: I maintain InfinityKeys, the MIT-licensed local gateway used in this example. Groq is the primary inference provider in this workflow. This article is an independent integration guide, not an endorsement by Groq.

## Why use a gateway?

Groq's OpenAI-compatible endpoint lets applications request inference through a familiar API. For a single application, connecting directly to Groq is straightforward. When several coding agents or applications need the same provider, a local gateway can separate the provider credential from the client credential and centralize routing policy. This walkthrough uses InfinityKeys as one implementation of that pattern; other compatible gateways can use a similar architecture.

```
SDK or coding agent ── scoped gateway key ──> local gateway ── Groq key ──> Groq
                                                      └── optional compatible backup
```

The vault and gateway run on your machine. When you choose a hosted model, the prompt and the necessary upstream credential still travel to that provider. This is not a promise that inference is offline or that hosted requests are free.

## Prerequisites

- A GroqCloud account and a Groq API key: https://console.groq.com/keys
- InfinityKeys 3.13.5 on macOS, Windows, or Linux: https://github.com/jacobcowanr/InfinityKeys/releases/tag/v3.13.5
- Python 3 for the small client below (no third-party packages).
- Confirm your Groq account's quota and billing before making a real request.

## 1. Connect Groq

1. Open InfinityKeys and unlock its local vault.
2. In **Vault → Add key**, select Groq and enter your own API key. Do not publish that key or put it in a screenshot.
3. In **Universal Key**, enable Groq in the fallback chain and put it first. Select a currently available chat model from the provider's model picker. Check the provider model catalog and rate limits rather than relying on a model ID copied from an old tutorial.
4. Initially leave only Groq enabled, so the first test cannot silently use a different provider.
5. Open the gateway connection setup, test the provider, and verify the endpoint is local: `http://127.0.0.1:8790/v1`.

## 2. Use a separate key for your client

For a quick local integration, the Universal Key screen supplies a base URL and gateway key. For an application you want to limit independently, create a Custom unique key under **Unique Keys → New unique key**, allow only the intended provider, and use the exact provider model ID if you configure a model allowlist. Set a budget or expiry if appropriate.

The client should receive an InfinityKeys gateway credential, never your raw Groq credential. A gateway key can still authorize API usage, so protect it too.

## 3. Send a small request

Save the following as `groq_via_gateway.py`:

```python
import getpass
import json
import urllib.error
import urllib.request

def first_reply(base_url, gateway_key):
    payload = {
        "model": "auto",
        "messages": [{"role": "user", "content": "Reply with the word READY."}],
        "stream": False,
        "max_tokens": 16,
    }
    request = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + gateway_key,
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)
        return (
            result["choices"][0]["message"]["content"],
            response.headers.get("x-infinitykeys-provider", "not supplied"),
            response.headers.get("x-infinitykeys-attempts", "not supplied"),
        )

if __name__ == "__main__":
    key = getpass.getpass("Paste the local InfinityKeys gateway key: ")
    try:
        reply, provider, attempts = first_reply("http://127.0.0.1:8790/v1", key)
        print("Reply:", reply)
        print("Provider:", provider)
        print("Attempts:", attempts)
    except urllib.error.HTTPError as exc:
        print("HTTP error:", exc.code, "- inspect gateway activity for details.")
    except urllib.error.URLError as exc:
        print("Connection failed; check that the local gateway is running.")
```

Run `python3 groq_via_gateway.py` (or `py groq_via_gateway.py` on Windows). The key is entered without echoing it to the terminal. The example sends an innocuous request and reports response metadata when available. Open the gateway Activity view to confirm which provider answered, especially when the header is absent.

Expected behavior: a successful response and Groq shown as the responding provider when it is the only eligible route. Actual output, provider latency, quota, and model availability depend on your environment.

## 4. Optional controlled failover

After you have verified the Groq-only connection, add one compatible backup route. If you are testing without a paid backup, a separately installed local Ollama model is one option; other hosted providers may incur charges.

- Restrict the client key to Groq and your intended backup, not every saved provider.
- Keep the same client URL and gateway key.
- Inspect gateway Activity after an eligible failure that occurs before response streaming begins. Confirm whether the backup was actually selected.
- Do not deliberately exhaust paid credits or disrupt a production provider to demonstrate failover. Use a disposable profile and a controlled mock provider for failure testing. A failure after data has already streamed to a client cannot necessarily be retried safely.

A Free tier key only routes to models InfinityKeys classifies as free, but provider-side pricing, rate limits, BYOK/private-account rules, and optional services still apply. Always check account billing and usage separately.

## Troubleshooting

| Symptom | What to check |
|---|---|
| Connection refused | Desktop gateway is running and bound to loopback port 8790. |
| HTTP 401 or 403 | Confirm you used the correct IK gateway key; check scoped permissions and upstream key validity in the vault. |
| HTTP 429 | Check Groq quota/rate limits and gateway Activity. Retry after the provider's suggested delay. |
| Wrong provider | Inspect the chain, model alias, and key allowlist. Verify the actual provider before drawing conclusions. |
| No fallback response | Confirm a healthy compatible backup is configured and allowed, and that the first provider failed before streaming. |

## Further reading

- Groq quickstart: https://console.groq.com/docs/quickstart
- InfinityKeys release-specific gateway routing: https://github.com/jacobcowanr/InfinityKeys/blob/v3.13.5/docs/gateway-and-routing.md
- First-reply guide: https://github.com/jacobcowanr/InfinityKeys/blob/main/docs/opencode-first-reply.md
- Full 3.13.5 YouTube walkthrough: https://www.youtube.com/watch?v=qgYy3T_0Lcw

**Verification note:** The Python client's request and metadata handling were checked against a loopback mock response. This tutorial does not represent a fresh live Groq run; readers should confirm the real provider and model in their own environment before relying on the integration.
