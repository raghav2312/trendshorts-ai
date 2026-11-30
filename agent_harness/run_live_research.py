"""
inputs the task to the llm
"""
import argparse
import json
from pathlib import Path

from agent_harness.openai_provider import OpenAIResearchProvider
from agent_harness.groq_provider import GroqResearchProvider
from agent_harness.research_runner import execute_research_agent
from agent_harness.revision_controller import execute_with_one_revision


# Find the generated live task inside our project.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
LIVE_TASK_PATH = (
    PROJECT_ROOT / "data" / "live_tasks" / "research_task.json"
)

MODEL_NAME = "gpt-5.4-mini"


def main():
    """
    Load real YouTube evidence and optionally execute an LLM.

    By default, preview the input without calling the API.
    The --execute flag explicitly enables a paid request.
    """

    parser = argparse.ArgumentParser()
    # Choose which LLM provider runs the research task.
    parser.add_argument(
        "--provider",
        choices=["groq", "openai"],
        default="groq",
        help="LLM provider to use (default: groq).",
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Make a real, billable OpenAI API request.",
    )
    args = parser.parse_args()

    # Read the previously generated live research task.
    task = json.loads(
        LIVE_TASK_PATH.read_text(encoding="utf-8")
    )

    videos = task["input_data"]["videos"]

    print("\nTREND SHORTS — LIVE RESEARCH\n")
    print(f"Topic: {task['topic']}")
        # Show the model that would be used.
    selected_model = (
        "openai/gpt-oss-20b"
        if args.provider == "groq"
        else MODEL_NAME
    )

    print(f"Provider: {args.provider}")
    print(f"Model: {selected_model}")
    print(f"Evidence videos: {len(videos)}")

    for video in videos:
        print(f" - {video['id']}: {video['title']}")

    # Require explicit authorization before spending tokens.
    if not args.execute:
        print("\nPreview only. No API request was made.")
        return


    # Route the same research task to the selected provider.
    if args.provider == "groq":
        provider = GroqResearchProvider(
            model="openai/gpt-oss-20b"
        )
    else:
        provider = OpenAIResearchProvider(
            model=MODEL_NAME
        )


    # Execute the full harness:
    # provider -> schema -> evidence -> usage tracking.
    # Attempt the research task once.
    # If evidence validation fails, allow one feedback-guided revision.
    # Each attempt is recorded separately in SQLite.
    result = execute_with_one_revision(task, provider)

    print("\nLIVE AGENT RESULT\n")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
