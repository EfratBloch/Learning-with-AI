"""The 3 quality checks ("evaluators") for the LangSmith experiment (stage 3).

An evaluator is a plain function. LangSmith gives it the example's inputs
and the question the model wrote (outputs), and it returns a score:
1 = passed, 0 = failed.

- structure:        checked in code, no model.
- correctness and difficulty_match: a model acts as judge ("LLM-as-judge").
  Both are asked in one call, to save the free-tier daily quota.
"""
import os

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.rate_limiters import InMemoryRateLimiter
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field

from prompts import LEVEL_GUIDE

load_dotenv()

# Gemini limits how many requests you may send per minute (else: error 429).
# The rate limiter makes every call wait its turn: at most 1 call a second.
# (On the free tier, lower it to 0.15, about 9 calls a minute.)
rate_limiter = InMemoryRateLimiter(requests_per_second=1,
                                   check_every_n_seconds=0.2, max_bucket_size=1)
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
llm = ChatGoogleGenerativeAI(model=MODEL, thinking_level="low", rate_limiter=rate_limiter)

# The judge can use a different model (each model has its own free daily quota).
# Not set in .env -> the same model as the questions.
judge_llm = ChatGoogleGenerativeAI(model=os.getenv("JUDGE_MODEL", MODEL),
                                   thinking_level="low", rate_limiter=rate_limiter)


class Verdict(BaseModel):
    """The judge's answer for both checks, in ONE call (saves free-tier quota).
    reasoning comes first, so the judge thinks before deciding."""

    reasoning: str = Field(description="2-3 sentences: is the answer right, and is the level right")
    answer_is_correct: bool = Field(description="True if the marked option is correct and the only correct one")
    difficulty_matches: bool = Field(description="True if the question matches the requested difficulty")


judge = judge_llm.with_structured_output(Verdict)


def format_question(q: dict) -> str:
    options = "\n".join(f"{i}. {o}" for i, o in enumerate(q["options"]))
    return (f"Question: {q['question']}\nOptions:\n{options}\n"
            f"Marked as correct: {q['correct_index']}\nExplanation: {q['explanation']}")


# ---------- 1. Structure (code) ----------

def structure(outputs: dict) -> dict:
    options = outputs.get("options", [])
    ok = (len(options) == 4
          and len({o.strip().lower() for o in options}) == 4   # all different
          and outputs.get("correct_index") in (0, 1, 2, 3))
    return {"key": "structure", "score": int(ok)}


# ---------- 2 + 3. Correctness and difficulty match (one LLM judge call) ----------

JUDGE_PROMPT = ChatPromptTemplate.from_messages([
    ("system", "You are a strict Python teacher who checks quiz questions. "
               "The difficulty levels are defined like this:\n{level_guide}"),
    ("human", "Requested difficulty: {difficulty}\n\n{question}\n\n"
              "Check two things:\n"
              "1. Is the option marked as correct really correct, and the only correct option?\n"
              "2. Does the question match the requested difficulty, following the "
              "definitions above? Not easier and not harder."),
])


def llm_judge(inputs: dict, outputs: dict) -> dict:
    """One evaluator that returns two scores: correctness and difficulty_match."""
    if "options" not in outputs:          # the model failed to write a question
        return {"results": [{"key": "correctness", "score": 0},
                            {"key": "difficulty_match", "score": 0}]}
    v = judge.invoke(JUDGE_PROMPT.invoke({
        "level_guide": LEVEL_GUIDE,
        "difficulty": inputs["difficulty"],
        "question": format_question(outputs),
    }))
    return {"results": [
        {"key": "correctness", "score": int(v.answer_is_correct), "comment": v.reasoning},
        {"key": "difficulty_match", "score": int(v.difficulty_matches), "comment": v.reasoning},
    ]}
