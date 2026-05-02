"""
Decision Engine — deterministic signal selection.
This runs BEFORE the LLM. It decides WHAT to say; the LLM only writes HOW.

The core principle: ground every decision in received context, not templates.
"""

from typing import Dict, Any, Optional, List, Tuple
from .category_intelligence import get_category_profile, get_trigger_profile


class Decision:
    """Structured decision output from the signal selector."""

    def __init__(
        self,
        primary_signal: str,
        merchant_name: str,
        category: str,
        trigger_type: str,
        key_stat: Optional[str],
        best_offer: Optional[Dict[str, Any]],
        urgency_level: str,
        suppression_key: str,
        send_as: str,
        supporting_facts: List[str],
        avoid_topics: List[str],
        is_repeat_message: bool = False
    ):
        self.primary_signal = primary_signal
        self.merchant_name = merchant_name
        self.category = category
        self.trigger_type = trigger_type
        self.key_stat = key_stat
        self.best_offer = best_offer
        self.urgency_level = urgency_level
        self.suppression_key = suppression_key
        self.send_as = send_as
        self.supporting_facts = supporting_facts
        self.avoid_topics = avoid_topics
        self.is_repeat_message = is_repeat_message


def select_best_offer(offers: List[Dict[str, Any]], trigger_type: str, category: str) -> Optional[Dict[str, Any]]:
    """
    Pick the most relevant offer given trigger + category.
    Scoring: active > highest discount % > lowest price point.
    """
    if not offers:
        return None

    def score_offer(offer: Dict[str, Any]) -> float:
        score = 0.0

        # Active offers win
        status = str(offer.get("status", "")).lower()
        if status in ("active", "live", "running"):
            score += 10.0
        elif status in ("paused", "draft"):
            score -= 5.0

        # Discount % is a strong engagement signal
        discount = offer.get("discount_pct") or offer.get("discount_percent") or offer.get("discount", 0)
        try:
            score += float(discount) * 0.2
        except (TypeError, ValueError):
            pass

        # Trigger-specific bonus
        offer_name = str(offer.get("name", "") + offer.get("title", "")).lower()
        if trigger_type == "festival" and any(w in offer_name for w in ["festival", "special", "occasion", "seasonal"]):
            score += 5.0
        if trigger_type in ("spike", "research") and any(w in offer_name for w in ["check", "consult", "trial", "intro"]):
            score += 3.0
        if trigger_type == "recall" and any(w in offer_name for w in ["welcome back", "miss", "return", "loyalty"]):
            score += 5.0

        return score

    return max(offers, key=score_offer)


def extract_key_performance_stat(performance: Dict[str, Any], trigger_type: str) -> Optional[str]:
    """
    Pull the single most impactful stat to anchor the message.
    Returns a human-readable string like '47 searches in your area today'.
    """
    if not performance:
        return None

    # Trigger-matched stats first
    if trigger_type == "spike":
        searches = performance.get("local_searches") or performance.get("search_volume") or performance.get("searches_today")
        if searches:
            return f"{searches} people in your area are actively searching right now"
        orders = performance.get("orders_today") or performance.get("order_spike")
        if orders:
            return f"{orders} orders placed today — above your daily average"

    if trigger_type == "dip":
        dip_pct = performance.get("footfall_dip_pct") or performance.get("revenue_dip_pct") or performance.get("order_dip")
        if dip_pct:
            return f"footfall is down {dip_pct}% vs last week"
        last_week = performance.get("last_week_orders") or performance.get("weekly_baseline")
        this_week = performance.get("this_week_orders")
        if last_week and this_week:
            return f"orders dropped from {last_week} to {this_week} this week"

    if trigger_type == "recall":
        days_inactive = performance.get("days_since_last_order") or performance.get("days_inactive") or performance.get("lapsed_days")
        if days_inactive:
            return f"{days_inactive} days since last customer visit"
        lapsed_customers = performance.get("lapsed_customers") or performance.get("inactive_customers")
        if lapsed_customers:
            return f"{lapsed_customers} customers haven't visited in 30+ days"

    if trigger_type == "research":
        searches = performance.get("local_searches") or performance.get("search_volume")
        if searches:
            return f"{searches} people nearby are actively researching your category"

    # Generic fallback — use whatever is available
    for key in ["rating", "avg_rating"]:
        val = performance.get(key)
        if val:
            return f"current rating: {val}★"

    for key in ["total_orders", "orders_this_month", "monthly_orders"]:
        val = performance.get(key)
        if val:
            return f"{val} orders this month"

    return None


def extract_supporting_facts(merchant: Dict[str, Any]) -> List[str]:
    """
    Build a list of real, specific facts from merchant context
    that can anchor specificity in the message.
    """
    facts = []
    identity = merchant.get("identity", {})
    performance = merchant.get("performance", {})
    offers = merchant.get("offers", [])

    # Identity facts
    if identity.get("years_in_business") or identity.get("established_year"):
        yrs = identity.get("years_in_business") or (2026 - int(identity.get("established_year", 2020)))
        facts.append(f"{yrs} years in business")

    if identity.get("locality") or identity.get("area"):
        loc = identity.get("locality") or identity.get("area")
        facts.append(f"located in {loc}")

    # Performance facts
    for key, label in [
        ("rating", "rating"), ("avg_rating", "rating"),
        ("total_customers", "customers served"), ("total_orders", "orders served"),
        ("repeat_rate", "repeat customer rate"), ("avg_order_value", "avg order value")
    ]:
        val = performance.get(key)
        if val:
            facts.append(f"{label}: {val}")

    # Offer facts
    active_offers = [o for o in offers if str(o.get("status", "")).lower() in ("active", "live", "running")]
    if active_offers:
        o = active_offers[0]
        name = o.get("name") or o.get("title", "offer")
        price = o.get("price") or o.get("discounted_price")
        original = o.get("original_price") or o.get("mrp")
        if price and original:
            facts.append(f"live offer: {name} at ₹{price} (was ₹{original})")
        elif price:
            facts.append(f"live offer: {name} at ₹{price}")

    return facts[:6]  # cap at 6 facts to keep prompt focused


def build_suppression_key(merchant: Dict[str, Any], trigger: Dict[str, Any]) -> str:
    """
    Create a deterministic dedup key.
    Format: {merchant_id}:{trigger_type}:{trigger_id_or_date}
    """
    identity = merchant.get("identity", {})
    mid = identity.get("id") or identity.get("merchant_id") or identity.get("name", "unknown")
    mid = str(mid).lower().replace(" ", "_")[:20]

    trigger_type = str(trigger.get("type", "generic")).lower()
    trigger_ref = str(trigger.get("id") or trigger.get("trigger_id") or trigger.get("date", "")).lower()[:10]

    return f"{mid}:{trigger_type}:{trigger_ref}" if trigger_ref else f"{mid}:{trigger_type}"


def determine_send_as(merchant: Dict[str, Any], category: str) -> str:
    """Decide which identity sends the message."""
    identity = merchant.get("identity", {})
    name = identity.get("name") or identity.get("business_name")

    if category == "dentist":
        # Dentists prefer personal brand (Dr. X's clinic)
        doctor_name = identity.get("doctor_name") or identity.get("owner_name")
        if doctor_name:
            return f"Dr. {doctor_name.split()[-1]}'s Clinic via Vera"
    if name:
        return f"{name} via Vera"
    return "vera"


def make_decision(
    merchant: Dict[str, Any],
    trigger: Dict[str, Any],
    customer: Optional[Dict[str, Any]],
    conversation_history: List[Dict[str, Any]]
) -> Decision:
    """
    Core decision function.
    Reads context, selects strongest signal, returns structured Decision.
    """
    identity = merchant.get("identity", {})
    performance = merchant.get("performance", {})
    offers = merchant.get("offers", [])

    # Detect category
    category = (
        identity.get("category") or
        identity.get("type") or
        identity.get("business_type") or
        trigger.get("category") or
        "restaurant"
    ).lower()

    # Detect trigger type
    trigger_type = (
        trigger.get("type") or
        trigger.get("trigger_type") or
        "recall"
    ).lower()

    merchant_name = (
        identity.get("name") or
        identity.get("business_name") or
        "your business"
    )

    # Check conversation history to avoid repeating
    recent_suppression_keys = [
        h.get("suppression_key", "") for h in conversation_history[-5:]
        if h.get("role") == "vera"
    ]

    suppression_key = build_suppression_key(merchant, trigger)
    is_repeat = suppression_key in recent_suppression_keys

    # Select best offer and key stat
    best_offer = select_best_offer(offers, trigger_type, category)
    key_stat = extract_key_performance_stat(performance, trigger_type)

    # Override with trigger's own stat if richer
    trigger_stat = trigger.get("stat") or trigger.get("value") or trigger.get("search_volume")
    if trigger_stat and trigger_type in ("spike", "research"):
        key_stat = f"{trigger_stat} {trigger.get('stat_label', 'local searches')} right now"

    supporting_facts = extract_supporting_facts(merchant)

    # Build primary signal — the single most compelling thing to say
    category_profile = get_category_profile(category)
    trigger_profile = get_trigger_profile(trigger_type)

    primary_signal = _build_primary_signal(
        trigger_type, trigger, key_stat, best_offer, merchant_name, category, customer
    )

    avoid_topics = list(category_profile.get("avoid", []))
    if is_repeat:
        avoid_topics.append("repeating previous message topic")

    send_as = determine_send_as(merchant, category)
    urgency_level = trigger_profile.get("urgency", "medium")

    return Decision(
        primary_signal=primary_signal,
        merchant_name=merchant_name,
        category=category,
        trigger_type=trigger_type,
        key_stat=key_stat,
        best_offer=best_offer,
        urgency_level=urgency_level,
        suppression_key=suppression_key,
        send_as=send_as,
        supporting_facts=supporting_facts,
        avoid_topics=avoid_topics,
        is_repeat_message=is_repeat
    )


def _build_primary_signal(
    trigger_type: str,
    trigger: Dict[str, Any],
    key_stat: Optional[str],
    best_offer: Optional[Dict[str, Any]],
    merchant_name: str,
    category: str,
    customer: Optional[Dict[str, Any]]
) -> str:
    """Compose a concise primary signal sentence."""

    offer_str = ""
    if best_offer:
        name = best_offer.get("name") or best_offer.get("title", "offer")
        price = best_offer.get("price") or best_offer.get("discounted_price")
        offer_str = f" — {name} at ₹{price}" if price else f" — {name}"

    if trigger_type == "spike" and key_stat:
        return f"{key_stat}{offer_str}"

    if trigger_type == "dip":
        dip_msg = key_stat or "footfall is below baseline"
        return f"{dip_msg} — a targeted offer could recover it{offer_str}"

    if trigger_type == "recall":
        if customer:
            cname = customer.get("name") or customer.get("customer_name", "a valued customer")
            days = customer.get("days_since_visit") or customer.get("days_inactive", "")
            days_str = f" hasn't visited in {days} days" if days else " hasn't visited recently"
            return f"{cname}{days_str}{offer_str}"
        lapsed = trigger.get("lapsed_count") or trigger.get("inactive_customers", "")
        lapsed_str = f"{lapsed} customers " if lapsed else "customers "
        return f"{lapsed_str}haven't visited recently{offer_str}"

    if trigger_type == "research" and key_stat:
        return f"{key_stat}{offer_str}"

    if trigger_type == "festival":
        festival = trigger.get("festival_name") or trigger.get("occasion") or "upcoming festival"
        return f"{festival} is the moment — customers are actively looking{offer_str}"

    return f"new opportunity for {merchant_name}{offer_str}"
