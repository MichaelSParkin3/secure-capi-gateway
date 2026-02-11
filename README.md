# Secure CAPI Gateway 🛡️

A production-grade, asynchronous server-side tracking gateway connecting **Stripe Webhooks** directly to **Meta Conversions API (CAPI)**.

Designed to recover lost ad attribution (iOS 14+), ensure 100% data privacy (SHA-256), and prevent event duplication.

---

## 🚀 Why This Exists
Most tracking setups rely on browser pixels or "black box" plugins that often fail, leading to:
1.  **Lost Revenue Data:** Ad blockers and iOS updates block client-side tracking.
2.  **Duplicate Events:** Server and Browser events clash, inflating reported revenue.
3.  **Stripe Timeouts:** Slow API calls to Meta cause Stripe to retry webhooks, creating zombie orders.

**This Gateway solves all three:**
*   ✅ **Server-Side Truth:** Listens directly to Stripe (the source of truth).
*   ✅ **Deduplication:** Generates unique `event_id` keys to merge Browser + Server events seamlessly.
*   ✅ **Non-Blocking:** Uses background threading to reply `200 OK` to Stripe instantly, processing CAPI asynchronously.

---

## 🏗️ Architecture

```mermaid
graph LR
    A[Stripe Webhook] -->|Payment Succeeded| B(Python Flask Server)
    B -->|Verify Signature| C{Valid?}
    C -->|No| D[Reject 400]
    C -->|Yes| E[Async Thread Start]
    E -->|Immediate Response| F[Return 200 OK]
    
    subgraph "Background Worker"
    E --> G[Data Normalizer]
    G -->|Clean & Hash PII| H[SHA-256 Payload]
    H --> I[Meta Graph API]
    I -->|Log Result| J[Guardian Module]
    J -->|Webhook| K[n8n / Slack Alert]
    end
```

---

## 🛠️ Tech Stack
*   **Python 3.10+**: Flask, Requests, Threading.
*   **Meta Business SDK**: Direct Graph API integration.
*   **Stripe SDK**: Secure webhook signature verification.
*   **n8n**: Observability layer for audit logging (Google Sheets) and error alerting (Slack).

---

## 🔑 Key Features

### 1. Data Normalization & Hashing
Before data ever leaves the server, PII (Personally Identifiable Information) is scrubbed and hashed according to Meta's strict standards.
*   **Email/Phone:** Trimmed, lowercased, and SHA-256 hashed.
*   **City/State:** Standardized for maximum Match Quality Score.

### 2. Event Deduplication
We generate a deterministic `event_id` based on the Stripe Charge ID:
```python
event_id = f"purchase_{stripe_charge_id}"
```
This ensures that if the Browser Pixel sends an event for the same purchase, Meta recognizes them as one single event, prioritizing the higher-quality server data.

### 3. "Guardian" Observability
The system is not a black box. Every event (Success or Error) is dispatched to an n8n webhook which:
*   Logs the event to **Google Sheets** for audit.
*   Alerts **Slack** immediately if Meta returns an error (e.g., Rate Limit).

---

## ⚙️ Setup & Installation

### 1. Environment Variables
Create a `.env` file in the root directory:
```bash
# Meta / Facebook
META_ACCESS_TOKEN=your_token_here
META_PIXEL_ID=your_pixel_id_here

# Stripe
STRIPE_SECRET_KEY=sk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...

# Observability
N8N_WEBHOOK_URL=https://your-n8n-instance.com/webhook/...
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Run Server
```bash
python server.py
```
*Server runs on port `4242` by default.*

---

## 🧪 Testing
Use the Stripe CLI to trigger a mock payment:
```bash
stripe trigger payment_intent.succeeded
```
You should see:
1.  `200 OK` returned instantly.
2.  Logs showing "Background Task Started".
3.  Hashed payload preview (safe for logs).
4.  "Guardian Log Sent" confirming the audit trail.

---

## 📄 License
MIT
