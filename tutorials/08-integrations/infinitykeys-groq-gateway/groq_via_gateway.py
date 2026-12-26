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
