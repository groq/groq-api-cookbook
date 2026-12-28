# Failover across free providers, with Groq first

A personal AI assistant answers every message from a chain of free model routes, with Groq first. This guide is about the walk: what to do when Groq refuses a turn, how to tell a per-minute ceiling from a spent daily allowance, and how to check the logic without spending real quota.

I run a personal AI assistant called Autarch. It answers on Telegram, and every answer comes from a free model tier. The chain holds ten routes across eight providers; five are live today. No paid provider, no card behind it. When someone sends a message, one of the live routes answers, and the person has no idea which.

That is the point: nobody ever sees a 429.

## The chain

    message
      |
      v
    groq:120b -> groq:20b
      -> groq:qwen -> cloudflare
      -> cohere -> cerebras
      -> openrouter -> mistral
      -> together -> openai
      -> gemini x3
      |
      +--> all refused? queue the
           turn, answer it later

I benched each route myself: a vendor's free-tier page and a route that actually answers are different things. Cloudflare is not a fixed slot; it is spliced in right after Groq when its credentials exist.

What the live routes allowed when I measured them:

- **Groq, gpt-oss-120b (plus two more Groq slots).** 100 requests/day and 8,000 tokens/minute, per model; every key in one organisation shares it. First answer 322 ms.
- **Cloudflare Workers AI, gpt-oss-120b.** 10,000 neurons/day for the account; it was gone by 11:23 one morning. First answer 429.
- **Cohere, command-a, trial key.** 1,000 calls/month, 20 requests/minute. First answer 299 ms.
- **OpenRouter, free model.** No number in our code on purpose: the free cap depends on account credit. We saw 50 requests/day on 17 December; it resets 05:30 IST. First answer 1003 ms.
- **Gemini, three model slots.** A free daily allowance counted per model, not per key, so one Google key carries three slots: a rate limit on one does not bench the other two. First answer 445 to 677 ms.

Three routes are inert today: Mistral answers 402, Together and OpenAI have no key.

## The walk

    for route in chain:
      if cooling(route): continue
      try:
        r = post(route, body, 15)
      except Timeout:
        bench(route, 60); continue
      if r.status in RETRYABLE:
        bench(r.retry_after or 60)
        continue
      if r.status >= 400:  # our bug
        log(r.body); continue
      return r
    queue_turn()

Two of those lines cost me real time.

The first: a 400 must not stop the chain. On 25 December a browser task died on Groq's 20b with an HTTP 400 while three other providers sat behind it unused. A request-shape problem is my bug, and one provider refusing my shape says nothing about the next one. Now every non-2xx walks, and the 400 body is logged so I can find the field one model accepts and another rejects.

The second: a 429 is not a verdict, and it is not one thing. The per-minute ceiling, the daily allowance actually spent, and a rejected key used to read the same to me. Groq's free tier is 100 requests a day per model but also 8,000 tokens a minute per model, so a burst hits the minute ceiling long before request 100. I spent a morning hunting a spent quota that was not spent. Now the log names which of the three it was.

## The bench

A provider that says when it will be back is believed: Groq's 429 carries a retry-after and the chain honours it, with a ceiling so one bad header cannot bench a route for a day. No header means 60 seconds; a 503 or a timeout benches the same.

The cool-off is a preference, not a lock. If every route is cooling the chain still tries them, because a provider that said "wait 30 seconds" forty seconds ago is probably fine. A bench never deletes a route: one 429 is not a reason to drop a provider.

## When every route is dry

The code's own note puts the free pool at roughly 150 provider requests a day, and a turn costs one or two, or up to about eight when every provider refuses. That is about 75 to 150 messages a day for the whole product.

When it is dry the turn goes into a queue and the person gets one quiet line: "One moment. I'm still working on this, and the answer will appear here." A loop re-attempts it about once a minute and writes the real answer into the same conversation, under the message it answers. Bounded at both ends: a turn older than 30 minutes expires, and eight failed attempts stop it. Separately each account gets 15 messages a day on the free plan, adjustable per account, because the pool is the constraint and not the code; at that allowance nothing is queued, and the line says the message is saved.

## What I would do differently

Write the failure taxonomy before the retry logic. One bucket called "failed" hid the difference between busy, spent, rejected and my own malformed request for a week.

Do not trust a vendor's model list. gemini-3.8-flash, the id in my own notes, came back 404 "no longer available to new users" for a new key while gemini-flash-latest answered. And do not trust a 200 either: one retired host answered OK to everything, nonsense model names included. Prove a route with a real chat request carrying a tools array.

Everything above is checked against a stubbed transport, because a probe spends the quota it measures.

I build Autarch alone from Delhi, it is invite-only, and it has a handful of users. The chain is the part I am least embarrassed by: ten routes, five live, and nobody has seen a provider error. It is a demo budget, not a business. The honest next step is a paid floor on the cheapest route, and I would rather say that than pretend free tiers are infrastructure.
