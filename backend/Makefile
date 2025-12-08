# =============================================================================
# Form Builder - Makefile
# Created: 2025-12-07
# Description: Convenience commands for development
# =============================================================================

.PHONY: help install test test-fast test-cov test-app lint format migrate run shell clean

# Default target
help:
	@echo "Form Builder Development Commands"
	@echo "================================="
	@echo ""
	@echo "Setup:"
	@echo "  make install       Install dependencies"
	@echo "  make install-dev   Install dev dependencies"
	@echo ""
	@echo "Testing:"
	@echo "  make test          Run all tests"
	@echo "  make test-fast     Run tests (exclude slow)"
	@echo "  make test-cov      Run tests with coverage"
	@echo "  make test-html     Run tests with HTML coverage report"
	@echo "  make test-app APP=users  Run tests for specific app"
	@echo ""
	@echo "Code Quality:"
	@echo "  make lint          Run linters"
	@echo "  make format        Format code"
	@echo ""
	@echo "Database:"
	@echo "  make migrate       Run migrations"
	@echo "  make makemigrations  Create migrations"
	@echo ""
	@echo "Development:"
	@echo "  make run           Start development server"
	@echo "  make shell         Start Django shell"
	@echo "  make clean         Clean up cache files"

# Installation
install:
	pip install -r requirements.txt

install-dev:
	pip install -r requirements-dev.txt

# Testing
test:
	pytest

test-fast:
	pytest -m "not slow"

test-cov:
	pytest --cov=apps --cov-report=term-missing

test-html:
	pytest --cov=apps --cov-report=html:htmlcov
	@echo "Coverage report: htmlcov/index.html"

test-app:
	pytest apps/$(APP)/tests.py -v

test-unit:
	pytest -m unit

test-integration:
	pytest -m integration

test-failed:
	pytest --lf

# Code Quality
lint:
	flake8 apps/
	mypy apps/

format:
	black apps/
	isort apps/

check: lint
	bandit -r apps/

# Database
migrate:
	python manage.py migrate

makemigrations:
	python manage.py makemigrations

# Development
run:
	python manage.py runserver

shell:
	python manage.py shell_plus

createsuperuser:
	python manage.py createsuperuser

# Cleanup
clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name "htmlcov" -exec rm -rf {} +
	find . -type f -name ".coverage" -delete

# Docker
docker-build:
	docker-compose -f docker/docker-compose.yml build

docker-up:
	docker-compose -f docker/docker-compose.yml up -d

docker-down:
	docker-compose -f docker/docker-compose.yml down

docker-logs:
	docker-compose -f docker/docker-compose.yml logs -f
