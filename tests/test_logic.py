"""Tests for logic.py. Run from the quiz-app folder:  pytest -v

Each test_ function checks one rule. "assert X" means: X must be True,
otherwise the test fails and pytest shows what went wrong.
"""
from logic import (format_report, has_mastery, next_difficulty,
                   report_stats, should_finish)


def answer(is_correct, difficulty="Medium", concept="Loops"):
    """A small helper: one fake record of answer_history."""
    return {"is_correct": is_correct, "difficulty": difficulty, "concept": concept}


# ---------- Difficulty ----------

def test_one_correct_keeps_level_and_counts_streak():
    assert next_difficulty("Easy", 0, True) == ("Easy", 1)


def test_two_correct_in_a_row_level_up_and_reset_streak():
    assert next_difficulty("Easy", 1, True) == ("Medium", 0)
    assert next_difficulty("Medium", 1, True) == ("Hard", 0)


def test_two_correct_at_hard_stays_hard():
    assert next_difficulty("Hard", 1, True) == ("Hard", 0)


def test_wrong_answer_level_down_and_reset_streak():
    assert next_difficulty("Hard", 1, False) == ("Medium", 0)
    assert next_difficulty("Medium", 0, False) == ("Easy", 0)


def test_wrong_at_easy_stays_easy():
    assert next_difficulty("Easy", 1, False) == ("Easy", 0)


def test_full_sequence():
    # correct, correct -> Medium; correct, correct -> Hard; wrong -> Medium
    level, streak = "Easy", 0
    for ok in [True, True, True, True, False]:
        level, streak = next_difficulty(level, streak, ok)
    assert (level, streak) == ("Medium", 0)


# ---------- Mastery ----------

def test_mastery_3_of_last_4_with_medium():
    history = [answer(True, "Easy"), answer(False, "Medium"),
               answer(True, "Medium"), answer(True, "Medium")]
    assert has_mastery(history)


def test_no_mastery_when_all_correct_are_easy():
    history = [answer(True, "Easy"), answer(True, "Easy"), answer(True, "Easy")]
    assert not has_mastery(history)


def test_no_mastery_with_only_2_of_last_4():
    history = [answer(True), answer(True), answer(True),   # old answers
               answer(False), answer(True), answer(False), answer(True)]
    assert not has_mastery(history)   # only the last 4 count


# ---------- Finish ----------

def test_finish_when_user_presses_q():
    assert should_finish(True, 3)


def test_finish_after_20_questions():
    assert should_finish(False, 20)


def test_continue_before_20_questions():
    # Even at Hard, and even with mastery, the quiz goes on until 20 or Q.
    assert not should_finish(False, 19)


# ---------- Report ----------

def test_report_numbers_and_concepts():
    history = [answer(True, concept="Loops"), answer(True, concept="loops "),
               answer(False, concept="Lists"), answer(True, concept="Lists"),
               answer(False, concept="Functions")]
    stats = report_stats("Python", history, "Medium")
    assert stats["total"] == 5
    assert stats["correct"] == 3
    assert stats["percent"] == 60
    assert stats["strong"] == ["Loops"]        # "Loops" and "loops " are the same concept
    assert stats["weak"] == ["Functions"]      # Lists is 50%: not strong, not weak


def test_report_with_no_answers():
    stats = report_stats("Python", [], "Easy")
    assert stats["total"] == 0 and stats["percent"] == 0


def test_format_report_contains_all_parts():
    stats = report_stats("Python", [answer(True)], "Hard")
    text = format_report(stats, "Keep practicing loops.")
    for part in ["נושא: Python", "שאלות: 1", "תשובות נכונות: 1 (100%)",
                 "רמה סופית: קשה", "נושאים חזקים: Loops",
                 "נושאים לחיזוק: -", "המלצה: Keep practicing loops."]:
        assert part in text
