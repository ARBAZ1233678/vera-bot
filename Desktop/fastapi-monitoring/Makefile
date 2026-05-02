# FastAPI Observability Demo - Makefile
# Make commands for easy project management

.PHONY: help up down logs clean build test traffic dashboard

# Default target
help:
	@echo "FastAPI Observability Demo - Available Commands:"
	@echo ""
	@echo "🚀 Quick Start:"
	@echo "  make up          - Start all services"
	@echo "  make dashboard   - Open Grafana dashboard in browser"
	@echo "  make traffic     - Generate sample traffic"
	@echo "  make logs        - Show logs from all services"
	@echo "  make down        - Stop all services"
	@echo ""
	@echo "🛠️  Development:"
	@echo "  make build       - Build services from scratch"
	@echo "  make clean       - Clean up volumes and containers"
	@echo "  make restart     - Restart all services"
	@echo ""
	@echo "📊 Monitoring:"
	@echo "  make status      - Show service status"
	@echo "  make prometheus  - Open Prometheus in browser" 
	@echo "  make grafana     - Open Grafana in browser"
	@echo ""
	@echo "🧪 Testing:"
	@echo "  make test-light  - Light traffic test (2 min)"
	@echo "  make test-heavy  - Heavy traffic test (5 min)"
	@echo "  make test-spike  - Spike traffic test"
	@echo "  make test-error  - Error rate test"

# Start all services
up:
	@echo "🚀 Starting FastAPI Observability Stack..."
	docker-compose up -d
	@echo "✅ All services started!"
	@echo ""
	@echo "📊 Access URLs:"
	@echo "  FastAPI:    http://localhost:8000"
	@echo "  Grafana:    http://localhost:3000 (admin/admin)"
	@echo "  Prometheus: http://localhost:9090"
	@echo ""
	@echo "Run 'make traffic' to generate test traffic"
	@echo "Run 'make dashboard' to open Grafana"

# Stop all services
down:
	@echo "🛑 Stopping all services..."
	docker-compose down
	@echo "✅ All services stopped"

# Show logs
logs:
	docker-compose logs -f

# Show logs for specific service
logs-%:
	docker-compose logs -f $*

# Build all services
build:
	@echo "🔨 Building all services..."
	docker-compose build --no-cache
	@echo "✅ Build completed"

# Clean up everything
clean:
	@echo "🧹 Cleaning up containers, volumes, and images..."
	docker-compose down -v --remove-orphans
	docker system prune -f
	@echo "✅ Cleanup completed"

# Restart all services
restart:
	@echo "🔄 Restarting all services..."
	docker-compose restart
	@echo "✅ All services restarted"

# Show service status
status:
	@echo "📊 Service Status:"
	@docker-compose ps
	@echo ""
	@echo "🔍 Service Health Checks:"
	@echo -n "FastAPI:    "; curl -s http://localhost:8000/health | grep -o '"status":"[^"]*"' | cut -d'"' -f4 || echo "❌ Not responding"
	@echo -n "Prometheus: "; curl -s http://localhost:9090/-/healthy | head -1 || echo "❌ Not responding" 
	@echo -n "Grafana:    "; curl -s http://localhost:3000/api/health | grep -o '"database":"[^"]*"' | cut -d'"' -f4 || echo "❌ Not responding"

# Open Grafana dashboard
dashboard:
	@echo "🎯 Opening Grafana Dashboard..."
	@which open >/dev/null && open http://localhost:3000 || echo "Please open http://localhost:3000 in your browser"

# Open Grafana
grafana:
	@echo "📈 Opening Grafana..."
	@which open >/dev/null && open http://localhost:3000 || echo "Please open http://localhost:3000 in your browser"

# Open Prometheus
prometheus:
	@echo "🔥 Opening Prometheus..."
	@which open >/dev/null && open http://localhost:9090 || echo "Please open http://localhost:9090 in your browser"

# Generate sample traffic
traffic:
	@echo "🚦 Generating sample traffic..."
	@if [ -f "traffic/generator.py" ]; then \
		cd traffic && python generator.py --mode random --duration 120 --rps 5; \
	else \
		echo "❌ Traffic generator not found. Please run from project root."; \
	fi

# Light traffic test
test-light:
	@echo "🧪 Running light traffic test (2 minutes, 5 RPS)..."
	@cd traffic && python generator.py --mode random --duration 120 --rps 5

# Heavy traffic test  
test-heavy:
	@echo "🧪 Running heavy traffic test (5 minutes, 20 RPS)..."
	@cd traffic && python generator.py --mode random --duration 300 --rps 20

# Spike traffic test
test-spike:
	@echo "🧪 Running spike traffic test..."
	@cd traffic && python generator.py --mode spike --spike-rps 50

# Error rate test
test-error:
	@echo "🧪 Running error rate test..."
	@cd traffic && python generator.py --mode error --duration 180 --error-rate 0.3

# Install traffic generator dependencies
install-traffic:
	@echo "📦 Installing traffic generator dependencies..."
	@cd traffic && pip install -r requirements.txt
	@echo "✅ Dependencies installed"

# Quick setup for new users
setup: up install-traffic
	@echo "🎉 Setup completed!"
	@echo ""
	@echo "Next steps:"
	@echo "1. Wait 30 seconds for all services to start"
	@echo "2. Run 'make traffic' to generate test data"
	@echo "3. Run 'make dashboard' to view metrics"

# Development helpers
dev-logs:
	docker-compose logs -f fastapi-service

dev-shell:
	docker-compose exec fastapi-service bash

dev-metrics:
	curl -s http://localhost:8000/metrics | head -20

dev-health:
	@echo "🔍 Health Check Summary:"
	@echo "FastAPI: $$(curl -s http://localhost:8000/health | jq -r .status 2>/dev/null || echo 'Error')"
	@echo "Prometheus: $$(curl -s http://localhost:9090/-/healthy 2>/dev/null && echo 'OK' || echo 'Error')"
	@echo "Grafana: $$(curl -s http://localhost:3000/api/health | jq -r .database 2>/dev/null || echo 'Error')"
