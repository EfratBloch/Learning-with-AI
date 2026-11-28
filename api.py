"""A small web server over the graph, for the React site (stage 4).

Run:  python run.py   (starts this server and opens the browser)

It does two jobs:
1. /api/...  the quiz itself, over the graph.
2. /         the React site, already built, from the folder web/dist.

The graph is the same one main.py uses (graph.py). Only the "screen" changed:
- POST /api/start   starts a quiz and returns the first question.
- POST /api/answer  resumes the graph with Command(resume=answer).

The answer is streamed back in 2 lines (NDJSON): first the feedback
(right after check_answer), then the next question or the report. So the
site shows the explanation while the model is still writing the next question.

The terminal Hebrew fix (FIX_HEBREW / python-bidi in main.py) is NOT used here:
the browser shows right-to-left text correctly by itself.
"""
import json
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from langgraph.types import Command
from pydantic import BaseModel

import logic
from graph import graph
from logic import LEVEL_NAMES, LEVELS, MAX_QUESTIONS

app = FastAPI(title="Smart Study Assistant API")


class StartRequest(BaseModel):
    topic: str
    level: str = "Easy"


class AnswerRequest(BaseModel):
    thread_id: str
    answer: str          # "0"-"3" = the chosen option, "q" = finish


def config_for(thread_id: str) -> dict:
    # One thread_id = one quiz. MemorySaver keeps its State between requests.
    return {"configurable": {"thread_id": thread_id}}


def status(thread_id: str) -> dict:
    """Where the quiz is now, read from the saved State."""
    state = graph.get_state(config_for(thread_id)).values
    history = state.get("answer_history", [])
    return {
        "number": len(history) + 1,
        "max_questions": MAX_QUESTIONS,
        "level": state.get("difficulty"),
        "level_name": LEVEL_NAMES.get(state.get("difficulty"), ""),
        "correct": sum(h["is_correct"] for h in history),
        "answered": len(history),
    }


def public(question: dict) -> dict:
    """The question without the correct answer, so it is not visible in the browser."""
    return {"question": question["question"], "options": question["options"],
            "concept": question["concept"]}


def run_until_pause(graph_input, thread_id: str):
    """Run the graph until interrupt() or the end, and yield lines for the site.

    The loop runs to its end (no return inside), so LangSmith does not mark
    the run as an error (see the README, insight 3).
    """
    config = config_for(thread_id)
    question = None
    for chunk in graph.stream(graph_input, config, stream_mode="updates"):
        update = chunk.get("check_answer")
        if update:                                   # empty when "finish" was pressed
            record = update["answer_history"][-1]
            yield {"type": "feedback", "feedback": {
                **record,
                "difficulty_name": LEVEL_NAMES[record["difficulty"]],
                "new_difficulty_name": LEVEL_NAMES[record["new_difficulty"]],
            }}
        if "__interrupt__" in chunk:
            question = chunk["__interrupt__"][0].value

    if question is not None:
        yield {"type": "question", "question": public(question), "status": status(thread_id)}
    else:                                            # the graph ended: final_report ran
        state = graph.get_state(config).values
        history = state.get("answer_history", [])
        stats = logic.report_stats(state["topic"], history, state["difficulty"])
        report = state.get("report", "")
        # The model's recommendation is the last line of the report text.
        recommendation = report.split("המלצה: ", 1)[1] if "המלצה: " in report else ""
        yield {"type": "report", "report": report, "recommendation": recommendation,
               "stats": {**stats, "final_level_name": LEVEL_NAMES[stats["final_level"]]},
               "history": [{"question": h["question"], "concept": h["concept"],
                            "is_correct": h["is_correct"],
                            "level_name": LEVEL_NAMES[h["difficulty"]]} for h in history],
               "status": status(thread_id)}


def ndjson(events, thread_id: str):
    """Send each event as one JSON line, the moment it is ready."""
    try:
        for event in events:
            yield json.dumps({**event, "thread_id": thread_id}, ensure_ascii=False) + "\n"
    except Exception as error:                       # e.g. no key, or model quota
        yield json.dumps({"type": "error", "message": str(error)}, ensure_ascii=False) + "\n"


@app.post("/api/start")
def start(req: StartRequest):
    if req.level not in LEVELS:
        raise HTTPException(400, "level must be Easy, Medium or Hard")
    thread_id = str(uuid.uuid4())
    first = {"topic": req.topic.strip() or "Python", "difficulty": req.level,
             "answer_history": [], "streak": 0,
             "mastery_announced": False, "finish_requested": False}
    return StreamingResponse(ndjson(run_until_pause(first, thread_id), thread_id),
                             media_type="application/x-ndjson")


@app.post("/api/answer")
def answer(req: AnswerRequest):
    if req.answer not in ("0", "1", "2", "3", "q"):
        raise HTTPException(400, "answer must be 0-3 or q")
    snapshot = graph.get_state(config_for(req.thread_id))
    if not snapshot.next:                            # unknown thread, or quiz already ended
        raise HTTPException(404, "quiz not found, start a new one")
    return StreamingResponse(
        ndjson(run_until_pause(Command(resume=req.answer), req.thread_id), req.thread_id),
        media_type="application/x-ndjson")


@app.get("/api/health")
def health():
    return {"ok": True}


# ---------- The React site ----------
# web/dist is the built site (made by "npm run build" in the web folder).
# It is mounted last, so /api/... above is matched first.
SITE = Path(__file__).parent / "web" / "dist"
if SITE.exists():
    app.mount("/", StaticFiles(directory=SITE, html=True), name="site")
