from datetime import datetime

import streamlit as st


_STATUS_COLORS = {
    "submitted": "blue",
    "approved": "green",
    "rejected": "red",
}


def render_idea_card(idea: dict) -> None:
    status = idea.get("status", "submitted")
    color = _STATUS_COLORS.get(status, "gray")
    label = f":{color}[{status.upper()}]"

    with st.expander(f"**{idea['name']}**  {label}"):
        st.markdown(f"**Summary:** {idea['summary']}")
        st.divider()

        s = idea.get("scrutinization") or {}

        col1, col2 = st.columns(2)
        with col1:
            st.metric("Failure Likelihood", f"{s.get('failure_likelihood', 0)}%")
        with col2:
            st.metric("Hours Committed", s.get("hours_commitment", 0))

        if s.get("assumptions"):
            st.markdown("**Assumptions:**")
            st.markdown(s["assumptions"])

        submitted_at = idea.get("submitted_at", "")
        if submitted_at:
            try:
                dt = datetime.fromisoformat(submitted_at)
                st.caption(f"Submitted {dt.strftime('%b %d, %Y at %I:%M %p UTC')}")
            except ValueError:
                st.caption(f"Submitted {submitted_at}")
