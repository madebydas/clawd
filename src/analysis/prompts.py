"""Prompts for AI analysis of call transcripts."""

from src.config.das_context import DAS_CONTEXT


class AnalysisPrompts:
    """Collection of prompts for call analysis."""

    @staticmethod
    def get_full_analysis_prompt(
        transcript: str,
        account_name: str,
        participants: str,
        call_title: str,
        previous_calls_summary: str = "",
    ) -> str:
        """
        Generate the main analysis prompt for a call transcript.

        Args:
            transcript: Full call transcript text
            account_name: Name of the client account
            participants: Formatted participant list
            call_title: Title of the call
            previous_calls_summary: Summary of previous calls with this account

        Returns:
            Formatted prompt string
        """
        context = DAS_CONTEXT.get_analysis_prompt_context()

        previous_context = ""
        if previous_calls_summary:
            previous_context = f"""
PREVIOUS CALL HISTORY:
{previous_calls_summary}

Use this history to identify trends and changes in the relationship.
"""

        return f"""You are an expert business analyst for {DAS_CONTEXT.company_name}, an audience monetization agency.

Analyze the following client call transcript and provide a comprehensive assessment.

{context}

CALL DETAILS:
- Account: {account_name}
- Call Title: {call_title}
- Participants: {participants}
{previous_context}

TRANSCRIPT:
{transcript}

---

Provide your analysis in the following JSON format:

{{
    "sentiment_score": <number 1-10>,
    "sentiment_explanation": "<brief explanation of sentiment rating>",
    "executive_summary": "<3-4 sentence summary of the call, focusing on key outcomes and implications>",
    "growth_signals": [
        {{
            "signal": "<type of growth signal>",
            "evidence": "<quote or description from transcript>",
            "opportunity": "<specific upsell or expansion opportunity>",
            "confidence": <0.0-1.0>
        }}
    ],
    "churn_risks": [
        {{
            "signal": "<type of churn risk>",
            "evidence": "<quote or description from transcript>",
            "severity": "<low/medium/high>",
            "recommended_action": "<what DAS should do>"
        }}
    ],
    "action_items": [
        {{
            "description": "<what was promised or needs to be done>",
            "assignee": "<who is responsible, if mentioned>",
            "deadline_text": "<when it's due, if mentioned>",
            "priority": "<low/medium/high>"
        }}
    ],
    "pillar_alignment": {{
        "data": {{
            "mentions": ["<relevant quotes about data/analytics>"],
            "opportunities": "<opportunities in this pillar>",
            "score": <1-10 alignment score>
        }},
        "demand": {{
            "mentions": ["<relevant quotes about creative/content>"],
            "opportunities": "<opportunities in this pillar>",
            "score": <1-10 alignment score>
        }},
        "distribution": {{
            "mentions": ["<relevant quotes about media/placement>"],
            "opportunities": "<opportunities in this pillar>",
            "score": <1-10 alignment score>
        }}
    }},
    "client_priorities": [
        {{
            "priority": "<what the client cares about>",
            "das_alignment": "<how well DAS addresses this>",
            "gap": "<any gap between priority and DAS delivery>"
        }}
    ],
    "key_moments": [
        {{
            "timestamp": "<approximate location in call if available>",
            "speaker": "<who said it>",
            "quote": "<important quote>",
            "significance": "<why this matters>"
        }}
    ],
    "relationship_health_indicators": {{
        "engagement_level": "<high/medium/low>",
        "trust_indicators": ["<signs of trust or distrust>"],
        "communication_quality": "<assessment of how well parties communicated>"
    }},
    "recommended_follow_ups": [
        "<specific follow-up action for DAS team>"
    ]
}}

Be specific and cite evidence from the transcript. Focus on actionable intelligence.
If certain information is not available in the transcript, use null or empty arrays.
"""

    @staticmethod
    def get_daily_digest_prompt(
        calls_summary: str,
        churn_risks: str,
        growth_opportunities: str,
        weekly_patterns: str,
    ) -> str:
        """
        Generate prompt for daily digest creation.

        Args:
            calls_summary: Summary of yesterday's calls
            churn_risks: Identified churn risks
            growth_opportunities: Identified growth opportunities
            weekly_patterns: Pattern recognition from the week

        Returns:
            Formatted prompt string
        """
        return f"""You are creating a daily intelligence digest for the leadership team at {DAS_CONTEXT.company_name}.

Generate a concise, actionable digest based on the following information.

YESTERDAY'S CALLS:
{calls_summary}

CHURN RISKS IDENTIFIED:
{churn_risks}

GROWTH OPPORTUNITIES:
{growth_opportunities}

WEEKLY PATTERNS:
{weekly_patterns}

---

Create a Slack-formatted digest with the following structure:

1. **🚨 Accounts Requiring Immediate Attention** (churn risks, sorted by severity)
2. **📈 Growth Opportunities** (upsell potential, new channel interest)
3. **📊 Yesterday's Call Summary** (quick stats and highlights)
4. **🔍 Weekly Patterns** (recurring themes across multiple clients)
5. **✅ Key Action Items** (most important follow-ups)

Guidelines:
- Be concise - leadership should scan this in 2 minutes
- Prioritize by: churn risk > growth opportunity > routine
- Use emoji indicators: 🔴 critical, 🟡 monitor, 🟢 positive
- Include specific account names
- End with clear next steps

Return the formatted Slack message as plain text with Slack markdown formatting.
"""

    @staticmethod
    def get_quick_sentiment_prompt(transcript: str) -> str:
        """
        Generate a quick sentiment analysis prompt.

        Args:
            transcript: Call transcript text

        Returns:
            Formatted prompt string
        """
        return f"""Analyze the sentiment of this client call transcript.

TRANSCRIPT:
{transcript}

---

Return ONLY a JSON object:
{{
    "score": <number 1-10>,
    "explanation": "<one sentence explanation>"
}}

Scoring guide:
- 1-3: Negative (frustration, complaints, churn signals)
- 4-6: Neutral (routine updates, no strong signals)
- 7-9: Positive (satisfaction, growth interest, strong engagement)
- 10: Exceptional (strong advocacy, major expansion)
"""

    @staticmethod
    def get_account_detection_prompt(transcript: str, known_accounts: list) -> str:
        """
        Generate prompt to detect which account a call is about.

        Args:
            transcript: Call transcript text
            known_accounts: List of known account names

        Returns:
            Formatted prompt string
        """
        accounts_list = "\n".join([f"- {a}" for a in known_accounts])

        return f"""Identify which client account this call is about.

KNOWN ACCOUNTS:
{accounts_list}

TRANSCRIPT EXCERPT:
{transcript[:3000]}

---

Return ONLY a JSON object:
{{
    "account_name": "<detected account name or null if unknown>",
    "confidence": <0.0-1.0>,
    "brand_category": "<CPG/Wellness/Luxury/Other>",
    "evidence": "<why you think this is the account>"
}}

If the account is not in the known list but you can identify the company name, return the new name.
"""

    @staticmethod
    def get_participant_classification_prompt(
        participants: list,
        das_team_domains: list = None,
    ) -> str:
        """
        Generate prompt to classify participants as DAS team or client.

        Args:
            participants: List of participant names/emails
            das_team_domains: List of email domains for DAS team

        Returns:
            Formatted prompt string
        """
        das_domains = das_team_domains or ["dasaudiencedev.com", "das.agency"]
        participants_str = "\n".join([f"- {p}" for p in participants])
        domains_str = ", ".join(das_domains)

        return f"""Classify call participants as either DAS team members or client contacts.

DAS TEAM EMAIL DOMAINS: {domains_str}

PARTICIPANTS:
{participants_str}

---

Return ONLY a JSON array:
[
    {{
        "name": "<participant name>",
        "email": "<email if available>",
        "is_das_team": <true/false>,
        "role": "<estimated role>",
        "company": "<company name>"
    }}
]
"""
