"""Fireflies.ai API client for fetching call transcripts."""

import logging
from datetime import datetime
from typing import Optional, List, Dict, Any

import requests

logger = logging.getLogger(__name__)


class FirefliesClient:
    """
    Client for interacting with Fireflies.ai GraphQL API.

    Fireflies.ai provides meeting transcription and analysis.
    API Documentation: https://docs.fireflies.ai/
    """

    GRAPHQL_ENDPOINT = "https://api.fireflies.ai/graphql"

    def __init__(self, api_key: str):
        """
        Initialize Fireflies client.

        Args:
            api_key: Fireflies.ai API key
        """
        self.api_key = api_key
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

    def _execute_query(self, query: str, variables: Optional[Dict] = None) -> Dict:
        """Execute a GraphQL query."""
        payload = {"query": query}
        if variables:
            payload["variables"] = variables

        try:
            response = requests.post(
                self.GRAPHQL_ENDPOINT,
                json=payload,
                headers=self.headers,
                timeout=30,
            )
            response.raise_for_status()
            result = response.json()

            if "errors" in result:
                logger.error(f"GraphQL errors: {result['errors']}")
                raise Exception(f"GraphQL errors: {result['errors']}")

            return result.get("data", {})

        except requests.exceptions.RequestException as e:
            logger.error(f"Fireflies API request failed: {e}")
            raise

    def get_transcripts(
        self,
        limit: int = 20,
        skip: int = 0,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
    ) -> List[Dict[str, Any]]:
        """
        Fetch list of transcripts.

        Args:
            limit: Number of transcripts to fetch
            skip: Number to skip (for pagination)
            from_date: Filter transcripts from this date
            to_date: Filter transcripts until this date

        Returns:
            List of transcript metadata
        """
        query = """
        query Transcripts($limit: Int, $skip: Int) {
            transcripts(limit: $limit, skip: $skip) {
                id
                title
                date
                duration
                organizer_email
                participants
                transcript_url
                audio_url
                video_url
            }
        }
        """

        variables = {"limit": limit, "skip": skip}
        result = self._execute_query(query, variables)

        transcripts = result.get("transcripts", [])

        # Filter by date if specified
        if from_date or to_date:
            filtered = []
            for t in transcripts:
                t_date = datetime.fromtimestamp(t.get("date", 0) / 1000)
                if from_date and t_date < from_date:
                    continue
                if to_date and t_date > to_date:
                    continue
                filtered.append(t)
            transcripts = filtered

        return transcripts

    def get_transcript_by_id(self, transcript_id: str) -> Optional[Dict[str, Any]]:
        """
        Fetch a specific transcript by ID with full details.

        Args:
            transcript_id: Fireflies transcript ID

        Returns:
            Full transcript data including text
        """
        query = """
        query Transcript($transcriptId: String!) {
            transcript(id: $transcriptId) {
                id
                title
                date
                duration
                organizer_email
                participants
                transcript_url
                audio_url
                video_url
                sentences {
                    index
                    speaker_id
                    speaker_name
                    text
                    raw_text
                    start_time
                    end_time
                }
                summary {
                    keywords
                    action_items
                    outline
                    shorthand_bullet
                    overview
                    bullet_gist
                }
            }
        }
        """

        variables = {"transcriptId": transcript_id}
        result = self._execute_query(query, variables)
        return result.get("transcript")

    def get_recent_transcripts(
        self,
        minutes: int = 15,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """
        Get transcripts from the last N minutes.

        Used for polling to catch new transcripts.

        Args:
            minutes: Look back this many minutes
            limit: Maximum number to return

        Returns:
            List of recent transcripts
        """
        from_date = datetime.utcnow().timestamp() - (minutes * 60)

        transcripts = self.get_transcripts(limit=limit)

        # Filter to only recent ones
        recent = []
        for t in transcripts:
            t_timestamp = t.get("date", 0) / 1000  # Fireflies uses milliseconds
            if t_timestamp >= from_date:
                recent.append(t)

        return recent

    def get_transcript_text(self, transcript_id: str) -> str:
        """
        Get the full transcript text for a meeting.

        Args:
            transcript_id: Fireflies transcript ID

        Returns:
            Formatted transcript text
        """
        transcript = self.get_transcript_by_id(transcript_id)
        if not transcript:
            return ""

        sentences = transcript.get("sentences", [])
        if not sentences:
            return ""

        # Format transcript with speaker names
        lines = []
        current_speaker = None

        for sentence in sentences:
            speaker = sentence.get("speaker_name", "Unknown")
            text = sentence.get("text", "")

            if speaker != current_speaker:
                if lines:
                    lines.append("")  # Add blank line between speakers
                lines.append(f"**{speaker}:**")
                current_speaker = speaker

            lines.append(text)

        return "\n".join(lines)

    def search_transcripts(
        self,
        account_name: str,
        limit: int = 20,
    ) -> List[Dict[str, Any]]:
        """
        Search transcripts by account name in title or participants.

        Args:
            account_name: Account/company name to search for
            limit: Maximum number to return

        Returns:
            List of matching transcripts
        """
        # Get recent transcripts
        transcripts = self.get_transcripts(limit=100)

        # Filter by account name in title or participants
        matches = []
        account_lower = account_name.lower()

        for t in transcripts:
            title = (t.get("title") or "").lower()
            participants = t.get("participants", []) or []

            # Check title
            if account_lower in title:
                matches.append(t)
                continue

            # Check participants
            for p in participants:
                if account_lower in p.lower():
                    matches.append(t)
                    break

        return matches[:limit]

    def get_user_info(self) -> Dict[str, Any]:
        """
        Get information about the authenticated user.

        Returns:
            User information
        """
        query = """
        query User {
            user {
                user_id
                email
                name
                integrations
                minutes_consumed
                is_admin
            }
        }
        """

        result = self._execute_query(query)
        return result.get("user", {})

    def validate_api_key(self) -> bool:
        """
        Validate the API key by making a test request.

        Returns:
            True if API key is valid
        """
        try:
            user = self.get_user_info()
            return bool(user.get("user_id"))
        except Exception as e:
            logger.error(f"API key validation failed: {e}")
            return False


def parse_fireflies_transcript(transcript_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Parse Fireflies transcript data into a standardized format.

    Args:
        transcript_data: Raw transcript data from Fireflies

    Returns:
        Standardized transcript dict
    """
    # Extract participants
    participants = []
    raw_participants = transcript_data.get("participants", []) or []

    for p in raw_participants:
        if isinstance(p, str):
            participants.append({
                "name": p,
                "email": p if "@" in p else None,
            })
        elif isinstance(p, dict):
            participants.append(p)

    # Build full transcript text
    sentences = transcript_data.get("sentences", [])
    transcript_text = ""

    if sentences:
        lines = []
        current_speaker = None

        for sentence in sentences:
            speaker = sentence.get("speaker_name", "Unknown")
            text = sentence.get("text", "")

            if speaker != current_speaker:
                if lines:
                    lines.append("")
                lines.append(f"{speaker}:")
                current_speaker = speaker

            lines.append(f"  {text}")

        transcript_text = "\n".join(lines)

    # Get summary if available
    summary = transcript_data.get("summary", {}) or {}

    # Parse date
    date_ms = transcript_data.get("date", 0)
    call_date = datetime.fromtimestamp(date_ms / 1000) if date_ms else datetime.utcnow()

    return {
        "fireflies_id": transcript_data.get("id"),
        "title": transcript_data.get("title", "Untitled Call"),
        "call_date": call_date,
        "duration_minutes": transcript_data.get("duration", 0),
        "participants": participants,
        "transcript": transcript_text,
        "transcript_url": transcript_data.get("transcript_url"),
        "recording_url": transcript_data.get("audio_url") or transcript_data.get("video_url"),
        "keywords": summary.get("keywords", []),
        "action_items": summary.get("action_items", []),
        "overview": summary.get("overview", ""),
    }
