"""
Category Intelligence — tone profiles, offer patterns, and category-specific
decision rules for each of the 5 verticals.
"""

from typing import Dict, Any, Optional


CATEGORY_PROFILES: Dict[str, Dict[str, Any]] = {
    "dentist": {
        "tone": "clinical, reassuring, professional",
        "voice": "Dr. {name}'s clinic — authoritative but warm",
        "offer_patterns": ["discounted check-up", "teeth cleaning package", "X-ray + consultation"],
        "seasonal_moments": ["new year resolution (Jan)", "wedding season (Oct-Nov)", "summer holidays (May-Jun)"],
        "urgency_drivers": ["local search volume", "appointment slots", "festive offers"],
        "avoid": ["overly casual language", "pushy sales tone", "vague claims"],
        "cta_style": "yes/no appointment booking",
        "message_format": "clinical stat → specific offer with price → single booking CTA",
        "typical_offer_range": "₹199–₹999",
        "trust_signals": ["years of experience", "patient count", "rating"],
    },
    "salon": {
        "tone": "visual, aspirational, trend-aware",
        "voice": "style-forward, friendly, outcome-focused",
        "offer_patterns": ["haircut + blowdry combo", "bridal package", "color treatment", "keratin package"],
        "seasonal_moments": ["wedding season", "festivals (Diwali/Navratri)", "summer hair care"],
        "urgency_drivers": ["trending style demand", "weekend slots", "seasonal packages"],
        "avoid": ["clinical language", "overly technical jargon"],
        "cta_style": "book slot / see package",
        "message_format": "trend hook → specific package with price → slot availability CTA",
        "typical_offer_range": "₹299–₹2999",
        "trust_signals": ["stylist expertise", "before/after results", "client count"],
    },
    "restaurant": {
        "tone": "appetizing, urgent, local pride",
        "voice": "warm, fast, food-first",
        "offer_patterns": ["combo meal", "happy hour", "free delivery", "new dish launch", "loyalty discount"],
        "seasonal_moments": ["lunch rush (12-2pm)", "dinner peak (7-9pm)", "festivals", "weekends"],
        "urgency_drivers": ["time-limited offer", "footfall dip", "competitor activity", "new dish"],
        "avoid": ["slow/formal tone", "ambiguous offers"],
        "cta_style": "order now / table booking",
        "message_format": "hunger hook → specific dish/combo with price → time-limited CTA",
        "typical_offer_range": "₹49–₹499",
        "trust_signals": ["orders served", "rating", "delivery time"],
    },
    "gym": {
        "tone": "motivational, data-driven, transformation-focused",
        "voice": "coach-like, direct, results-oriented",
        "offer_patterns": ["free trial", "monthly membership", "personal training session", "batch enrollment"],
        "seasonal_moments": ["new year (Jan)", "summer body (Apr-May)", "post-festive (Nov)", "marathon season"],
        "urgency_drivers": ["new batch start", "limited slots", "trial expiry", "seasonal resolution"],
        "avoid": ["guilt-tripping", "unrealistic promises"],
        "cta_style": "claim trial / join batch",
        "message_format": "transformation hook → specific offer with price/slots → urgency CTA",
        "typical_offer_range": "₹499–₹4999",
        "trust_signals": ["member count", "trainer certifications", "transformation stories"],
    },
    "pharmacy": {
        "tone": "utility-first, trustworthy, efficient",
        "voice": "helpful, factual, no-frills",
        "offer_patterns": ["prescription discount", "health package", "home delivery", "generic substitution"],
        "seasonal_moments": ["monsoon (Jun-Sep)", "winter health (Nov-Feb)", "diabetes awareness (Nov)", "heart health (Sep)"],
        "urgency_drivers": ["seasonal illness spike", "refill reminder", "new health camp"],
        "avoid": ["fear-mongering", "unverified health claims", "pushy tone"],
        "cta_style": "order now / call for delivery",
        "message_format": "health context → specific product/service with saving → simple action CTA",
        "typical_offer_range": "₹0–₹499",
        "trust_signals": ["years in business", "licensed pharmacist", "home delivery speed"],
    }
}


def get_category_profile(category: str) -> Dict[str, Any]:
    """Returns category profile, defaulting to restaurant if unknown."""
    key = category.lower().strip()
    # Normalize common variants
    if key in ("dental", "dentistry", "dental_clinic"):
        key = "dentist"
    elif key in ("saloon", "beauty_salon", "beauty parlour", "parlour"):
        key = "salon"
    elif key in ("eatery", "cafe", "dhaba", "food"):
        key = "restaurant"
    elif key in ("fitness", "fitness_center", "health_club"):
        key = "gym"
    elif key in ("medical_store", "chemist", "drug_store", "medical"):
        key = "pharmacy"
    return CATEGORY_PROFILES.get(key, CATEGORY_PROFILES["restaurant"])


def build_category_prompt_block(category: str) -> str:
    profile = get_category_profile(category)
    return f"""CATEGORY PROFILE ({category.upper()}):
- Tone: {profile['tone']}
- Voice: {profile['voice']}
- Message format: {profile['message_format']}
- CTA style: {profile['cta_style']}
- Avoid: {', '.join(profile['avoid'])}
- Trust signals to use if available: {', '.join(profile['trust_signals'])}
"""


TRIGGER_PROFILES: Dict[str, Dict[str, Any]] = {
    "spike": {
        "urgency": "high",
        "frame": "demand is here right now — capitalize immediately",
        "signal": "local search volume or order spike",
        "time_sensitivity": "hours, not days"
    },
    "dip": {
        "urgency": "medium",
        "frame": "footfall/orders are down — re-engage with an offer",
        "signal": "performance below baseline",
        "time_sensitivity": "within the day"
    },
    "recall": {
        "urgency": "medium",
        "frame": "customer hasn't visited in a while — warm re-engagement",
        "signal": "lapsed customer or dormant period",
        "time_sensitivity": "this week"
    },
    "research": {
        "urgency": "low-medium",
        "frame": "customer is actively comparing options — be the best answer",
        "signal": "search intent detected",
        "time_sensitivity": "today"
    },
    "festival": {
        "urgency": "high",
        "frame": "cultural moment — relevant offer tied to occasion",
        "signal": "upcoming or active festival",
        "time_sensitivity": "before festival ends"
    }
}


def get_trigger_profile(trigger_type: str) -> Dict[str, Any]:
    key = trigger_type.lower().strip()
    return TRIGGER_PROFILES.get(key, TRIGGER_PROFILES["recall"])
