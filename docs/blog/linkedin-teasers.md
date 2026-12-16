# LinkedIn teasers

## 1. [What I retry when a free server wakes up](01-free-tier-reliability.md)

A user clicks Create link while the API is waking up. The connection fails. Is it safe to try again?

I ran into this while fitting a link management service onto free tiers. A delayed response can mean the server is still starting. It can also mean the database committed the write and the reply never arrived.

I moved the retries to a shared readiness check. The browser can ask about health repeatedly without creating another link. I also counted what monitoring costs in Redis commands and ran a local encrypted backup and restore drill.

The most useful line in the recovery transcript was a failure. The restore refused a database that already contained data.

Which operations in your client are safe to repeat after a lost response?

## 2. [What happens between a warning and a redirect](02-abuse-review.md)

Someone opens a suspicious short link and pauses on the warning screen. While they read it, a moderator blocks the destination. What should happen when they press Continue?

I built that timing case into the tests for Relaymark. The warning carries a code, and the server checks the current decision again before sending the visitor anywhere.

I also measured how much the URL classifier misses. On a reused set of 64 examples, my revised heuristics detected 13 of 35 labeled positives. The previous scorer found three. Neither produced a false positive on the small negative sample.

Those misses explain why I kept public reports, human review and the ability to change a decision after a link has been shared.

When does your application last check permission before an irreversible action?

## 3. [How I limited anonymous links without a visitor IP](03-anonymous-links.md)

How do you enforce a limit per visitor when your application can reliably identify only the proxy?

For anonymous links in Relaymark, I stopped trying to infer an identity. I set a global budget for attempts before challenge verification and a separate pair of limits for creation after verification.

A Redis script checks both creation windows before incrementing either. A destination rejected later still consumes the reservation. That choice bounds expensive work, although it also means one caller can use capacity that someone else wanted.

I kept the feature off by default and left anonymous links visible to platform moderators. A link without a customer account still needs someone who can take it down.

Would you accept a shared allowance for a convenience feature, or require an account instead?

## 4. [A kill switch I can still reach during an incident](04-kill-switches.md)

I tried to design a kill switch by imagining how I could accidentally lock myself out.

If turning off signups also prevented existing administrators from signing back in, my recovery plan would require another deployment. If every request read its switches from PostgreSQL, a database incident would make the controls part of the problem.

I kept an environment ceiling, a database restriction and a local snapshot in each process. The interesting bug was a slow read that could arrive after a newer administrative change. A lock around each assignment still allowed the wrong value to win.

I added a generation check and documented the exception that still requires deployment access.

When you test a kill switch, do you also test how to undo it with an expired session?

## 5. [The route that cost me a histogram bucket](05-series-budget.md)

A workspace usage endpoint failed my observability test before it received any traffic.

The projected cost went from 1,967 time series to 2,012. My budget was below 2,000. Each route multiplied across status classes, histogram buckets, a sum, a count and a request counter.

I searched the dashboards, alerts and service objectives before removing a single interior latency boundary. The revised design came to 1,792 series at that point. Later endpoints have brought the estimate back to 1,992.

The test exercises the actual metric instruments across the supported combinations. It still cannot tell me the provider’s bill.

If you had to remove one bucket from your latency histogram, could you identify which operational decision would become harder to make?

## 6. [Where tenant isolation actually happens in my PostgreSQL app](06-workspace-isolation.md)

I enabled PostgreSQL row-level security and still had to test every private link lookup for a workspace filter.

The reason was the database role. My application connects with owner privileges. The restrictions that protect against direct access by an unprivileged client do not give that connection tenant isolation.

A short code makes the distinction easy to see. Anyone can follow a public link with the code alone. The editor needs both the code and an authorized workspace. I keep those lookups separate and exercise them with data belonging to another tenant.

The migration tests also check something that sounds counterintuitive at first. Row security is enabled with zero policies.

Which database role actually executes the query in your tenant isolation tests?

## 7. [Why I counted 122 outcomes for 121 redirects](07-click-delivery.md)

My failure test produced 121 successful redirects, 103 analytics rows and 19 reported drops.

That adds up to 122 outcomes. I had assumed that when my publisher gave up, the broker could not have accepted the event. A missing reply leaves both possibilities open.

I changed the publisher to retry with the original event identifier and kept a uniqueness check at the database. I also tested what happens when a transaction commits but the worker cannot acknowledge the message.

The repeat experiment recorded 121 clicks for 121 redirects. I still have an in-memory queue that can lose work if the process dies.

How many of your failure counters describe what the client observed rather than what the server actually did?

## 8. [What I let an AI agent do with a short link](08-mcp-access.md)

I wanted an AI agent to check whether a short link was active. Opening the link would have created a click and changed the analytics it was supposed to inspect.

I gave the MCP server a status lookup instead. It goes through the authenticated API, runs on demand and leaves the destination unopened.

Reviewing the integration exposed another problem. A tool guide described administrative operations available with a key, while the current backend requires a verified human administrator. A successful mocked tool call cannot prove that a real credential has permission.

I also keep the agent label separate from authorization because the caller can supply it.

Does your integration test what the server actually permits, or only what the client knows how to request?

## 9. [All 24 design checks passed. They covered three titles.](09-design-fidelity.md)

I got 24 passing layout comparisons and zero failures. When I looked at the text behind those checks, I found only three distinct titles.

The same settings heading appeared across several screens, widths and themes. The dashboard had no comparable pairs at all because the reference used different content.

I built the comparison to isolate typography and height differences. It did that job. The mistake would have been presenting its pass rate as a measure of the entire interface.

I now report unpaired elements and different text alongside the passing observations. I also check browser paint separately because a dialog can have perfect dimensions while inheriting the wrong theme.

What could be visibly broken on your most important screen while every visual check still passes?

## 10. [What I could validate about an AWS design without provisioning it](10-aws-validation.md)

I validated an AWS architecture without creating AWS resources. The hardest part was deciding what I could honestly claim afterward.

Terraform validation checked provider configuration. My policy scan recorded 185 passes, zero failures and seven exceptions. I documented those exceptions and added a separate check for a security group relationship that crossed module boundaries.

I used a disposable local Kubernetes cluster for questions that required a running application. That exercise caught a load generator problem that static analysis could never have exposed.

The proposed AWS service uses Fargate. A passing Kubernetes smoke test cannot prove an ECS task will start or that the account has the necessary permissions.

Which assumptions in your infrastructure design can you test before you spend anything, and which require an actual deployment?
