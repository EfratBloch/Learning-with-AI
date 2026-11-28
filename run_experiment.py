"""Run one LangSmith experiment (stage 3).

    python run_experiment.py v1     <- "before": the simple prompt
    python run_experiment.py v2     <- "after": with level definitions and examples

An experiment = run the prompt on every example in the Dataset,
then score each question with the 3 evaluators. LangSmith saves it all,
so the two experiments can be compared side by side.
"""
import sys

from dotenv import load_dotenv
from langsmith import evaluate

from create_dataset import DATASET_NAME
from evaluators import llm, llm_judge, structure
from prompts import QUESTION_PROMPT_V1, QUESTION_PROMPT_V2
from state import Question

load_dotenv()

PROMPTS = {"v1": QUESTION_PROMPT_V1, "v2": QUESTION_PROMPT_V2}


def main():
    version = sys.argv[1] if len(sys.argv) > 1 else "v1"
    if version not in PROMPTS:
        sys.exit("Use: python run_experiment.py v1   or   python run_experiment.py v2")

    # The same chain as in graph.py, only with the chosen prompt version.
    chain = PROMPTS[version] | llm.with_structured_output(Question)

    def make_question(inputs: dict) -> dict:
        """The "target": what is being tested. One Dataset example in, one question out."""
        q = chain.invoke({
            "topic": f"{inputs['topic']} - {inputs['concept']}",
            "difficulty": inputs["difficulty"],
            "asked": "(none yet)",
        })
        return q.model_dump()

    print(f"Running experiment with prompt {version}. "
          "This takes a few minutes. Watch the progress in the LangSmith link below.")
    results = evaluate(
        make_question,
        data=DATASET_NAME,
        evaluators=[structure, llm_judge],
        experiment_prefix=f"prompt-{version}",
        metadata={"prompt_version": version},
        max_concurrency=1,          # one example at a time (rate limit)
    )

    # A short summary in the terminal. The full details are in LangSmith.
    scores = {"structure": [], "correctness": [], "difficulty_match": []}
    for row in results:
        for r in row["evaluation_results"]["results"]:
            scores[r.key].append(r.score or 0)
    print("\nAverage scores (1.0 = all passed):")
    for key, values in scores.items():
        if values:
            print(f"  {key}: {sum(values) / len(values):.2f}")
    print("\nOpen LangSmith -> Datasets & Experiments -> python-quiz-questions to see it.")


if __name__ == "__main__":
    main()
