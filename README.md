# Account Intelligence Monitor

Internal tool for **DAS Audience Development** to monitor client calls and generate actionable intelligence reports.

## Overview

The Account Intelligence Monitor automatically processes call transcripts from Fireflies.ai, analyzes them using AI (Claude), and posts summaries to Slack. It helps leadership stay informed about account health, growth opportunities, and churn risks.

### Key Features

- **Automatic Call Processing**: Integrates with Fireflies.ai to process call transcripts within 15 minutes
- **AI-Powered Analysis**: Uses Claude to analyze sentiment, detect signals, and extract action items
- **Slack Integration**: Posts formatted summaries to `#das-leadership-intel`
- **Daily Digest**: Automated morning briefing at 8 AM EST
- **Web Dashboard**: Password-protected dashboard for detailed call breakdowns

## Architecture

```
account-intelligence-monitor/
├── main.py                 # Application entry point
├── src/
│   ├── config/            # Settings and DAS business context
│   ├── database/          # SQLite models and repository
│   ├── fireflies/         # Fireflies.ai API integration
│   ├── analysis/          # AI analysis engine (Claude)
│   ├── slack_bot/         # Slack Bolt integration
│   ├── dashboard/         # Streamlit web dashboard
│   └── scheduler/         # Periodic task scheduler
├── requirements.txt
└── .env.example
```

## Quick Start

### 1. Prerequisites

- Python 3.10+
- Fireflies.ai account with API access
- Slack workspace with bot permissions
- Anthropic API key (Claude)

### 2. Installation

```bash
# Clone the repository
git clone <repository-url>
cd account-intelligence-monitor

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configuration

Copy the environment template and fill in your credentials:

```bash
cp .env.example .env
```

Edit `.env` with your API keys and settings (see Configuration section below).

### 4. Running the Application

**Start all services (scheduler + webhook server):**
```bash
python main.py
```

**Start only the scheduler:**
```bash
python main.py --scheduler-only
```

**Start only the webhook server:**
```bash
python main.py --webhook-only --webhook-port 5000
```

**Start the dashboard:**
```bash
streamlit run src/dashboard/app.py
```

**One-off commands:**
```bash
# Generate daily digest immediately
python main.py --digest-now

# Process calls from the last 60 minutes
python main.py --process-calls 60

# Validate configuration
python main.py --validate-only
```

## Configuration

### Required Environment Variables

| Variable | Description |
|----------|-------------|
| `FIREFLIES_API_KEY` | Your Fireflies.ai API key |
| `SLACK_BOT_TOKEN` | Slack bot OAuth token (xoxb-...) |
| `SLACK_SIGNING_SECRET` | Slack app signing secret |
| `SLACK_CHANNEL_ID` | Channel ID for `#das-leadership-intel` |
| `ANTHROPIC_API_KEY` | Anthropic API key for Claude |

### Optional Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `SLACK_APP_TOKEN` | - | For Socket Mode (xapp-...) |
| `FIREFLIES_WEBHOOK_SECRET` | - | Webhook signature verification |
| `DATABASE_URL` | `sqlite:///./account_intel.db` | Database connection string |
| `DASHBOARD_PASSWORD` | `das-intel-2024` | Dashboard login password |
| `DASHBOARD_BASE_URL` | `http://localhost:8501` | Base URL for dashboard links |
| `DAILY_DIGEST_HOUR` | `8` | Hour for daily digest (EST) |
| `DAILY_DIGEST_MINUTE` | `0` | Minute for daily digest |
| `CALL_PROCESSING_INTERVAL_MINUTES` | `15` | How often to check for new calls |
| `TIMEZONE` | `America/New_York` | Timezone for scheduling |

## Slack App Setup

### 1. Create a Slack App

1. Go to [api.slack.com/apps](https://api.slack.com/apps)
2. Click "Create New App" > "From scratch"
3. Name it "Account Intelligence Monitor"
4. Select your workspace

### 2. Configure Bot Permissions

Under **OAuth & Permissions**, add these scopes:

**Bot Token Scopes:**
- `chat:write` - Post messages
- `channels:read` - Read channel info
- `reactions:write` - Add reactions
- `commands` - Slash commands (optional)

### 3. Install to Workspace

1. Click "Install to Workspace"
2. Copy the **Bot User OAuth Token** (starts with `xoxb-`)
3. Invite the bot to `#das-leadership-intel`

### 4. Get Signing Secret

Under **Basic Information**, copy the **Signing Secret**.

### 5. Get Channel ID

Right-click on `#das-leadership-intel` > "View channel details" > Copy the Channel ID at the bottom.

## Fireflies.ai Setup

### 1. Get API Key

1. Log in to [Fireflies.ai](https://fireflies.ai)
2. Go to Settings > Integrations
3. Generate an API key

### 2. Configure Webhook (Optional)

For real-time processing, set up a webhook:

1. In Fireflies settings, add webhook URL: `https://your-server.com/webhook/fireflies`
2. Copy the webhook secret for signature verification

## Dashboard Usage

The dashboard is password-protected. Default password: `das-intel-2024`

### Pages

- **Recent Calls**: View all processed calls with sentiment scores
- **Accounts**: Overview of all client accounts and health metrics
- **Daily Digests**: Historical digest messages
- **Settings**: View current configuration

### Call Detail View

Click on any call to see:
- Full sentiment analysis
- Growth signals with evidence
- Churn risks with recommendations
- DAS Pillars alignment scores
- Action items
- Key moments from the transcript
- Relationship health trend
- Full transcript

## Slack Message Format

### Call Summary

Each processed call posts a message with:
- Account name & brand category (CPG/Wellness/Luxury)
- Participants (DAS team + client contacts)
- Sentiment score with color coding
- Executive summary
- Growth signals
- Churn risks
- Action items
- Link to detailed breakdown

### Daily Digest (8 AM EST)

- Accounts requiring immediate attention
- Growth opportunities
- Yesterday's call summary
- Weekly patterns
- Key action items

## DAS Business Context

The AI analysis is tuned for DAS's specific business:

### Brand Categories
- CPG (Consumer Packaged Goods)
- Wellness
- Luxury

### Three Pillars
- **Data**: Intelligence, analytics, attribution
- **Demand**: Creative, content, assets
- **Distribution**: Media, placement, channels

### Growth Signals Detected
- New channel expansion interest
- Budget increase discussions
- New product launches
- Attribution concerns (opportunity)
- Competitor dissatisfaction

### Churn Risks Detected
- Budget cuts
- Leadership changes
- In-house considerations
- Competitor mentions
- Renewal hesitation
- Performance concerns
- Scope reduction

## Troubleshooting

### Common Issues

**Slack messages not posting:**
- Verify bot is invited to the channel
- Check `SLACK_CHANNEL_ID` is correct
- Ensure bot has `chat:write` permission

**Fireflies not connecting:**
- Validate API key with `python main.py --validate-only`
- Check Fireflies subscription includes API access

**Dashboard not loading:**
- Ensure database file exists
- Check `DATABASE_URL` path is correct

**Analysis quality issues:**
- Verify `ANTHROPIC_API_KEY` is valid
- Check for transcript quality from Fireflies

### Logs

All operations are logged to stdout. For debugging:

```bash
# Set debug mode
export DEBUG=true
python main.py
```

## Development

### Project Structure

```
src/
├── config/
│   ├── settings.py      # Pydantic settings
│   └── das_context.py   # DAS business context
├── database/
│   ├── models.py        # SQLAlchemy models
│   └── repository.py    # Database operations
├── fireflies/
│   ├── client.py        # GraphQL API client
│   └── webhook.py       # Webhook handler
├── analysis/
│   ├── analyzer.py      # AI analysis engine
│   └── prompts.py       # Claude prompts
├── slack_bot/
│   ├── bot.py           # Slack Bolt app
│   └── messages.py      # Block Kit formatters
├── dashboard/
│   └── app.py           # Streamlit dashboard
└── scheduler/
    └── tasks.py         # APScheduler tasks
```

### Running Tests

```bash
pytest tests/
```

### Adding New Signal Types

Edit `src/config/das_context.py` to add new growth or churn signals:

```python
growth_signals = [
    {
        "signal": "Your new signal",
        "keywords": ["keyword1", "keyword2"],
        "weight": 0.8,
    },
    # ...
]
```

## Support

For issues or feature requests, contact the engineering team or open an issue in this repository.

---

Built for DAS Audience Development
