"""Tests for database models and repository."""

import pytest
from datetime import datetime, timedelta
import tempfile
import os

from src.database import DatabaseRepository, Account, CallRecord, CallAnalysis


@pytest.fixture
def db_repo():
    """Create a temporary database for testing."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    repo = DatabaseRepository(f"sqlite:///{db_path}")
    yield repo

    # Cleanup
    os.unlink(db_path)


class TestAccountOperations:
    """Test account CRUD operations."""

    def test_create_account(self, db_repo):
        """Test creating a new account."""
        account = db_repo.create_account(
            name="Test Brand",
            brand_category="CPG",
        )

        assert account.id is not None
        assert account.name == "Test Brand"
        assert account.brand_category == "CPG"
        assert account.is_active is True

    def test_get_account_by_name(self, db_repo):
        """Test finding account by name."""
        db_repo.create_account(name="Test Brand")

        found = db_repo.get_account_by_name("Test Brand")
        assert found is not None
        assert found.name == "Test Brand"

        # Case insensitive
        found = db_repo.get_account_by_name("test brand")
        assert found is not None

    def test_get_or_create_account(self, db_repo):
        """Test get_or_create functionality."""
        # First call creates
        account1 = db_repo.get_or_create_account(name="New Account")
        assert account1.id is not None

        # Second call retrieves existing
        account2 = db_repo.get_or_create_account(name="New Account")
        assert account2.id == account1.id


class TestCallRecordOperations:
    """Test call record operations."""

    def test_create_call_record(self, db_repo):
        """Test creating a call record."""
        account = db_repo.create_account(name="Test Brand")

        call = db_repo.create_call_record(
            fireflies_id="ff_123",
            call_date=datetime.utcnow(),
            account_id=account.id,
            title="Weekly Sync",
            duration_minutes=30,
        )

        assert call.id is not None
        assert call.fireflies_id == "ff_123"
        assert call.is_processed is False

    def test_get_unprocessed_calls(self, db_repo):
        """Test getting unprocessed calls."""
        # Create some calls
        for i in range(3):
            db_repo.create_call_record(
                fireflies_id=f"ff_{i}",
                call_date=datetime.utcnow(),
            )

        unprocessed = db_repo.get_unprocessed_calls()
        assert len(unprocessed) == 3

    def test_mark_call_processed(self, db_repo):
        """Test marking call as processed."""
        call = db_repo.create_call_record(
            fireflies_id="ff_test",
            call_date=datetime.utcnow(),
        )

        assert call.is_processed is False

        updated = db_repo.mark_call_processed(call.id)
        assert updated.is_processed is True
        assert updated.processed_at is not None


class TestAnalysisOperations:
    """Test analysis operations."""

    def test_create_analysis(self, db_repo):
        """Test creating call analysis."""
        call = db_repo.create_call_record(
            fireflies_id="ff_test",
            call_date=datetime.utcnow(),
        )

        analysis = db_repo.create_call_analysis(
            call_id=call.id,
            sentiment_score=7.5,
            executive_summary="Great call with positive outcomes.",
            growth_signals=[{"signal": "Budget increase"}],
            churn_risks=[],
        )

        assert analysis.id is not None
        assert analysis.sentiment_score == 7.5
        assert len(analysis.growth_signals) == 1

    def test_get_analysis_for_call(self, db_repo):
        """Test retrieving analysis for a call."""
        call = db_repo.create_call_record(
            fireflies_id="ff_test",
            call_date=datetime.utcnow(),
        )

        db_repo.create_call_analysis(
            call_id=call.id,
            sentiment_score=8.0,
            executive_summary="Test summary",
        )

        analysis = db_repo.get_analysis_for_call(call.id)
        assert analysis is not None
        assert analysis.sentiment_score == 8.0


class TestAnalytics:
    """Test analytics operations."""

    def test_sentiment_trend(self, db_repo):
        """Test getting sentiment trend for account."""
        account = db_repo.create_account(name="Test Brand")

        # Create calls with analyses
        for i in range(3):
            call = db_repo.create_call_record(
                fireflies_id=f"ff_{i}",
                call_date=datetime.utcnow() - timedelta(days=i),
                account_id=account.id,
            )
            db_repo.create_call_analysis(
                call_id=call.id,
                sentiment_score=5.0 + i,
                executive_summary=f"Call {i}",
            )

        trend = db_repo.get_sentiment_trend(account.id)
        assert len(trend) == 3

    def test_average_sentiment(self, db_repo):
        """Test calculating average sentiment."""
        account = db_repo.create_account(name="Test Brand")

        # Create calls with analyses
        scores = [6.0, 7.0, 8.0]
        for i, score in enumerate(scores):
            call = db_repo.create_call_record(
                fireflies_id=f"ff_{i}",
                call_date=datetime.utcnow(),
                account_id=account.id,
            )
            db_repo.create_call_analysis(
                call_id=call.id,
                sentiment_score=score,
                executive_summary="Test",
            )

        avg = db_repo.get_average_sentiment_for_account(account.id)
        assert avg == pytest.approx(7.0, 0.1)
