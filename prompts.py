"""Prompts for the model (stage 3 + Hebrew).

ChatPromptTemplate is a LangChain "form" with {placeholders}.
We fill them in at run time with .invoke({...}).
"""
from langchain_core.prompts import ChatPromptTemplate

# v1: the simple prompt (the "before" experiment in LangSmith).
QUESTION_PROMPT_V1 = ChatPromptTemplate.from_messages([
    ("system", "You write multiple-choice quiz questions. "
               "Each question has exactly 4 different options and exactly one correct answer."),
    ("human", "Topic: {topic}\n"
              "Difficulty: {difficulty}\n"
              "Questions already asked (do not repeat them or ask the same thing):\n"
              "{asked}\n\n"
              "Write one new question."),
])


# What each level means. v2 gives this to the model, and the LangSmith judge
# (evaluators.py) uses the same text, so both mean the same thing by "Easy".
LEVEL_GUIDE = """Easy: checks one basic fact or definition. A beginner who read the first lesson can answer. No tricky details.
Example (Python lists): Which symbol is used to create a list in Python? -> [ ]

Medium: the student must apply the concept, usually by reading 2-4 lines of code and saying the result.
Example (Python lists): What does print([1, 2, 3][1:]) print? -> [2, 3]

Hard: needs deep understanding: an edge case, a common mistake, or how two ideas work together. A beginner would most likely get it wrong.
Example (Python lists): a = [1, 2]; b = a; b.append(3). What is a now? -> [1, 2, 3]"""

# v2: the improved prompt = v1 + a definition and an example for each level.
QUESTION_PROMPT_V2 = ChatPromptTemplate.from_messages([
    ("system", "You write multiple-choice quiz questions. "
               "Each question has exactly 4 different options and exactly one correct answer.\n"
               "The question must match the requested difficulty exactly. The levels:\n"
               "{level_guide}\n"
               "Wrong options should look reasonable, not silly."),
    ("human", "Topic: {topic}\n"
              "Difficulty: {difficulty}\n"
              "Questions already asked (do not repeat them or ask the same thing):\n"
              "{asked}\n\n"
              "Write one new question."),
]).partial(level_guide=LEVEL_GUIDE)

# The language the user sees. Added only to the app prompt below, so the
# LangSmith experiments (v1, v2) stay exactly as they were measured.
HEBREW_RULE = ("Write the question, the 4 options, the explanation and the concept in Hebrew. "
               "Keep code, Python keywords and technical names in English, as they are.")

# The prompt the app uses: v2 + the Hebrew rule.
# (To go back to English, use QUESTION_PROMPT_V2 here.)
QUESTION_PROMPT = QUESTION_PROMPT_V2 + [("system", HEBREW_RULE)]


# The report: the numbers are calculated in code (logic.py),
# the model only writes a short recommendation from them.
RECOMMENDATION_PROMPT = ChatPromptTemplate.from_messages([
    ("system", "You are a friendly study coach. Answer in Hebrew, in 2-3 short sentences."),
    ("human", "A student practiced the topic: {topic}\n"
              "Score: {correct} of {total} correct ({percent}%)\n"
              "Final level: {final_level}\n"
              "Strong concepts: {strong}\n"
              "Weak concepts: {weak}\n\n"
              "Write a short recommendation: what to practice next and at which level."),
])
