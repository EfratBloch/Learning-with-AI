"""Run the quiz in the terminal (stage 3 + Hebrew).

Run:  python main.py
"""
import textwrap
import uuid

from langgraph.types import Command

from graph import graph
from logic import LEVEL_NAMES, MAX_QUESTIONS

try:                                    # python-bidi 0.5 and newer
    from bidi import get_display
except ImportError:                     # older python-bidi
    from bidi.algorithm import get_display

LETTERS = "ABCD"
LEVELS = {"1": "Easy", "2": "Medium", "3": "Hard"}

# The Windows terminal shows Hebrew letters in reverse order (right-to-left
# is not supported there). get_display() from python-bidi flips each line so
# it reads correctly. If Hebrew looks reversed WITH this fix (your terminal
# already handles right-to-left), change to False.
FIX_HEBREW = True
LINE_WIDTH = 70   # long lines are cut first, then flipped, so they stay in order


def rtl(line: str) -> str:
    """One line, ready to print."""
    return get_display(line) if FIX_HEBREW else line


def say(text: str = ""):
    """print() for Hebrew: cuts long lines and flips each one."""
    for line in str(text).split("\n"):
        parts = textwrap.wrap(line, LINE_WIDTH) if FIX_HEBREW else [line]
        for part in parts or [""]:
            print(rtl(part), flush=True)


def ask(prompt: str) -> str:
    """input() for Hebrew."""
    return input(rtl(prompt))


def ask_topic_and_level():
    topic = ask("על איזה נושא לתרגל? ").strip() or "Python"
    choice = ask("רמת התחלה - 1 קל, 2 בינוני, 3 קשה: ").strip()
    return topic, LEVELS.get(choice, "Easy")


def read_answer() -> str:
    """Return "0"-"3" for A-D, or "q" to finish."""
    while True:
        text = ask("התשובה שלך (A-D, או Q לסיום): ").strip().upper()
        if text == "Q":
            return "q"
        if len(text) == 1 and text in LETTERS:
            return str(LETTERS.index(text))
        say("נא להקליד A, B, C, D או Q.")


def show_question(q: dict, number: int, level: str):
    say(f"\n--- שאלה {number} מתוך {MAX_QUESTIONS} ({LEVEL_NAMES[level]}) ---")
    say(q["question"])
    for letter, option in zip(LETTERS, q["options"]):
        say(f"{letter}. {option}")


def show_feedback(record: dict):
    if record["is_correct"]:
        say("נכון!")
    else:
        # The answer gets its own line: code like [2, 3] inside a Hebrew
        # sentence can come out jumbled in the terminal.
        say("לא נכון. התשובה הנכונה:")
        say(record["correct_option"])
    say(f"הסבר: {record['explanation']}")
    old, new = record["difficulty"], record["new_difficulty"]
    if new != old:
        say(f"הרמה השתנתה: מ{LEVEL_NAMES[old]} ל{LEVEL_NAMES[new]}")
    if record.get("mastery_now"):
        say("*** הגעת לשליטה בנושא! אפשר להמשיך לתרגל או להקיש Q. ***")


def run_until_pause(graph_input, config):
    """Run the graph until it pauses at interrupt() or ends.

    graph.stream(..., stream_mode="updates") gives us each node's result
    the moment that node finishes. So the feedback is printed right after
    check_answer, before the model starts writing the next question.
    Returns the next question, or None when the graph has ended.

    We let the loop run to its end (no "return" inside it). Leaving a stream
    in the middle closes it by force, and LangSmith then marks the run as
    an error (GeneratorExit).
    """
    question = None
    for chunk in graph.stream(graph_input, config, stream_mode="updates"):
        update = chunk.get("check_answer")
        if update:                                   # empty when Q was pressed
            show_feedback(update["answer_history"][-1])
            say("\nרגע, מכין את השאלה הבאה...")
        if "__interrupt__" in chunk:
            question = chunk["__interrupt__"][0].value
    return question


def main():
    topic, level = ask_topic_and_level()
    # One thread_id = one practice session. MemorySaver keeps its State.
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    start = {"topic": topic, "difficulty": level,
             "answer_history": [], "streak": 0,
             "mastery_announced": False, "finish_requested": False}
    say("מכין את השאלה הראשונה...")
    question = run_until_pause(start, config)

    while question is not None:
        state = graph.get_state(config).values     # the saved State
        number = len(state.get("answer_history", [])) + 1
        show_question(question, number, state["difficulty"])
        answer = read_answer()
        question = run_until_pause(Command(resume=answer), config)

    say("\n===== דוח סיום =====")
    say(graph.get_state(config).values["report"])


if __name__ == "__main__":
    main()
