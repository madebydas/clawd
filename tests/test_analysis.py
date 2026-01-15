"""Tests for the analysis module."""

import pytest

from src.config.das_context import DASContext, DAS_CONTEXT
from src.analysis.prompts import AnalysisPrompts


class TestDASContext:
    """Test DAS business context configuration."""

    def test_default_values(self):
        """Test default context values are set correctly."""
        context = DASContext()

        assert context.company_name == "DAS Audience Development"
        assert context.icp_min_revenue == 50_000_000
        assert context.icp_min_ad_spend == 250_000
        assert "CPG" in context.brand_categories
        assert "Wellness" in context.brand_categories
        assert "Luxury" in context.brand_categories

    def test_pillars(self):
        """Test three pillars are defined."""
        context = DASContext()

        assert "Data" in context.pillars
        assert "Demand" in context.pillars
        assert "Distribution" in context.pillars

        assert "Intelligence" in context.pillars["Data"]["description"]
        assert "Creative" in context.pillars["Demand"]["description"]
        assert "Placement" in context.pillars["Distribution"]["description"]

    def test_growth_signals(self):
        """Test growth signals are defined."""
        context = DASContext()

        assert len(context.growth_signals) > 0

        signal_types = [s["signal"] for s in context.growth_signals]
        assert "New channel expansion" in signal_types
        assert "Budget increase discussion" in signal_types

    def test_churn_signals(self):
        """Test churn signals are defined."""
        context = DASContext()

        assert len(context.churn_signals) > 0

        signal_types = [s["signal"] for s in context.churn_signals]
        assert "Budget cuts" in signal_types
        assert "Competitor mentions" in signal_types

    def test_analysis_prompt_context(self):
        """Test generating analysis prompt context."""
        context = DASContext()
        prompt_context = context.get_analysis_prompt_context()

        assert "DAS Audience Development" in prompt_context
        assert "$50,000,000" in prompt_context
        assert "Data" in prompt_context
        assert "Demand" in prompt_context
        assert "Distribution" in prompt_context


class TestAnalysisPrompts:
    """Test prompt generation."""

    def test_full_analysis_prompt(self):
        """Test full analysis prompt generation."""
        prompt = AnalysisPrompts.get_full_analysis_prompt(
            transcript="Speaker A: Hello\nSpeaker B: Hi there",
            account_name="Test Brand",
            participants="- John (DAS)\n- Jane (Client)",
            call_title="Weekly Sync",
        )

        assert "Test Brand" in prompt
        assert "Weekly Sync" in prompt
        assert "John" in prompt
        assert "sentiment_score" in prompt
        assert "growth_signals" in prompt
        assert "churn_risks" in prompt

    def test_quick_sentiment_prompt(self):
        """Test quick sentiment prompt."""
        prompt = AnalysisPrompts.get_quick_sentiment_prompt(
            transcript="Great call, very positive outcomes."
        )

        assert "sentiment" in prompt.lower()
        assert "score" in prompt.lower()

    def test_account_detection_prompt(self):
        """Test account detection prompt."""
        prompt = AnalysisPrompts.get_account_detection_prompt(
            transcript="Hi this is the call with Acme Corp...",
            known_accounts=["Acme Corp", "Test Brand", "Big Co"],
        )

        assert "Acme Corp" in prompt
        assert "Test Brand" in prompt
        assert "account_name" in prompt

    def test_daily_digest_prompt(self):
        """Test daily digest prompt generation."""
        prompt = AnalysisPrompts.get_daily_digest_prompt(
            calls_summary="3 calls processed",
            churn_risks="1 high risk account",
            growth_opportunities="2 upsell opportunities",
            weekly_patterns="Attribution mentioned 3 times",
        )

        assert "3 calls processed" in prompt
        assert "1 high risk account" in prompt
        assert "leadership" in prompt.lower()


class TestAnalysisResult:
    """Test AnalysisResult dataclass."""

    def test_sentiment_emoji(self):
        """Test sentiment emoji generation."""
        from src.analysis.analyzer import AnalysisResult

        # Test different score ranges
        result = AnalysisResult(sentiment_score=2.0)
        assert result.get_sentiment_emoji() == "🔴"

        result = AnalysisResult(sentiment_score=5.0)
        assert result.get_sentiment_emoji() == "🟡"

        result = AnalysisResult(sentiment_score=8.0)
        assert result.get_sentiment_emoji() == "🟢"

        result = AnalysisResult(sentiment_score=10.0)
        assert result.get_sentiment_emoji() == "🔵"

    def test_has_critical_signals(self):
        """Test critical signal detection."""
        from src.analysis.analyzer import AnalysisResult

        # No critical signals
        result = AnalysisResult(churn_risks=[{"severity": "low"}])
        assert result.has_critical_signals() is False

        # Has critical signals
        result = AnalysisResult(churn_risks=[{"severity": "high"}])
        assert result.has_critical_signals() is True

    def test_to_dict(self):
        """Test conversion to dictionary."""
        from src.analysis.analyzer import AnalysisResult

        result = AnalysisResult(
            sentiment_score=7.5,
            executive_summary="Test summary",
            growth_signals=[{"signal": "Test"}],
        )

        data = result.to_dict()

        assert data["sentiment_score"] == 7.5
        assert data["executive_summary"] == "Test summary"
        assert len(data["growth_signals"]) == 1
