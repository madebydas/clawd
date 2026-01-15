"""Scheduled tasks for Account Intelligence Monitor."""

import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
import pytz

from src.config import get_settings, DASContext
from src.database import DatabaseRepository
from src.fireflies import FirefliesClient, parse_fireflies_transcript
from src.analysis import CallAnalyzer, AnalysisResult
from src.slack_bot import SlackBot

logger = logging.getLogger(__name__)


class CallProcessor:
    """
    Processes incoming calls from Fireflies.ai.

    Handles:
    - Fetching new transcripts
    - Running AI analysis
    - Posting summaries to Slack
    - Storing results in database
    """

    def __init__(
        self,
        db_repo: DatabaseRepository,
        fireflies_client: FirefliesClient,
        analyzer: CallAnalyzer,
        slack_bot: SlackBot,
        dashboard_url: str,
    ):
        """
        Initialize call processor.

        Args:
            db_repo: Database repository
            fireflies_client: Fireflies API client
            analyzer: AI analyzer
            slack_bot: Slack bot for posting
            dashboard_url: Base URL for dashboard links
        """
        self.db_repo = db_repo
        self.fireflies = fireflies_client
        self.analyzer = analyzer
        self.slack_bot = slack_bot
        self.dashboard_url = dashboard_url
        self.das_context = DASContext()

    def process_new_calls(self, minutes_back: int = 15) -> int:
        """
        Process new calls from the last N minutes.

        Args:
            minutes_back: How far back to look for calls

        Returns:
            Number of calls processed
        """
        logger.info(f"Checking for new calls from last {minutes_back} minutes")

        try:
            # Get recent transcripts from Fireflies
            transcripts = self.fireflies.get_recent_transcripts(
                minutes=minutes_back,
                limit=20,
            )

            if not transcripts:
                logger.info("No new transcripts found")
                return 0

            processed_count = 0

            for transcript_meta in transcripts:
                fireflies_id = transcript_meta.get("id")

                # Check if already processed
                existing = self.db_repo.get_call_by_fireflies_id(fireflies_id)
                if existing and existing.is_processed:
                    continue

                # Process this transcript
                try:
                    self.process_single_call(fireflies_id)
                    processed_count += 1
                except Exception as e:
                    logger.error(f"Failed to process transcript {fireflies_id}: {e}")

            logger.info(f"Processed {processed_count} new calls")
            return processed_count

        except Exception as e:
            logger.error(f"Error processing new calls: {e}")
            return 0

    def process_single_call(self, fireflies_id: str) -> Optional[int]:
        """
        Process a single call by Fireflies ID.

        Args:
            fireflies_id: Fireflies transcript ID

        Returns:
            Database call ID if successful
        """
        logger.info(f"Processing call {fireflies_id}")

        # Fetch full transcript
        transcript_data = self.fireflies.get_transcript_by_id(fireflies_id)
        if not transcript_data:
            logger.error(f"Could not fetch transcript {fireflies_id}")
            return None

        # Parse transcript data
        parsed = parse_fireflies_transcript(transcript_data)

        # Detect account
        known_accounts = [a.name for a in self.db_repo.get_all_accounts()]
        account_info = self.analyzer.detect_account(
            transcript=parsed["transcript"][:5000],
            known_accounts=known_accounts,
        )

        account_name = account_info.get("account_name") or "Unknown Account"
        brand_category = account_info.get("brand_category", "Other")

        # Get or create account
        account = self.db_repo.get_or_create_account(
            name=account_name,
            brand_category=brand_category,
        )

        # Create call record
        call = self.db_repo.create_call_record(
            fireflies_id=fireflies_id,
            call_date=parsed["call_date"],
            account_id=account.id,
            title=parsed["title"],
            duration_minutes=parsed["duration_minutes"],
            transcript=parsed["transcript"],
            transcript_url=parsed["transcript_url"],
            recording_url=parsed["recording_url"],
        )

        # Classify participants
        raw_participants = parsed.get("participants", [])
        participant_names = [
            p.get("name") or p.get("email", "Unknown")
            for p in raw_participants
        ]

        classified_participants = self.analyzer.classify_participants(
            participants=participant_names,
            das_team_domains=["dasaudiencedev.com", "das.agency"],
        )

        # Store participants
        self.db_repo.add_call_participants(call.id, classified_participants)

        # Get previous calls summary for context
        previous_calls = self.db_repo.get_calls_for_account(account.id, limit=5)
        previous_summary = ""
        if len(previous_calls) > 1:
            summaries = []
            for prev_call in previous_calls[1:]:  # Skip current call
                prev_analysis = self.db_repo.get_analysis_for_call(prev_call.id)
                if prev_analysis:
                    summaries.append(
                        f"- {prev_call.call_date.strftime('%Y-%m-%d')}: "
                        f"Sentiment {prev_analysis.sentiment_score}/10 - "
                        f"{prev_analysis.executive_summary[:100]}..."
                    )
            previous_summary = "\n".join(summaries)

        # Run AI analysis
        analysis_result = self.analyzer.analyze_call(
            transcript=parsed["transcript"],
            account_name=account_name,
            participants=classified_participants,
            call_title=parsed["title"],
            previous_calls_summary=previous_summary,
        )

        # Store analysis
        analysis = self.db_repo.create_call_analysis(
            call_id=call.id,
            sentiment_score=analysis_result.sentiment_score,
            executive_summary=analysis_result.executive_summary,
            sentiment_explanation=analysis_result.sentiment_explanation,
            growth_signals=analysis_result.growth_signals,
            churn_risks=analysis_result.churn_risks,
            data_pillar_mentions=analysis_result.pillar_alignment.get("data", {}).get("mentions", []),
            demand_pillar_mentions=analysis_result.pillar_alignment.get("demand", {}).get("mentions", []),
            distribution_pillar_mentions=analysis_result.pillar_alignment.get("distribution", {}).get("mentions", []),
            key_moments=analysis_result.key_moments,
            client_priorities=analysis_result.client_priorities,
            full_analysis=analysis_result.full_analysis,
        )

        # Store action items
        if analysis_result.action_items:
            self.db_repo.add_action_items(call.id, analysis_result.action_items)

        # Update account health score based on sentiment trend
        avg_sentiment = self.db_repo.get_average_sentiment_for_account(account.id)
        if avg_sentiment:
            self.db_repo.update_account_health_score(account.id, avg_sentiment)

        # Post to Slack
        message_ts = self.slack_bot.post_call_summary(
            account_name=account_name,
            brand_category=brand_category,
            participants=classified_participants,
            sentiment_score=analysis_result.sentiment_score,
            executive_summary=analysis_result.executive_summary,
            growth_signals=analysis_result.growth_signals,
            churn_risks=analysis_result.churn_risks,
            action_items=analysis_result.action_items,
            call_date=call.call_date,
            dashboard_url=self.dashboard_url,
            call_id=call.id,
        )

        # Update analysis with Slack info
        if message_ts:
            settings = get_settings()
            self.db_repo.update_analysis_slack_info(
                analysis.id,
                message_ts=message_ts,
                channel_id=settings.slack_channel_id,
            )

        # Mark call as processed
        self.db_repo.mark_call_processed(call.id)

        logger.info(f"Successfully processed call {fireflies_id} for {account_name}")
        return call.id

    def process_by_fireflies_id(self, fireflies_id: str) -> bool:
        """
        Process a specific call by Fireflies ID (webhook handler).

        Args:
            fireflies_id: Fireflies transcript ID

        Returns:
            True if successful
        """
        try:
            call_id = self.process_single_call(fireflies_id)
            return call_id is not None
        except Exception as e:
            logger.error(f"Failed to process call {fireflies_id}: {e}")
            return False


class DigestGenerator:
    """
    Generates and posts daily digests.

    Aggregates information from the previous day's calls
    and sends a summary to Slack.
    """

    def __init__(
        self,
        db_repo: DatabaseRepository,
        analyzer: CallAnalyzer,
        slack_bot: SlackBot,
    ):
        """
        Initialize digest generator.

        Args:
            db_repo: Database repository
            analyzer: AI analyzer for generating digest content
            slack_bot: Slack bot for posting
        """
        self.db_repo = db_repo
        self.analyzer = analyzer
        self.slack_bot = slack_bot

    def generate_and_post_digest(self) -> bool:
        """
        Generate and post the daily digest.

        Returns:
            True if successful
        """
        logger.info("Generating daily digest")

        settings = get_settings()
        tz = pytz.timezone(settings.timezone)
        now = datetime.now(tz)

        # Get yesterday's date range
        yesterday_end = now.replace(hour=0, minute=0, second=0, microsecond=0)
        yesterday_start = yesterday_end - timedelta(days=1)

        # Get calls from yesterday
        calls = self.db_repo.get_calls_in_date_range(yesterday_start, yesterday_end)

        if not calls:
            logger.info("No calls to include in digest")
            # Still post a "no calls" digest
            self.slack_bot.post_alert(
                title="Daily Digest",
                message="No client calls were recorded yesterday.",
                severity="info",
            )
            return True

        # Build calls summary
        calls_summary_parts = []
        for call in calls:
            analysis = self.db_repo.get_analysis_for_call(call.id)
            account_name = call.account.name if call.account else "Unknown"
            sentiment = analysis.sentiment_score if analysis else "N/A"
            summary = analysis.executive_summary[:100] if analysis else "Not analyzed"
            calls_summary_parts.append(
                f"- {account_name}: Sentiment {sentiment}/10 - {summary}..."
            )

        calls_summary = "\n".join(calls_summary_parts)

        # Get churn risks from last 24 hours
        churn_analyses = self.db_repo.get_analyses_with_churn_risks(days=1)
        churn_risks_parts = []
        critical_accounts = []

        for analysis in churn_analyses:
            if analysis.call and analysis.call.account:
                account_name = analysis.call.account.name
                for risk in analysis.churn_risks:
                    severity = risk.get("severity", "medium")
                    churn_risks_parts.append(
                        f"- {account_name}: {risk.get('signal')} ({severity})"
                    )
                    if severity == "high":
                        critical_accounts.append({
                            "account_name": account_name,
                            "risk_type": risk.get("signal"),
                            "severity": severity,
                            "recommended_action": risk.get("recommended_action", "Review immediately"),
                            "call_id": analysis.call.id,
                        })

        churn_risks = "\n".join(churn_risks_parts) or "No churn risks detected"

        # Get growth opportunities from last 24 hours
        growth_analyses = self.db_repo.get_analyses_with_growth_signals(days=1)
        growth_parts = []
        growth_opportunities = []

        for analysis in growth_analyses:
            if analysis.call and analysis.call.account:
                account_name = analysis.call.account.name
                for signal in analysis.growth_signals:
                    growth_parts.append(
                        f"- {account_name}: {signal.get('signal')} - {signal.get('opportunity', 'N/A')}"
                    )
                    growth_opportunities.append({
                        "account_name": account_name,
                        "signal_type": signal.get("signal"),
                        "opportunity": signal.get("opportunity", ""),
                        "confidence": signal.get("confidence", 0.5),
                    })

        growth_summary = "\n".join(growth_parts) or "No growth opportunities detected"

        # Get weekly patterns
        weekly_patterns = self.db_repo.get_weekly_signal_patterns(days=7)
        patterns_parts = []
        for pattern, count in sorted(weekly_patterns.items(), key=lambda x: x[1], reverse=True)[:5]:
            patterns_parts.append(f"- {pattern}: {count} mentions")

        weekly_patterns_text = "\n".join(patterns_parts) or "No significant patterns"

        # Generate AI digest content
        digest_content = self.analyzer.generate_daily_digest(
            calls_summary=calls_summary,
            churn_risks=churn_risks,
            growth_opportunities=growth_summary,
            weekly_patterns=weekly_patterns_text,
        )

        # Post to Slack
        message_ts = self.slack_bot.post_daily_digest(
            digest_date=now,
            total_calls=len(calls),
            critical_accounts=critical_accounts,
            growth_opportunities=growth_opportunities,
            weekly_patterns=weekly_patterns,
            digest_content=digest_content,
        )

        # Store digest in database
        self.db_repo.create_daily_digest(
            digest_date=now,
            digest_content=digest_content,
            calls_processed=len(calls),
            critical_accounts=critical_accounts,
            growth_opportunities=growth_opportunities,
            churn_risks=[{"text": r} for r in churn_risks_parts],
            weekly_patterns=[{"pattern": k, "count": v} for k, v in weekly_patterns.items()],
            slack_message_ts=message_ts,
        )

        logger.info(f"Daily digest posted successfully. Covered {len(calls)} calls.")
        return True


class Scheduler:
    """
    Main scheduler for all periodic tasks.

    Manages:
    - Call processing (every 15 minutes)
    - Daily digest (8 AM EST)
    """

    def __init__(
        self,
        call_processor: CallProcessor,
        digest_generator: DigestGenerator,
    ):
        """
        Initialize scheduler.

        Args:
            call_processor: Call processor instance
            digest_generator: Digest generator instance
        """
        self.call_processor = call_processor
        self.digest_generator = digest_generator
        self.scheduler = BackgroundScheduler()
        self.settings = get_settings()

    def _process_calls_job(self):
        """Job function for processing calls."""
        try:
            self.call_processor.process_new_calls(
                minutes_back=self.settings.call_processing_interval_minutes + 5
            )
        except Exception as e:
            logger.error(f"Call processing job failed: {e}")

    def _daily_digest_job(self):
        """Job function for daily digest."""
        try:
            self.digest_generator.generate_and_post_digest()
        except Exception as e:
            logger.error(f"Daily digest job failed: {e}")

    def start(self):
        """Start the scheduler with all jobs."""
        logger.info("Starting scheduler...")

        # Add call processing job (every 15 minutes)
        self.scheduler.add_job(
            self._process_calls_job,
            trigger=IntervalTrigger(
                minutes=self.settings.call_processing_interval_minutes
            ),
            id="process_calls",
            name="Process New Calls",
            replace_existing=True,
        )

        # Add daily digest job (8 AM EST)
        tz = pytz.timezone(self.settings.timezone)
        self.scheduler.add_job(
            self._daily_digest_job,
            trigger=CronTrigger(
                hour=self.settings.daily_digest_hour,
                minute=self.settings.daily_digest_minute,
                timezone=tz,
            ),
            id="daily_digest",
            name="Daily Digest",
            replace_existing=True,
        )

        # Start the scheduler
        self.scheduler.start()
        logger.info(
            f"Scheduler started. "
            f"Calls every {self.settings.call_processing_interval_minutes} min, "
            f"Digest at {self.settings.daily_digest_hour}:{self.settings.daily_digest_minute:02d} {self.settings.timezone}"
        )

    def stop(self):
        """Stop the scheduler."""
        logger.info("Stopping scheduler...")
        self.scheduler.shutdown(wait=True)

    def run_digest_now(self):
        """Manually trigger the daily digest."""
        logger.info("Manually triggering daily digest")
        self._daily_digest_job()

    def run_call_processing_now(self, minutes_back: int = 60):
        """Manually trigger call processing."""
        logger.info(f"Manually triggering call processing (last {minutes_back} min)")
        self.call_processor.process_new_calls(minutes_back=minutes_back)
