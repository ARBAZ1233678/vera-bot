"""
API models — strict contracts matching the judge harness spec.
"""

from pydantic import BaseModel, Field
from typing import Optional, Any, List, Dict
from datetime import datetime


# ─── Context ────────────────────────────────────────────────────────────────

class ContextRequest(BaseModel):
    scope: str = Field(..., description="merchant | customer | trigger | category")
    context_id: str
    version: int = Field(..., ge=1)
    payload: Dict[str, Any]
    delivered_at: Optional[str] = None


class ContextResponse(BaseModel):
    accepted: bool
    ack_id: str
    stored_at: str
    note: Optional[str] = None


# ─── Tick ────────────────────────────────────────────────────────────────────

class TickRequest(BaseModel):
    merchant_id: Optional[str] = None
    customer_id: Optional[str] = None
    trigger_id: Optional[str] = None

    # Inline payloads — allow direct pass without prior /context call
    merchant: Optional[Dict[str, Any]] = None
    customer: Optional[Dict[str, Any]] = None
    trigger: Optional[Dict[str, Any]] = None

    conversation_history: Optional[List[Dict[str, Any]]] = None


class TickResponse(BaseModel):
    message: str = Field(..., description="The composed outbound message")
    cta: str = Field(..., description="Single clear call-to-action")
    send_as: str = Field(..., description="Identity: vera | merchant_name | system")
    suppression_key: str = Field(..., description="Dedup key to prevent re-send")
    rationale: str = Field(..., description="Why this message was chosen")
    category: Optional[str] = None
    trigger_type: Optional[str] = None
    confidence: Optional[float] = None


# ─── Reply ───────────────────────────────────────────────────────────────────

class ReplyRequest(BaseModel):
    merchant_id: Optional[str] = None
    reply_text: str
    prior_message: Optional[str] = None
    merchant: Optional[Dict[str, Any]] = None
    conversation_history: Optional[List[Dict[str, Any]]] = None


class ReplyResponse(BaseModel):
    intent: str = Field(..., description="yes | no | question | objection | ignore | handoff")
    vera_followup: Optional[str] = Field(None, description="Vera's next message if applicable")
    action: str = Field(..., description="proceed | pause | escalate | close | clarify")
    rationale: str


# ─── Health + Metadata ───────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str
    version: str
    timestamp: str


class MetadataResponse(BaseModel):
    name: str
    version: str
    description: str
    author: str
    capabilities: List[str]
    supported_categories: List[str]
    supported_triggers: List[str]
