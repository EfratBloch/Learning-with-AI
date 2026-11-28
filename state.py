"""The State definition (stage 2).

The State is the graph's shared "notebook". Every node reads from it
and returns only the fields it changed. LangGraph merges them in.
"""
from typing import TypedDict

from pydantic import BaseModel, Field


class Question(BaseModel):
    """The exact shape we ask the model to return (structured output)."""

    question: str = Field(description="The question text")
    options: list[str] = Field(description="Exactly 4 answer options, without letters")
    correct_index: int = Field(description="Index of the correct option: 0, 1, 2 or 3")
    explanation: str = Field(description="Short explanation of the correct answer")
    concept: str = Field(description="The sub-topic this question checks, 1-3 words")


class State(TypedDict, total=False):
    topic: str                 # what the user wants to practice
    difficulty: str            # "Easy", "Medium" or "Hard"
    current_question: dict     # a Question, saved as a dict
    user_answer: int           # index 0-3 that the user chose
    answer_history: list       # one dict per answered question
    streak: int                # correct answers in a row (2 = level up)
    mastery_announced: bool    # True after the "mastery" message was shown once
    finish_requested: bool     # True when the user typed "q"
    report: str                # the final report text
