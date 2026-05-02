# FastAPI Observability Demo

A complete **production-quality** FastAPI application with comprehensive observability stack including **Prometheus metrics**, **Grafana dashboards**, **Loki logging**, **Tempo tracing**, and **traffic simulation**.

![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)
![Prometheus](https://img.shields.io/badge/Prometheus-E6522C?style=for-the-badge&logo=Prometheus&logoColor=white)
![Grafana](https://img.shields.io/badge/grafana-%23F46800.svg?style=for-the-badge&logo=grafana&logoColor=white)
![Docker](https://img.shields.io/badge/docker-%230db7ed.svg?style=for-the-badge&logo=docker&logoColor=white)

## 🏗️ Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   FastAPI       │────│ OpenTelemetry    │────│   Tempo         │
│   Service       │    │ Collector        │    │ (Traces)        │
└─────────────────┘    └──────────────────┘    └─────────────────┘
         │                        │                       │
         │ metrics                │ logs                  │
         ▼                        ▼                       │
┌─────────────────┐    ┌──────────────────┐              │
│   Prometheus    │    │      Loki        │              │
│   (Metrics)     │    │    (Logs)        │              │
└─────────────────┘    └──────────────────┘              │
         │                        │                       │
         └────────────────────────┼───────────────────────┘
                                  │
                                  ▼
                      ┌──────────────────┐
                      │     Grafana      │
                      │  (Visualization) │
                      └──────────────────┘
```

## 🚀 Quick Start

### Prerequisites

- **Docker** and **Docker Compose** installed
- **Python 3.11+** (for traffic generation)
- **8GB+ RAM** recommended
- Ports available: `3000`, `3100`, `3200`, `8000`, `9090`

### 1. Clone and Start

```bash
# Clone this repository (or download the files)
cd fastapi-monitoring

# Start the entire stack
docker-compose up -d

# Check all services are running
docker-compose ps
```

### 2. Verify Services

| Service | URL | Description |
|---------|-----|-------------|
| **FastAPI** | http://localhost:8000 | Main application with `/docs` |
| **Grafana** | http://localhost:3000 | Dashboards (admin/admin) |
| **Prometheus** | http://localhost:9090 | Metrics database |
| **Loki** | http://localhost:3100 | Log aggregation |
| **Tempo** | http://localhost:3200 | Trace storage |

### 3. Generate Traffic

```bash
# Install Python dependencies for traffic generation
cd traffic
pip install -r requirements.txt

# Generate random traffic for 2 minutes
python generator.py --mode random --duration 120 --rps 10

# Or use the simple shell script
chmod +x simple_traffic.sh
./simple_traffic.sh 120 5  # 120 seconds, 5 RPS
```

### 4. View Observability Data

1. **📊 Open Grafana**: http://localhost:3000 (admin/admin)
2. **📈 View Dashboard**: Navigate to "FastAPI Observability Dashboard"
3. **🔍 Explore Data**:
   - **Metrics**: Request rates, latency percentiles, error rates
   - **Logs**: Structured logs with correlation
   - **Traces**: Distributed traces with span details

## 📁 Project Structure

```
fastapi-monitoring/
├── 🐳 docker-compose.yml              # Main orchestration
├── 📚 README.md                       # This file
│
├── 🚀 service/                        # FastAPI Application
│   ├── 📦 Dockerfile
│   ├── 📋 requirements.txt
│   └── 📱 app/
│       └── 🔧 main.py                 # Main FastAPI app with instrumentation
│
├── 📊 config/                         # Configuration Files
│   ├── 🔥 prometheus/
│   │   └── ⚙️ prometheus.yml          # Prometheus scraping config
│   ├── 📈 grafana/
│   │   ├── 🎛️ provisioning/           # Auto-configuration
│   │   │   ├── 🔌 datasources/
│   │   │   │   └── datasources.yml
│   │   │   └── 📊 dashboards/
│   │   │       └── dashboards.yml
│   │   └── 📋 dashboards/
│   │       └── fastapi-dashboard.json  # Pre-built dashboard
│   ├── 📝 loki/
│   │   ├── ⚙️ loki-config.yml         # Loki storage config
│   │   └── 📤 promtail-config.yml     # Log collection config
│   ├── 🔍 tempo/
│   │   └── ⚙️ tempo-config.yml        # Distributed tracing config
│   └── 🔄 otel-collector/
│       └── ⚙️ otel-collector-config.yml # Telemetry collector config
│
└── 🚦 traffic/                        # Traffic Generation
    ├── 📋 requirements.txt
    ├── 🐍 generator.py                # Advanced Python traffic generator
    └── 📜 simple_traffic.sh           # Basic shell script
```

## 🔧 FastAPI Service Features

### 📍 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Root endpoint with basic response |
| `/health` | GET | Health check endpoint |
| `/ping` | GET | Simple ping/pong |
| `/process` | POST | Data processing simulation |
| `/slow` | GET | Slow endpoint (2s delay) |
| `/error` | GET | Intentional error for testing |
| `/random` | GET | Random response (success/error/slow) |
| `/metrics` | GET | Prometheus metrics endpoint |

### 🛠️ Instrumentation Features

- **✅ Prometheus Metrics**:
  - Request count, duration, size
  - Custom business metrics
  - Active request tracking
  - Response status code distribution

- **✅ Structured Logging**:
  - JSON formatted logs
  - Request correlation IDs
  - Automatic error logging
  - Contextual information

- **✅ Distributed Tracing**:
  - OpenTelemetry integration
  - Automatic span generation
  - Trace correlation with logs
  - Performance monitoring

## 📊 Monitoring Stack Details

### 🔥 Prometheus Configuration

- **Scrape Interval**: 15 seconds
- **Targets**: FastAPI service, monitoring components
- **Retention**: Default (15 days)
- **Storage**: Local volume

### 📈 Grafana Dashboard

The included dashboard provides:

- **📋 Overview Panels**:
  - Request rate (requests/second)
  - Response time percentiles (P50, P95, P99)
  - HTTP status code distribution
  - Active requests count

- **📊 Business Metrics**:
  - Operation type breakdown
  - Custom business counters
  - Service health indicators

- **📝 Log Integration**:
  - Real-time log streaming
  - Structured log parsing
  - Correlation with metrics

### 📝 Loki Log Aggregation

- **Log Sources**: Docker containers via Promtail
- **Log Format**: JSON structured logs
- **Labels**: Service, container, log level
- **Retention**: Configurable (default: indefinite)

### 🔍 Tempo Distributed Tracing

- **Protocol**: OpenTelemetry (OTLP)
- **Storage**: Local filesystem
- **Integration**: Correlates with Grafana logs and metrics
- **Retention**: 1 hour (configurable)

## 🚦 Traffic Generation

### Python Traffic Generator (`generator.py`)

Advanced traffic generator with multiple modes:

```bash
# Random traffic pattern
python generator.py --mode random --duration 300 --rps 15

# Spike traffic pattern (baseline → spike → baseline)
python generator.py --mode spike --spike-rps 50

# Error-heavy traffic for error testing
python generator.py --mode error --duration 120 --error-rate 0.4

# Service warmup
python generator.py --mode warmup
```

**Features**:
- 📊 Real-time statistics
- 🎯 Multiple endpoint coverage
- ⚡ Configurable request rates
- 📈 Response time analysis
- ❌ Error simulation

### Simple Shell Script (`simple_traffic.sh`)

Basic traffic generation using curl:

```bash
./simple_traffic.sh [duration_seconds] [requests_per_second] [base_url]

# Examples:
./simple_traffic.sh 120 10                    # 2 min, 10 RPS
./simple_traffic.sh 300 5 http://localhost:8000  # 5 min, 5 RPS
```

## 🔍 Exploring the Data

### 1. 📈 Metrics in Grafana

1. Open Grafana: http://localhost:3000
2. Login: `admin` / `admin`
3. Navigate to "FastAPI Observability Dashboard"
4. Observe real-time metrics while traffic is running

### 2. 📝 Logs in Grafana

1. Go to "Explore" in Grafana
2. Select "Loki" datasource
3. Query examples:
   ```logql
   {service="fastapi-service"}
   {service="fastapi-service"} |= "ERROR"
   {service="fastapi-service"} | json | status_code="500"
   ```

### 3. 🔍 Traces in Grafana

1. Go to "Explore" in Grafana
2. Select "Tempo" datasource
3. Search traces by:
   - Service name: `fastapi-service`
   - Operation: HTTP endpoints
   - Duration: >100ms

### 4. 📊 Custom Queries

**Prometheus Queries** (in Grafana or http://localhost:9090):

```promql
# Request rate
rate(http_requests_total[5m])

# 95th percentile latency
histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))

# Error rate
rate(http_requests_total{status_code=~"5.."}[5m]) / rate(http_requests_total[5m])

# Active requests
http_requests_active
```

## 🛠️ Customization

### Adding Custom Metrics

In `service/app/main.py`:

```python
# Add new metric
custom_metrics["my_counter"] = Counter(
    "my_business_operations_total",
    "Description of my metric",
    ["label1", "label2"]
)

# Use in endpoint
@app.get("/my-endpoint")
async def my_endpoint():
    custom_metrics["my_counter"].labels(label1="value1", label2="value2").inc()
    return {"message": "Hello"}
```

### Modifying Dashboard

1. Edit `config/grafana/dashboards/fastapi-dashboard.json`
2. Or create new dashboard in Grafana UI and export JSON
3. Restart Grafana service: `docker-compose restart grafana`

### Adjusting Log Configuration

Edit `config/loki/promtail-config.yml` to:
- Change log parsing rules
- Add new log sources
- Modify label extraction

## 🚨 Troubleshooting

### Common Issues

**🔴 Services not starting**:
```bash
# Check Docker resources
docker system df
docker system prune  # If needed

# Check logs
docker-compose logs [service-name]
```

**🔴 Grafana dashboard empty**:
```bash
# Verify Prometheus targets
curl http://localhost:9090/api/v1/targets

# Check FastAPI metrics
curl http://localhost:8000/metrics
```

**🔴 No logs in Grafana**:
```bash
# Check Loki labels
curl http://localhost:3100/loki/api/v1/labels

# Verify Promtail
docker-compose logs promtail
```

**🔴 Missing traces**:
```bash
# Check OpenTelemetry Collector
docker-compose logs otel-collector

# Verify Tempo
curl http://localhost:3200/api/search
```

### Resource Requirements

| Component | Memory | CPU |
|-----------|--------|-----|
| FastAPI | 100MB | 0.1 cores |
| Prometheus | 200MB | 0.2 cores |
| Grafana | 150MB | 0.1 cores |
| Loki | 100MB | 0.1 cores |
| Tempo | 100MB | 0.1 cores |
| **Total** | **~650MB** | **~0.6 cores** |

## 📈 Performance Testing

### Load Testing Scenarios

1. **Baseline Testing**:
   ```bash
   python generator.py --mode random --duration 600 --rps 10
   ```

2. **Spike Testing**:
   ```bash
   python generator.py --mode spike --spike-rps 100
   ```

3. **Error Rate Testing**:
   ```bash
   python generator.py --mode error --duration 300 --error-rate 0.2
   ```

### Monitoring During Tests

Watch these key metrics during load tests:

- **Request Rate**: Should match your target RPS
- **Response Time**: P95 should stay under acceptable limits
- **Error Rate**: Should remain low for normal traffic
- **Active Requests**: Should not accumulate
- **Resource Usage**: Memory and CPU of services

## 🔒 Production Considerations

### Security

- [ ] **Change default Grafana password**
- [ ] **Add authentication to services**  
- [ ] **Use HTTPS/TLS**
- [ ] **Implement proper secrets management**
- [ ] **Network segmentation**

### Scalability

- [ ] **External storage** for Prometheus/Loki/Tempo
- [ ] **High availability** setup
- [ ] **Load balancing** for FastAPI
- [ ] **Resource limits** in Docker
- [ ] **Monitoring alerting rules**

### Reliability

- [ ] **Health checks** for all services
- [ ] **Data backup** strategies
- [ ] **Disaster recovery** plans
- [ ] **Service restart policies**
- [ ] **Log rotation** configuration

## 🎯 Next Steps

1. **📊 Extend Metrics**: Add business-specific metrics
2. **🚨 Add Alerting**: Configure Prometheus alerting rules
3. **🔍 Add More Traces**: Instrument database calls, external APIs
4. **📱 Mobile Dashboard**: Create mobile-friendly Grafana views
5. **🤖 CI/CD Integration**: Add monitoring to deployment pipeline
6. **🧪 Chaos Testing**: Implement failure injection
7. **📈 Capacity Planning**: Use metrics for resource planning

## 📚 Learning Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Prometheus Documentation](https://prometheus.io/docs/)
- [Grafana Documentation](https://grafana.com/docs/)
- [OpenTelemetry Python](https://opentelemetry-python.readthedocs.io/)
- [Loki Documentation](https://grafana.com/docs/loki/)
- [Tempo Documentation](https://grafana.com/docs/tempo/)

## 🤝 Contributing

Feel free to:
- 🐛 **Report bugs** or issues
- 💡 **Suggest improvements**
- 📝 **Add documentation**
- 🔧 **Submit pull requests**
- ⭐ **Star this repository**

## 📄 License

This project is provided as-is for educational and demonstration purposes.

---

**🎉 Happy Monitoring!** 

This setup provides a solid foundation for observability in modern Python web applications. Use it as a starting point for your production monitoring needs.
