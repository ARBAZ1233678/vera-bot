# Vera Bot — magicpin AI Challenge Submission

A production-ready, stateful message engine for Vera — magicpin's AI assistant for merchant growth.

---

## Architecture

### Core Principle: Decision First, Language Second

The single most important design choice: **the LLM never sees raw JSON**. It only sees a grounded, structured prompt built by a deterministic decision engine. This means:

- Outputs are **grounded** in actual received context, not hallucinated
- Every message contains **real numbers** (₹299, 47 searches, 3.8★ rating)
- The system handles **fresh, unseen scenarios** as well as it handles the 30 canonical pairs
- Results are **reproducible** for the same input

### Two-Stage Pipeline

```
/v1/tick
  │
  ├── Stage 1: Decision Engine (pure Python, no LLM)
  │   ├── detect category + trigger type
  │   ├── select best live offer (scored by relevance)
  │   ├── extract strongest performance signal
  │   ├── build suppression key
  │   └── → structured Decision object
  │
  └── Stage 2: LLM Generation (Claude Sonnet)
      ├── receives tight, grounded prompt (not raw JSON)
      ├── temperature=0 for determinism
      └── → message + cta + rationale
```

### Project Structure

```
vera-bot/
├── app/
│   ├── main.py                 # FastAPI routes
│   ├── models.py               # Pydantic request/response models
│   ├── store.py                # Thread-safe versioned context store
│   ├── decision_engine.py      # Signal selection (pure logic)
│   ├── category_intelligence.py # Tone/voice profiles per vertical
│   ├── composer.py             # Orchestrates decision → LLM → output
│   └── responder.py            # Reply intent classification + follow-up
├── run.py                      # Entry point
├── requirements.txt
├── Dockerfile
├── railway.toml                # Railway.app deployment
└── render.yaml                 # Render.com deployment
```

---

## API Endpoints

### `GET /v1/healthz`
```json
{ "status": "ok", "version": "1.0.0", "timestamp": "..." }
```

### `GET /v1/metadata`
Returns bot capabilities, supported categories and triggers.

### `POST /v1/context`
Idempotent context ingestion. Same scope+id+version → no-op. Higher version replaces atomically.

```json
{
  "scope": "merchant",
  "context_id": "m_001_drmeera",
  "version": 3,
  "payload": { "identity": {...}, "performance": {...}, "offers": [...] },
  "delivered_at": "2026-04-29T10:00:00Z"
}
```

### `POST /v1/tick`
Core composition endpoint. Accepts stored IDs or inline payloads.

```json
{
  "merchant_id": "m_001_drmeera",
  "trigger_id": "t_spike_001",
  "customer_id": "c_001"
}
```

**Response:**
```json
{
  "message": "190 people nearby are searching for dental check-ups right now. I can send them your ₹299 check-up offer — should I reach out to them now?",
  "cta": "Should I send them your offer now?",
  "send_as": "Dr. Meera's Clinic via Vera",
  "suppression_key": "drmeera_clinic:spike:2026-04-29",
  "rationale": "Spike trigger with 190 local searches — live ₹299 offer directly matches search intent",
  "category": "dentist",
  "trigger_type": "spike",
  "confidence": 0.9
}
```

### `POST /v1/reply`
Handle merchant reply. Classifies intent and returns follow-up.

```json
{
  "merchant_id": "m_001_drmeera",
  "reply_text": "yes, go ahead",
  "prior_message": "190 people are searching..."
}
```

---

## Decision Engine Logic

### Signal Selection Priority

| Trigger | Primary Signal | Secondary Signal |
|---------|---------------|-----------------|
| `spike` | Local search volume / order spike | Live offer + price |
| `dip` | % drop vs baseline | Recovery offer |
| `recall` | Days since last visit | Loyalty offer |
| `research` | Search intent count | Best-fit offer |
| `festival` | Festival name + timing | Seasonal offer |

### Offer Scoring
Offers are scored by: `active status` (+10) → `discount %` (+0.2/%) → `trigger relevance` (+3–5)

### Suppression Keys
Format: `{merchant_id}:{trigger_type}:{date}` — prevents duplicate sends.

---

## Category Intelligence

Each vertical has a defined voice and message format:

| Category | Tone | Message Pattern |
|----------|------|----------------|
| Dentist | Clinical, reassuring | Stat → offer with price → booking CTA |
| Salon | Visual, aspirational | Trend hook → package → slot CTA |
| Restaurant | Urgent, appetizing | Hunger hook → dish/combo → time-limited CTA |
| Gym | Motivational, data-driven | Transformation hook → trial → urgency CTA |
| Pharmacy | Utility-first, trustworthy | Health context → saving → simple CTA |

---

## Scoring Rubric Alignment

| Dimension | How We Address It |
|-----------|------------------|
| Decision quality | Two-stage pipeline: logic decides, LLM writes |
| Specificity | Real numbers from context injected into every prompt |
| Category fit | Per-category tone profiles with avoid rules |
| Merchant fit | Offer scoring + performance signal extraction |
| Engagement compulsion | Single yes/no CTA enforced at prompt level |

---

## Deployment

### Option 1: Railway (Recommended — free tier, 1-click)

1. Push to GitHub
2. Connect repo to [railway.app](https://railway.app)
3. Set `ANTHROPIC_API_KEY` in Environment Variables
4. Deploy — Railway auto-reads `railway.toml`

### Option 2: Render

1. Push to GitHub
2. Connect repo to [render.com](https://render.com)
3. Set `ANTHROPIC_API_KEY` in Environment Variables
4. Deploy — Render reads `render.yaml`

### Option 3: Local

```bash
pip install -r requirements.txt
cp .env.example .env
# Set ANTHROPIC_API_KEY in .env
python run.py
# → http://localhost:8000
```

### Option 4: Docker

```bash
docker build -t vera-bot .
docker run -p 8000:8000 -e ANTHROPIC_API_KEY=sk-ant-... vera-bot
```

---

## Quick Test

```bash
# Health check
curl https://your-bot.example/v1/healthz

# Send context
curl -X POST https://your-bot.example/v1/context \
  -H "Content-Type: application/json" \
  -d '{
    "scope": "merchant",
    "context_id": "m_001",
    "version": 1,
    "payload": {
      "identity": {"name": "Dr. Meera Dental", "category": "dentist", "locality": "Koramangala"},
      "performance": {"local_searches": 190, "rating": 4.2},
      "offers": [{"name": "Check-up Package", "price": 299, "status": "active"}]
    },
    "delivered_at": "2026-04-29T10:00:00Z"
  }'

# Compose message
curl -X POST https://your-bot.example/v1/tick \
  -H "Content-Type: application/json" \
  -d '{
    "merchant_id": "m_001",
    "trigger": {"type": "spike", "search_volume": 190}
  }'
```

---

## Model Choice & Tradeoffs

- **Model:** Claude Sonnet 4 — best reasoning-to-speed ratio, strong instruction following
- **Temperature:** 0 — fully deterministic for same input
- **Fallback:** If LLM is unavailable, a rule-based fallback constructs a message from decision facts
- **Stateful store:** In-memory with threading lock — fast, no external dependency. For production scale, swap with Redis.

---

## What Makes This Different

The typical approach: dump merchant JSON into a prompt, ask LLM to "write a good message."

**This approach:** run structured signal selection first, then give the LLM a pre-decided brief. The LLM's job is copywriting, not strategy. Strategy is deterministic and testable.

This means the bot handles unseen scenarios well — because it doesn't pattern-match prompts, it extracts signals.
