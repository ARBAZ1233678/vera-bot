"""
Responder — handles merchant replies to Vera's outbound messages.
Classifies intent, then generates appropriate follow-up.
"""

import os
import json
import logging
import httpx
from typing import Dict, Any, Optional, List

logger = logging.getLogger(__name__)

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
MODEL = "claude-sonnet-4-20250514"

# Intent keyword shortcuts (fast path before LLM)
YES_SIGNALS = {"yes", "haan", "ha", "ok", "okay", "sure", "do it", "go ahead", "send", "bhejo", "kar do", "👍", "✅"}
NO_SIGNALS = {"no", "nahi", "nope", "not now", "later", "abhi nahi", "ruk", "wait", "band karo", "stop", "👎"}
QUESTION_SIGNALS = {"?", "how", "kaise", "what", "kya", "kyun", "why", "when", "kitna", "how much"}


def fast_classify_intent(reply_text: str) -> Optional[str]:
    """
    Fast keyword-based intent classification.
    Returns intent string or None if uncertain (falls through to LLM).
    """
    text = reply_text.lower().strip()

    # Exact yes/no
    if text in YES_SIGNALS:
        return "yes"
    if text in NO_SIGNALS:
        return "no"

    # Contains question word
    if any(q in text for q in QUESTION_SIGNALS):
        return "question"

    # Too ambiguous — let LLM decide
    return None


async def handle_reply(
    merchant: Dict[str, Any],
    reply_text: str,
    prior_message: Optional[str] = None,
    conversation_history: Optional[List[Dict[str, Any]]] = None
) -> Dict[str, Any]:
    """
    Process merchant reply and return next action + optional follow-up message.
    """
    history = conversation_history or []
    identity = merchant.get("identity", {})
    merchant_name = identity.get("name") or identity.get("business_name", "Merchant")
    category = (identity.get("category") or identity.get("type") or "restaurant").lower()

    # Fast path
    fast_intent = fast_classify_intent(reply_text)

    if fast_intent == "yes":
        followup = await _generate_confirmation_followup(merchant, prior_message, category)
        return {
            "intent": "yes",
            "vera_followup": followup,
            "action": "proceed",
            "rationale": "Merchant confirmed — initiating campaign/action"
        }

    if fast_intent == "no":
        return {
            "intent": "no",
            "vera_followup": f"Got it! I'll check back with you when there's a better moment. 🙂",
            "action": "pause",
            "rationale": "Merchant declined — pausing outreach, will retry at next trigger"
        }

    # LLM path for complex replies
    try:
        result = await _llm_classify_and_respond(
            merchant=merchant,
            reply_text=reply_text,
            prior_message=prior_message,
            history=history,
            category=category
        )
        return result
    except Exception as e:
        logger.error(f"Reply LLM error: {e}")
        return {
            "intent": "question",
            "vera_followup": "I'll get you more details on that shortly. What's the best time to follow up?",
            "action": "clarify",
            "rationale": "LLM unavailable — generic clarification response"
        }


async def _generate_confirmation_followup(
    merchant: Dict[str, Any],
    prior_message: Optional[str],
    category: str
) -> str:
    """Generate a specific confirmation + next-step message."""
    offers = merchant.get("offers", [])
    active = [o for o in offers if str(o.get("status", "")).lower() in ("active", "live")]
    offer_ref = ""
    if active:
        o = active[0]
        name = o.get("name") or o.get("title", "offer")
        price = o.get("price") or o.get("discounted_price", "")
        offer_ref = f" for the {name}" + (f" at ₹{price}" if price else "")

    followup_map = {
        "dentist": f"Great! I'll send the campaign{offer_ref} to your target patients now. You'll see booking requests come in within the hour. ✅",
        "salon": f"Perfect! Sending the offer{offer_ref} to interested customers now. Expect slot requests soon! 💇",
        "restaurant": f"On it! Pushing your offer{offer_ref} to hungry customers nearby right now. 🍽️",
        "gym": f"Let's go! Sending the trial offer{offer_ref} to prospects in your area now. 💪",
        "pharmacy": f"Done! Your offer{offer_ref} is being sent to eligible customers nearby. 📦",
    }

    return followup_map.get(category, f"Done! Sending your offer{offer_ref} to customers right now. ✅")


async def _llm_classify_and_respond(
    merchant: Dict[str, Any],
    reply_text: str,
    prior_message: Optional[str],
    history: List[Dict[str, Any]],
    category: str
) -> Dict[str, Any]:
    """Use LLM to classify ambiguous reply and generate response."""
    identity = merchant.get("identity", {})
    merchant_name = identity.get("name") or "Merchant"

    history_str = ""
    if history:
        recent = history[-4:]
        history_str = "\n".join(
            f"{'Vera' if h.get('role') == 'vera' else 'Merchant'}: {h.get('message', '')}"
            for h in recent
        )

    prompt = f"""You are Vera, magicpin's AI assistant.
Merchant: {merchant_name} ({category})
Prior Vera message: {prior_message or 'N/A'}
Merchant reply: "{reply_text}"
Recent history:
{history_str or 'None'}

Classify the reply intent and write a follow-up if needed.

Intent options: yes | no | question | objection | ignore | handoff

Respond ONLY as JSON:
{{
  "intent": "yes|no|question|objection|ignore|handoff",
  "vera_followup": "Vera's next message (null if no follow-up needed)",
  "action": "proceed|pause|escalate|close|clarify",
  "rationale": "brief explanation"
}}"""

    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json"
            },
            json={
                "model": MODEL,
                "max_tokens": 256,
                "temperature": 0,
                "system": "Output only valid JSON. No markdown, no preamble.",
                "messages": [{"role": "user", "content": prompt}]
            }
        )
        resp.raise_for_status()
        data = resp.json()

    raw = data["content"][0]["text"].strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    return json.loads(raw.strip())
