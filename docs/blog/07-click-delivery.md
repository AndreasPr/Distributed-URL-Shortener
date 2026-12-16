---
title: "Why I counted 122 outcomes for 121 redirects"
slug: click-delivery
summary: "A paused broker exposed an ambiguous write. I followed it from a background queue through database commit and acknowledgement."
tags: ["Kafka","Redis","PostgreSQL"]
sources:
  - app/workers/analytics_worker.py
  - app/events/publisher.py
  - app/events/redis_streams.py
  - app/events/kafka.py
  - docs/adr/0030-event-bus.md
  - docs/adr/0022-retry-ambiguous-click-publications.md
  - docs/chaos.md
  - docs/event-bus-verification.md
  - tests/test_event_bus.py
  - docs/adr/0031-abuse-pipeline.md
  - docs/hosted-limits.md
---

# Why I counted 122 outcomes for 121 redirects

I paused Redis during a local failure experiment and got a result that looked mathematically impossible. The browser side recorded 121 successful redirects. PostgreSQL held 103 analytics rows. The publisher reported 19 drops. When I added the last two figures I had accounted for 122 outcomes.

My mistake was treating a publisher giving up and a message failing to arrive as the same observation. Those counters belong to different systems. If the server accepted a command but I never received its reply, the publisher and database could both be telling the truth. The aggregate results couldn't identify a particular event that did this. They were enough to make me reconsider what I meant by delivery.

## What I owe a visitor

I wanted the visitor to get a redirect even if analytics was having a bad day. An earlier implementation called the Kafka producer and flushed it from the request. Waiting for broker metadata or confirmation put an external dependency directly between a visitor and the destination.

I considered using the transactional outbox I use for abuse review. When creating a link I already have a database write. Adding the work record to that transaction is natural. A cached redirect has a different cost structure. Persisting a record before returning every hit would put a database write back into the path I was trying to keep short.

I chose a bounded, in-process queue. The request constructs an event and attempts to enqueue it without waiting. The default capacity is 1,000. A background publisher handles broker communication. With a full queue I count the local loss and let the redirect proceed. A process crash can also lose queued events. I would never use those counts to calculate a bill that had to be exact.

I run the hosted application on free tiers, which introduces another source of loss. The hosted profile uses Redis Streams on a service whose free state can disappear on restart. A durable-looking consumer API cannot compensate for a missing stream. I use the same consumer contract with Kafka in the separate local profile, but I don't infer identical durability from the fact that both implement the interface.

## The part I can retry

I create an event identifier once. It belongs to the click, independently of how many times the publisher tries to submit it. The envelope carries an occurrence time, a version, a type, the code and trace context. Preserving the original timestamp matters when events wait in a backlog. I want a delayed click attributed to when it happened.

After the failed experiment I changed the background publisher to retry the same object. The recorded configuration allows 60 attempts with a quarter-second retry delay. A confirmed retry can settle uncertainty for the publisher, even if an earlier attempt already reached the broker. Giving every attempt a new identifier would turn that uncertainty into extra clicks in the database.

I also refuse to manufacture a fresh identity when an old or malformed message arrives without the required envelope. It would get a different identity each time I read it. I would have no reliable way to tell a retry from another genuine click.

```mermaid
sequenceDiagram
  participant P as Publisher
  participant B as Broker
  participant W as Consumer
  participant D as PostgreSQL
  P->>B: Publish event
  B--xP: Confirmation lost
  P->>B: Retry same event ID
  B->>W: Deliver events
  W->>D: Insert with conflict handling and commit
  W->>B: Publish any rejected records to DLQ
  W->>B: Acknowledge ordered batch
```

Diagram description: Two submissions can reach the consumer, where the stable identifier protects the database effect and acknowledgement follows successful handling.

## The order that matters in the worker

I batch the work to avoid committing every insert individually. The default flush point is 100 messages or five seconds from the first buffered arrival. A timer checked only on the arrival of another message can leave the last click sitting indefinitely after traffic stops. I use bounded polls and a monotonic deadline so the worker can notice time passing even in an empty stream.

Healthy records and rejected records can share a batch. I use savepoints around individual inserts. That lets me isolate a deterministic row failure without discarding its healthy neighbors. A database outage is different. Sending a whole batch to the dead-letter queue because PostgreSQL was temporarily unreachable would turn an infrastructure incident into a data cleanup exercise.

From `app/workers/analytics_worker.py`

```python
        # Kafka commits advance over earlier messages: acknowledge the entire
        # ordered batch only after EVERY row commits or its DLQ publish succeeds.
        for dead_letter in dead_letters:
            with event_span(
                "events.dead_letter", dead_letter.trace_context, trace.SpanKind.PRODUCER
            ):
                dead_letter.trace_context = inject_context()
                self.bus.publish(settings.EVENT_DLQ_TOPIC, dead_letter)
            dlq_events_total.inc()
        self.bus.ack(self.buffer)
```

The database commit happens immediately before this excerpt. If the commit fails, I roll back and leave the messages unacknowledged. For Kafka, an offset can cover records that came before it. If I advanced past a rejected record before its dead-letter publication succeeded, I could lose the very message I wanted to investigate. I wait for the rejected records as well as the successful transaction before acknowledging the batch.

A second crash window remains. The database can commit and the acknowledgement can fail. The broker then has good reason to send me the same click again. A unique index on non-null event identifiers and conflict handling keep the repeated insert from adding a second row. That guarantee applies to the database effect. It doesn't mean the broker delivered exactly once or that the dead-letter stream can never contain a repeat.

I also had to decide what a rejected record should contain. For malformed data, retaining only the parsed fields would be especially unhelpful because parsing is precisely what failed. I preserve the original bytes encoded for transport, together with the source topic, an exception category and the attempt count. Encoding is reversible. I treat the rejected payload as potentially sensitive and avoid sending it to ordinary logs.

A deterministic failure gets three attempts by default. The waits give a brief failure a chance to clear, but repeating the same unsupported envelope forever would keep healthy work waiting. The replay test checks the original identity as well. A repair that gives a previously handled click a fresh identifier could get around the exact uniqueness constraint I rely on during normal recovery.

## Trying to break each promise

I test a duplicate delivery and record the order of commit and acknowledgement. I inject a failed commit and a failed dead-letter publication separately. I feed a poison row alongside healthy rows and check that the good records survive. I also exercise recovery of pending Redis messages and explicit Kafka offsets. These tests answer more precise questions than a successful request count alone.

The repeat of the broker pause on Compose produced 121 successful redirects, 121 recorded clicks and zero reported drops. A separate disposable run recorded 122 of 122. A worker interruption on the local Kubernetes cluster ended at 124 of 124. Those are bounded experiments. They don't erase the failure I started with, and none killed the API while it held a full in-memory queue.

## The counter I would change next

I would distinguish confirmed publication, definite rejection before enqueueing and exhausted attempts with an unknown broker outcome. I would keep those categories bounded rather than adding an event identifier to a [metric label](05-series-budget.md). For a controlled drill I would reconcile identifiers separately so I could locate an overlap instead of reasoning from sums.

If I needed a complete accounting ledger, I would revisit durable admission before returning the redirect and measure the cost under failure. Today the trade I can explain is narrower. I accept possible loss before durable handling, retry ambiguous sends and make repeated deliveries harmless to the click count when they preserve their identity.

Sources: [app/workers/analytics_worker.py](../../app/workers/analytics_worker.py), [app/events/publisher.py](../../app/events/publisher.py), [app/events/redis_streams.py](../../app/events/redis_streams.py), [app/events/kafka.py](../../app/events/kafka.py), [docs/adr/0030-event-bus.md](../../docs/adr/0030-event-bus.md), [docs/adr/0022-retry-ambiguous-click-publications.md](../../docs/adr/0022-retry-ambiguous-click-publications.md), [docs/chaos.md](../../docs/chaos.md), [docs/event-bus-verification.md](../../docs/event-bus-verification.md), [tests/test_event_bus.py](../../tests/test_event_bus.py), [docs/adr/0031-abuse-pipeline.md](../../docs/adr/0031-abuse-pipeline.md), [docs/hosted-limits.md](../../docs/hosted-limits.md).
