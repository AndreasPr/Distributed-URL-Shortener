---
title: "What I retry when a free server wakes up"
slug: free-tier-reliability
summary: "I separated waiting for the API from replaying a write, then tested what I could recover after losing state."
tags: ["reliability","PostgreSQL","operations"]
sources:
  - frontend/lib/reliability.ts
  - docs/hosting-runbook.md
  - docs/adr/0046-free-tier-reliability.md
  - docs/adr/0040-one-container-hosted-profile.md
  - docs/design-port-plan.md
  - docs/hosted-limits.md
  - docs/uptime.md
  - docs/backup-restore-verification.md
  - frontend/tests/reliability.test.cjs
  - frontend/e2e/reliability.spec.ts
  - tests/test_hosted_profile.py
---

# What I retry when a free server wakes up

If I press Create link and nothing comes back, did I just spend part of my daily allowance? I can imagine answering that question by looking in my database. The person staring at a spinning button has no such option. The frontend of Relaymark, my link management application, can load while the free web service behind it is asleep. A perfectly ordinary first visit can therefore look like a failed write.

I had separate processes for the API, click analytics and abuse review in my local stack. The free hosted profile gave me a single web container. I wanted to keep enough of the shape of the larger system to exercise real failures. That meant keeping the consumers, a database, a broker and an actual browser client. It also meant being honest about which failures would now affect all of them together.

## What I put in the container

I could have removed asynchronous processing and done all the work before returning each redirect. That would have simplified startup at the expense of putting the speed of a database write or an abuse check directly in the visitor's path. I could have kept every process separate and budgeted for more services. That would have answered a different question about what I could run for free.

I kept the frontend on Vercel and used the hosted role on Render to supervise consumers alongside the API. Supabase holds the durable application records. Render Key Value carries Redis traffic including stream events. Those distinctions matter when the service goes quiet. A supervisor can restart a consumer after a crash while the process is alive. It cannot keep consuming while the container sleeps, or rebuild a stream lost when the free data service restarts.

I kept separate worker processes for local development and Kubernetes. I can still stop a worker in isolation there. I have to be careful when describing that experiment because stopping an independent process and losing a shared container have different consequences.

I made a similar distinction at startup. A process that can answer a liveness check can still be waiting for its schema migration. I run that work under a transaction-scoped lock and hold business routes back until it succeeds. Otherwise a second instance starting during a deployment could begin the same work, or a visitor could exercise a handler against an older schema. The browser needs a useful answer about readiness. The host also needs to know whether there is a process there at all. I give those questions different paths through the service.

## The first request

I considered putting exponential backoff in the common HTTP client and applying it to every failed request. Imagine that the API committed the link just before the connection broke. Repeating the operation could create another link. Even a retry that returned an error could make the first outcome harder to explain. The question I could safely ask repeatedly was whether the API was ready.

From `frontend/lib/reliability.ts`

```typescript
      if (ready) return Promise.resolve();
      if (flight) return flight;
      flight = (async () => {
        const deadline = now() + 90000;
        notify({ phase: "connecting" });
        const timer = setTimeout(() => notify({ phase: "waking" }), 3000);
        let delay = 1000;
```

The first caller starts the check. Another caller arriving during that check gets the same promise. I wanted the dashboard and its neighboring controls to wait together, rather than having every component start its own countdown and its own stream of requests. A fast start never needs a waking message. At three seconds the interface tells the visitor what is happening.

```mermaid
sequenceDiagram
  participant B as Browser
  participant A as API
  participant D as Dependencies
  loop Until ready or deadline
    B->>A: GET /health
    A->>D: Check database and Redis
    A-->>B: Health result
  end
  alt Ready
    B->>A: Submit the requested write once
  else Deadline reached
    B-->>B: Show unavailable state
  end
```

Diagram description: The browser repeats the health check before sending a write and stops waiting at the deadline.

I start with a second of delay, double it and cap it at ten seconds. Each attempt also has a timeout constrained by the remaining time. Otherwise a loop that looks bounded in a code review could still be sitting inside its last request after the advertised deadline. A successful HTTP exchange alone is insufficient. The response has to describe a healthy service. I leave real authentication failures visible because waiting longer will never grant someone permission.

The design pass on the site gave me another useful constraint. A convincing sample screen is easy to draw. It would be misleading if the sample appeared to have a live dependency problem. I kept the in-memory demo outside the readiness traffic. I also wanted the real application to distinguish recovery from an operator deliberately [pausing creation](04-kill-switches.md).

## The cost of asking

An external check of the health endpoint every five minutes makes 288 visits in a day if it runs exactly on schedule. The steady path includes a Redis PING, which makes that 288 PINGs before a single visitor opens the product. A backup schedule running at the same frequency can add as many again. Scheduled workflows can run late. I treat the calculation as a way to price the design in commands, never as evidence of uptime.

I also counted the foreground work on a healthy cached redirect. The assembled application test records two Redis client commands, a rate check and a destination lookup. It would be tempting to divide a provider allowance by two to estimate capacity. That would omit the publisher, consumers, acknowledgements, lag checks and cache misses. Even the meaning of a billable command may differ from the calls I counted. I keep provider dashboards in the operating procedure for limits the application cannot see.

## A recovery test with an inconvenient second run

I tested the waiting behavior with controlled responses and a delayed browser fixture. That lets me distinguish an interface that happens to work with a warm server from one that can explain a cold start. I also wanted a test for the opposite end of the failure. If I lost the database, what would I have left?

I chose a compressed PostgreSQL archive encrypted before it reaches workflow artifact storage. The runner needs the public recipient. I keep the private identity separately. For the database connection I documented the session pooler because the runner needs an IPv4 path. The backup workflow retains ciphertext for 14 days when configured. Losing the private identity would leave me with perfectly readable filenames and unusable backups.

The local restoration drill used a disposable PostgreSQL database and a separate encryption identity. I restored a user, a membership, a link and a click. The recorded result was one of each, with row security retained on the public tables. I then tried to restore into a nonempty target. The failure line in that transcript is one of the most useful results in the exercise. It shows that the guard refused to overwrite a populated database.

## What I would test next

That drill leaves out managed identity configuration, storage objects and the state of the event stream. Restoring a link does not restore a click that never reached PostgreSQL. I describe that boundary in [the analytics delivery experiment](07-click-delivery.md).

My next drill would start with a missing service and end with a browser opening a restored link and inspecting its analytics. I would time the entire sequence, including finding the correct archive and recovering access to the encryption identity. Until I have done that, the result I can defend is narrower. I know what my browser waits for, what it refuses to repeat and which records survived one local restore.

Sources: [frontend/lib/reliability.ts](../../frontend/lib/reliability.ts), [docs/hosting-runbook.md](../../docs/hosting-runbook.md), [docs/adr/0046-free-tier-reliability.md](../../docs/adr/0046-free-tier-reliability.md), [docs/adr/0040-one-container-hosted-profile.md](../../docs/adr/0040-one-container-hosted-profile.md), [docs/design-port-plan.md](../../docs/design-port-plan.md), [docs/hosted-limits.md](../../docs/hosted-limits.md), [docs/uptime.md](../../docs/uptime.md), [docs/backup-restore-verification.md](../../docs/backup-restore-verification.md), [frontend/tests/reliability.test.cjs](../../frontend/tests/reliability.test.cjs), [frontend/e2e/reliability.spec.ts](../../frontend/e2e/reliability.spec.ts), [tests/test_hosted_profile.py](../../tests/test_hosted_profile.py).
