"""
Health check endpoint.

Cloud Run's load balancer, uptime monitors, and CI/CD tooling all use
this to verify the service is running. Keep it lightweight — no DB call.
"""

from datetime import datetime

from fastapi import APIRouter


router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict:
    """
    Return service liveness status.

    Returns:
        JSON with status, service name, and current UTC timestamp.
    """
    return {
        "status": "ok",
        "service": "jarvisaim-intake-api",
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }