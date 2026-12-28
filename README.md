# 🔎 AI Job Hunter Agent

An AI agent that searches live remote job listings, scores each job against your profile, saves the best ones to a tracker, and writes honest cover letters. It is built with Python and **Claude tool use**.

You give it a goal in plain English, for example *"Find remote AI trainer jobs and write cover letters for the top 2"*. The agent then decides by itself which tools to call and in what order.

## What it does

| Step | Tool the agent calls | What happens |
|---|---|---|
| 1 | `read_my_profile` | Reads `profile.md`: your skills, the roles you want and the roles to avoid |
| 2 | `search_remote_jobs` | Searches live remote jobs ([Remotive API](https://remotive.com)) and removes sales, calling and support roles and jobs your country can't apply for |
| 3 | (Claude reasons) | Scores every job from 0 to 100 against your profile |
| 4 | `save_job_to_tracker` | Saves jobs scoring 60+ to `output/jobs_tracker.csv`, skipping duplicates |
| 5 | `save_cover_letter` | Writes a short cover letter per top job to `output/cover_letters/` |

```mermaid
flowchart LR
    U[Your goal] --> A[Claude agent]
    A -->|reads| P[profile.md]
    A -->|searches| J[Remote jobs API]
    A -->|saves| T[jobs_tracker.csv]
    A -->|writes| C[cover letters]
    A --> S[Summary for you]
```

## Project structure

```
job_agent/
  tools.py    # The 4 tools: plain Python functions the agent can call
  agent.py    # The agent: gives Claude the tools and runs the loop
main.py       # Run from the terminal
app.py        # Simple web page (Streamlit)
profile.md    # Your profile: edit this first
tests/        # Tests that run offline, no API key needed
```

## How to run it

1. Install Python 3.10 or newer, then install the packages:
   ```bash
   pip install -r requirements.txt
   ```
2. Sign in to the Claude API:
   ```bash
   ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
   ```
3. Edit `profile.md` with your own details.
4. Run it, either in the terminal:
   ```bash
   python main.py "Find remote AI jobs for a fresher and save the best 5"
   ```
   or as a web page:
   ```bash
   streamlit run app.py
   ```

The default model is `claude-opus-5-6`. To use a different model, set `CLAUDE_MODEL`, for example `CLAUDE_MODEL=claude-haiku-5-5`, which costs much less per run.

## Run the tests

```bash
pytest
```

The tests replace the job API with fake data, so they need no internet and no API key.

## What I learned

- How an **AI agent** works: the model picks tools in a loop until the goal is done
- Writing **tool functions** with clear docstrings, which become the tool descriptions Claude reads
- Calling a **REST API** and cleaning its data (HTML stripping, filtering by title and location)
- Saving results to **CSV** and Markdown files
- Writing **offline tests** with `pytest` and `monkeypatch`
- Building a quick **web UI** with Streamlit

## Ideas to extend it

- Add more job sources (another job board API)
- Read a PDF resume instead of `profile.md`
- Email you a daily digest of new matches

## Credits

Job data comes from the [Remotive](https://remotive.com) public API. Please link back to Remotive and don't call it more than a few times a day.

## License

MIT
