"""Database models for Account Intelligence Monitor."""

from datetime import datetime
from typing import Optional, List
from enum import Enum

from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Text,
    DateTime,
    Float,
    Boolean,
    ForeignKey,
    JSON,
    Enum as SQLEnum,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker

Base = declarative_base()


class BrandCategory(str, Enum):
    """Brand category enum."""

    CPG = "CPG"
    WELLNESS = "Wellness"
    LUXURY = "Luxury"
    OTHER = "Other"


class Account(Base):
    """Client account model."""

    __tablename__ = "accounts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), unique=True, nullable=False, index=True)
    brand_category = Column(String(50), default="Other")
    annual_revenue = Column(Integer, nullable=True)  # Estimated annual revenue
    monthly_ad_spend = Column(Integer, nullable=True)  # Monthly ad spend
    primary_contact = Column(String(255), nullable=True)
    das_account_manager = Column(String(255), nullable=True)
    contract_start_date = Column(DateTime, nullable=True)
    contract_end_date = Column(DateTime, nullable=True)
    health_score = Column(Float, default=7.0)  # 1-10 scale
    is_active = Column(Boolean, default=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    calls = relationship("CallRecord", back_populates="account", lazy="dynamic")

    def __repr__(self):
        return f"<Account {self.name}>"


class CallRecord(Base):
    """Individual call record from Fireflies.ai."""

    __tablename__ = "call_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    fireflies_id = Column(String(255), unique=True, nullable=False, index=True)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=True)
    title = Column(String(500), nullable=True)
    call_date = Column(DateTime, nullable=False)
    duration_minutes = Column(Integer, nullable=True)
    transcript = Column(Text, nullable=True)
    transcript_url = Column(String(500), nullable=True)
    recording_url = Column(String(500), nullable=True)
    is_processed = Column(Boolean, default=False)
    processed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    account = relationship("Account", back_populates="calls")
    analysis = relationship(
        "CallAnalysis", back_populates="call", uselist=False, cascade="all, delete-orphan"
    )
    participants = relationship(
        "CallParticipant", back_populates="call", cascade="all, delete-orphan"
    )
    action_items = relationship(
        "ActionItem", back_populates="call", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<CallRecord {self.fireflies_id}>"


class CallAnalysis(Base):
    """AI-generated analysis of a call."""

    __tablename__ = "call_analyses"

    id = Column(Integer, primary_key=True, autoincrement=True)
    call_id = Column(Integer, ForeignKey("call_records.id"), nullable=False, unique=True)

    # Sentiment
    sentiment_score = Column(Float, nullable=True)  # 1-10 scale
    sentiment_explanation = Column(Text, nullable=True)

    # Summary
    executive_summary = Column(Text, nullable=True)

    # Signals (stored as JSON arrays)
    growth_signals = Column(JSON, default=list)  # List of detected growth signals
    churn_risks = Column(JSON, default=list)  # List of detected churn risks

    # DAS Pillars alignment
    data_pillar_mentions = Column(JSON, default=list)
    demand_pillar_mentions = Column(JSON, default=list)
    distribution_pillar_mentions = Column(JSON, default=list)

    # Key moments (highlighted sections with timestamps)
    key_moments = Column(JSON, default=list)

    # Client priorities vs DAS alignment
    client_priorities = Column(JSON, default=list)
    alignment_score = Column(Float, nullable=True)  # How well DAS aligns with client needs
    alignment_notes = Column(Text, nullable=True)

    # Full analysis JSON (for detailed view)
    full_analysis = Column(JSON, default=dict)

    # Slack message ID (for reference)
    slack_message_ts = Column(String(50), nullable=True)
    slack_channel_id = Column(String(50), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    call = relationship("CallRecord", back_populates="analysis")

    def __repr__(self):
        return f"<CallAnalysis for call {self.call_id}>"

    def get_sentiment_emoji(self) -> str:
        """Get emoji based on sentiment score."""
        if self.sentiment_score is None:
            return "⚪"
        if self.sentiment_score <= 3:
            return "🔴"
        elif self.sentiment_score <= 6:
            return "🟡"
        elif self.sentiment_score <= 9:
            return "🟢"
        else:
            return "🔵"


class CallParticipant(Base):
    """Participant in a call."""

    __tablename__ = "call_participants"

    id = Column(Integer, primary_key=True, autoincrement=True)
    call_id = Column(Integer, ForeignKey("call_records.id"), nullable=False)
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=True)
    role = Column(String(100), nullable=True)  # e.g., "DAS Team", "Client"
    is_das_team = Column(Boolean, default=False)
    company = Column(String(255), nullable=True)

    # Relationships
    call = relationship("CallRecord", back_populates="participants")

    def __repr__(self):
        return f"<CallParticipant {self.name}>"


class ActionItem(Base):
    """Action item extracted from a call."""

    __tablename__ = "action_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    call_id = Column(Integer, ForeignKey("call_records.id"), nullable=False)
    description = Column(Text, nullable=False)
    assignee = Column(String(255), nullable=True)
    deadline = Column(DateTime, nullable=True)
    deadline_text = Column(String(255), nullable=True)  # Original text like "next week"
    is_completed = Column(Boolean, default=False)
    completed_at = Column(DateTime, nullable=True)
    priority = Column(String(50), default="medium")  # low, medium, high
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    call = relationship("CallRecord", back_populates="action_items")

    def __repr__(self):
        return f"<ActionItem {self.description[:50]}>"


class DailyDigest(Base):
    """Daily digest record."""

    __tablename__ = "daily_digests"

    id = Column(Integer, primary_key=True, autoincrement=True)
    digest_date = Column(DateTime, nullable=False, index=True)
    calls_processed = Column(Integer, default=0)
    critical_accounts = Column(JSON, default=list)  # Accounts needing attention
    growth_opportunities = Column(JSON, default=list)
    churn_risks = Column(JSON, default=list)
    weekly_patterns = Column(JSON, default=list)  # Pattern recognition
    digest_content = Column(Text, nullable=True)  # Full digest message
    slack_message_ts = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<DailyDigest {self.digest_date}>"


def init_database(database_url: str):
    """Initialize the database and create tables."""
    engine = create_engine(database_url, echo=False)
    Base.metadata.create_all(engine)
    return engine


def get_session(engine):
    """Create a new database session."""
    Session = sessionmaker(bind=engine)
    return Session()
