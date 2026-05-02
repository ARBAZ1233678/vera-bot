"""
Composer — orchestrates Decision Engine → LLM generation.

Flow:
  1. make_decision() → structured Decision (pure logic, no LLM)
  2. build_prompt()  → tight, grounded prompt from Decision
  3. call_llm()      → Claude writes the message
  4. parse + return  → structured TickResponse dict
"""

import os
import json
import logging
import httpx
from typing import Dict, Any, Optional, List

from .decision_engine import make_decision, Decision
from .category_intelligence import build_category_prompt_block, get_trigger_profile

logger = logging.getLogger(__name__)

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
MODEL = "claude-sonnet-4-20250514"
LLM_TIMEOUT = 25.0


def build_composition_prompt(decision: Decision, customer: Optional[Dict[str, Any]] = None) -> str:
    category_block = build_category_prompt_block(decision.category)
    trigger_profile = get_trigger_profile(decision.trigger_type)

    offer_block = ""
    if decision.best_offer:
        o = decision.best_offer
        name = o.get("name") or o.get("title", "offer")
        price = o.get("price") or o.get("discounted_price", "")
        original = o.get("original_price") or o.get("mrp", "")
        desc = o.get("description") or o.get("terms", "")
        offer_block = f"""
BEST OFFER TO USE:
- Name: {name}
- Price: ₹{price}{f' (was ₹{original})' if original else ''}
- Details: {desc}
"""

    facts_block = ""
    if decision.supporting_facts:
        facts_block = "MERCHANT FACTS (use at least 2):\n" + "\n".join(f"- {f}" for f in decision.supporting_facts)

    customer_block = ""
    if customer:
        cname = customer.get("name") or customer.get("customer_name", "")
        rel = customer.get("relationship") or customer.get("status", "")
        days = customer.get("days_since_visit") or customer.get("days_inactive", "")
        pref = customer.get("preferences") or customer.get("interest", "")
        customer_block = f"""
CUSTOMER CONTEXT:
- Name: {cname}
- Relationship: {rel}
- Days since last visit: {days}
- Preferences: {pref}
"""

    avoid_block = "AVOID: " + " | ".join(decision.avoid_topics) if decision.avoid_topics else ""

    repeat_warning = ""
    if decision.is_repeat_message:
        repeat_warning = "\n⚠️ IMPORTANT: This topic was already sent recently. Approach from a fresh angle.\n"

    return f"""You are Vera, magicpin's AI assistant for merchant growth.
Your job: write ONE outbound WhatsApp message for this merchant.

{category_block}

TRIGGER: {decision.trigger_type.upper()} ({trigger_profile['frame']})
PRIMARY SIGNAL: {decision.primary_signal}
URGENCY: {decision.urgency_level}
{offer_block}
{facts_block}
{customer_block}
{repeat_warning}
HARD RULES:
1. Exactly ONE clear yes/no CTA — nothing more
2. Use REAL numbers from the facts above — no vague claims
3. Max 3 sentences total
4. Do NOT start with "Hi" or generic greetings
5. End with the CTA as a question
{avoid_block}

Respond ONLY as valid JSON with this exact structure:
{{
  "message": "the full WhatsApp message",
  "cta": "the CTA text only (short)",
  "rationale": "1–2 sentences explaining why this signal+offer combination"
}}
"""


async def call_llm(prompt: str) -> Dict[str, Any]:
    """Call Claude API and parse JSON response."""
    if not ANTHROPIC_API_KEY:
        raise ValueError("ANTHROPIC_API_KEY not set")

    payload = {
        "model": MODEL,
        "max_tokens": 512,
        "temperature": 0,  # Deterministic
        "system": "You are a precise JSON-only responder. Output only valid JSON, no markdown, no preamble.",
        "messages": [{"role": "user", "content": prompt}]
    }

    async with httpx.AsyncClient(timeout=LLM_TIMEOUT) as client:
        resp = await client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json"
            },
            json=payload
        )
        resp.raise_for_status()
        data = resp.json()

    raw = data["content"][0]["text"].strip()

    # Strip markdown fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    return json.loads(raw)


async def compose_message(
    merchant: Dict[str, Any],
    trigger: Dict[str, Any],
    customer: Optional[Dict[str, Any]] = None,
    conversation_history: Optional[List[Dict[str, Any]]] = None
) -> Dict[str, Any]:
    """
    Main composition function.
    Returns dict matching TickResponse schema.
    """
    history = conversation_history or []

    # Stage 1: Deterministic decision
    decision = make_decision(merchant, trigger, customer, history)

    # Stage 2: Build grounded prompt
    prompt = build_composition_prompt(decision, customer)

    # Stage 3: LLM writes the message
    try:
        llm_result = await call_llm(prompt)
    except Exception as e:
        logger.error(f"LLM call failed: {e}", exc_info=True)
        # Fallback: construct a basic message from decision without LLM
        llm_result = _fallback_message(decision)

    return {
        "message": llm_result.get("message", ""),
        "cta": llm_result.get("cta", ""),
        "send_as": decision.send_as,
        "suppression_key": decision.suppression_key,
        "rationale": llm_result.get("rationale", decision.primary_signal),
        "category": decision.category,
        "trigger_type": decision.trigger_type,
        "confidence": 0.9 if not decision.is_repeat_message else 0.6
    }


def _fallback_message(decision: Decision) -> Dict[str, Any]:
    """
    Deterministic fallback when LLM is unavailable.
    Uses decision facts directly.
    """
    offer_text = ""
    if decision.best_offer:
        name = decision.best_offer.get("name") or decision.best_offer.get("title", "special offer")
        price = decision.best_offer.get("price") or decision.best_offer.get("discounted_price", "")
        offer_text = f" I can book them in with {name} at ₹{price}." if price else f" I have a {name} to offer them."

    cta = "Should I reach out to them now?"

    if decision.trigger_type == "spike":
        message = f"{decision.primary_signal}.{offer_text} {cta}"
    elif decision.trigger_type == "dip":
        message = f"{decision.primary_signal}.{offer_text} {cta}"
    elif decision.trigger_type == "festival":
        message = f"{decision.primary_signal}.{offer_text} {cta}"
    else:
        message = f"{decision.primary_signal}.{offer_text} {cta}"

    return {
        "message": message,
        "cta": cta,
        "rationale": f"Fallback: {decision.primary_signal}"
    }
