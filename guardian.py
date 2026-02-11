import requests
from datetime import datetime

class GuardianLogger:
    def __init__(self, webhook_url):
        self.webhook_url = webhook_url

    def log_event(self, event_type, status, details=None):
        """
        Sends a log to n8n for auditing.
        """
        # If no URL is provided, just print to console and exit
        if not self.webhook_url:
            print(f"⚠️ Guardian Warning: No n8n URL. Event '{event_type}' was status '{status}'")
            return

        payload = {
            "timestamp": datetime.now().isoformat(),
            "event_type": event_type,
            "status": status,
            "details": details or {}
        }

        try:
            # We use a 5-second timeout so the server doesn't hang if n8n is down
            response = requests.post(self.webhook_url, json=payload, timeout=5)

            # DEBUGGING: Print the exact response from n8n
            if response.status_code == 200:
                print(f"🛡️ Guardian Log Sent: {status}")
            else:
                print(f"⚠️ Guardian REJECTED by n8n (Status {response.status_code}): {response.text}")

        except Exception as e:
            print(f"⚠️ Guardian Connection Failed: {e}")
