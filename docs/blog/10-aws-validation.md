---
title: "What I could validate about an AWS design without provisioning it"
slug: aws-validation
summary: "I separated Terraform checks from local Kubernetes experiments and wrote down which failures neither could detect."
tags: ["Terraform","Kubernetes","AWS"]
sources:
  - scripts/kind_smoke.sh
  - docs/adr/0019-validation-only-aws-design.md
  - docs/adr/0032-ci-load-allocation-and-cleanup.md
  - docs/terraform-verification.md
  - docs/aws-design.md
  - infra/terraform/envs/dev/main.tf
  - infra/terraform/envs/dev/README.md
  - tests/test_terraform_design.py
  - docs/kubernetes.md
  - docs/kubernetes-verification.md
  - k8s/overlays/ci/kustomization.yaml
  - scripts/smoke_load_test.js
  - docs/hosting-runbook.md
---

# What I could validate about an AWS design without provisioning it

I wanted to know how I would deploy Relaymark if I needed to separate its public entry point, application tasks and data stores on AWS. I also wanted to finish the exercise without an AWS bill. Those constraints ruled out the easiest way to settle many infrastructure questions. I could not create the resources and find out what happened.

I split the work into two experiments. I used Terraform to express an AWS design and check its consistency against provider schemas and policy rules. I used a disposable Kubernetes cluster on my machine to find operational mistakes in the application. The distinction matters because I chose Fargate for the AWS design. A green Kubernetes test cannot tell me that an ECS task will start.

The hosted application runs on free tiers with a shared backend container and the possibility of sleep. None of the AWS resources described here are part of that deployment. The zero cost I can account for is the absence of provisioned AWS resources during validation.

## Starting from what the application can speak

I considered a managed message queue. It would have been attractive to remove broker management from the design. My application already understood Kafka and Redis Streams, though, and it had no SQS adapter. Calling a box in a diagram a queue would leave me to solve message ownership, retries and acknowledgement semantics later.

I considered managed Kafka as well. It would preserve the partition model I already exercised locally. For this design I chose Redis Streams on ElastiCache with encrypted transport. That let me specify a service the existing application could use without implying it had Kafka's durability. The [delivery experiment](07-click-delivery.md) explains why I care about the difference.

I placed the application load balancer in public subnets and the application tasks in private subnets. I connected the service to PostgreSQL on RDS and Redis through security groups. I split the Terraform configuration into local modules so I could inspect the connections between the network, service, identity, data and observability resources. I wanted a reviewer to be able to trace which security group was actually attached to a task.

The network spans two availability zones. Private connectivity to AWS services can avoid depending on a general internet gateway for those calls, but the endpoints themselves cost money. A single optional NAT path adds another expense and a potential dependency on one zone. I recorded those tradeoffs without assigning a monthly price to a deployment I had never run.

## Making an accidental deployment harder

I kept the provider checksums in version control and made initialization run without a remote backend for these checks. I separated empty secret resources from their eventual values. The design includes a deployment guard and a bootstrap state with no running application tasks. I also test that the continuous integration configuration does not quietly acquire an apply operation or credentials.

Formatting catches one narrow class of problems. Schema validation checks how the configuration uses the provider. Linting and static policy checks answer different questions again. I wanted to run all of them because a syntactically valid resource can still have a policy I would be unwilling to deploy.

```mermaid
flowchart TD
  A[Repository] --> B[Terraform configuration]
  A --> C[Application image and overlays]
  B --> D[Schema, lint and policy checks]
  C --> E[Disposable kind cluster]
  E --> F[Migration and HTTP smoke]
  F --> G[Bounded redirect check]
  D --> H[Review remaining AWS assumptions]
  G --> H
```

Diagram description: Static checks examine the proposed cloud resources while a separate local deployment exercises the application, leaving AWS assumptions for review.

## Reading the exceptions

The Terraform verification recorded 185 policy checks passing, zero failures and seven skipped checks. I would be uncomfortable showing only the first number. The exceptions include load balancer access logging, web application firewall policies, enhanced database monitoring and rotation checks for empty secret resources. Another involved a security group relationship across module boundaries.

For that last case I wanted an independent check of the attachment. I added a repository test that looks at the connection between the modules. A static scanner missing the relationship and an application actually lacking the relationship would be very different problems. I preserved the explanation so a future change to the modules can be reviewed against the assumption that justified the exception.

I also tried running the checks with outbound access blocked. The full validation target failed during initialization because the provider registry was still queried despite the cached provider. The direct validation, formatting, lint and policy checks worked after the tools were installed. I had demonstrated a path without AWS access. I had also learned that a fresh environment still needs a way to obtain its tools.

## Running the part I could afford to run

For the application experiment I wanted a cluster I could throw away without risking an existing development environment. This part of the local smoke script captures a rule I care about more than how quickly it creates the cluster.

From `scripts/kind_smoke.sh`

```bash
trap cleanup EXIT
if [[ "${KIND_EXISTING:-false}" == true ]]; then
  kind get clusters | grep -qx "$NAME"
  kind get kubeconfig --name "$NAME" > "$KUBECONFIG"
else
  if kind get clusters | grep -qx "$NAME"; then echo "Cluster $NAME already exists; refusing to reuse/delete it" >&2; exit 1; fi
  CREATED=true
  kind create cluster --name "$NAME" --image kindest/node:v1.37.0 --kubeconfig "$KUBECONFIG" --wait 120s
fi
```

If a cluster with the selected name already exists, the default path refuses to reuse or delete it. Reuse requires an explicit decision. Cleanup tracks whether the script created the cluster. That distinction is important when a failed deployment leaves a developer trying to inspect a different environment with a familiar name.

The script loads an image tagged from the source revision. The overlays let me exercise Redis Streams in the CI configuration and Kafka in the local configuration. The recorded Kubernetes verification found 109 resources valid against the chosen schemas, with none invalid or skipped. Both profiles passed the HTTP smoke exercise. The local tests use development authentication settings. They do not demonstrate the hosted production identity configuration.

I also learned to inspect the load generator itself. A redirect check scheduled five arrivals per second for 30 seconds. With only two virtual users ready at the start, a transient delay could leave no worker available for a scheduled arrival. The application could meet the percentile target for the requests it received and the test could still fail because arrivals were dropped.

I preallocated the existing ceiling of five virtual users. I kept the zero-drop requirement, the redirect p95 below 500 milliseconds and the error rate below one percent. Changing how the generator prepared for a brief stall preserved the question I wanted the test to ask. This is a small local smoke check. I did not use it to load test a free hosted service.

There is a subtle interaction between the HTTP checks and the arrival test. The smoke exercise deliberately exhausts a write allowance. Reusing its credential for the next setup operation would let that earlier test determine whether the next one could even start. The script provisions a separate credential for the load exercise. I want the second check to answer a question about redirects under a controlled arrival rate, without inheriting the state of a deliberately exhausted write bucket.

## The questions I still have

I have no deployed evidence that the proposed task identity can read exactly the secrets it needs, that the network permits every startup dependency or that a database failover completes within an acceptable time. I cannot infer account quotas or a final cost from the configuration files.

If I were authorized to fund a deployment, I would start by reviewing a real plan against a budget and testing one isolated service startup before exercising recovery. Until then I would describe the project in two sentences. I validated an AWS design without provisioning resources. I deployed the application locally on Kubernetes and recorded what happened there.

Sources: [scripts/kind_smoke.sh](../../scripts/kind_smoke.sh), [docs/adr/0019-validation-only-aws-design.md](../../docs/adr/0019-validation-only-aws-design.md), [docs/adr/0032-ci-load-allocation-and-cleanup.md](../../docs/adr/0032-ci-load-allocation-and-cleanup.md), [docs/terraform-verification.md](../../docs/terraform-verification.md), [docs/aws-design.md](../../docs/aws-design.md), [infra/terraform/envs/dev/main.tf](../../infra/terraform/envs/dev/main.tf), [infra/terraform/envs/dev/README.md](../../infra/terraform/envs/dev/README.md), [tests/test_terraform_design.py](../../tests/test_terraform_design.py), [docs/kubernetes.md](../../docs/kubernetes.md), [docs/kubernetes-verification.md](../../docs/kubernetes-verification.md), [k8s/overlays/ci/kustomization.yaml](../../k8s/overlays/ci/kustomization.yaml), [scripts/smoke_load_test.js](../../scripts/smoke_load_test.js), [docs/hosting-runbook.md](../../docs/hosting-runbook.md).
