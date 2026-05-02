"""
Vera Bot - magicpin AI Challenge
A stateful, deterministic message engine for merchant growth.
"""

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime, timezone
import uuid
import logging

from .store import ContextStore
from .composer import compose_message
from .models import (
    ContextRequest, ContextResponse,
    TickRequest, TickResponse,
    ReplyRequest, ReplyResponse,
    HealthResponse, MetadataResponse
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Vera Bot",
    description="magicpin AI Challenge - Merchant Message Engine",
    version="1.0.0"
)

store = ContextStore()


@app.get("/v1/healthz", response_model=HealthResponse)
async def healthz():
    return HealthResponse(
        status="ok",
        version="1.0.0",
        timestamp=datetime.now(timezone.utc).isoformat()
    )


@app.get("/v1/metadata", response_model=MetadataResponse)
async def metadata():
    return MetadataResponse(
        name="Vera Bot",
        version="1.0.0",
        description="Deterministic merchant message engine for magicpin Vera",
        author="Vera Challenge Submission",
        capabilities=["merchant_context", "customer_context", "trigger_context", "conversation_history"],
        supported_categories=["dentist", "salon", "restaurant", "gym", "pharmacy"],
        supported_triggers=["recall", "spike", "dip", "research", "festival"]
    )


@app.post("/v1/context", response_model=ContextResponse)
async def receive_context(req: ContextRequest):
    """
    Idempotent context ingestion.
    Same scope+context_id+version → no-op.
    Higher version atomically replaces prior.
    """
    try:
        result = store.upsert(req.scope, req.context_id, req.version, req.payload)
        ack_id = f"ack_{uuid.uuid4().hex[:8]}"
        stored_at = datetime.now(timezone.utc).isoformat()

        if result == "no_op":
            return ContextResponse(
                accepted=True,
                ack_id=ack_id,
                stored_at=stored_at,
                note="no_op: same version already stored"
            )

        return ContextResponse(accepted=True, ack_id=ack_id, stored_at=stored_at)

    except Exception as e:
        logger.error(f"Context error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/v1/tick", response_model=TickResponse)
async def tick(req: TickRequest):
    """
    Core message composition endpoint.
    Pulls stored context, runs decision engine, returns composed message.
    """
    try:
        # Pull all relevant context from store
        merchant_ctx = store.get("merchant", req.merchant_id) if req.merchant_id else None
        customer_ctx = store.get("customer", req.customer_id) if req.customer_id else None
        trigger_ctx = store.get("trigger", req.trigger_id) if req.trigger_id else None

        # Also allow inline payloads (direct pass-through without prior /context call)
        merchant_payload = req.merchant or (merchant_ctx["payload"] if merchant_ctx else None)
        customer_payload = req.customer or (customer_ctx["payload"] if customer_ctx else None)
        trigger_payload = req.trigger or (trigger_ctx["payload"] if trigger_ctx else None)

        if not merchant_payload:
            raise HTTPException(status_code=422, detail="merchant context required")
        if not trigger_payload:
            raise HTTPException(status_code=422, detail="trigger context required")

        result = await compose_message(
            merchant=merchant_payload,
            trigger=trigger_payload,
            customer=customer_payload,
            conversation_history=req.conversation_history or []
        )

        # Store conversation turn
        if req.merchant_id:
            store.append_history(req.merchant_id, {
                "role": "vera",
                "message": result["message"],
                "suppression_key": result["suppression_key"],
                "timestamp": datetime.now(timezone.utc).isoformat()
            })

        return TickResponse(**result)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Tick error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/v1/reply", response_model=ReplyResponse)
async def reply(req: ReplyRequest):
    """
    Handle merchant reply to Vera's outbound message.
    Interprets intent, determines next action.
    """
    try:
        merchant_ctx = store.get("merchant", req.merchant_id) if req.merchant_id else None
        merchant_payload = req.merchant or (merchant_ctx["payload"] if merchant_ctx else None)

        if not merchant_payload:
            raise HTTPException(status_code=422, detail="merchant context required")

        from .responder import handle_reply
        result = await handle_reply(
            merchant=merchant_payload,
            reply_text=req.reply_text,
            prior_message=req.prior_message,
            conversation_history=req.conversation_history or []
        )

        # Store reply turn
        if req.merchant_id:
            store.append_history(req.merchant_id, {
                "role": "merchant",
                "message": req.reply_text,
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
            if result.get("vera_followup"):
                store.append_history(req.merchant_id, {
                    "role": "vera",
                    "message": result["vera_followup"],
                    "timestamp": datetime.now(timezone.utc).isoformat()
                })

        return ReplyResponse(**result)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Reply error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled error: {exc}", exc_info=True)
    return JSONResponse(status_code=500, content={"detail": "internal server error"})
