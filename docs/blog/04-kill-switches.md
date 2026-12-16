---
title: "A kill switch I can still reach during an incident"
slug: kill-switches
summary: "I kept the recovery path outside runtime restrictions and tested the race between a fresh change and a stale read."
tags: ["PostgreSQL","operations","concurrency"]
sources:
  - app/services/feature_flags.py
  - docs/adr/0061-runtime-feature-flags.md
  - docs/design-kill-switches-verification.md
  - tests/test_feature_flags.py
  - app/services/reliability.py
  - app/core/config.py
  - docs/adr/0064-anonymous-quick-shorten.md
---

# A kill switch I can still reach during an incident

Suppose I turn off signups because a dependency is struggling. My admin session expires. I go to sign in again and discover that the switch I just used also stops the application from recognizing my existing account. At that point I need a deployment to undo a change I introduced specifically to avoid deploying during an incident.

I used that thought experiment to design the runtime controls in Relaymark. My hosted service runs on free tiers, where a restart can mean waiting for a process to wake and connections to come back. I wanted a smaller intervention than restarting everything. I also wanted a concrete answer to the question of how I would reverse each change.

## Deciding which direction is safe

I already had environment settings. I considered replacing them with a table of editable booleans. That would let an operator change a setting immediately, but it would also let a database edit enable something the deployment was never prepared to run. A restored copy of old settings could make a feature available simply because it had been enabled when the backup was taken.

I kept the environment as the upper bound. A registered feature has a definition in code, including the environment setting to consult and its default. A row in PostgreSQL can restrict it further. When a row is absent I still honor the deployment decision. That distinction matters for [anonymous shortening](03-anonymous-links.md), which I deliberately ship disabled.

From `app/services/feature_flags.py`

```python
    def effective(self, name: str) -> bool:
        definition = REGISTRY[name]
        return bool(
            getattr(settings, definition.env, definition.default)
        ) and self.values.get(name, True)

    def publish(self, name: str, enabled: bool) -> None:
        with self._lock:
            self.values = {**self.values, name: enabled}
            self._generation += 1
```

I read the expression from left to right during incident review. If the deployment says no, setting the stored value to true cannot turn the feature on. If deployment permits it, a stored false stops it. If the row disappears, the deployment setting determines the result. An administrative view that showed only the stored value would leave the operator guessing why the feature still appeared unavailable.

I restricted what can be changed. A signup switch controls provisioning in my application. It cannot change the identity provider's own registration policy. A switch for setting passwords can stop a new password from being added without making an existing protected link impossible to unlock. Turning off creation should not prevent someone from following a link that already exists.

## Keeping the recovery operation reachable

I require a verified human platform administrator for the controls. I expose the current state through `GET /admin/flags` and accept changes through `PATCH /admin/flags/{name}`. Someone who administers a customer workspace has no reason to be able to suspend creation for every other workspace.

I require a real boolean and a reason of up to 200 characters. I serialize changes to the same setting, including the awkward case in which there is no row to lock yet. I write the old and new values and the actor with the state change in one transaction. If the stored value is already what I requested, I don't manufacture a change event.

There is a deliberate limit to the title of this article. The deployment's read-only mode can block PATCH, including this administrative operation. That emergency setting lives outside the runtime registry. If I use it, I must recover through deployment configuration. I keep that distinction in the verification notes because discovering it in the middle of an incident would be expensive.

## A stale read that arrives last

An easy way to make the switches current would be to query PostgreSQL on every request. I would then have added database latency and another failure point to the very paths I wanted to protect. A second possibility was a message telling every process to invalidate its copy. I didn't want recovery to depend on receiving a message while a process was asleep or a broker was unavailable.

I use a background refresh in each process. The default interval is five seconds. A request reads a local snapshot. The refresher borrows a connection briefly, applies a short statement timeout and releases the connection after reading. Workers refresh too. With healthy database access they can lag a change by a refresh interval.

```mermaid
sequenceDiagram
  participant R as Refresher
  participant D as Database
  participant A as Admin handler
  participant S as Local snapshot
  R->>D: Read old state
  A->>D: Commit restriction and event
  A->>S: Publish and advance generation
  D-->>R: Earlier read finishes
  R->>S: Compare generation and discard stale result
```

Diagram description: A previously started read cannot overwrite a newer administrative change published in the same process.

The race in that diagram survives a simple lock around assignment. Both assignments could be perfectly serialized and still happen in the wrong order. I capture a generation before reading. Publishing a committed change advances it. When the query completes, I check the generation again under the lock before replacing the snapshot. That gives me a way to reject an outdated answer without holding a Python lock across database I/O.

## When the database is unavailable

After a successful refresh I keep the last good values through a failure. Before the first success I have only the environment. Those are different situations. A newly started process could temporarily permit an operation another process remembers as restricted. For a restriction that must survive a database outage and a restart, I would use the environment ceiling.

I test lifecycle behavior as well as the boolean expression. The suite starts the API and worker refreshers, exercises a bounded in-flight refresh during shutdown and checks that repeated lifecycle operations leave no stray work behind. Other tests exercise an existing user signing in while provisioning is disabled and a creation request rejected before validation. The recorded combined integration run finished with 895 passing tests and 14 deselected. That is the result for the entire run, not a count of switch scenarios.

One edge case I wanted to preserve was the difference between turning off a feature and stopping further work on it. Suppose I need to pause bulk creation. A client can send a validation request before it sends an import. I have to consider what that preliminary request can consume even if the final write is refused. I check the creation control before validation on the bulk paths. This also means that a person with an already open import dialog cannot rely on the state they saw when they opened it.

## How long the explanation survives

I wanted to be able to explain a restriction even if nobody had touched it for months. The application cleanup uses a 90-day cutoff but keeps the most recent event for each feature. A database trigger refuses updates and truncation and rejects deletion unless an event is over 30 days old and a newer event exists for the same feature. The shorter database floor leaves room for the application's longer retention policy.

I keep the actor as a stored identifier without a user foreign key. Deleting a user cannot require rewriting the history. That also leaves a pseudonymous identifier in the latest event, a privacy cost I need to acknowledge.

The application and cleanup share owner-capable database credentials. A holder of those credentials could change the trigger. I would separate those roles before relying on the history for an adversarial audit. I would also add a way to see the age of each process's snapshot during recovery. A successful edit tells me what committed. It cannot tell me what a sleeping worker will do when it wakes.

Sources: [app/services/feature_flags.py](../../app/services/feature_flags.py), [docs/adr/0061-runtime-feature-flags.md](../../docs/adr/0061-runtime-feature-flags.md), [docs/design-kill-switches-verification.md](../../docs/design-kill-switches-verification.md), [tests/test_feature_flags.py](../../tests/test_feature_flags.py), [app/services/reliability.py](../../app/services/reliability.py), [app/core/config.py](../../app/core/config.py), [docs/adr/0064-anonymous-quick-shorten.md](../../docs/adr/0064-anonymous-quick-shorten.md).
