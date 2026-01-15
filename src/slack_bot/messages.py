"""Slack message formatting for Account Intelligence Monitor."""

from datetime import datetime
from typing import List, Dict, Any, Optional


class MessageFormatter:
    """Formatter for Slack messages using Block Kit."""

    @staticmethod
    def format_call_summary(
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
    ) -> List[Dict[str, Any]]:
        """
        Format a call summary as Slack blocks.

        Args:
            account_name: Name of the client account
            brand_category: CPG/Wellness/Luxury/Other
            participants: List of participant dicts
            sentiment_score: 1-10 sentiment score
            executive_summary: 3-4 sentence summary
            growth_signals: List of growth signals detected
            churn_risks: List of churn risks detected
            action_items: List of action items
            call_date: When the call occurred
            dashboard_url: Base URL for dashboard
            call_id: Database ID for the call

        Returns:
            List of Slack blocks
        """
        # Get sentiment emoji
        if sentiment_score <= 3:
            sentiment_emoji = "🔴"
            sentiment_text = "Negative"
        elif sentiment_score <= 6:
            sentiment_emoji = "🟡"
            sentiment_text = "Neutral"
        elif sentiment_score <= 9:
            sentiment_emoji = "🟢"
            sentiment_text = "Positive"
        else:
            sentiment_emoji = "🔵"
            sentiment_text = "Exceptional"

        # Format participants
        das_team = [p for p in participants if p.get("is_das_team")]
        clients = [p for p in participants if not p.get("is_das_team")]

        das_names = ", ".join([p.get("name", "Unknown") for p in das_team]) or "Not identified"
        client_names = ", ".join([p.get("name", "Unknown") for p in clients]) or "Not identified"

        # Category emoji
        category_emoji = {
            "CPG": "🛒",
            "Wellness": "🧘",
            "Luxury": "💎",
            "Other": "📋",
        }.get(brand_category, "📋")

        blocks = [
            # Header
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"📞 Call Intelligence: {account_name}",
                    "emoji": True,
                },
            },
            # Account info
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Account:*\n{category_emoji} {account_name}",
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Category:*\n{brand_category}",
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*DAS Team:*\n{das_names}",
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Client Contacts:*\n{client_names}",
                    },
                ],
            },
            # Sentiment
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Sentiment Score:* {sentiment_emoji} *{sentiment_score}/10* ({sentiment_text})",
                },
            },
            {"type": "divider"},
            # Executive Summary
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*📝 Executive Summary*\n{executive_summary}",
                },
            },
        ]

        # Growth Signals
        if growth_signals:
            growth_text = "*📈 Growth Signals*\n"
            for signal in growth_signals[:3]:  # Limit to top 3
                signal_type = signal.get("signal", "Opportunity")
                opportunity = signal.get("opportunity", signal.get("evidence", ""))
                growth_text += f"• *{signal_type}:* {opportunity}\n"

            blocks.append({
                "type": "section",
                "text": {"type": "mrkdwn", "text": growth_text.strip()},
            })

        # Churn Risks
        if churn_risks:
            risk_text = "*⚠️ Churn Risks*\n"
            for risk in churn_risks[:3]:  # Limit to top 3
                signal_type = risk.get("signal", "Risk")
                severity = risk.get("severity", "medium")
                severity_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(
                    severity, "🟡"
                )
                action = risk.get("recommended_action", "Monitor closely")
                risk_text += f"• {severity_emoji} *{signal_type}:* {action}\n"

            blocks.append({
                "type": "section",
                "text": {"type": "mrkdwn", "text": risk_text.strip()},
            })

        # Action Items
        if action_items:
            action_text = "*✅ Action Items*\n"
            for item in action_items[:5]:  # Limit to top 5
                description = item.get("description", "")
                assignee = item.get("assignee", "")
                deadline = item.get("deadline_text", "")

                action_line = f"• {description}"
                if assignee:
                    action_line += f" _(Owner: {assignee})_"
                if deadline:
                    action_line += f" [Due: {deadline}]"
                action_text += action_line + "\n"

            blocks.append({
                "type": "section",
                "text": {"type": "mrkdwn", "text": action_text.strip()},
            })

        # Footer with link
        blocks.extend([
            {"type": "divider"},
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"🕐 Call Date: {call_date.strftime('%B %d, %Y at %I:%M %p')}",
                    },
                ],
            },
            {
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "text": {
                            "type": "plain_text",
                            "text": "📊 View Full Breakdown",
                            "emoji": True,
                        },
                        "url": f"{dashboard_url}/call/{call_id}",
                        "action_id": "view_breakdown",
                    },
                ],
            },
        ])

        return blocks

    @staticmethod
    def format_daily_digest_header(
        digest_date: datetime,
        total_calls: int,
        critical_count: int,
        growth_count: int,
    ) -> List[Dict[str, Any]]:
        """
        Format the header for daily digest.

        Args:
            digest_date: Date of the digest
            total_calls: Total calls processed
            critical_count: Number of critical items
            growth_count: Number of growth opportunities

        Returns:
            List of Slack blocks
        """
        date_str = digest_date.strftime("%A, %B %d, %Y")

        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"🌅 Daily Intelligence Digest - {date_str}",
                    "emoji": True,
                },
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*📞 Calls Analyzed:*\n{total_calls}",
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*🚨 Critical Items:*\n{critical_count}",
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*📈 Growth Opportunities:*\n{growth_count}",
                    },
                    {
                        "type": "mrkdwn",
                        "text": "*⏰ Time:*\n8:00 AM EST",
                    },
                ],
            },
            {"type": "divider"},
        ]

        return blocks

    @staticmethod
    def format_critical_account_block(
        account_name: str,
        risk_type: str,
        severity: str,
        recommended_action: str,
        call_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Format a critical account alert block.

        Args:
            account_name: Name of the account
            risk_type: Type of churn risk
            severity: Risk severity
            recommended_action: What to do
            call_id: Optional call ID for linking

        Returns:
            Slack block dict
        """
        severity_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(
            severity, "🟡"
        )

        return {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": (
                    f"{severity_emoji} *{account_name}*\n"
                    f"Risk: {risk_type}\n"
                    f"Action: {recommended_action}"
                ),
            },
        }

    @staticmethod
    def format_growth_opportunity_block(
        account_name: str,
        signal_type: str,
        opportunity: str,
        confidence: float,
    ) -> Dict[str, Any]:
        """
        Format a growth opportunity block.

        Args:
            account_name: Name of the account
            signal_type: Type of growth signal
            opportunity: Description of opportunity
            confidence: Confidence score 0-1

        Returns:
            Slack block dict
        """
        confidence_pct = int(confidence * 100)

        return {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": (
                    f"📈 *{account_name}*\n"
                    f"Signal: {signal_type}\n"
                    f"Opportunity: {opportunity}\n"
                    f"Confidence: {confidence_pct}%"
                ),
            },
        }

    @staticmethod
    def format_weekly_pattern_block(patterns: Dict[str, int]) -> Dict[str, Any]:
        """
        Format weekly patterns block.

        Args:
            patterns: Dict of pattern name to count

        Returns:
            Slack block dict
        """
        if not patterns:
            return {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": "*🔍 Weekly Patterns*\nNo significant patterns detected this week.",
                },
            }

        # Sort by count descending
        sorted_patterns = sorted(patterns.items(), key=lambda x: x[1], reverse=True)

        text = "*🔍 Weekly Patterns*\n"
        for pattern, count in sorted_patterns[:5]:
            if pattern.startswith("growth:"):
                emoji = "📈"
                pattern_name = pattern.replace("growth:", "")
            elif pattern.startswith("churn:"):
                emoji = "⚠️"
                pattern_name = pattern.replace("churn:", "")
            else:
                emoji = "📊"
                pattern_name = pattern

            text += f"• {emoji} {pattern_name}: {count} mentions\n"

        return {
            "type": "section",
            "text": {"type": "mrkdwn", "text": text.strip()},
        }

    @staticmethod
    def format_simple_message(
        title: str,
        content: str,
        emoji: str = "📋",
    ) -> List[Dict[str, Any]]:
        """
        Format a simple message with title and content.

        Args:
            title: Message title
            content: Message content
            emoji: Emoji to use

        Returns:
            List of Slack blocks
        """
        return [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"{emoji} {title}",
                    "emoji": True,
                },
            },
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": content},
            },
        ]

    @staticmethod
    def format_error_message(error: str) -> List[Dict[str, Any]]:
        """
        Format an error message.

        Args:
            error: Error description

        Returns:
            List of Slack blocks
        """
        return [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"⚠️ *Error*\n{error}",
                },
            },
        ]
