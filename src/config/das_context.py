"""DAS Audience Development specific context and signals."""

from dataclasses import dataclass, field
from typing import List


@dataclass
class DASContext:
    """
    DAS Audience Development business context for AI analysis.

    DAS is an audience monetization agency serving CPG, wellness, and luxury brands.
    """

    # Company Identity
    company_name: str = "DAS Audience Development"
    tagline: str = "Audience Monetization Agency"

    # Ideal Customer Profile (ICP)
    icp_min_revenue: int = 50_000_000  # $50M+
    icp_min_ad_spend: int = 250_000  # $250K+ monthly

    # Brand Categories Served
    brand_categories: List[str] = field(
        default_factory=lambda: ["CPG", "Wellness", "Luxury"]
    )

    # The Three Pillars
    pillars: dict = field(
        default_factory=lambda: {
            "Data": {
                "description": "Intelligence - Data-driven insights and analytics",
                "keywords": [
                    "data",
                    "analytics",
                    "insights",
                    "reporting",
                    "attribution",
                    "measurement",
                    "first-party data",
                    "audience data",
                    "customer data platform",
                    "CDP",
                ],
            },
            "Demand": {
                "description": "Creative - Content and creative services",
                "keywords": [
                    "creative",
                    "content",
                    "assets",
                    "video",
                    "copy",
                    "design",
                    "campaign",
                    "messaging",
                    "brand",
                    "storytelling",
                ],
            },
            "Distribution": {
                "description": "Placement - Media buying and channel strategy",
                "keywords": [
                    "media",
                    "placement",
                    "channels",
                    "programmatic",
                    "social",
                    "paid",
                    "reach",
                    "impressions",
                    "spend",
                    "budget",
                ],
            },
        }
    )

    # Growth Signals - Indicators of upsell/expansion opportunity
    growth_signals: List[dict] = field(
        default_factory=lambda: [
            {
                "signal": "New channel expansion",
                "keywords": [
                    "new channels",
                    "expand",
                    "tiktok",
                    "connected tv",
                    "ctv",
                    "podcast",
                    "influencer",
                    "retail media",
                    "amazon",
                ],
                "weight": 0.9,
            },
            {
                "signal": "Budget increase discussion",
                "keywords": [
                    "increase budget",
                    "more spend",
                    "scale up",
                    "double down",
                    "invest more",
                    "q2 budget",
                    "next quarter",
                ],
                "weight": 1.0,
            },
            {
                "signal": "New product launch",
                "keywords": [
                    "new product",
                    "launch",
                    "launching",
                    "new sku",
                    "product line",
                    "expansion",
                ],
                "weight": 0.8,
            },
            {
                "signal": "Attribution concerns (opportunity)",
                "keywords": [
                    "attribution",
                    "can't track",
                    "measurement",
                    "prove roi",
                    "incrementality",
                ],
                "weight": 0.7,
            },
            {
                "signal": "Competitor dissatisfaction",
                "keywords": [
                    "not happy with",
                    "switching from",
                    "previous agency",
                    "looking for better",
                ],
                "weight": 0.8,
            },
            {
                "signal": "Positive performance feedback",
                "keywords": [
                    "great results",
                    "exceeded",
                    "impressed",
                    "love the",
                    "amazing job",
                    "killing it",
                ],
                "weight": 0.6,
            },
        ]
    )

    # Churn Signals - Indicators of potential client loss
    churn_signals: List[dict] = field(
        default_factory=lambda: [
            {
                "signal": "Budget cuts",
                "keywords": [
                    "cut budget",
                    "reduce spend",
                    "pulling back",
                    "less budget",
                    "cost cutting",
                    "tighten",
                ],
                "weight": 1.0,
            },
            {
                "signal": "Leadership changes",
                "keywords": [
                    "new cmo",
                    "new vp",
                    "leadership change",
                    "reorg",
                    "restructuring",
                    "new marketing lead",
                ],
                "weight": 0.8,
            },
            {
                "signal": "In-house consideration",
                "keywords": [
                    "in-house",
                    "bring internal",
                    "hire internally",
                    "build team",
                    "own team",
                ],
                "weight": 0.9,
            },
            {
                "signal": "Competitor mentions",
                "keywords": [
                    "other agencies",
                    "competitor",
                    "shopping around",
                    "rfp",
                    "pitch",
                    "alternatives",
                ],
                "weight": 0.9,
            },
            {
                "signal": "Renewal hesitation",
                "keywords": [
                    "renewal",
                    "contract end",
                    "renegotiate",
                    "think about it",
                    "not sure about continuing",
                ],
                "weight": 1.0,
            },
            {
                "signal": "Performance concerns",
                "keywords": [
                    "not seeing results",
                    "underperforming",
                    "disappointed",
                    "expected more",
                    "missing targets",
                ],
                "weight": 0.9,
            },
            {
                "signal": "Communication issues",
                "keywords": [
                    "haven't heard",
                    "slow response",
                    "waiting for",
                    "lack of updates",
                    "communication",
                ],
                "weight": 0.6,
            },
            {
                "signal": "Scope reduction",
                "keywords": [
                    "reduce scope",
                    "fewer channels",
                    "pause",
                    "hold off",
                    "scale back",
                ],
                "weight": 0.8,
            },
        ]
    )

    def get_analysis_prompt_context(self) -> str:
        """Generate context string for AI analysis prompts."""
        pillars_text = "\n".join(
            [
                f"  - {name}: {info['description']}"
                for name, info in self.pillars.items()
            ]
        )

        growth_text = "\n".join(
            [f"  - {s['signal']}" for s in self.growth_signals]
        )

        churn_text = "\n".join(
            [f"  - {s['signal']}" for s in self.churn_signals]
        )

        return f"""
COMPANY CONTEXT:
{self.company_name} is an audience monetization agency serving {', '.join(self.brand_categories)} brands.

IDEAL CUSTOMER PROFILE:
- Established brands with ${self.icp_min_revenue:,}+ annual revenue
- ${self.icp_min_ad_spend:,}+ monthly advertising spend

THREE SERVICE PILLARS:
{pillars_text}

GROWTH SIGNALS TO IDENTIFY:
{growth_text}

CHURN RISK SIGNALS TO IDENTIFY:
{churn_text}
"""


# Singleton instance
DAS_CONTEXT = DASContext()
