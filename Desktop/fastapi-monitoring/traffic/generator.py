#!/usr/bin/env python3
"""
Traffic generator for FastAPI Observability Demo

This script generates various types of traffic to test the monitoring setup.
It includes different patterns: constant load, spike testing, error simulation, etc.
"""

import asyncio
import argparse
import json
import random
import time
from concurrent.futures import ThreadPoolExecutor
from typing import List, Dict, Any

import requests
import threading
from datetime import datetime

class TrafficGenerator:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.session = requests.Session()
        self.stats = {
            "total_requests": 0,
            "successful_requests": 0,
            "failed_requests": 0,
            "response_times": [],
            "errors": [],
            "start_time": None,
            "end_time": None
        }
        self.running = False

    def make_request(self, method: str, endpoint: str, data: Dict[str, Any] = None) -> Dict[str, Any]:
        """Make a single HTTP request and return response info"""
        url = f"{self.base_url}{endpoint}"
        start_time = time.time()

        try:
            if method.upper() == "GET":
                response = self.session.get(url, timeout=30)
            elif method.upper() == "POST":
                response = self.session.post(url, json=data, timeout=30)
            else:
                raise ValueError(f"Unsupported method: {method}")

            end_time = time.time()
            response_time = end_time - start_time

            self.stats["total_requests"] += 1
            self.stats["response_times"].append(response_time)

            if response.status_code < 400:
                self.stats["successful_requests"] += 1
            else:
                self.stats["failed_requests"] += 1

            return {
                "status_code": response.status_code,
                "response_time": response_time,
                "success": response.status_code < 400,
                "endpoint": endpoint,
                "method": method
            }

        except Exception as e:
            end_time = time.time()
            response_time = end_time - start_time

            self.stats["total_requests"] += 1
            self.stats["failed_requests"] += 1
            self.stats["errors"].append(str(e))
            self.stats["response_times"].append(response_time)

            return {
                "status_code": 0,
                "response_time": response_time,
                "success": False,
                "error": str(e),
                "endpoint": endpoint,
                "method": method
            }

    def generate_random_traffic(self, duration: int, requests_per_second: float):
        """Generate random traffic for a specified duration"""
        print(f"🚀 Starting random traffic generation for {duration} seconds at {requests_per_second} RPS")

        endpoints = [
            ("GET", "/"),
            ("GET", "/health"),
            ("GET", "/ping"),
            ("POST", "/process", {"key": "value", "data": [1, 2, 3]}),
            ("GET", "/slow"),
            ("GET", "/random"),
            ("GET", "/error")  # This will generate errors
        ]

        self.stats["start_time"] = datetime.now()
        self.running = True

        def worker():
            while self.running:
                method, endpoint = random.choice(endpoints[:6])  # Avoid error endpoint mostly
                data = {"timestamp": time.time(), "random": random.randint(1, 1000)} if method == "POST" else None

                # 10% chance of hitting error endpoint
                if random.random() < 0.1:
                    method, endpoint = "GET", "/error"
                    data = None

                result = self.make_request(method, endpoint, data)

                # Print occasional status
                if self.stats["total_requests"] % 50 == 0:
                    print(f"📊 Requests: {self.stats['total_requests']}, "
                          f"Success: {self.stats['successful_requests']}, "
                          f"Failed: {self.stats['failed_requests']}")

                # Control request rate
                time.sleep(1 / requests_per_second if requests_per_second > 0 else 1)

        # Start workers
        num_workers = min(10, max(1, int(requests_per_second)))
        with ThreadPoolExecutor(max_workers=num_workers) as executor:
            # Submit worker tasks
            futures = [executor.submit(worker) for _ in range(num_workers)]

            # Run for specified duration
            time.sleep(duration)
            self.running = False

            # Wait for workers to finish
            for future in futures:
                future.result()

        self.stats["end_time"] = datetime.now()
        print("✅ Traffic generation completed")

    def generate_spike_traffic(self, spike_duration: int = 30, base_rps: float = 2, spike_rps: float = 20):
        """Generate spike traffic pattern"""
        print(f"📈 Starting spike traffic: {base_rps} RPS baseline, {spike_rps} RPS spike for {spike_duration}s")

        # Base traffic for 30 seconds
        print("🔹 Phase 1: Base traffic")
        self.generate_random_traffic(30, base_rps)

        # Spike traffic
        print("🔹 Phase 2: Spike traffic")
        self.generate_random_traffic(spike_duration, spike_rps)

        # Back to base traffic
        print("🔹 Phase 3: Return to base traffic") 
        self.generate_random_traffic(30, base_rps)

    def generate_error_traffic(self, duration: int = 60, error_rate: float = 0.5):
        """Generate traffic with high error rate"""
        print(f"❌ Starting error traffic generation for {duration} seconds with {error_rate*100}% error rate")

        self.stats["start_time"] = datetime.now()
        self.running = True

        def worker():
            while self.running:
                if random.random() < error_rate:
                    # Generate error
                    endpoint = "/error"
                    method = "GET"
                else:
                    # Generate normal request
                    endpoints = ["/", "/health", "/ping"]
                    endpoint = random.choice(endpoints)
                    method = "GET"

                self.make_request(method, endpoint)
                time.sleep(random.uniform(0.5, 2.0))

        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(worker) for _ in range(5)]

            time.sleep(duration)
            self.running = False

            for future in futures:
                future.result()

        self.stats["end_time"] = datetime.now()
        print("✅ Error traffic generation completed")

    def warmup_service(self):
        """Warm up the service with a few requests"""
        print("🔥 Warming up service...")
        endpoints = ["/", "/health", "/ping"]

        for endpoint in endpoints:
            try:
                result = self.make_request("GET", endpoint)
                print(f"  - {endpoint}: {result['status_code']} ({result['response_time']:.3f}s)")
            except Exception as e:
                print(f"  - {endpoint}: Error - {e}")

        print("✅ Service warm-up completed")

    def print_stats(self):
        """Print traffic generation statistics"""
        if not self.stats["start_time"]:
            print("No statistics available")
            return

        duration = (self.stats["end_time"] - self.stats["start_time"]).total_seconds()

        print("\n" + "="*50)
        print("📊 TRAFFIC GENERATION STATISTICS")
        print("="*50)
        print(f"Duration: {duration:.1f} seconds")
        print(f"Total requests: {self.stats['total_requests']}")
        print(f"Successful requests: {self.stats['successful_requests']}")
        print(f"Failed requests: {self.stats['failed_requests']}")
        print(f"Success rate: {(self.stats['successful_requests']/self.stats['total_requests']*100):.1f}%")
        print(f"Average RPS: {self.stats['total_requests']/duration:.2f}")

        if self.stats["response_times"]:
            response_times = sorted(self.stats["response_times"])
            print(f"Response time stats:")
            print(f"  - Min: {min(response_times):.3f}s")
            print(f"  - Max: {max(response_times):.3f}s")
            print(f"  - Average: {sum(response_times)/len(response_times):.3f}s")
            print(f"  - P50: {response_times[int(len(response_times)*0.5)]:.3f}s")
            print(f"  - P95: {response_times[int(len(response_times)*0.95)]:.3f}s")
            print(f"  - P99: {response_times[int(len(response_times)*0.99)]:.3f}s")

        if self.stats["errors"]:
            print(f"\nErrors encountered: {len(self.stats['errors'])}")
            for error in set(self.stats["errors"][:5]):  # Show unique errors, max 5
                print(f"  - {error}")

        print("="*50)


def main():
    parser = argparse.ArgumentParser(description="FastAPI Traffic Generator")
    parser.add_argument("--url", default="http://localhost:8000", 
                       help="Base URL of the FastAPI service")
    parser.add_argument("--mode", choices=["random", "spike", "error", "warmup"], 
                       default="random", help="Traffic generation mode")
    parser.add_argument("--duration", type=int, default=120, 
                       help="Duration in seconds (for random/error modes)")
    parser.add_argument("--rps", type=float, default=5.0, 
                       help="Requests per second (for random mode)")
    parser.add_argument("--spike-rps", type=float, default=20.0,
                       help="Spike requests per second (for spike mode)")
    parser.add_argument("--error-rate", type=float, default=0.3,
                       help="Error rate (0-1) for error mode")

    args = parser.parse_args()

    generator = TrafficGenerator(args.url)

    # Test connectivity
    print(f"🔗 Testing connectivity to {args.url}")
    try:
        response = requests.get(f"{args.url}/health", timeout=5)
        print(f"✅ Service is reachable (status: {response.status_code})")
    except Exception as e:
        print(f"❌ Cannot reach service: {e}")
        print("Make sure the FastAPI service is running!")
        return

    try:
        if args.mode == "warmup":
            generator.warmup_service()
        elif args.mode == "random":
            generator.warmup_service()
            generator.generate_random_traffic(args.duration, args.rps)
        elif args.mode == "spike":
            generator.warmup_service() 
            generator.generate_spike_traffic(spike_rps=args.spike_rps)
        elif args.mode == "error":
            generator.warmup_service()
            generator.generate_error_traffic(args.duration, args.error_rate)

        if args.mode != "warmup":
            generator.print_stats()

    except KeyboardInterrupt:
        print("\n🛑 Traffic generation interrupted by user")
        generator.running = False
        if args.mode != "warmup":
            generator.print_stats()
    except Exception as e:
        print(f"❌ Error during traffic generation: {e}")


if __name__ == "__main__":
    main()
