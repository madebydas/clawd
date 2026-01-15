"""Slack bot for Account Intelligence Monitor using Bolt."""

import logging
from datetime import datetime
from typing import Optional, List, Dict, Any

from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

from .messages import MessageFormatter

logger = logging.getLogger(__name__)


class SlackBot:
    """
    Slack bot for sending call intelligence summaries.

    Uses Slack Bolt framework for interactions and
    WebClient for posting messages.
    """

    def __init__(
        self,
        bot_token: str,
        signing_secret: str,
        app_token: Optional[str] = None,
        channel_id: Optional[str] = None,
    ):
        """
        Initialize Slack bot.

        Args:
            bot_token: Slack bot OAuth token
            signing_secret: Slack signing secret
            app_token: Slack app token (for Socket Mode)
            channel_id: Default channel to post to
        """
        self.bot_token = bot_token
        self.app_token = app_token
        self.channel_id = channel_id
        self.formatter = MessageFormatter()

        # Initialize Bolt app
        self.app = App(
            token=bot_token,
            signing_secret=signing_secret,
        )

        # Initialize WebClient for direct API calls
        self.client = WebClient(token=bot_token)

        # Register event handlers
        self._register_handlers()

    def _register_handlers(self):
        """Register Slack event and action handlers."""

        @self.app.event("app_mention")
        def handle_mention(event, say):
            """Handle when bot is mentioned."""
            user = event.get("user")
            say(
                f"<@{user}> Hello! I'm the Account Intelligence Monitor. "
                "I automatically post call summaries and daily digests to this channel. "
                "Use the dashboard for detailed breakdowns."
            )

        @self.app.action("view_breakdown")
        def handle_view_breakdown(ack, body, logger):
            """Handle view breakdown button click."""
            ack()
            # Button opens URL directly, no action needed

        @self.app.command("/account-status")
        def handle_account_status(ack, command, say):
            """Handle /account-status slash command."""
            ack()
            account_name = command.get("text", "").strip()
            if not account_name:
                say("Please provide an account name: `/account-status [account name]`")
                return

            say(f"Looking up status for *{account_name}*... Check the dashboard for details.")

        @self.app.command("/digest")
        def handle_digest_request(ack, command, say):
            """Handle /digest slash command to request immediate digest."""
            ack()
            say("📊 Generating on-demand digest... This may take a moment.")

    def start_socket_mode(self):
        """Start the bot in Socket Mode (for development)."""
        if not self.app_token:
            raise ValueError("App token required for Socket Mode")

        handler = SocketModeHandler(self.app, self.app_token)
        logger.info("Starting Slack bot in Socket Mode...")
        handler.start()

    def post_call_summary(
        self,
        account_name: str,
        brand_category: str,
        participants: List[Dict[str, Any]],
        sentiment_score: float,
        executive_summary: str,
        growth_signals: List[Dict[str, Any]],
        churn_risks: List[Dict[str, Any]],
        action_items: List[Dict[str, Any]],
        call_date: datetime,
        dashboard_url: str,
        call_id: int,
        channel_id: Optional[str] = None,
    ) -> Optional[str]:
        """
        Post a call summary to Slack.

        Args:
            account_name: Name of the client account
            brand_category: CPG/Wellness/Luxury/Other
            participants: List of participant dicts
            sentiment_score: 1-10 sentiment score
            executive_summary: 3-4 sentence summary
            growth_signals: List of growth signals
            churn_risks: List of churn risks
            action_items: List of action items
            call_date: When the call occurred
            dashboard_url: Base URL for dashboard
            call_id: Database ID for the call
            channel_id: Channel to post to (overrides default)

        Returns:
            Message timestamp if successful, None otherwise
        """
        target_channel = channel_id or self.channel_id
        if not target_channel:
            logger.error("No channel ID specified for posting")
            return None

        blocks = self.formatter.format_call_summary(
            account_name=account_name,
            brand_category=brand_category,
            participants=participants,
            sentiment_score=sentiment_score,
            executive_summary=executive_summary,
            growth_signals=growth_signals,
            churn_risks=churn_risks,
            action_items=action_items,
            call_date=call_date,
            dashboard_url=dashboard_url,
            call_id=call_id,
        )

        try:
            response = self.client.chat_postMessage(
                channel=target_channel,
                blocks=blocks,
                text=f"Call Intelligence: {account_name}",  # Fallback text
            )
            logger.info(f"Posted call summary for {account_name} to {target_channel}")
            return response.get("ts")

        except SlackApiError as e:
            logger.error(f"Failed to post call summary: {e}")
            return None

    def post_daily_digest(
        self,
        digest_date: datetime,
        total_calls: int,
        critical_accounts: List[Dict[str, Any]],
        growth_opportunities: List[Dict[str, Any]],
        weekly_patterns: Dict[str, int],
        digest_content: str,
        channel_id: Optional[str] = None,
    ) -> Optional[str]:
        """
        Post the daily digest to Slack.

        Args:
            digest_date: Date of the digest
            total_calls: Total calls analyzed
            critical_accounts: List of accounts needing attention
            growth_opportunities: List of growth opportunities
            weekly_patterns: Pattern recognition data
            digest_content: AI-generated digest content
            channel_id: Channel to post to (overrides default)

        Returns:
            Message timestamp if successful, None otherwise
        """
        target_channel = channel_id or self.channel_id
        if not target_channel:
            logger.error("No channel ID specified for posting")
            return None

        # Build blocks
        blocks = self.formatter.format_daily_digest_header(
            digest_date=digest_date,
            total_calls=total_calls,
            critical_count=len(critical_accounts),
            growth_count=len(growth_opportunities),
        )

        # Add critical accounts section
        if critical_accounts:
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": "*🚨 Accounts Requiring Immediate Attention*",
                },
            })
            for account in critical_accounts[:5]:
                blocks.append(
                    self.formatter.format_critical_account_block(
                        account_name=account.get("account_name", "Unknown"),
                        risk_type=account.get("risk_type", "Unknown risk"),
                        severity=account.get("severity", "medium"),
                        recommended_action=account.get("recommended_action", "Review"),
                        call_id=account.get("call_id"),
                    )
                )
            blocks.append({"type": "divider"})

        # Add growth opportunities section
        if growth_opportunities:
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": "*📈 Growth Opportunities*",
                },
            })
            for opp in growth_opportunities[:5]:
                blocks.append(
                    self.formatter.format_growth_opportunity_block(
                        account_name=opp.get("account_name", "Unknown"),
                        signal_type=opp.get("signal_type", "Opportunity"),
                        opportunity=opp.get("opportunity", ""),
                        confidence=opp.get("confidence", 0.5),
                    )
                )
            blocks.append({"type": "divider"})

        # Add weekly patterns
        blocks.append(self.formatter.format_weekly_pattern_block(weekly_patterns))

        # Add AI-generated digest content
        if digest_content:
            blocks.append({"type": "divider"})
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*📝 AI Summary*\n{digest_content[:2900]}",  # Slack limit
                },
            })

        try:
            response = self.client.chat_postMessage(
                channel=target_channel,
                blocks=blocks,
                text=f"Daily Intelligence Digest - {digest_date.strftime('%Y-%m-%d')}",
            )
            logger.info(f"Posted daily digest to {target_channel}")
            return response.get("ts")

        except SlackApiError as e:
            logger.error(f"Failed to post daily digest: {e}")
            return None

    def post_alert(
        self,
        title: str,
        message: str,
        severity: str = "info",
        channel_id: Optional[str] = None,
    ) -> Optional[str]:
        """
        Post an alert message to Slack.

        Args:
            title: Alert title
            message: Alert message
            severity: info/warning/critical
            channel_id: Channel to post to

        Returns:
            Message timestamp if successful, None otherwise
        """
        target_channel = channel_id or self.channel_id
        if not target_channel:
            return None

        emoji = {
            "info": "ℹ️",
            "warning": "⚠️",
            "critical": "🚨",
        }.get(severity, "📋")

        blocks = self.formatter.format_simple_message(
            title=title,
            content=message,
            emoji=emoji,
        )

        try:
            response = self.client.chat_postMessage(
                channel=target_channel,
                blocks=blocks,
                text=f"{emoji} {title}",
            )
            return response.get("ts")

        except SlackApiError as e:
            logger.error(f"Failed to post alert: {e}")
            return None

    def update_message(
        self,
        channel_id: str,
        message_ts: str,
        blocks: List[Dict[str, Any]],
        text: str = "Updated message",
    ) -> bool:
        """
        Update an existing message.

        Args:
            channel_id: Channel containing the message
            message_ts: Timestamp of message to update
            blocks: New blocks for the message
            text: Fallback text

        Returns:
            True if successful
        """
        try:
            self.client.chat_update(
                channel=channel_id,
                ts=message_ts,
                blocks=blocks,
                text=text,
            )
            return True

        except SlackApiError as e:
            logger.error(f"Failed to update message: {e}")
            return False

    def add_reaction(
        self,
        channel_id: str,
        message_ts: str,
        emoji: str,
    ) -> bool:
        """
        Add a reaction to a message.

        Args:
            channel_id: Channel containing the message
            message_ts: Timestamp of the message
            emoji: Emoji name (without colons)

        Returns:
            True if successful
        """
        try:
            self.client.reactions_add(
                channel=channel_id,
                timestamp=message_ts,
                name=emoji,
            )
            return True

        except SlackApiError as e:
            logger.error(f"Failed to add reaction: {e}")
            return False

    def validate_channel(self, channel_id: str) -> bool:
        """
        Validate that the bot can post to a channel.

        Args:
            channel_id: Channel ID to validate

        Returns:
            True if bot can post to channel
        """
        try:
            response = self.client.conversations_info(channel=channel_id)
            channel = response.get("channel", {})
            return channel.get("is_member", False)

        except SlackApiError as e:
            logger.error(f"Failed to validate channel: {e}")
            return False
