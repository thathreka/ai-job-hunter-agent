"""Run the agent from the terminal.

    python main.py
    python main.py "Find AI trainer jobs and save the best 3"
"""

import sys

from job_agent.agent import DEFAULT_GOAL, run_agent


def main() -> None:
    goal = " ".join(sys.argv[1:]) or DEFAULT_GOAL
    print(f"🎯 Goal: {goal}\n")
    summary = run_agent(goal)
    print("\n✅ Summary\n")
    print(summary)
    print("\nYour saved jobs are in output/jobs_tracker.csv and cover letters in output/cover_letters/")


if __name__ == "__main__":
    main()
