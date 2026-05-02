#!/bin/bash

# FastAPI Monitoring Project Verification Script
echo "🔍 FastAPI Monitoring Project Verification"
echo "==========================================="

# Check if we're in the right directory
if [ ! -f "docker-compose.yml" ]; then
    echo "❌ Please run this script from the fastapi-monitoring directory"
    exit 1
fi

echo "📁 Checking project structure..."

# Define required files and directories
required_files=(
    "docker-compose.yml"
    "Makefile"
    "README.md"
    ".gitignore"
    "service/Dockerfile"
    "service/requirements.txt"
    "service/app/main.py"
    "config/prometheus/prometheus.yml"
    "config/grafana/provisioning/datasources/datasources.yml"
    "config/grafana/provisioning/dashboards/dashboards.yml"
    "config/grafana/dashboards/fastapi-dashboard.json"
    "config/loki/loki-config.yml"
    "config/loki/promtail-config.yml"
    "config/tempo/tempo-config.yml"
    "config/otel-collector/otel-collector-config.yml"
    "traffic/generator.py"
    "traffic/requirements.txt"
    "traffic/simple_traffic.sh"
)

missing_files=()
for file in "${required_files[@]}"; do
    if [ -f "$file" ]; then
        echo "✅ $file"
    else
        echo "❌ $file"
        missing_files+=("$file")
    fi
done

if [ ${#missing_files[@]} -eq 0 ]; then
    echo ""
    echo "🎉 All required files are present!"
else
    echo ""
    echo "❌ Missing files:"
    for file in "${missing_files[@]}"; do
        echo "  - $file"
    done
    exit 1
fi

echo ""
echo "🐳 Checking Docker..."
if command -v docker &> /dev/null; then
    echo "✅ Docker is installed"
    if docker info &> /dev/null; then
        echo "✅ Docker is running"
    else
        echo "❌ Docker is not running - please start Docker"
    fi
else
    echo "❌ Docker is not installed"
fi

if command -v docker-compose &> /dev/null; then
    echo "✅ Docker Compose is installed"
else
    echo "❌ Docker Compose is not installed"
fi

echo ""
echo "🐍 Checking Python for traffic generation..."
if command -v python3 &> /dev/null; then
    echo "✅ Python 3 is available"
    python3 --version
else
    echo "❌ Python 3 is not installed"
fi

echo ""
echo "📊 Next Steps:"
echo "1. Start the stack:    make up"
echo "2. Generate traffic:   make traffic"
echo "3. Open dashboard:     make dashboard"
echo "4. View logs:          make logs"
echo ""
echo "Or use Docker Compose directly:"
echo "1. docker-compose up -d"
echo "2. cd traffic && python generator.py --mode random --duration 120"
echo "3. Open http://localhost:3000 (Grafana - admin/admin)"
echo ""
echo "📚 See README.md for detailed instructions"
