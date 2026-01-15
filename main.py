#!/usr/bin/env python3
"""
Account Intelligence Monitor - Main Application

DAS Audience Development internal tool for monitoring client calls
and generating intelligence reports.

Usage:
    python main.py                    # Start all services
    python main.py --scheduler-only   # Start only the scheduler
    python main.py --webhook-only     # Start only webhook server
    python main.py --digest-now       # Generate digest immediately
    python main.py --process-calls    # Process recent calls immediately

For dashboard:
    streamlit run src/dashboard/app.py
"""

import argparse
import logging
import signal
import sys
import threading
from typing import Optional

from src.config import get_settings
from src.database import DatabaseRepository
from src.fireflies import FirefliesClient, FirefliesWebhookHandler, create_webhook_app
from src.analysis import CallAnalyzer
from src.slack_bot import SlackBot
from src.scheduler import CallProcessor, DigestGenerator, Scheduler

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
    ],
)

logger = logging.getLogger(__name__)


def validate_settings():
    """Validate required settings are present."""
    settings = get_settings()
    errors = []

    if not settings.fireflies_api_key:
        errors.append("FIREFLIES_API_KEY is required")

    if not settings.slack_bot_token:
        errors.append("SLACK_BOT_TOKEN is required")

    if not settings.slack_signing_secret:
        errors.append("SLACK_SIGNING_SECRET is required")

    if not settings.slack_channel_id:
        errors.append("SLACK_CHANNEL_ID is required")

    if not settings.anthropic_api_key:
        errors.append("ANTHROPIC_API_KEY is required")

    if errors:
        for error in errors:
            logger.error(f"Configuration error: {error}")
        return False

    return True


def create_components():
    """Create and wire up all application components."""
    settings = get_settings()

    # Database
    db_repo = DatabaseRepository(settings.database_url)
    logger.info(f"Database initialized: {settings.database_url}")

    # Fireflies client
    fireflies_client = FirefliesClient(settings.fireflies_api_key)

    # AI analyzer
    analyzer = CallAnalyzer(settings.anthropic_api_key)

    # Slack bot
    slack_bot = SlackBot(
        bot_token=settings.slack_bot_token,
        signing_secret=settings.slack_signing_secret,
        app_token=settings.slack_app_token,
        channel_id=settings.slack_channel_id,
    )

    # Call processor
    call_processor = CallProcessor(
        db_repo=db_repo,
        fireflies_client=fireflies_client,
        analyzer=analyzer,
        slack_bot=slack_bot,
        dashboard_url=settings.dashboard_base_url,
    )

    # Digest generator
    digest_generator = DigestGenerator(
        db_repo=db_repo,
        analyzer=analyzer,
        slack_bot=slack_bot,
    )

    # Scheduler
    scheduler = Scheduler(
        call_processor=call_processor,
        digest_generator=digest_generator,
    )

    return {
        "settings": settings,
        "db_repo": db_repo,
        "fireflies_client": fireflies_client,
        "analyzer": analyzer,
        "slack_bot": slack_bot,
        "call_processor": call_processor,
        "digest_generator": digest_generator,
        "scheduler": scheduler,
    }


def run_webhook_server(components: dict, port: int = 5000):
    """Run the Fireflies webhook server."""
    call_processor = components["call_processor"]
    settings = components["settings"]

    # Create webhook handler
    webhook_handler = FirefliesWebhookHandler(
        webhook_secret=settings.fireflies_webhook_secret,
        on_transcript_ready=call_processor.process_by_fireflies_id,
    )

    # Create Flask app
    app = create_webhook_app(webhook_handler)

    logger.info(f"Starting webhook server on port {port}")
    app.run(host="0.0.0.0", port=port, debug=False)


def run_scheduler(components: dict):
    """Run the scheduler for periodic tasks."""
    scheduler = components["scheduler"]

    # Handle shutdown gracefully
    def signal_handler(signum, frame):
        logger.info("Received shutdown signal")
        scheduler.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    scheduler.start()

    # Keep the main thread alive
    try:
        while True:
            signal.pause()
    except (KeyboardInterrupt, SystemExit):
        scheduler.stop()


def main():
    """Main application entry point."""
    parser = argparse.ArgumentParser(
        description="Account Intelligence Monitor for DAS Audience Development"
    )
    parser.add_argument(
        "--scheduler-only",
        action="store_true",
        help="Run only the scheduler (no webhook server)",
    )
    parser.add_argument(
        "--webhook-only",
        action="store_true",
        help="Run only the webhook server (no scheduler)",
    )
    parser.add_argument(
        "--webhook-port",
        type=int,
        default=5000,
        help="Port for webhook server (default: 5000)",
    )
    parser.add_argument(
        "--digest-now",
        action="store_true",
        help="Generate and post daily digest immediately",
    )
    parser.add_argument(
        "--process-calls",
        type=int,
        nargs="?",
        const=60,
        help="Process calls from the last N minutes (default: 60)",
    )
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Only validate configuration and exit",
    )

    args = parser.parse_args()

    # Validate settings
    if not validate_settings():
        logger.error("Configuration validation failed. Check your .env file.")
        sys.exit(1)

    if args.validate_only:
        logger.info("Configuration is valid!")
        sys.exit(0)

    # Create components
    logger.info("Initializing Account Intelligence Monitor...")
    components = create_components()

    # Handle one-off commands
    if args.digest_now:
        logger.info("Generating daily digest...")
        components["digest_generator"].generate_and_post_digest()
        logger.info("Done!")
        return

    if args.process_calls:
        logger.info(f"Processing calls from the last {args.process_calls} minutes...")
        count = components["call_processor"].process_new_calls(
            minutes_back=args.process_calls
        )
        logger.info(f"Processed {count} calls. Done!")
        return

    # Run services
    if args.webhook_only:
        run_webhook_server(components, port=args.webhook_port)
    elif args.scheduler_only:
        run_scheduler(components)
    else:
        # Run both webhook server and scheduler
        logger.info("Starting all services...")

        # Start webhook server in a thread
        webhook_thread = threading.Thread(
            target=run_webhook_server,
            args=(components, args.webhook_port),
            daemon=True,
        )
        webhook_thread.start()

        # Run scheduler in main thread
        run_scheduler(components)


if __name__ == "__main__":
    main()
