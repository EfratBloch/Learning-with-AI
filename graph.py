"""The graph and its nodes (stage 3 + Hebrew).

START -> generate_question -> ask_user -> check_answer -> (route)
      -> generate_question again, or final_report -> END

The rules themselves live in logic.py. The nodes here only call them.
"""
import os

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

import logic
from prompts import QUESTION_PROMPT, RECOMMENDATION_PROMPT
from state import Question, State

load_dotenv()

# The model. To switch provider later, change only this line.
# thinking_level="low": the model "thinks" less before answering, so it is
# much faster. A quiz question does not need long reasoning.
llm = ChatGoogleGenerativeAI(model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
                             thinking_level="low")

# Two "chains": prompt -> model.
# The first must answer in the Question shape, the second answers in plain text.
question_chain = QUESTION_PROMPT | llm.with_structured_output(Question)
recommendation_chain = RECOMMENDATION_PROMPT | llm


# ---------- Nodes: plain functions, State in, changed fields out ----------

def generate_question(state: State) -> dict:
    history = state.get("answer_history", [])
    asked = "\n".join(f"- {h['question']}" for h in history) or "(none yet)"
    q = question_chain.invoke({
        "topic": state["topic"],
        "difficulty": state["difficulty"],
        "asked": asked,
    })
    return {"current_question": q.model_dump()}


def ask_user(state: State) -> dict:
    # interrupt() pauses the graph and hands the question to main.py.
    # When main.py resumes with Command(resume=...), that value comes back here.
    answer = interrupt(state["current_question"])
    if answer == "q":
        return {"finish_requested": True}
    return {"user_answer": int(answer)}


def check_answer(state: State) -> dict:
    if state.get("finish_requested"):
        return {}  # nothing to check, the user asked to stop
    q = state["current_question"]
    level = state["difficulty"]
    is_correct = state["user_answer"] == q["correct_index"]

    # Difficulty rule from logic.py: 2 correct in a row = up, wrong = down.
    new_level, new_streak = logic.next_difficulty(level, state.get("streak", 0), is_correct)

    record = {
        "question": q["question"],
        "concept": q["concept"],
        "difficulty": level,          # the level the question was asked at
        "is_correct": is_correct,
        "correct_option": q["options"][q["correct_index"]],
        "explanation": q["explanation"],
        "new_difficulty": new_level,  # main.py uses it to say "level up/down"
    }
    history = state.get("answer_history", []) + [record]
    update = {"answer_history": history, "difficulty": new_level, "streak": new_streak}

    # Mastery: show the message once, and keep going.
    if not state.get("mastery_announced") and logic.has_mastery(history):
        record["mastery_now"] = True
        update["mastery_announced"] = True
    return update


def final_report(state: State) -> dict:
    # The numbers come from code, the model writes only the recommendation.
    history = state.get("answer_history", [])
    stats = logic.report_stats(state["topic"], history, state["difficulty"])
    if stats["total"] == 0:
        return {"report": "לא נענו שאלות, ולכן אין דוח."}
    reply = recommendation_chain.invoke({
        "topic": stats["topic"],
        "correct": stats["correct"],
        "total": stats["total"],
        "percent": stats["percent"],
        "final_level": logic.LEVEL_NAMES[stats["final_level"]],
        "strong": ", ".join(stats["strong"]) or "אין",
        "weak": ", ".join(stats["weak"]) or "אין",
    })
    return {"report": logic.format_report(stats, reply.text)}


# ---------- The decision after check_answer (a function, not a node) ----------

def route(state: State) -> str:
    finished = logic.should_finish(state.get("finish_requested", False),
                                   len(state.get("answer_history", [])))
    return "final_report" if finished else "generate_question"


# ---------- Build the graph ----------

def build_graph():
    builder = StateGraph(State)
    builder.add_node("generate_question", generate_question)
    builder.add_node("ask_user", ask_user)
    builder.add_node("check_answer", check_answer)
    builder.add_node("final_report", final_report)

    builder.add_edge(START, "generate_question")
    builder.add_edge("generate_question", "ask_user")
    builder.add_edge("ask_user", "check_answer")
    builder.add_conditional_edges("check_answer", route,
                                  ["generate_question", "final_report"])
    builder.add_edge("final_report", END)

    # MemorySaver remembers where the graph stopped, per thread_id.
    return builder.compile(checkpointer=MemorySaver())


graph = build_graph()
