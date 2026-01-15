"""AI-powered call transcript analyzer using Claude."""

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict, Any

import anthropic

from .prompts import AnalysisPrompts

logger = logging.getLogger(__name__)


@dataclass
class AnalysisResult:
    """Result of call analysis."""

    # Core metrics
    sentiment_score: float = 5.0
    sentiment_explanation: str = ""
    executive_summary: str = ""

    # Signals
    growth_signals: List[Dict[str, Any]] = field(default_factory=list)
    churn_risks: List[Dict[str, Any]] = field(default_factory=list)

    # Action items
    action_items: List[Dict[str, Any]] = field(default_factory=list)

    # DAS Pillar alignment
    pillar_alignment: Dict[str, Any] = field(default_factory=dict)

    # Client insights
    client_priorities: List[Dict[str, Any]] = field(default_factory=list)
    key_moments: List[Dict[str, Any]] = field(default_factory=list)

    # Relationship
    relationship_health: Dict[str, Any] = field(default_factory=dict)
    recommended_follow_ups: List[str] = field(default_factory=list)

    # Full raw analysis
    full_analysis: Dict[str, Any] = field(default_factory=dict)

    # Metadata
    analyzed_at: datetime = field(default_factory=datetime.utcnow)
    model_used: str = ""
    error: Optional[str] = None

    def get_sentiment_emoji(self) -> str:
        """Get emoji based on sentiment score."""
        if self.sentiment_score <= 3:
            return "🔴"
        elif self.sentiment_score <= 6:
            return "🟡"
        elif self.sentiment_score <= 9:
            return "🟢"
        else:
            return "🔵"

    def has_critical_signals(self) -> bool:
        """Check if there are any critical churn signals."""
        for risk in self.churn_risks:
            if risk.get("severity") == "high":
                return True
        return False

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage."""
        return {
            "sentiment_score": self.sentiment_score,
            "sentiment_explanation": self.sentiment_explanation,
            "executive_summary": self.executive_summary,
            "growth_signals": self.growth_signals,
            "churn_risks": self.churn_risks,
            "action_items": self.action_items,
            "pillar_alignment": self.pillar_alignment,
            "client_priorities": self.client_priorities,
            "key_moments": self.key_moments,
            "relationship_health": self.relationship_health,
            "recommended_follow_ups": self.recommended_follow_ups,
            "analyzed_at": self.analyzed_at.isoformat(),
            "model_used": self.model_used,
        }


class CallAnalyzer:
    """
    AI-powered analyzer for call transcripts.

    Uses Claude to analyze transcripts and extract business intelligence.
    """

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-20250514"):
        """
        Initialize the analyzer.

        Args:
            api_key: Anthropic API key
            model: Claude model to use
        """
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model
        self.prompts = AnalysisPrompts()

    def _call_claude(
        self,
        prompt: str,
        max_tokens: int = 4096,
        temperature: float = 0.3,
    ) -> str:
        """
        Make a call to Claude API.

        Args:
            prompt: The prompt to send
            max_tokens: Maximum tokens in response
            temperature: Sampling temperature

        Returns:
            Claude's response text
        """
        try:
            message = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                temperature=temperature,
                messages=[{"role": "user", "content": prompt}],
            )
            return message.content[0].text

        except Exception as e:
            logger.error(f"Claude API call failed: {e}")
            raise

    def _parse_json_response(self, response: str) -> Dict[str, Any]:
        """
        Parse JSON from Claude's response.

        Handles cases where JSON is wrapped in markdown code blocks.

        Args:
            response: Raw response text

        Returns:
            Parsed JSON dict
        """
        text = response.strip()

        # Remove markdown code blocks if present
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]

        if text.endswith("```"):
            text = text[:-3]

        text = text.strip()

        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            logger.debug(f"Raw response: {response[:500]}")
            raise ValueError(f"Invalid JSON response: {e}")

    def analyze_call(
        self,
        transcript: str,
        account_name: str,
        participants: List[Dict[str, Any]],
        call_title: str = "",
        previous_calls_summary: str = "",
    ) -> AnalysisResult:
        """
        Perform full analysis of a call transcript.

        Args:
            transcript: Full transcript text
            account_name: Name of the client account
            participants: List of participant dicts
            call_title: Title of the call
            previous_calls_summary: Summary of previous calls

        Returns:
            AnalysisResult with all extracted intelligence
        """
        result = AnalysisResult(model_used=self.model)

        # Format participants for prompt
        participants_str = "\n".join([
            f"- {p.get('name', 'Unknown')} ({p.get('role', 'Unknown role')})"
            for p in participants
        ])

        # Generate and send prompt
        prompt = self.prompts.get_full_analysis_prompt(
            transcript=transcript,
            account_name=account_name,
            participants=participants_str,
            call_title=call_title,
            previous_calls_summary=previous_calls_summary,
        )

        try:
            response = self._call_claude(prompt, max_tokens=4096)
            analysis = self._parse_json_response(response)

            # Populate result
            result.sentiment_score = analysis.get("sentiment_score", 5.0)
            result.sentiment_explanation = analysis.get("sentiment_explanation", "")
            result.executive_summary = analysis.get("executive_summary", "")
            result.growth_signals = analysis.get("growth_signals", [])
            result.churn_risks = analysis.get("churn_risks", [])
            result.action_items = analysis.get("action_items", [])
            result.pillar_alignment = analysis.get("pillar_alignment", {})
            result.client_priorities = analysis.get("client_priorities", [])
            result.key_moments = analysis.get("key_moments", [])
            result.relationship_health = analysis.get(
                "relationship_health_indicators", {}
            )
            result.recommended_follow_ups = analysis.get("recommended_follow_ups", [])
            result.full_analysis = analysis

        except Exception as e:
            logger.error(f"Call analysis failed: {e}")
            result.error = str(e)

        return result

    def quick_sentiment(self, transcript: str) -> Dict[str, Any]:
        """
        Get quick sentiment analysis of a transcript.

        Args:
            transcript: Transcript text (will be truncated if too long)

        Returns:
            Dict with score and explanation
        """
        # Truncate if needed
        truncated = transcript[:10000] if len(transcript) > 10000 else transcript

        prompt = self.prompts.get_quick_sentiment_prompt(truncated)

        try:
            response = self._call_claude(prompt, max_tokens=200, temperature=0.1)
            return self._parse_json_response(response)
        except Exception as e:
            logger.error(f"Quick sentiment analysis failed: {e}")
            return {"score": 5.0, "explanation": f"Analysis failed: {e}"}

    def detect_account(
        self,
        transcript: str,
        known_accounts: List[str],
    ) -> Dict[str, Any]:
        """
        Detect which account a call is about.

        Args:
            transcript: Transcript text
            known_accounts: List of known account names

        Returns:
            Dict with detected account info
        """
        prompt = self.prompts.get_account_detection_prompt(
            transcript=transcript[:3000],
            known_accounts=known_accounts,
        )

        try:
            response = self._call_claude(prompt, max_tokens=300, temperature=0.1)
            return self._parse_json_response(response)
        except Exception as e:
            logger.error(f"Account detection failed: {e}")
            return {
                "account_name": None,
                "confidence": 0.0,
                "brand_category": "Other",
                "evidence": f"Detection failed: {e}",
            }

    def classify_participants(
        self,
        participants: List[str],
        das_team_domains: List[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Classify participants as DAS team or client.

        Args:
            participants: List of participant names/emails
            das_team_domains: Email domains for DAS team

        Returns:
            List of classified participant dicts
        """
        prompt = self.prompts.get_participant_classification_prompt(
            participants=participants,
            das_team_domains=das_team_domains,
        )

        try:
            response = self._call_claude(prompt, max_tokens=500, temperature=0.1)
            return self._parse_json_response(response)
        except Exception as e:
            logger.error(f"Participant classification failed: {e}")
            # Return basic classification
            return [
                {"name": p, "is_das_team": False, "role": "Unknown"}
                for p in participants
            ]

    def generate_daily_digest(
        self,
        calls_summary: str,
        churn_risks: str,
        growth_opportunities: str,
        weekly_patterns: str,
    ) -> str:
        """
        Generate the daily digest message.

        Args:
            calls_summary: Summary of yesterday's calls
            churn_risks: Identified churn risks
            growth_opportunities: Identified growth opportunities
            weekly_patterns: Weekly patterns

        Returns:
            Formatted Slack message
        """
        prompt = self.prompts.get_daily_digest_prompt(
            calls_summary=calls_summary,
            churn_risks=churn_risks,
            growth_opportunities=growth_opportunities,
            weekly_patterns=weekly_patterns,
        )

        try:
            response = self._call_claude(prompt, max_tokens=2000, temperature=0.4)
            return response.strip()
        except Exception as e:
            logger.error(f"Daily digest generation failed: {e}")
            return f"⚠️ Daily digest generation failed: {e}"
