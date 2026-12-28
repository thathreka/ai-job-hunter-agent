"""A simple web page for the agent.

    streamlit run app.py
"""

import csv

import streamlit as st

from job_agent.agent import DEFAULT_GOAL, run_agent
from job_agent.tools import data_dir, profile_path

st.set_page_config(page_title="AI Job Hunter Agent", page_icon="🔎", layout="wide")
st.title("🔎 AI Job Hunter Agent")
st.caption("Finds remote jobs, scores them against your profile and drafts cover letters. Built with Claude tool use.")

with st.sidebar:
    st.header("Your profile")
    path = profile_path()
    profile = st.text_area("profile.md", path.read_text(encoding="utf-8") if path.exists() else "", height=420)
    if st.button("Save profile"):
        path.write_text(profile, encoding="utf-8")
        st.success("Profile saved")

goal = st.text_area("What should the agent do?", DEFAULT_GOAL, height=80)

if st.button("Run agent", type="primary"):
    with st.status("Agent is working…", expanded=True) as status:
        summary = run_agent(goal, on_step=st.write)
        status.update(label="Done", state="complete")
    st.subheader("Summary")
    st.markdown(summary)

tracker = data_dir() / "jobs_tracker.csv"
if tracker.exists():
    st.subheader("Saved jobs")
    with tracker.open(encoding="utf-8", newline="") as file:
        rows = sorted(csv.DictReader(file), key=lambda row: int(row["match_score"]), reverse=True)
    st.dataframe(rows, width="stretch", column_config={"url": st.column_config.LinkColumn("url")})

letters = sorted((data_dir() / "cover_letters").glob("*.md"))
if letters:
    st.subheader("Cover letters")
    for letter in letters:
        with st.expander(letter.stem):
            st.markdown(letter.read_text(encoding="utf-8"))
