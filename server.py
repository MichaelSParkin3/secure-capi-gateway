import os
from flask import Flask, request, jsonify
import stripe
from dotenv import load_dotenv
from threading import Thread

# --- CUSTOM MODULES ---
from normalizer import DataNormalizer
from transmitter import CapiTransmitter
from guardian import GuardianLogger

load_dotenv()

app = Flask(__name__)

# 1. Configuration
stripe.api_key = os.getenv('STRIPE_SECRET_KEY')
endpoint_secret = os.getenv('STRIPE_WEBHOOK_SECRET')

# Initialize Services
try:
    capi = CapiTransmitter(
        access_token=os.getenv('META_ACCESS_TOKEN'),
        pixel_id=os.getenv('META_PIXEL_ID')
    )
except Exception as e:
    print(f"⚠️ CAPI Setup Warning: {e}")
    capi = None

guardian = GuardianLogger(webhook_url=os.getenv('N8N_WEBHOOK_URL'))

def process_capi_event(raw_user_data, amount_dollars, stripe_id):
    """
    Background worker to handle the heavy lifting of CAPI + Logging
    so we don't block the Stripe response.
    """
    print(f"🧵 Background Task Started for {stripe_id}")
    
    # A. Normalization (The "Clean Room")
    hashed_payload = DataNormalizer.process_user_data(raw_user_data)
    print(f"🔐 Hashed for Meta: {hashed_payload}")

    # B. Deduplication ID
    # Critical: Matches the Browser Pixel's event_id to prevent double counting
    event_id = f"purchase_{stripe_id}"

    # C. Transmission (Sending to Meta)
    meta_response = {}
    if capi:
        print("🚀 Sending to Meta CAPI...")
        meta_response = capi.send_event(
            event_name='Purchase',
            user_data_hash=hashed_payload,
            custom_data={'amount': amount_dollars},
            event_id=event_id
        )
    else:
        meta_response = {"status": "skipped", "message": "CapiTransmitter not initialized"}

    # D. Guardian Logging (The "Paper Trail")
    guardian.log_event(
        event_type="Purchase",
        status=meta_response.get('status', 'unknown'),
        details={
            "stripe_id": stripe_id,
            "event_id": event_id,
            "amount": amount_dollars,
            "meta_response": meta_response,
            "hashed_email_snippet": hashed_payload.get('em', '')[:10] + "..." 
        }
    )
    print(f"✅ Background Task Completed for {stripe_id}")


@app.route('/webhook', methods=['POST'])
def webhook():
    payload = request.get_data()
    sig_header = request.headers.get('Stripe-Signature')
    event = None

    # 2. Security Verification
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, endpoint_secret
        )
    except (ValueError, stripe.error.SignatureVerificationError):
        return jsonify({'error': 'Invalid payload/signature'}), 400

    # 3. Event Processing
    if event['type'] == 'payment_intent.succeeded':
        pi = event['data']['object']

        # Extraction
        charge_data = pi.get('charges', {}).get('data', [{}])[0]
        billing = charge_data.get('billing_details', {})

        raw_user_data = {
            'email': billing.get('email') or pi.get('receipt_email'),
            'phone': billing.get('phone'),
            'city': billing.get('address', {}).get('city'),
            'state': billing.get('address', {}).get('state'),
        }

        # Calculate Value
        amount_cents = charge_data.get('amount', 0)
        amount_dollars = amount_cents / 100.0
        stripe_id = pi.get('id')

        # Async Execution: Start thread and return immediately
        thread = Thread(target=process_capi_event, args=(raw_user_data, amount_dollars, stripe_id))
        thread.start()

    return jsonify({'status': 'processing'}), 200

if __name__ == '__main__':
    app.run(port=4242)
