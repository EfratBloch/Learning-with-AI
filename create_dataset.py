"""Create the LangSmith Dataset (stage 3). Run once:  python create_dataset.py

A Dataset is a fixed list of test inputs. We run every prompt version on
the same list, so the scores can be compared fairly.
Each example = one request for a question: topic, difficulty and concept.
"""
from dotenv import load_dotenv
from langsmith import Client

load_dotenv()  # reads LANGSMITH_API_KEY from .env

DATASET_NAME = "python-quiz-questions"

# 20 requests: 4 concepts, every level, plus a few more specific concepts.
REQUESTS = [
    ("Easy", "Variables"), ("Medium", "Variables"), ("Hard", "Variables"),
    ("Easy", "Lists"), ("Medium", "Lists"), ("Hard", "Lists"),
    ("Easy", "Loops"), ("Medium", "Loops"), ("Hard", "Loops"),
    ("Easy", "Functions"), ("Medium", "Functions"), ("Hard", "Functions"),
    ("Easy", "Variable types"), ("Hard", "Variable scope"),
    ("Medium", "List slicing"), ("Hard", "List comprehension"),
    ("Easy", "For loops with range"), ("Medium", "While loops"),
    ("Medium", "Default arguments"), ("Hard", "Return values"),
]


def main():
    client = Client()
    if client.has_dataset(dataset_name=DATASET_NAME):
        print(f"The dataset '{DATASET_NAME}' already exists. Nothing to do.")
        return
    dataset = client.create_dataset(DATASET_NAME,
                                    description="Requests for Python quiz questions")
    client.create_examples(
        dataset_id=dataset.id,
        examples=[{"inputs": {"topic": "Python", "difficulty": level, "concept": concept}}
                  for level, concept in REQUESTS],
    )
    print(f"Created '{DATASET_NAME}' with {len(REQUESTS)} examples.")


if __name__ == "__main__":
    main()
