import asyncio
import logging
import os
import time
from contextlib import asynccontextmanager
from typing import Dict, Any

import structlog
import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from prometheus_fastapi_instrumentator import Instrumentator, metrics
from prometheus_fastapi_instrumentator.metrics import Info
from prometheus_client import Counter, Histogram, Gauge

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

# Initialize OpenTelemetry
def setup_opentelemetry():
    """Configure OpenTelemetry tracing"""
    # Set service resource
    resource = Resource(attributes={
        SERVICE_NAME: "fastapi-service"
    })

    # Create tracer provider
    provider = TracerProvider(resource=resource)

    # Configure OTLP exporter
    otlp_exporter = OTLPSpanExporter(
        endpoint="http://otel-collector:4317",
        insecure=True
    )

    # Add span processor
    span_processor = BatchSpanProcessor(otlp_exporter)
    provider.add_span_processor(span_processor)

    # Set the global tracer provider
    trace.set_tracer_provider(provider)

    logger.info("OpenTelemetry configured", endpoint="http://otel-collector:4317")

# Custom Prometheus metrics
custom_metrics = {
    "request_duration": Histogram(
        "http_request_duration_seconds_custom", 
        "Custom HTTP request duration in seconds",
        ["method", "endpoint", "status_code"]
    ),
    "active_requests": Gauge(
        "http_requests_active", 
        "Number of active HTTP requests"
    ),
    "business_metric": Counter(
        "business_operations_total",
        "Total business operations",
        ["operation_type"]
    )
}

def custom_request_counter():
    """Custom metric for counting requests by endpoint"""
    def instrumentation(info: Info) -> None:
        if info.response:
            custom_metrics["request_duration"].labels(
                method=info.method,
                endpoint=info.modified_handler,
                status_code=info.response.status_code
            ).observe(info.modified_duration)
    return instrumentation

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    logger.info("Starting FastAPI service")

    # Setup OpenTelemetry
    setup_opentelemetry()

    # Initialize instrumentations
    RequestsInstrumentor().instrument()
    FastAPIInstrumentor.instrument_app(app)

    # Setup Prometheus instrumentator
    instrumentator = Instrumentator(
        should_group_status_codes=False,
        should_ignore_untemplated=True,
        should_respect_env_var=True,
        should_instrument_requests_inprogress=True,
        excluded_handlers=["/docs", "/redoc", "/openapi.json", "/metrics"],
        env_var_name="ENABLE_METRICS",
        inprogress_name="inprogress",
        inprogress_labels=True,
    )

    # Add custom metrics
    instrumentator.add(custom_request_counter())

    # Instrument and expose metrics
    instrumentator.instrument(app).expose(app)

    logger.info("FastAPI service startup complete")
    yield

    logger.info("FastAPI service shutdown")

# Create FastAPI app
app = FastAPI(
    title="FastAPI Observability Demo",
    description="A demo FastAPI service with comprehensive observability",
    version="1.0.0",
    lifespan=lifespan
)

# Custom middleware for request logging and active request tracking
@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    """Log requests and track active requests"""
    start_time = time.time()
    request_id = f"{int(start_time)}-{id(request)}"

    # Increment active requests
    custom_metrics["active_requests"].inc()

    # Log request start
    logger.info(
        "Request started",
        request_id=request_id,
        method=request.method,
        url=str(request.url),
        headers=dict(request.headers)
    )

    try:
        # Process request
        response = await call_next(request)

        # Calculate duration
        duration = time.time() - start_time

        # Log response
        logger.info(
            "Request completed",
            request_id=request_id,
            method=request.method,
            url=str(request.url),
            status_code=response.status_code,
            duration=duration
        )

        return response

    except Exception as e:
        duration = time.time() - start_time

        # Log error
        logger.error(
            "Request failed",
            request_id=request_id,
            method=request.method,
            url=str(request.url),
            error=str(e),
            duration=duration,
            exc_info=True
        )

        # Re-raise the exception
        raise

    finally:
        # Decrement active requests
        custom_metrics["active_requests"].dec()

# API Endpoints
@app.get("/")
async def root():
    """Root endpoint"""
    logger.info("Root endpoint accessed")
    custom_metrics["business_metric"].labels(operation_type="root_access").inc()

    return {
        "message": "FastAPI Observability Demo",
        "status": "healthy",
        "timestamp": time.time()
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    logger.info("Health check performed")
    custom_metrics["business_metric"].labels(operation_type="health_check").inc()

    return {
        "status": "healthy",
        "service": "fastapi-service",
        "timestamp": time.time()
    }

@app.get("/ping")
async def ping():
    """Simple ping endpoint"""
    logger.info("Ping endpoint accessed")
    custom_metrics["business_metric"].labels(operation_type="ping").inc()

    return {"message": "pong", "timestamp": time.time()}

@app.post("/process")
async def process_data(data: Dict[str, Any]):
    """Process some data (simulate business logic)"""
    logger.info("Processing data", data_keys=list(data.keys()))
    custom_metrics["business_metric"].labels(operation_type="data_processing").inc()

    # Simulate some processing time
    await asyncio.sleep(0.1)

    return {
        "processed": True,
        "received_keys": list(data.keys()),
        "timestamp": time.time()
    }

@app.get("/slow")
async def slow_endpoint():
    """Slow endpoint for testing"""
    logger.info("Slow endpoint accessed")
    custom_metrics["business_metric"].labels(operation_type="slow_operation").inc()

    # Simulate slow operation
    await asyncio.sleep(2)

    return {
        "message": "This was a slow operation",
        "duration": "2 seconds",
        "timestamp": time.time()
    }

@app.get("/error")
async def error_endpoint():
    """Endpoint that raises an error"""
    logger.error("Error endpoint accessed - will raise exception")
    custom_metrics["business_metric"].labels(operation_type="error").inc()

    raise HTTPException(status_code=500, detail="This is a test error")

@app.get("/random")
async def random_endpoint():
    """Random response endpoint"""
    import random

    response_type = random.choice(["success", "error", "slow"])
    logger.info("Random endpoint accessed", response_type=response_type)

    if response_type == "error":
        custom_metrics["business_metric"].labels(operation_type="random_error").inc()
        raise HTTPException(status_code=400, detail="Random error occurred")
    elif response_type == "slow":
        custom_metrics["business_metric"].labels(operation_type="random_slow").inc()
        await asyncio.sleep(random.uniform(1, 3))

    custom_metrics["business_metric"].labels(operation_type="random_success").inc()

    return {
        "type": response_type,
        "random_number": random.randint(1, 100),
        "timestamp": time.time()
    }

if __name__ == "__main__":
    # Configure uvicorn logging
    log_config = uvicorn.config.LOGGING_CONFIG
    log_config["formatters"]["default"]["fmt"] = "%(asctime)s [%(name)s] %(levelprefix)s %(message)s"

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_config=log_config
    )
