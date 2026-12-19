PROFILE ?= kafka

PYTHON := $(CURDIR)/.venv/bin/python
UV := $(CURDIR)/.venv/bin/uv
PYTHON_VERSION := $(shell cat .python-version)

.PHONY: up down logs test lint typecheck check fmt frontend-check mcp-test demo lock

up:
	docker compose --profile $(PROFILE) up --build -d

down:
	docker compose --profile $(PROFILE) down

logs:
	docker compose --profile $(PROFILE) logs --follow --tail=100

# Normal pytest capture is enabled. Recreate .venv with the pinned interpreter
# instead of using the broken Anaconda readline build documented in developer.md.
test:
	$(PYTHON) -m pytest -m "not integration and not docker" --cov=app --cov-fail-under=0 --cov-report=term-missing --cov-report=xml

.PHONY: test-integration test-integration-slow
test-integration:
	$(PYTHON) -m pytest --run-integration -m "not slow and not docker" --cov=app --cov-report=term-missing --cov-report=xml --cov-report=json:coverage.json

test-integration-slow:
	$(PYTHON) -m pytest --run-integration -m "not docker" --cov=app --cov-report=term-missing --cov-report=xml --cov-report=json:coverage.json

STYLE_PATHS := app/ eval/ mcp-server/mcp_server/ scripts/*.py alembic/ tests/

.PHONY: lint-black lint-isort lint-flake8
lint: lint-black lint-isort lint-flake8

lint-black:
	$(PYTHON) -m black --check $(STYLE_PATHS)

lint-isort:
	$(PYTHON) -m isort --check-only $(subst scripts/*.py,scripts/,$(STYLE_PATHS))

lint-flake8:
	$(PYTHON) -m flake8 $(STYLE_PATHS)

typecheck:
	$(PYTHON) -m mypy app/ eval/
	$(PYTHON) -m mypy --disallow-untyped-defs --disallow-incomplete-defs scripts/ alembic/

check: lint typecheck test prometheus-check

fmt:
	$(PYTHON) -m isort $(STYLE_PATHS)
	$(PYTHON) -m black $(STYLE_PATHS)

frontend-check:
	cd frontend && npm ci --no-audit --no-fund
	cd frontend && npm run lint -- --max-warnings=0
	cd frontend && npm test
	cd frontend && ./node_modules/.bin/tsc --noEmit --incremental false

mcp-test:
	$(PYTHON) -m black --check mcp-server/mcp_server
	$(PYTHON) -m isort --check-only mcp-server/mcp_server
	$(PYTHON) -m flake8 mcp-server/mcp_server
	$(PYTHON) -m mypy mcp-server/mcp_server
	cd mcp-server && $(PYTHON) -m pytest

# Host bootstrap uses stdlib only: a fresh clone does not need a local .venv.
DEMO_PYTHON ?= python3
.PHONY: demo demo-down
demo:
	$(DEMO_PYTHON) scripts/demo.py up

demo-down:
	$(DEMO_PYTHON) scripts/demo.py down

# Generate a shared resolution first, then constrain deployment locks to it.
lock:
	$(UV) pip compile requirements-dev.in --python-version $(PYTHON_VERSION) --universal --generate-hashes --custom-compile-command "make lock" -q -o requirements-dev.txt
	$(UV) pip compile requirements.in -c requirements-dev.txt --python-version $(PYTHON_VERSION) --universal --generate-hashes --custom-compile-command "make lock" -q -o requirements.txt
	$(UV) pip compile mcp-server/requirements.in -c requirements-dev.txt --python-version $(PYTHON_VERSION) --universal --generate-hashes --custom-compile-command "make lock" -q -o mcp-server/requirements.txt

.PHONY: audit
audit:
	$(PYTHON) -m pip_audit --disable-pip --no-deps -r requirements.txt -r mcp-server/requirements.txt

.PHONY: prometheus-check
prometheus-check:
	sh scripts/check-prometheus.sh

# Deliberate provider choice; .env is not sourced. Default is entirely offline.
EVAL_PROVIDER ?= $(if $(LLM_PROVIDER),$(LLM_PROVIDER),fake)
EVAL_LIMIT ?= 0
EVAL_SEED ?= 42
.PHONY: eval
eval:
	$(PYTHON) -m eval.abuse.run --variant heuristics --provider $(EVAL_PROVIDER) --limit $(EVAL_LIMIT) --seed $(EVAL_SEED)
	$(PYTHON) -m eval.abuse.run --variant combined --provider $(EVAL_PROVIDER) --limit $(EVAL_LIMIT) --seed $(EVAL_SEED)
	$(PYTHON) -m eval.abuse.report --provider $(EVAL_PROVIDER)

# Validation-only AWS design: no credentials, plan, apply, or destroy targets.
TERRAFORM ?= terraform
TFLINT ?= tflint
CHECKOV ?= checkov
TF_ROOT := infra/terraform
TF_ENV := $(TF_ROOT)/envs/dev
.PHONY: tf-fmt tf-validate tf-lint tf-sec
tf-fmt:
	$(TERRAFORM) fmt -check -recursive $(TF_ROOT)

tf-validate:
	$(TERRAFORM) -chdir=$(TF_ENV) init -backend=false -input=false -lockfile=readonly
	$(TERRAFORM) -chdir=$(TF_ENV) validate -no-color

tf-lint:
	$(TFLINT) --init --config "$(CURDIR)/$(TF_ROOT)/.tflint.hcl"
	$(TFLINT) --recursive --chdir $(TF_ROOT) --config "$(CURDIR)/$(TF_ROOT)/.tflint.hcl"

tf-sec:
	$(CHECKOV) -d $(TF_ENV) --framework terraform --download-external-modules false --skip-download --compact

.PHONY: perf
perf:
	$(PYTHON) scripts/run_perf.py

# Existing local stack; explicitly disrupts and restores services sequentially.
.PHONY: chaos
chaos:
	bash scripts/chaos/redis_down.sh
	bash scripts/chaos/worker_down.sh
	bash scripts/chaos/broker_down.sh
