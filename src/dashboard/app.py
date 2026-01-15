"""Streamlit dashboard for Account Intelligence Monitor."""

import streamlit as st
from datetime import datetime, timedelta
from typing import Optional
import json

# Note: This module is designed to be run as a Streamlit app
# Run with: streamlit run src/dashboard/app.py


def check_password() -> bool:
    """Check if password is correct for dashboard access."""

    def password_entered():
        """Check password when entered."""
        if st.session_state.get("password") == st.session_state.get("expected_password", "das-intel-2024"):
            st.session_state["authenticated"] = True
            del st.session_state["password"]
        else:
            st.session_state["authenticated"] = False

    if st.session_state.get("authenticated"):
        return True

    st.text_input(
        "Password",
        type="password",
        on_change=password_entered,
        key="password",
    )

    if "authenticated" in st.session_state and not st.session_state["authenticated"]:
        st.error("Incorrect password")

    return False


def render_sentiment_badge(score: float) -> str:
    """Render sentiment score as colored badge."""
    if score <= 3:
        return f"🔴 {score}/10 (Negative)"
    elif score <= 6:
        return f"🟡 {score}/10 (Neutral)"
    elif score <= 9:
        return f"🟢 {score}/10 (Positive)"
    else:
        return f"🔵 {score}/10 (Exceptional)"


def render_call_detail_page(call_id: int, db_repo):
    """Render detailed call breakdown page."""
    from src.database import CallRecord, CallAnalysis

    # Get call and analysis
    call = db_repo.get_call_by_id(call_id)
    if not call:
        st.error(f"Call {call_id} not found")
        return

    analysis = db_repo.get_analysis_for_call(call_id)
    participants = db_repo.get_participants_for_call(call_id)

    # Header
    account_name = call.account.name if call.account else "Unknown Account"
    st.title(f"📞 Call Breakdown: {account_name}")
    st.caption(f"Call Date: {call.call_date.strftime('%B %d, %Y at %I:%M %p')}")

    # Quick stats
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Duration", f"{call.duration_minutes or 0} min")

    with col2:
        if analysis:
            st.metric("Sentiment", render_sentiment_badge(analysis.sentiment_score))
        else:
            st.metric("Sentiment", "Not analyzed")

    with col3:
        if analysis:
            st.metric("Growth Signals", len(analysis.growth_signals or []))
        else:
            st.metric("Growth Signals", "N/A")

    with col4:
        if analysis:
            st.metric("Churn Risks", len(analysis.churn_risks or []))
        else:
            st.metric("Churn Risks", "N/A")

    st.divider()

    # Participants
    st.subheader("👥 Participants")

    das_team = [p for p in participants if p.is_das_team]
    clients = [p for p in participants if not p.is_das_team]

    col1, col2 = st.columns(2)

    with col1:
        st.write("**DAS Team:**")
        for p in das_team:
            st.write(f"- {p.name} ({p.role or 'Team Member'})")
        if not das_team:
            st.write("- Not identified")

    with col2:
        st.write("**Client Contacts:**")
        for p in clients:
            st.write(f"- {p.name} ({p.role or 'Contact'})")
        if not clients:
            st.write("- Not identified")

    st.divider()

    if analysis:
        # Executive Summary
        st.subheader("📝 Executive Summary")
        st.write(analysis.executive_summary)

        st.divider()

        # Two-column layout for signals
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("📈 Growth Signals")
            if analysis.growth_signals:
                for signal in analysis.growth_signals:
                    with st.expander(f"**{signal.get('signal', 'Opportunity')}**"):
                        st.write(f"**Evidence:** {signal.get('evidence', 'N/A')}")
                        st.write(f"**Opportunity:** {signal.get('opportunity', 'N/A')}")
                        confidence = signal.get('confidence', 0)
                        st.progress(confidence, text=f"Confidence: {int(confidence * 100)}%")
            else:
                st.info("No growth signals detected")

        with col2:
            st.subheader("⚠️ Churn Risks")
            if analysis.churn_risks:
                for risk in analysis.churn_risks:
                    severity = risk.get('severity', 'medium')
                    severity_color = {
                        'high': '🔴',
                        'medium': '🟡',
                        'low': '🟢'
                    }.get(severity, '🟡')

                    with st.expander(f"{severity_color} **{risk.get('signal', 'Risk')}** ({severity})"):
                        st.write(f"**Evidence:** {risk.get('evidence', 'N/A')}")
                        st.write(f"**Recommended Action:** {risk.get('recommended_action', 'N/A')}")
            else:
                st.success("No churn risks detected")

        st.divider()

        # DAS Pillars Alignment
        st.subheader("🏛️ DAS Pillars Alignment")

        pillar_data = analysis.pillar_alignment or {}

        col1, col2, col3 = st.columns(3)

        with col1:
            st.write("**📊 Data (Intelligence)**")
            data_pillar = pillar_data.get('data', {})
            score = data_pillar.get('score', 0)
            st.progress(score / 10, text=f"Alignment: {score}/10")
            st.write(f"Opportunities: {data_pillar.get('opportunities', 'N/A')}")

        with col2:
            st.write("**🎨 Demand (Creative)**")
            demand_pillar = pillar_data.get('demand', {})
            score = demand_pillar.get('score', 0)
            st.progress(score / 10, text=f"Alignment: {score}/10")
            st.write(f"Opportunities: {demand_pillar.get('opportunities', 'N/A')}")

        with col3:
            st.write("**📡 Distribution (Placement)**")
            dist_pillar = pillar_data.get('distribution', {})
            score = dist_pillar.get('score', 0)
            st.progress(score / 10, text=f"Alignment: {score}/10")
            st.write(f"Opportunities: {dist_pillar.get('opportunities', 'N/A')}")

        st.divider()

        # Action Items
        st.subheader("✅ Action Items")

        action_items = db_repo.get_pending_action_items()
        call_actions = [a for a in action_items if a.call_id == call_id]

        if call_actions:
            for item in call_actions:
                priority_emoji = {
                    'high': '🔴',
                    'medium': '🟡',
                    'low': '🟢'
                }.get(item.priority, '⚪')

                st.checkbox(
                    f"{priority_emoji} {item.description}",
                    value=item.is_completed,
                    key=f"action_{item.id}",
                )
                if item.assignee or item.deadline_text:
                    info = []
                    if item.assignee:
                        info.append(f"Owner: {item.assignee}")
                    if item.deadline_text:
                        info.append(f"Due: {item.deadline_text}")
                    st.caption(" | ".join(info))
        else:
            st.info("No action items for this call")

        st.divider()

        # Key Moments
        st.subheader("⭐ Key Moments")

        key_moments = analysis.key_moments or []
        if key_moments:
            for moment in key_moments:
                with st.expander(f"**{moment.get('speaker', 'Unknown')}**: \"{moment.get('quote', '')[:100]}...\""):
                    st.write(f"**Full Quote:** {moment.get('quote', 'N/A')}")
                    st.write(f"**Significance:** {moment.get('significance', 'N/A')}")
        else:
            st.info("No key moments highlighted")

        st.divider()

        # Relationship Health Trend (if multiple calls exist)
        if call.account:
            st.subheader("📈 Relationship Health Trend")

            trend_data = db_repo.get_sentiment_trend(call.account.id)

            if len(trend_data) > 1:
                import pandas as pd

                df = pd.DataFrame(trend_data)
                df['date'] = pd.to_datetime(df['date'])

                st.line_chart(df.set_index('date')['sentiment'])
            else:
                st.info("Need more calls to show trend")

    else:
        st.warning("This call has not been analyzed yet")

    st.divider()

    # Full Transcript
    st.subheader("📜 Full Transcript")

    with st.expander("View Transcript"):
        if call.transcript:
            st.text(call.transcript)
        else:
            st.info("Transcript not available")

    # Link to recording if available
    if call.recording_url:
        st.link_button("🎵 Listen to Recording", call.recording_url)


def render_accounts_page(db_repo):
    """Render accounts overview page."""
    st.title("🏢 Accounts Overview")

    accounts = db_repo.get_all_accounts()

    if not accounts:
        st.info("No accounts found. Accounts are created automatically when calls are processed.")
        return

    # Filter options
    col1, col2 = st.columns(2)

    with col1:
        category_filter = st.selectbox(
            "Filter by Category",
            ["All", "CPG", "Wellness", "Luxury", "Other"]
        )

    with col2:
        sort_by = st.selectbox(
            "Sort by",
            ["Name", "Health Score", "Recent Activity"]
        )

    # Filter accounts
    if category_filter != "All":
        accounts = [a for a in accounts if a.brand_category == category_filter]

    # Sort accounts
    if sort_by == "Health Score":
        accounts = sorted(accounts, key=lambda a: a.health_score or 0, reverse=True)
    elif sort_by == "Recent Activity":
        accounts = sorted(accounts, key=lambda a: a.updated_at or datetime.min, reverse=True)
    else:
        accounts = sorted(accounts, key=lambda a: a.name)

    # Display accounts
    for account in accounts:
        with st.container():
            col1, col2, col3, col4 = st.columns([3, 1, 1, 1])

            with col1:
                category_emoji = {
                    "CPG": "🛒",
                    "Wellness": "🧘",
                    "Luxury": "💎",
                    "Other": "📋",
                }.get(account.brand_category, "📋")

                st.subheader(f"{category_emoji} {account.name}")

            with col2:
                health = account.health_score or 5.0
                health_emoji = "🟢" if health >= 7 else "🟡" if health >= 4 else "🔴"
                st.metric("Health", f"{health_emoji} {health:.1f}")

            with col3:
                call_count = db_repo.get_account_call_count(account.id, days=30)
                st.metric("Calls (30d)", call_count)

            with col4:
                avg_sentiment = db_repo.get_average_sentiment_for_account(account.id)
                if avg_sentiment:
                    st.metric("Avg Sentiment", f"{avg_sentiment:.1f}")
                else:
                    st.metric("Avg Sentiment", "N/A")

            # Show recent calls
            recent_calls = db_repo.get_calls_for_account(account.id, limit=3)
            if recent_calls:
                with st.expander("Recent Calls"):
                    for call in recent_calls:
                        st.write(f"- {call.call_date.strftime('%Y-%m-%d')}: {call.title or 'Untitled'}")

            st.divider()


def render_recent_calls_page(db_repo):
    """Render recent calls page."""
    st.title("📞 Recent Calls")

    # Time filter
    time_filter = st.selectbox(
        "Time Range",
        ["Last 24 Hours", "Last 7 Days", "Last 30 Days"]
    )

    hours_map = {
        "Last 24 Hours": 24,
        "Last 7 Days": 168,
        "Last 30 Days": 720,
    }

    hours = hours_map.get(time_filter, 24)
    calls = db_repo.get_recent_calls(hours=hours)

    if not calls:
        st.info("No calls found in the selected time range")
        return

    st.write(f"Found {len(calls)} calls")

    for call in calls:
        account_name = call.account.name if call.account else "Unknown Account"
        analysis = db_repo.get_analysis_for_call(call.id)

        with st.container():
            col1, col2, col3 = st.columns([3, 1, 1])

            with col1:
                st.write(f"**{account_name}** - {call.title or 'Untitled'}")
                st.caption(call.call_date.strftime('%B %d, %Y at %I:%M %p'))

            with col2:
                if analysis:
                    st.write(render_sentiment_badge(analysis.sentiment_score))
                else:
                    st.write("Not analyzed")

            with col3:
                if st.button("View Details", key=f"view_{call.id}"):
                    st.session_state["selected_call"] = call.id
                    st.rerun()

            st.divider()


def render_daily_digest_page(db_repo):
    """Render daily digests history page."""
    st.title("📊 Daily Digests")

    digests = db_repo.get_recent_digests(days=14)

    if not digests:
        st.info("No daily digests found")
        return

    for digest in digests:
        with st.expander(f"📅 {digest.digest_date.strftime('%A, %B %d, %Y')}"):
            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric("Calls Processed", digest.calls_processed)

            with col2:
                st.metric("Critical Items", len(digest.critical_accounts or []))

            with col3:
                st.metric("Growth Opps", len(digest.growth_opportunities or []))

            if digest.digest_content:
                st.divider()
                st.write(digest.digest_content)


def create_dashboard_app():
    """Create and configure the Streamlit dashboard."""
    # Page config
    st.set_page_config(
        page_title="DAS Account Intelligence Monitor",
        page_icon="📊",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    # Custom CSS
    st.markdown("""
        <style>
        .stMetric {
            background-color: #f0f2f6;
            padding: 10px;
            border-radius: 5px;
        }
        </style>
    """, unsafe_allow_html=True)

    # Check authentication
    if not check_password():
        st.stop()

    # Initialize database
    from src.config import get_settings
    from src.database import DatabaseRepository

    settings = get_settings()
    db_repo = DatabaseRepository(settings.database_url)

    # Sidebar navigation
    st.sidebar.title("🎯 DAS Intelligence")
    st.sidebar.caption("Account Intelligence Monitor")

    page = st.sidebar.radio(
        "Navigation",
        ["Recent Calls", "Accounts", "Daily Digests", "Settings"]
    )

    # Check if viewing specific call
    if "selected_call" in st.session_state:
        call_id = st.session_state["selected_call"]
        if st.sidebar.button("← Back to Calls"):
            del st.session_state["selected_call"]
            st.rerun()
        render_call_detail_page(call_id, db_repo)
        return

    # Route to appropriate page
    if page == "Recent Calls":
        render_recent_calls_page(db_repo)
    elif page == "Accounts":
        render_accounts_page(db_repo)
    elif page == "Daily Digests":
        render_daily_digest_page(db_repo)
    elif page == "Settings":
        st.title("⚙️ Settings")
        st.info("Settings are configured via environment variables. See README for details.")

        st.subheader("Current Configuration")
        st.write(f"- Database: `{settings.database_url}`")
        st.write(f"- Slack Channel: `{settings.slack_channel_id or 'Not configured'}`")
        st.write(f"- Daily Digest Time: `{settings.daily_digest_hour}:{settings.daily_digest_minute:02d} {settings.timezone}`")


# Entry point for Streamlit
if __name__ == "__main__":
    create_dashboard_app()
