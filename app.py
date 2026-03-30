import random
import string
import time
import uuid

import streamlit as st
from streamlit_autorefresh import st_autorefresh

from core.storage import (
    create_room, get_room, update_room, load_rooms,
    join_room, get_participants,
    get_solo_response, save_solo_response, get_all_solo_responses,
    get_scrutiny, save_scrutiny, get_all_scrutiny,
    save_acceptance, get_acceptances,
)

st.set_page_config(page_title="Mia", layout="wide", initial_sidebar_state="collapsed")

# ─── CSS ──────────────────────────────────────────────────────────────────────

st.markdown("""
<style>
[data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, header[data-testid="stHeader"] { display: none !important; }

@font-face {
    font-family: 'CustomFont';
    src: url('/app/static/Morrison-Regular.otf') format('opentype');
}

.mia-question {
    display: flex;
    align-items: center;
    justify-content: center;
    min-height: 40vh;
    padding: 2rem;
}
.mia-question p {
    font-family: 'CustomFont', sans-serif;
    font-size: 3rem;
    text-align: center;
    font-weight: 500;
    line-height: 1.35;
    max-width: 820px;
    margin: 0;
}
.stage-label {
    font-family: 'CustomFont', sans-serif;
}
.stage-active {
    color: #1696ff;
}
.mia-room-code {
    font-family: 'CustomFont', sans-serif;
    font-size: 1rem;
    text-align: center;
    opacity: 0.4;
    letter-spacing: 0.15em;
    margin-bottom: 0.5rem;
}
[data-testid="stBaseButton-primary"] p,
[data-testid="stBaseButton-secondary"] p,
[data-testid="stBaseButton-primary"],
[data-testid="stBaseButton-secondary"] {
    font-family: 'CustomFont', sans-serif !important;
    font-size: 1.2rem !important;
}
[data-testid="stBaseButton-secondary"]:hover {
    background-color: #1696ff !important;
    border-color: #1696ff !important;
    color: white !important;
}
.mia-waiting {
    font-family: 'CustomFont', sans-serif;
    font-size: 1.1rem;
    text-align: center;
    opacity: 0.5;
    margin-top: 1rem;
}
.mia-phase-label {
    font-family: 'CustomFont', sans-serif;
    font-size: 0.85rem;
    text-align: center;
    opacity: 0.5;
    letter-spacing: 0.1em;
    margin-bottom: 0.25rem;
}

@keyframes typing-bounce {
    0%, 60%, 100% { transform: translateY(0); opacity: 0.3; }
    30% { transform: translateY(-8px); opacity: 1; }
}
.typing-bubble span {
    display: inline-block;
    width: 12px; height: 12px;
    margin: 0 4px;
    background: #1696ff;
    border-radius: 50%;
    animation: typing-bounce 1.2s infinite;
}
.typing-bubble span:nth-child(2) { animation-delay: 0.2s; }
.typing-bubble span:nth-child(3) { animation-delay: 0.4s; }
.mia-timer {
    font-family: 'CustomFont', sans-serif;
    font-size: 0.9rem;
    text-align: center;
    opacity: 0.5;
    margin: 0 0 1.5rem 0;
    letter-spacing: 0.05em;
}
.mia-timer-count {
    font-size: 1.1rem;
    opacity: 1;
    color: #1696ff;
    font-weight: 600;
}
.mia-timer-done {
    color: #22c55e;
    opacity: 0.7;
}
</style>
""", unsafe_allow_html=True)

# ─── Helpers ──────────────────────────────────────────────────────────────────

def generate_code(n=6):
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=n))


def get_scrutiny_target(participants: list, my_id: str) -> dict | None:
    """Return the participant whose solo answers this user will scrutinize.
    With one participant, they scrutinize themselves."""
    ids = [p["id"] for p in participants]
    if my_id not in ids:
        return None
    if len(ids) == 1:
        return participants[0]
    idx = ids.index(my_id)
    return participants[(idx + 1) % len(ids)]


# ─── Session state ─────────────────────────────────────────────────────────────

if "participant_id" not in st.session_state:
    st.session_state.participant_id = str(uuid.uuid4())
if "room_code" not in st.session_state:
    st.session_state.room_code = None
if "participant_name" not in st.session_state:
    st.session_state.participant_name = None
if "is_host" not in st.session_state:
    st.session_state.is_host = False
if "landing_mode" not in st.session_state:
    st.session_state.landing_mode = None
# Solo phase state
if "solo_intake" not in st.session_state:
    st.session_state.solo_intake = {}
if "solo_intake_index" not in st.session_state:
    st.session_state.solo_intake_index = 0
# Research timer
if "solo_research_start" not in st.session_state:
    st.session_state.solo_research_start = None
# Scrutiny phase state
if "scrutiny_index" not in st.session_state:
    st.session_state.scrutiny_index = 0
if "scrutiny_answers" not in st.session_state:
    st.session_state.scrutiny_answers = {}

# ─── Auto-refresh when in a room ──────────────────────────────────────────────

if st.session_state.room_code:
    st_autorefresh(interval=2500, key="room_refresh")

# ─── Views ────────────────────────────────────────────────────────────────────

def show_landing():
    mode = st.session_state.landing_mode

    if mode is None:
        tagline = "Your idea probably sucks. Prove it doesn't."
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.markdown("<h1 style='text-align:center;font-family:CustomFont,sans-serif;font-size:5rem;font-weight:400;margin:0'>Mia</h1>", unsafe_allow_html=True)
        st.markdown(f"<p style='text-align:center;opacity:0.4;font-family:CustomFont,sans-serif;margin-bottom:2rem'>{tagline}</p>", unsafe_allow_html=True)
        _, col2, _ = st.columns([1, 2, 1])
        with col2:
            c1, c2, c3 = st.columns(3)
            with c1:
                if st.button("New", use_container_width=True, type="primary"):
                    st.session_state.landing_mode = "create"
                    st.rerun()
            with c2:
                if st.button("Join", use_container_width=True):
                    st.session_state.landing_mode = "join"
                    st.rerun()
            with c3:
                if st.button("Projects", use_container_width=True):
                    st.session_state.landing_mode = "projects"
                    st.rerun()

    elif mode == "create":
        st.markdown("<div class='mia-question'><p>What's the idea?</p></div>", unsafe_allow_html=True)
        _, col2, _ = st.columns([1, 2, 1])
        with col2:
            idea_name = st.text_input("a", placeholder="Name it...", label_visibility="collapsed")
            idea_desc = st.text_area("a", placeholder="What does it do or solve?", height=100, label_visibility="collapsed")
            if st.button("Start", type="primary", use_container_width=True):
                if not idea_name.strip():
                    st.error("Give the idea a name.")
                else:
                    code = generate_code()
                    create_room(code, st.session_state.participant_id, idea_name.strip(), idea_desc.strip())
                    join_room(code, st.session_state.participant_id, "Host", is_host=True)
                    st.session_state.room_code = code
                    st.session_state.participant_name = "Host"
                    st.session_state.is_host = True
                    st.session_state.landing_mode = None
                    st.rerun()
            if st.button("Back", use_container_width=True):
                st.session_state.landing_mode = None
                st.rerun()

    elif mode == "join":
        st.markdown("<div class='mia-question'><p>Join a room.</p></div>", unsafe_allow_html=True)
        _, col2, _ = st.columns([1, 2, 1])
        with col2:
            name = st.text_input("a", placeholder="Your name", label_visibility="collapsed")
            code = st.text_input("a", placeholder="Room code", label_visibility="collapsed").upper().strip()
            if st.button("Join", type="primary", use_container_width=True):
                if not name.strip():
                    st.error("Enter your name.")
                elif not code:
                    st.error("Enter a room code.")
                else:
                    room = get_room(code)
                    if not room:
                        st.error("Room not found.")
                    elif room["status"] == "complete":
                        st.error("That session has already ended.")
                    else:
                        join_room(code, st.session_state.participant_id, name.strip())
                        st.session_state.room_code = code
                        st.session_state.participant_name = name.strip()
                        st.session_state.is_host = False
                        st.session_state.landing_mode = None
                        st.rerun()
            if st.button("Back", use_container_width=True):
                st.session_state.landing_mode = None
                st.rerun()

    elif mode == "projects":
        import re
        import altair as alt
        import pandas as pd

        def _parse_num(s):
            if not s:
                return None
            m = re.search(r'[\d]+\.?\d*', str(s).replace(',', ''))
            return float(m.group()) if m else None

        rooms = load_rooms()
        if not rooms:
            st.markdown("<div class='mia-question'><p style='opacity:0.4'>No projects yet.</p></div>", unsafe_allow_html=True)
        else:
            rows = []
            for r in rooms:
                inv = _parse_num(r.get("final_investment"))
                roi = _parse_num(r.get("final_roi"))
                roi_text = str(r.get("final_roi") or "")
                roi_type = "hours" if "hour" in roi_text.lower() else "dollars"
                if inv is not None and roi is not None and inv >= 0 and roi >= 0 and r.get("status") == "complete":
                    rows.append({
                        "Project": r.get("final_name") or r["idea_name"],
                        "Investment": inv,
                        "ROI": roi,
                        "ROI Type": roi_type,
                        "code": r["code"],
                    })

            if not rows:
                st.markdown("<div class='mia-question'><p style='opacity:0.4'>No completed projects with data yet.</p></div>", unsafe_allow_html=True)
            else:
                df = pd.DataFrame(rows)
                if "roi_unit" not in st.session_state:
                    st.session_state.roi_unit = "hours"
                _, tc1, tc2, _ = st.columns([2, 1, 1, 2])
                with tc1:
                    if st.button("Hours", use_container_width=True, type="primary" if st.session_state.roi_unit == "hours" else "secondary"):
                        st.session_state.roi_unit = "hours"
                        st.rerun()
                with tc2:
                    if st.button("Dollars", use_container_width=True, type="primary" if st.session_state.roi_unit == "dollars" else "secondary"):
                        st.session_state.roi_unit = "dollars"
                        st.rerun()
                roi_unit = st.session_state.roi_unit

                filtered = df[df["ROI Type"] == roi_unit]
                y_label = f"ROI ({roi_unit})"

                if filtered.empty:
                    st.markdown(f"<p style='text-align:center;opacity:0.4;margin-top:2rem'>No projects with ROI in {roi_unit}.</p>", unsafe_allow_html=True)
                else:
                    chart = (
                        alt.Chart(filtered)
                        .mark_circle(size=120, color="#1696ff")
                        .encode(
                            x=alt.X("Investment:Q", title="Investment"),
                            y=alt.Y("ROI:Q", title=y_label),
                            tooltip=["Project:N", "Investment:Q", "ROI:Q"],
                        )
                        .properties(height=420)
                        .interactive()
                    )
                    st.altair_chart(chart, use_container_width=True)

                completed = [r for r in rooms if r.get("status") == "complete"]
                if completed:
                    st.markdown("<br>", unsafe_allow_html=True)
                    _, col2, _ = st.columns([1, 2, 1])
                    with col2:
                        names = {r["code"]: (r.get("final_name") or r["idea_name"]) for r in completed}
                        selected = st.selectbox("View project", options=list(names.keys()), format_func=lambda c: names[c], label_visibility="collapsed")
                        if st.button("View", use_container_width=True, type="primary"):
                            st.session_state.room_code = selected
                            st.session_state.is_host = False
                            st.rerun()

        st.markdown("<br>", unsafe_allow_html=True)
        _, col2, _ = st.columns([1, 2, 1])
        with col2:
            if st.button("Back", use_container_width=True):
                st.session_state.landing_mode = None
                st.rerun()


def show_waiting_room(room, participants):
    st.markdown(f"<p class='mia-room-code'>ROOM · {room['code']}</p>", unsafe_allow_html=True)
    st.markdown(f"<h2 style='text-align:center;font-family:CustomFont,sans-serif;font-weight:400'>{room['idea_name']}</h2>", unsafe_allow_html=True)
    if room.get("idea_description"):
        st.markdown(f"<p style='text-align:center;opacity:0.5'>{room['idea_description']}</p>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("**Who's here:**")
        for p in participants:
            tag = " *(host)*" if p["is_host"] else ""
            st.markdown(f"- {p['name']}{tag}")

        st.markdown("<br>", unsafe_allow_html=True)

        if st.session_state.is_host:
            if st.button("Start Session", type="primary", use_container_width=True):
                update_room(room["code"], {"status": "active", "phase": "solo"})
                st.rerun()
        else:
            st.markdown("<p class='mia-waiting'>Waiting for the host to start...</p>", unsafe_allow_html=True)


# ─── Solo Phase ───────────────────────────────────────────────────────────────

INTAKE_STEPS = [
    {"key": "description",   "text": "What is the project?",                    "type": "text_area"},
    {"key": "investment",    "text": "How much investment is needed?",           "type": "text_input", "placeholder": "e.g. $50,000 or 200 hours"},
    {"key": "confidence",    "text": "How confident are you this will succeed?", "type": "slider"},
    {"key": "outcome_type",  "text": "How will the outcome be measured?",        "type": "selectbox",  "options": ["hours", "dollars"]},
    {"key": "outcome_value", "text": "What is the expected outcome?",            "type": "text_input", "placeholder": "e.g. 500 hours saved or $200,000"},
]

SCRUTINY_QUESTIONS = [
    "What's the biggest assumption in this plan?",
    "Where do you see this failing?",
    "Is the investment realistic for what's described?",
    "What's being overlooked here?",
]

def show_solo_phase(room, participants):
    pid = st.session_state.participant_id

    existing = get_solo_response(room["code"], pid)
    if existing and existing.get("solo_complete"):
        all_solo = get_all_solo_responses(room["code"])
        done = sum(1 for s in all_solo if s.get("solo_complete"))
        total = len(participants)
        if done >= total and st.session_state.is_host:
            update_room(room["code"], {"phase": "scrutiny"})
            st.rerun()
        st.markdown(f"<p class='mia-room-code'>ROOM · {room['code']}</p>", unsafe_allow_html=True)
        st.markdown(f"<p class='mia-waiting'>{'All done — moving on...' if done >= total else f'Waiting for {total - done} more...'}</p>", unsafe_allow_html=True)
        return

    i = st.session_state.solo_intake_index
    intake = st.session_state.solo_intake
    field = INTAKE_STEPS[i]

    # Dot indicator
    dot_cols = st.columns(len(INTAKE_STEPS))
    for j, col in enumerate(dot_cols):
        with col:
            if j < i:
                st.markdown("<p class='stage-label' style='text-align:center;margin:0;font-size:0.7rem;opacity:0.4'>✓</p>", unsafe_allow_html=True)
            elif j == i:
                st.markdown("<p class='stage-label stage-active' style='text-align:center;margin:0;font-size:0.7rem;font-weight:700'>●</p>", unsafe_allow_html=True)
            else:
                st.markdown("<p class='stage-label' style='text-align:center;margin:0;font-size:0.7rem;opacity:0.2'>○</p>", unsafe_allow_html=True)

    st.markdown(f'<div class="mia-question"><p>{field["text"]}</p></div>', unsafe_allow_html=True)

    if i == 0:
        RESEARCH_SECONDS = 300  # 5 minutes
        if st.session_state.solo_research_start is None:
            st.session_state.solo_research_start = time.time()
        elapsed = time.time() - st.session_state.solo_research_start
        remaining = max(0, RESEARCH_SECONDS - int(elapsed))
        mins = remaining // 60
        secs = remaining % 60
        if remaining > 0:
            st.markdown(f"<p class='mia-timer'>Research for <span class='mia-timer-count'>{mins}:{secs:02d}</span> before answering</p>", unsafe_allow_html=True)
        else:
            st.markdown("<p class='mia-timer mia-timer-done'>Ready to answer</p>", unsafe_allow_html=True)

    _, col_a, _ = st.columns([1, 2, 1])
    with col_a:
        widget_key = f"intake_{i}"
        if field["type"] == "text_area":
            answer = st.text_area("a", height=100, label_visibility="collapsed", placeholder="Describe it in your own words...", key=widget_key)
        elif field["type"] == "text_input":
            answer = st.text_input("a", label_visibility="collapsed", placeholder=field.get("placeholder", ""), key=widget_key)
        elif field["type"] == "slider":
            answer = st.slider("a", 0, 100, intake.get("confidence", 50), format="%d%%", label_visibility="collapsed", key=widget_key)
        elif field["type"] == "selectbox":
            answer = st.selectbox("a", field["options"], label_visibility="collapsed", key=widget_key)

        if st.button("Next", type="primary", use_container_width=True, key=f"btn_intake_{i}"):
            if field["type"] in ("text_area", "text_input") and not str(answer).strip():
                st.error("Please enter a response.")
            else:
                intake[field["key"]] = answer.strip() if field["type"] in ("text_area", "text_input") else answer
                st.session_state.solo_intake = intake
                if i == 0:
                    st.session_state.solo_research_start = None
                if i + 1 < len(INTAKE_STEPS):
                    st.session_state.solo_intake_index = i + 1
                else:
                    save_solo_response(room["code"], pid, {**intake, "solo_complete": True})
                    st.session_state.solo_intake_index = 0
                    st.session_state.solo_intake = {}
                st.rerun()


# ─── Scrutiny Phase ───────────────────────────────────────────────────────────

def show_scrutiny_phase(room, participants):
    pid = st.session_state.participant_id
    target = get_scrutiny_target(participants, pid)

    if target is None:
        st.markdown(f"<p class='mia-room-code'>ROOM · {room['code']}</p>", unsafe_allow_html=True)
        st.markdown("<p class='mia-waiting'>Something went wrong — no target found.</p>", unsafe_allow_html=True)
        return

    existing = get_scrutiny(room["code"], pid)
    if existing and existing.get("complete"):
        all_scrutiny = get_all_scrutiny(room["code"])
        done = sum(1 for s in all_scrutiny if s.get("complete"))
        total = len(participants)
        if done >= total and st.session_state.is_host:
            update_room(room["code"], {"phase": "final", "final_submitted": False})
            st.rerun()
        st.markdown(f"<p class='mia-room-code'>ROOM · {room['code']}</p>", unsafe_allow_html=True)
        st.markdown(f"<p class='mia-waiting'>{'All done — moving on...' if done >= total else f'Waiting for {total - done} more...'}</p>", unsafe_allow_html=True)
        return

    target_solo = get_solo_response(room["code"], target["id"])
    q_idx = st.session_state.scrutiny_index
    answers = st.session_state.scrutiny_answers.copy()

    if q_idx >= len(SCRUTINY_QUESTIONS):
        save_scrutiny(room["code"], pid, target["id"], answers, complete=True)
        st.session_state.scrutiny_index = 0
        st.session_state.scrutiny_answers = {}
        st.rerun()
        return

    # Dot indicator
    dot_cols = st.columns(len(SCRUTINY_QUESTIONS))
    for j, col in enumerate(dot_cols):
        with col:
            if j < q_idx:
                st.markdown("<p class='stage-label' style='text-align:center;margin:0;font-size:0.7rem;opacity:0.4'>✓</p>", unsafe_allow_html=True)
            elif j == q_idx:
                st.markdown("<p class='stage-label stage-active' style='text-align:center;margin:0;font-size:0.7rem;font-weight:700'>●</p>", unsafe_allow_html=True)
            else:
                st.markdown("<p class='stage-label' style='text-align:center;margin:0;font-size:0.7rem;opacity:0.2'>○</p>", unsafe_allow_html=True)

    # Show who you're scrutinizing
    st.markdown(f"<p class='mia-room-code' style='margin-top:1rem'>Scrutinizing {target['name']}'s idea</p>", unsafe_allow_html=True)

    # Target's summary
    if target_solo:
        _, col_s, _ = st.columns([1, 2, 1])
        with col_s:
            with st.container(border=True):
                st.markdown(f"*{target_solo.get('description', '—')}*")
                c1, c2, c3 = st.columns(3)
                with c1:
                    st.caption(f"Investment: {target_solo.get('investment', '—')}")
                with c2:
                    st.caption(f"Confidence: {target_solo.get('confidence', 0)}%")
                with c3:
                    st.caption(f"Outcome: {target_solo.get('outcome_value', '—')} {target_solo.get('outcome_type', '')}")

    st.markdown(f'<div class="mia-question"><p>{SCRUTINY_QUESTIONS[q_idx]}</p></div>', unsafe_allow_html=True)

    _, col_a, _ = st.columns([1, 2, 1])
    with col_a:
        answer = st.text_area("a", height=100, label_visibility="collapsed", placeholder="Be direct.", key=f"scrutiny_{q_idx}")
        if st.button("Next", type="primary", use_container_width=True, key=f"btn_scrutiny_{q_idx}"):
            if not answer.strip():
                st.error("Please enter a response.")
            else:
                answers[str(q_idx)] = answer.strip()
                st.session_state.scrutiny_answers = answers
                st.session_state.scrutiny_index = q_idx + 1
                st.rerun()


# ─── Final Phase ──────────────────────────────────────────────────────────────

def show_final_phase(room, participants):
    pid = st.session_state.participant_id
    final_submitted = room.get("final_submitted", False)

    st.markdown(f"<p class='mia-room-code'>ROOM · {room['code']}</p>", unsafe_allow_html=True)
    st.markdown("<p class='mia-phase-label'>FINAL PHASE</p>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if not final_submitted:
            if st.session_state.is_host:
                st.markdown("<p style='font-family:CustomFont,sans-serif;font-size:1.5rem;text-align:center'>Set the final project details.</p>", unsafe_allow_html=True)
                st.markdown("<br>", unsafe_allow_html=True)

                final_name = st.text_input("Project name", value=room.get("idea_name", ""))
                final_desc = st.text_area("Description", value=room.get("idea_description", ""), height=100)
                final_investment = st.text_input("Investment needed", value=room.get("final_investment") or "")
                final_confidence = st.slider("Confidence in success", 0, 100, room.get("final_confidence") or 50, format="%d%%")
                final_roi = st.text_input("Expected ROI (hours or dollars)", value=room.get("final_roi") or "")

                if st.button("Submit for Review", type="primary", use_container_width=True):
                    if not final_name.strip():
                        st.error("Enter a project name.")
                    elif not final_investment.strip():
                        st.error("Enter the investment.")
                    elif not final_roi.strip():
                        st.error("Enter the expected ROI.")
                    else:
                        update_room(room["code"], {
                            "final_submitted": True,
                            "final_name": final_name.strip(),
                            "final_description": final_desc.strip(),
                            "final_investment": final_investment.strip(),
                            "final_confidence": final_confidence,
                            "final_roi": final_roi.strip(),
                        })
                        st.rerun()
            else:
                st.markdown("<p class='mia-waiting'>Waiting for the host to submit final details...</p>", unsafe_allow_html=True)
        else:
            # Show final details for everyone to accept/reject
            st.markdown(f"<h2 style='text-align:center;font-family:CustomFont,sans-serif;font-weight:400'>{room.get('final_name', room['idea_name'])}</h2>", unsafe_allow_html=True)
            if room.get("final_description"):
                st.markdown(f"<p style='text-align:center;opacity:0.5'>{room['final_description']}</p>", unsafe_allow_html=True)
            st.markdown("<br>", unsafe_allow_html=True)

            c1, c2, c3 = st.columns(3)
            with c1:
                st.metric("Investment", room.get("final_investment", "—"))
            with c2:
                st.metric("Confidence", f"{room.get('final_confidence', 0)}%")
            with c3:
                st.metric("ROI", room.get("final_roi", "—"))

            st.markdown("<br>", unsafe_allow_html=True)

            # Check if this participant has already responded
            acceptances = get_acceptances(room["code"])
            my_acceptance = next((a for a in acceptances if a["participant_id"] == pid), None)

            if my_acceptance is None:
                st.markdown("<p style='text-align:center;font-family:CustomFont,sans-serif'>Do you accept these final results?</p>", unsafe_allow_html=True)
                a1, a2 = st.columns(2)
                with a1:
                    if st.button("Accept", use_container_width=True, key="final_accept"):
                        save_acceptance(room["code"], pid, True)
                        st.rerun()
                with a2:
                    if st.button("Reject", use_container_width=True, key="final_reject"):
                        save_acceptance(room["code"], pid, False)
                        st.rerun()
            else:
                vote = "Accepted" if my_acceptance["accepted"] else "Rejected"
                st.markdown(f"<p class='mia-waiting'>You {vote.lower()} — waiting for others...</p>", unsafe_allow_html=True)

                # Check if all have voted
                if len(acceptances) >= len(participants):
                    all_accepted = all(a["accepted"] for a in acceptances)
                    if all_accepted:
                        update_room(room["code"], {"status": "complete", "phase": "complete"})
                        st.rerun()
                    else:
                        # Someone rejected — host must revise
                        if st.session_state.is_host:
                            rejectors = [
                                a.get("mia_participants", {}).get("name", "Someone") if isinstance(a.get("mia_participants"), dict) else "Someone"
                                for a in acceptances if not a["accepted"]
                            ]
                            st.warning(f"{', '.join(rejectors)} rejected. Revise and resubmit.")
                            if st.button("Revise", use_container_width=True):
                                # Clear acceptances by resetting final_submitted
                                update_room(room["code"], {"final_submitted": False})
                                # Delete existing acceptances
                                from core.storage import _db
                                _db("mia_acceptances").delete().eq("room_code", room["code"]).execute()
                                st.rerun()
                        else:
                            st.markdown("<p class='mia-waiting'>Someone rejected — waiting for host to revise...</p>", unsafe_allow_html=True)


# ─── Complete ──────────────────────────────────────────────────────────────────

def show_complete(room):
    st.markdown("<br><br>", unsafe_allow_html=True)
    col_name, col_metrics = st.columns([2, 1])
    with col_name:
        st.markdown(f"<h1 style='font-family:CustomFont,sans-serif;font-weight:400;margin:0;padding-left:1rem;font-size:1.5rem'>{room.get('final_name', room['idea_name'])}</h1>", unsafe_allow_html=True)
        if room.get("final_description") or room.get("idea_description"):
            desc = room.get("final_description") or room.get("idea_description")
            st.markdown(f"<p style='opacity:0.4;margin:0.25rem 0 0 0;padding-left:1rem'>{desc}</p>", unsafe_allow_html=True)
    with col_metrics:
        st.markdown("""
        <style>
        [data-testid="stMetricValue"] { font-size: 1rem !important; }
        [data-testid="stMetricLabel"] { font-size: 0.65rem !important; }
        </style>
        <div style='padding-top:0.5rem'>
        """, unsafe_allow_html=True)
        c1, c2, c3 = st.columns(3)
        with c1:
            st.metric("Investment", room.get("final_investment", "—"))
        with c2:
            st.metric("Confidence", f"{room.get('final_confidence', 0)}%")
        with c3:
            st.metric("ROI", room.get("final_roi", "—"))
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<br><br>", unsafe_allow_html=True)

    # Solo responses
    with st.expander("Solo Responses", expanded=False):
        all_solo = get_all_solo_responses(room["code"])
        for sr in all_solo:
            name = sr.get("mia_participants", {}).get("name", "Unknown") if isinstance(sr.get("mia_participants"), dict) else "Unknown"
            with st.container(border=True):
                st.markdown(f"**{name}**")
                st.markdown(f"*{sr.get('description', '')}*")
                col_a, col_b, col_c = st.columns(3)
                with col_a:
                    st.metric("Investment", sr.get("investment", "—"))
                with col_b:
                    st.metric("Confidence", f"{sr.get('confidence', 0)}%")
                with col_c:
                    st.metric("Outcome", f"{sr.get('outcome_value', '—')} {sr.get('outcome_type', '')}")

    # Scrutiny results
    with st.expander("Scrutiny", expanded=False):
        all_scrutiny = get_all_scrutiny(room["code"])
        all_participants = get_participants(room["code"])
        pid_to_name = {p["id"]: p["name"] for p in all_participants}
        if not all_scrutiny:
            st.markdown("<p style='opacity:0.4'>No scrutiny data.</p>", unsafe_allow_html=True)
        for s in all_scrutiny:
            scrutinizer = pid_to_name.get(s["scrutinizer_id"], "Unknown")
            target = pid_to_name.get(s["target_id"], "Unknown")
            answers = s.get("answers") or {}
            with st.container(border=True):
                st.markdown(f"**{scrutinizer}** on **{target}'s** idea")
                for i, q in enumerate(SCRUTINY_QUESTIONS):
                    st.markdown(f"*{q}*")
                    st.markdown(answers.get(str(i), "—"))
                    if i < len(SCRUTINY_QUESTIONS) - 1:
                        st.divider()

    st.markdown("<br>", unsafe_allow_html=True)
    _, col_home, col_projects, _ = st.columns([2, 1, 1, 2])
    with col_home:
        if st.button("Home", use_container_width=True):
            st.session_state.room_code = None
            st.session_state.is_host = False
            st.session_state.solo_intake = {}
            st.session_state.solo_intake_index = 0
            st.session_state.scrutiny_index = 0
            st.session_state.scrutiny_answers = {}
            st.rerun()
    with col_projects:
        if st.button("Projects", use_container_width=True, type="primary"):
            st.session_state.room_code = None
            st.session_state.is_host = False
            st.session_state.solo_intake = {}
            st.session_state.solo_intake_index = 0
            st.session_state.scrutiny_index = 0
            st.session_state.scrutiny_answers = {}
            st.session_state.landing_mode = "projects"
            st.rerun()


# ─── Router ───────────────────────────────────────────────────────────────────

if not st.session_state.room_code:
    show_landing()
else:
    room = get_room(st.session_state.room_code)
    if not room:
        st.error("Room not found.")
        st.session_state.room_code = None
        st.rerun()
    else:
        participants = get_participants(room["code"])
        phase = room.get("phase", "waiting")

        if phase == "waiting":
            show_waiting_room(room, participants)
        elif phase == "solo":
            show_solo_phase(room, participants)
        elif phase == "scrutiny":
            show_scrutiny_phase(room, participants)
        elif phase == "final":
            show_final_phase(room, participants)
        else:
            show_complete(room)
