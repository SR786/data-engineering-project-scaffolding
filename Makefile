.PHONY: help setup build up down restart logs shell \
        dbt-deps dbt-compile dbt-run dbt-run-staging dbt-run-intermediate dbt-run-marts dbt-test dbt-docs \
        backfill ingest-test \
        test test-integration test-coverage \
        lint format typecheck quality \
        snowflake-setup clean

ENV        ?= dev
ENV_FILE    = envs/.env.$(ENV)
DBT_TARGET ?= $(ENV)

# ── Help ──────────────────────────────────────────────────────────────────────

help:  ## Show available targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-30s\033[0m %s\n", $$1, $$2}'

# ── Environment Setup ─────────────────────────────────────────────────────────

setup:  ## First-time setup: copy .env template, validate tools
	@echo "Setting up environment: $(ENV)"
	@[ -f $(ENV_FILE) ] || (echo "Creating $(ENV_FILE) from template..." && cp envs/.env.example $(ENV_FILE))
	@./scripts/bootstrap.sh $(ENV)

validate-env:  ## Validate all required env vars and external connections
	@./scripts/validate_connections.sh $(ENV)

# ── Docker / Airflow ──────────────────────────────────────────────────────────

build:  ## Build the custom Airflow Docker image
	docker compose build --no-cache airflow-scheduler

up:  ## Start all services
	docker compose --env-file $(ENV_FILE) up -d
	@echo "Airflow UI: http://localhost:8080  (admin / admin)"

down:  ## Stop all services
	docker compose down

restart:  ## Restart scheduler only (picks up DAG/plugin changes)
	docker compose restart airflow-scheduler

logs:  ## Tail scheduler logs
	docker compose logs -f airflow-scheduler

shell:  ## Open a shell inside the scheduler container
	docker compose exec airflow-scheduler bash

# ── dbt ───────────────────────────────────────────────────────────────────────

dbt-deps:  ## Install dbt package dependencies
	docker compose exec airflow-scheduler \
		dbt deps --project-dir /opt/airflow/transformation --profiles-dir /opt/airflow/transformation

dbt-compile:  ## Compile dbt models (validates SQL without running)
	docker compose exec airflow-scheduler \
		dbt compile --project-dir /opt/airflow/transformation \
		--profiles-dir /opt/airflow/transformation --target $(DBT_TARGET)

dbt-run:  ## Run all dbt models
	docker compose exec airflow-scheduler \
		dbt run --project-dir /opt/airflow/transformation \
		--profiles-dir /opt/airflow/transformation --target $(DBT_TARGET)

dbt-run-staging:  ## Run only staging layer models
	docker compose exec airflow-scheduler \
		dbt run --select tag:staging \
		--project-dir /opt/airflow/transformation \
		--profiles-dir /opt/airflow/transformation --target $(DBT_TARGET)

dbt-run-intermediate:  ## Run only intermediate layer models
	docker compose exec airflow-scheduler \
		dbt run --select tag:intermediate \
		--project-dir /opt/airflow/transformation \
		--profiles-dir /opt/airflow/transformation --target $(DBT_TARGET)

dbt-run-marts:  ## Run only marts layer models
	docker compose exec airflow-scheduler \
		dbt run --select tag:marts \
		--project-dir /opt/airflow/transformation \
		--profiles-dir /opt/airflow/transformation --target $(DBT_TARGET)

dbt-test:  ## Run all dbt tests
	docker compose exec airflow-scheduler \
		dbt test --project-dir /opt/airflow/transformation \
		--profiles-dir /opt/airflow/transformation --target $(DBT_TARGET)

dbt-docs:  ## Generate and serve dbt docs on port 8081
	docker compose exec airflow-scheduler bash -c \
		"dbt docs generate --project-dir /opt/airflow/transformation --profiles-dir /opt/airflow/transformation && \
		 dbt docs serve --project-dir /opt/airflow/transformation --port 8081"

# ── Ingestion / Backfill ──────────────────────────────────────────────────────

backfill:  ## Trigger 6-month historical backfill  (SOURCE= ENTITY= required)
	@[ "$(SOURCE)" ] || (echo "Usage: make backfill SOURCE=shopify ENTITY=orders"; exit 1)
	./scripts/run_backfill.sh $(ENV) $(SOURCE) $(ENTITY)

ingest-test:  ## Dry-run ingestion for one source/entity/date (SOURCE= ENTITY= DATE= required)
	docker compose exec airflow-scheduler \
		python -m ingestion.backfill.backfill_runner \
		--source $(SOURCE) --entity $(ENTITY) \
		--start-date $(DATE) --end-date $(DATE) --dry-run

# ── Testing ───────────────────────────────────────────────────────────────────

test:  ## Run all unit tests
	docker compose exec airflow-scheduler pytest tests/unit/ -v

test-integration:  ## Run integration tests (requires real credentials)
	docker compose exec airflow-scheduler pytest tests/integration/ -v -m integration

test-coverage:  ## Run unit tests with coverage report
	docker compose exec airflow-scheduler pytest tests/unit/ \
		--cov=ingestion --cov=observability --cov-report=term-missing

# ── Code Quality ──────────────────────────────────────────────────────────────

lint:  ## Run ruff linter
	docker compose exec airflow-scheduler \
		ruff check ingestion/ orchestration/ observability/ tests/

format:  ## Auto-format with ruff
	docker compose exec airflow-scheduler \
		ruff format ingestion/ orchestration/ observability/

typecheck:  ## Run mypy type checking
	docker compose exec airflow-scheduler \
		mypy ingestion/ observability/ --ignore-missing-imports

quality: lint typecheck  ## Run all code quality checks

# ── Infrastructure ────────────────────────────────────────────────────────────

snowflake-setup:  ## Run Snowflake setup SQL scripts in order
	./scripts/snowflake_setup.sh $(ENV)

# ── Utilities ─────────────────────────────────────────────────────────────────

clean:  ## Remove Python cache files and test artifacts
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null; \
	find . -name "*.pyc" -delete 2>/dev/null; \
	rm -rf .pytest_cache/ .mypy_cache/ .ruff_cache/ htmlcov/ || true
	@echo "Clean complete."
