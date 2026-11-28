"""Difficulty, finish and report rules (stage 2).

Plain Python only: no model, no LangGraph. That makes every rule
easy to test with pytest (see tests/test_logic.py).
"""

LEVELS = ["Easy", "Medium", "Hard"]   # from lowest to highest
# Inside the code the levels stay in English. The user sees these names:
LEVEL_NAMES = {"Easy": "קל", "Medium": "בינוני", "Hard": "קשה"}
MAX_QUESTIONS = 20                    # questions in one practice session
STREAK_TO_LEVEL_UP = 2                # correct in a row needed to go up

STRONG_FROM = 0.7   # a concept with 70% correct or more is "strong"
WEAK_BELOW = 0.5    # a concept with less than 50% correct is "weak"


# ---------- Difficulty ----------

def next_difficulty(level: str, streak: int, is_correct: bool) -> tuple[str, int]:
    """Return (new_level, new_streak) after one answer.

    - correct: streak + 1. When the streak reaches 2, go up one level
      (stay at Hard if already there) and reset the streak to 0.
    - wrong: go down one level (stay at Easy if already there), streak 0.
    """
    i = LEVELS.index(level)
    if not is_correct:
        return LEVELS[max(i - 1, 0)], 0
    streak += 1
    if streak >= STREAK_TO_LEVEL_UP:
        return LEVELS[min(i + 1, len(LEVELS) - 1)], 0
    return level, streak


# ---------- Mastery (a message only, the quiz goes on) ----------

def has_mastery(history: list) -> bool:
    """3 correct out of the last 4 answers, and at least one of those
    correct answers was at Medium or Hard."""
    last4 = history[-4:]
    correct = [h for h in last4 if h["is_correct"]]
    if len(correct) < 3:
        return False
    return any(h["difficulty"] != "Easy" for h in correct)


# ---------- Finish ----------

def should_finish(finish_requested: bool, answered: int,
                  max_questions: int = MAX_QUESTIONS) -> bool:
    """Finish when the user pressed Q, or after max_questions answers.
    Reaching Hard (or mastery) does not finish the quiz."""
    return finish_requested or answered >= max_questions


# ---------- Report ----------

def concept_scores(history: list) -> dict:
    """{concept: (correct, total)} for every concept that was asked."""
    scores = {}
    for h in history:
        name = h["concept"].strip().capitalize()
        correct, total = scores.get(name, (0, 0))
        scores[name] = (correct + h["is_correct"], total + 1)
    return scores


def report_stats(topic: str, history: list, final_level: str) -> dict:
    """All the report numbers, calculated in code (not by the model)."""
    total = len(history)
    correct = sum(h["is_correct"] for h in history)
    scores = concept_scores(history)
    return {
        "topic": topic,
        "total": total,
        "correct": correct,
        "percent": round(100 * correct / total) if total else 0,
        "final_level": final_level,
        "strong": [c for c, (ok, n) in scores.items() if ok / n >= STRONG_FROM],
        "weak": [c for c, (ok, n) in scores.items() if ok / n < WEAK_BELOW],
    }


def format_report(stats: dict, recommendation: str) -> str:
    """Turn the numbers and the model's recommendation into text (Hebrew)."""
    strong = ", ".join(stats["strong"]) or "-"
    weak = ", ".join(stats["weak"]) or "-"
    return (f"נושא: {stats['topic']}\n"
            f"שאלות: {stats['total']}\n"
            f"תשובות נכונות: {stats['correct']} ({stats['percent']}%)\n"
            f"רמה סופית: {LEVEL_NAMES[stats['final_level']]}\n"
            f"נושאים חזקים: {strong}\n"
            f"נושאים לחיזוק: {weak}\n"
            f"המלצה: {recommendation}")
