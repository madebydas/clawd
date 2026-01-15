"""Database repository for Account Intelligence Monitor."""

from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from contextlib import contextmanager

from sqlalchemy import create_engine, desc, and_, func
from sqlalchemy.orm import sessionmaker, Session

from .models import (
    Base,
    Account,
    CallRecord,
    CallAnalysis,
    CallParticipant,
    ActionItem,
    DailyDigest,
)


class DatabaseRepository:
    """Repository for database operations."""

    def __init__(self, database_url: str):
        """Initialize repository with database URL."""
        self.engine = create_engine(database_url, echo=False)
        Base.metadata.create_all(self.engine)
        self.SessionLocal = sessionmaker(bind=self.engine)

    @contextmanager
    def get_session(self) -> Session:
        """Get a database session with automatic cleanup."""
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    # ==================== Account Operations ====================

    def create_account(
        self,
        name: str,
        brand_category: str = "Other",
        **kwargs,
    ) -> Account:
        """Create a new account."""
        with self.get_session() as session:
            account = Account(name=name, brand_category=brand_category, **kwargs)
            session.add(account)
            session.flush()
            session.refresh(account)
            return account

    def get_account_by_name(self, name: str) -> Optional[Account]:
        """Get account by name (case-insensitive)."""
        with self.get_session() as session:
            return (
                session.query(Account)
                .filter(func.lower(Account.name) == name.lower())
                .first()
            )

    def get_account_by_id(self, account_id: int) -> Optional[Account]:
        """Get account by ID."""
        with self.get_session() as session:
            return session.query(Account).filter(Account.id == account_id).first()

    def get_or_create_account(self, name: str, **kwargs) -> Account:
        """Get existing account or create new one."""
        account = self.get_account_by_name(name)
        if account:
            return account
        return self.create_account(name=name, **kwargs)

    def get_all_accounts(self, active_only: bool = True) -> List[Account]:
        """Get all accounts."""
        with self.get_session() as session:
            query = session.query(Account)
            if active_only:
                query = query.filter(Account.is_active == True)
            return query.order_by(Account.name).all()

    def update_account_health_score(
        self, account_id: int, health_score: float
    ) -> Optional[Account]:
        """Update account health score."""
        with self.get_session() as session:
            account = session.query(Account).filter(Account.id == account_id).first()
            if account:
                account.health_score = health_score
                account.updated_at = datetime.utcnow()
                session.flush()
                session.refresh(account)
            return account

    # ==================== Call Record Operations ====================

    def create_call_record(
        self,
        fireflies_id: str,
        call_date: datetime,
        account_id: Optional[int] = None,
        **kwargs,
    ) -> CallRecord:
        """Create a new call record."""
        with self.get_session() as session:
            call = CallRecord(
                fireflies_id=fireflies_id,
                call_date=call_date,
                account_id=account_id,
                **kwargs,
            )
            session.add(call)
            session.flush()
            session.refresh(call)
            return call

    def get_call_by_fireflies_id(self, fireflies_id: str) -> Optional[CallRecord]:
        """Get call record by Fireflies ID."""
        with self.get_session() as session:
            return (
                session.query(CallRecord)
                .filter(CallRecord.fireflies_id == fireflies_id)
                .first()
            )

    def get_call_by_id(self, call_id: int) -> Optional[CallRecord]:
        """Get call record by ID."""
        with self.get_session() as session:
            return session.query(CallRecord).filter(CallRecord.id == call_id).first()

    def get_unprocessed_calls(self, limit: int = 50) -> List[CallRecord]:
        """Get calls that haven't been processed yet."""
        with self.get_session() as session:
            return (
                session.query(CallRecord)
                .filter(CallRecord.is_processed == False)
                .order_by(CallRecord.call_date.desc())
                .limit(limit)
                .all()
            )

    def get_calls_for_account(
        self, account_id: int, limit: int = 20
    ) -> List[CallRecord]:
        """Get recent calls for an account."""
        with self.get_session() as session:
            return (
                session.query(CallRecord)
                .filter(CallRecord.account_id == account_id)
                .order_by(CallRecord.call_date.desc())
                .limit(limit)
                .all()
            )

    def get_calls_in_date_range(
        self, start_date: datetime, end_date: datetime
    ) -> List[CallRecord]:
        """Get calls within a date range."""
        with self.get_session() as session:
            return (
                session.query(CallRecord)
                .filter(
                    and_(
                        CallRecord.call_date >= start_date,
                        CallRecord.call_date <= end_date,
                    )
                )
                .order_by(CallRecord.call_date.desc())
                .all()
            )

    def mark_call_processed(self, call_id: int) -> Optional[CallRecord]:
        """Mark a call as processed."""
        with self.get_session() as session:
            call = session.query(CallRecord).filter(CallRecord.id == call_id).first()
            if call:
                call.is_processed = True
                call.processed_at = datetime.utcnow()
                session.flush()
                session.refresh(call)
            return call

    def get_recent_calls(self, hours: int = 24) -> List[CallRecord]:
        """Get calls from the last N hours."""
        with self.get_session() as session:
            cutoff = datetime.utcnow() - timedelta(hours=hours)
            return (
                session.query(CallRecord)
                .filter(CallRecord.call_date >= cutoff)
                .order_by(CallRecord.call_date.desc())
                .all()
            )

    # ==================== Call Analysis Operations ====================

    def create_call_analysis(
        self,
        call_id: int,
        sentiment_score: float,
        executive_summary: str,
        **kwargs,
    ) -> CallAnalysis:
        """Create a new call analysis."""
        with self.get_session() as session:
            analysis = CallAnalysis(
                call_id=call_id,
                sentiment_score=sentiment_score,
                executive_summary=executive_summary,
                **kwargs,
            )
            session.add(analysis)
            session.flush()
            session.refresh(analysis)
            return analysis

    def get_analysis_for_call(self, call_id: int) -> Optional[CallAnalysis]:
        """Get analysis for a specific call."""
        with self.get_session() as session:
            return (
                session.query(CallAnalysis)
                .filter(CallAnalysis.call_id == call_id)
                .first()
            )

    def get_analyses_with_churn_risks(self, days: int = 7) -> List[CallAnalysis]:
        """Get analyses with churn risks from the last N days."""
        with self.get_session() as session:
            cutoff = datetime.utcnow() - timedelta(days=days)
            return (
                session.query(CallAnalysis)
                .join(CallRecord)
                .filter(
                    and_(
                        CallRecord.call_date >= cutoff,
                        CallAnalysis.churn_risks != [],
                    )
                )
                .order_by(CallAnalysis.sentiment_score.asc())
                .all()
            )

    def get_analyses_with_growth_signals(self, days: int = 7) -> List[CallAnalysis]:
        """Get analyses with growth signals from the last N days."""
        with self.get_session() as session:
            cutoff = datetime.utcnow() - timedelta(days=days)
            return (
                session.query(CallAnalysis)
                .join(CallRecord)
                .filter(
                    and_(
                        CallRecord.call_date >= cutoff,
                        CallAnalysis.growth_signals != [],
                    )
                )
                .order_by(CallRecord.call_date.desc())
                .all()
            )

    def update_analysis_slack_info(
        self, analysis_id: int, message_ts: str, channel_id: str
    ) -> Optional[CallAnalysis]:
        """Update Slack message info on analysis."""
        with self.get_session() as session:
            analysis = (
                session.query(CallAnalysis)
                .filter(CallAnalysis.id == analysis_id)
                .first()
            )
            if analysis:
                analysis.slack_message_ts = message_ts
                analysis.slack_channel_id = channel_id
                session.flush()
            return analysis

    # ==================== Participant Operations ====================

    def add_call_participants(
        self, call_id: int, participants: List[Dict[str, Any]]
    ) -> List[CallParticipant]:
        """Add participants to a call."""
        with self.get_session() as session:
            added = []
            for p in participants:
                participant = CallParticipant(
                    call_id=call_id,
                    name=p.get("name", "Unknown"),
                    email=p.get("email"),
                    role=p.get("role"),
                    is_das_team=p.get("is_das_team", False),
                    company=p.get("company"),
                )
                session.add(participant)
                added.append(participant)
            session.flush()
            return added

    def get_participants_for_call(self, call_id: int) -> List[CallParticipant]:
        """Get participants for a call."""
        with self.get_session() as session:
            return (
                session.query(CallParticipant)
                .filter(CallParticipant.call_id == call_id)
                .all()
            )

    # ==================== Action Item Operations ====================

    def add_action_items(
        self, call_id: int, items: List[Dict[str, Any]]
    ) -> List[ActionItem]:
        """Add action items to a call."""
        with self.get_session() as session:
            added = []
            for item in items:
                action = ActionItem(
                    call_id=call_id,
                    description=item.get("description", ""),
                    assignee=item.get("assignee"),
                    deadline=item.get("deadline"),
                    deadline_text=item.get("deadline_text"),
                    priority=item.get("priority", "medium"),
                )
                session.add(action)
                added.append(action)
            session.flush()
            return added

    def get_pending_action_items(
        self, account_id: Optional[int] = None
    ) -> List[ActionItem]:
        """Get pending action items, optionally filtered by account."""
        with self.get_session() as session:
            query = (
                session.query(ActionItem)
                .join(CallRecord)
                .filter(ActionItem.is_completed == False)
            )
            if account_id:
                query = query.filter(CallRecord.account_id == account_id)
            return query.order_by(ActionItem.created_at.desc()).all()

    def complete_action_item(self, item_id: int) -> Optional[ActionItem]:
        """Mark an action item as completed."""
        with self.get_session() as session:
            item = session.query(ActionItem).filter(ActionItem.id == item_id).first()
            if item:
                item.is_completed = True
                item.completed_at = datetime.utcnow()
                session.flush()
            return item

    # ==================== Daily Digest Operations ====================

    def create_daily_digest(
        self,
        digest_date: datetime,
        digest_content: str,
        **kwargs,
    ) -> DailyDigest:
        """Create a new daily digest."""
        with self.get_session() as session:
            digest = DailyDigest(
                digest_date=digest_date,
                digest_content=digest_content,
                **kwargs,
            )
            session.add(digest)
            session.flush()
            session.refresh(digest)
            return digest

    def get_digest_for_date(self, digest_date: datetime) -> Optional[DailyDigest]:
        """Get digest for a specific date."""
        with self.get_session() as session:
            start = digest_date.replace(hour=0, minute=0, second=0, microsecond=0)
            end = start + timedelta(days=1)
            return (
                session.query(DailyDigest)
                .filter(
                    and_(
                        DailyDigest.digest_date >= start,
                        DailyDigest.digest_date < end,
                    )
                )
                .first()
            )

    def get_recent_digests(self, days: int = 7) -> List[DailyDigest]:
        """Get recent digests."""
        with self.get_session() as session:
            cutoff = datetime.utcnow() - timedelta(days=days)
            return (
                session.query(DailyDigest)
                .filter(DailyDigest.digest_date >= cutoff)
                .order_by(DailyDigest.digest_date.desc())
                .all()
            )

    # ==================== Analytics Operations ====================

    def get_account_call_count(self, account_id: int, days: int = 30) -> int:
        """Get number of calls for an account in the last N days."""
        with self.get_session() as session:
            cutoff = datetime.utcnow() - timedelta(days=days)
            return (
                session.query(func.count(CallRecord.id))
                .filter(
                    and_(
                        CallRecord.account_id == account_id,
                        CallRecord.call_date >= cutoff,
                    )
                )
                .scalar()
            )

    def get_average_sentiment_for_account(
        self, account_id: int, days: int = 30
    ) -> Optional[float]:
        """Get average sentiment score for an account."""
        with self.get_session() as session:
            cutoff = datetime.utcnow() - timedelta(days=days)
            result = (
                session.query(func.avg(CallAnalysis.sentiment_score))
                .join(CallRecord)
                .filter(
                    and_(
                        CallRecord.account_id == account_id,
                        CallRecord.call_date >= cutoff,
                    )
                )
                .scalar()
            )
            return float(result) if result else None

    def get_sentiment_trend(
        self, account_id: int, limit: int = 5
    ) -> List[Dict[str, Any]]:
        """Get sentiment trend for an account (last N calls)."""
        with self.get_session() as session:
            results = (
                session.query(
                    CallRecord.call_date,
                    CallAnalysis.sentiment_score,
                )
                .join(CallAnalysis)
                .filter(CallRecord.account_id == account_id)
                .order_by(CallRecord.call_date.desc())
                .limit(limit)
                .all()
            )
            return [
                {"date": r[0], "sentiment": r[1]}
                for r in reversed(results)
            ]

    def get_weekly_signal_patterns(self, days: int = 7) -> Dict[str, int]:
        """Get count of different signals mentioned in the last week."""
        with self.get_session() as session:
            cutoff = datetime.utcnow() - timedelta(days=days)
            analyses = (
                session.query(CallAnalysis)
                .join(CallRecord)
                .filter(CallRecord.call_date >= cutoff)
                .all()
            )

            patterns = {}
            for analysis in analyses:
                # Count growth signals
                for signal in analysis.growth_signals or []:
                    signal_type = signal.get("signal", "Unknown")
                    patterns[f"growth:{signal_type}"] = (
                        patterns.get(f"growth:{signal_type}", 0) + 1
                    )
                # Count churn signals
                for signal in analysis.churn_risks or []:
                    signal_type = signal.get("signal", "Unknown")
                    patterns[f"churn:{signal_type}"] = (
                        patterns.get(f"churn:{signal_type}", 0) + 1
                    )

            return patterns
