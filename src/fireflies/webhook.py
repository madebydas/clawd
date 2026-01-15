"""Fireflies.ai webhook handler for real-time transcript notifications."""

import hmac
import hashlib
import logging
from datetime import datetime
from typing import Optional, Dict, Any, Callable

from flask import Flask, request, jsonify

logger = logging.getLogger(__name__)


class FirefliesWebhookHandler:
    """
    Handler for Fireflies.ai webhooks.

    Fireflies sends webhooks when:
    - A transcript is completed
    - A transcript is ready for processing

    Webhook payload example:
    {
        "meetingId": "abc123",
        "eventType": "Transcription completed",
        "clientReferenceId": "optional-reference"
    }
    """

    def __init__(
        self,
        webhook_secret: Optional[str] = None,
        on_transcript_ready: Optional[Callable[[str], None]] = None,
    ):
        """
        Initialize webhook handler.

        Args:
            webhook_secret: Secret for validating webhook signatures
            on_transcript_ready: Callback when a transcript is ready
        """
        self.webhook_secret = webhook_secret
        self.on_transcript_ready = on_transcript_ready

    def verify_signature(self, payload: bytes, signature: str) -> bool:
        """
        Verify webhook signature.

        Args:
            payload: Raw request body
            signature: Signature from X-Fireflies-Signature header

        Returns:
            True if signature is valid
        """
        if not self.webhook_secret:
            logger.warning("No webhook secret configured, skipping verification")
            return True

        expected = hmac.new(
            self.webhook_secret.encode(),
            payload,
            hashlib.sha256,
        ).hexdigest()

        return hmac.compare_digest(expected, signature)

    def handle_webhook(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process incoming webhook payload.

        Args:
            payload: Parsed JSON payload

        Returns:
            Response dict
        """
        event_type = payload.get("eventType", "")
        meeting_id = payload.get("meetingId")

        logger.info(f"Received Fireflies webhook: {event_type} for meeting {meeting_id}")

        if event_type == "Transcription completed" and meeting_id:
            if self.on_transcript_ready:
                try:
                    self.on_transcript_ready(meeting_id)
                except Exception as e:
                    logger.error(f"Error processing transcript {meeting_id}: {e}")
                    return {"status": "error", "message": str(e)}

            return {"status": "success", "message": f"Processing transcript {meeting_id}"}

        return {"status": "ignored", "message": f"Unhandled event type: {event_type}"}


def create_webhook_app(
    handler: FirefliesWebhookHandler,
    endpoint: str = "/webhook/fireflies",
) -> Flask:
    """
    Create a Flask app for handling Fireflies webhooks.

    Args:
        handler: Webhook handler instance
        endpoint: URL endpoint for webhooks

    Returns:
        Flask application
    """
    app = Flask(__name__)

    @app.route(endpoint, methods=["POST"])
    def handle_fireflies_webhook():
        """Handle incoming Fireflies webhook."""
        # Get signature header
        signature = request.headers.get("X-Fireflies-Signature", "")

        # Verify signature
        if not handler.verify_signature(request.data, signature):
            logger.warning("Invalid webhook signature")
            return jsonify({"error": "Invalid signature"}), 401

        # Parse payload
        try:
            payload = request.get_json()
        except Exception as e:
            logger.error(f"Failed to parse webhook payload: {e}")
            return jsonify({"error": "Invalid payload"}), 400

        # Handle the webhook
        result = handler.handle_webhook(payload)
        status_code = 200 if result.get("status") != "error" else 500

        return jsonify(result), status_code

    @app.route("/health", methods=["GET"])
    def health_check():
        """Health check endpoint."""
        return jsonify({
            "status": "healthy",
            "service": "account-intelligence-monitor",
            "timestamp": datetime.utcnow().isoformat(),
        })

    return app
