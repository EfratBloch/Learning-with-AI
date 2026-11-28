# Smart Study Assistant – AI Adaptive Quiz

An adaptive multiple-choice quiz built with LangGraph, LangChain and LangSmith, using Google Gemini.
The user types any topic and a starting level (Easy, Medium, Hard). The model writes a question,
the user answers, and the level goes up or down by the answers. After 20 questions (or Q) a short report is shown.
It runs in the browser (a React site, see below) or in the terminal.

![The quiz site](images/web-question.png)

## Setup

1. Install Python 3.10 or newer.
2. Create and activate a virtual environment:
   - Windows: `python -m venv .venv` then `.venv\Scripts\activate`
   - Mac/Linux: `python3 -m venv .venv` then `source .venv/bin/activate`
3. Install the libraries: `pip install -r requirements.txt`
4. Copy `.env.example` to `.env` and fill in:
   - `GOOGLE_API_KEY` – your Gemini key
   - `LANGSMITH_API_KEY` – from https://smith.langchain.com → Settings → API Keys
5. Check the Gemini key: `python check_key.py`

## Run

- The quiz in the browser: `python run.py` (opens http://localhost:8000, see "Web interface" below)
- The quiz in the terminal: `python main.py` (the quiz speaks Hebrew, see below)
- The tests: `pytest -v`
- The LangSmith evaluation (see below):
  1. `python create_dataset.py` (once)
  2. `python run_experiment.py v1`
  3. `python run_experiment.py v2`

## Hebrew

Everything the quiz user sees is in Hebrew: the questions, options, explanations and the report.
- `prompts.py`: the app prompt `QUESTION_PROMPT` is v2 plus one line, `HEBREW_RULE`
  (code and Python keywords stay in English). The report prompt also asks for Hebrew.
- Inside the code the levels stay `Easy` / `Medium` / `Hard`; `LEVEL_NAMES` in `logic.py` gives the Hebrew names.
- The Windows terminal does not support right-to-left text, so Hebrew would show reversed.
  `main.py` fixes it with `python-bidi` (`FIX_HEBREW = True`). If your terminal already supports
  right-to-left and the text looks reversed, set `FIX_HEBREW = False`.

## Web interface (React)

Everything runs on your own computer: a small Python server (`api.py`, FastAPI) runs the graph,
and the same server shows the React site. Anyone who downloads the project needs only Python and their own
Gemini key in `.env` (Setup above). Node.js is **not** needed to run it, because the built site (`web/dist`) is in the repo.

Run: `python run.py`, the browser opens at http://localhost:8000. Stop with `Ctrl+C`.
On Windows you can also just double-click `start-quiz.bat` (no VS Code needed). Close the black window to stop.

How it uses the graph (the same graph as `main.py`):

| The site | The server (`api.py`) | The graph |
|---|---|---|
| Topic + level, "start" | `POST /api/start` with a new `thread_id` | runs until `interrupt()` in `ask_user`, returns the question |
| Click an answer | `POST /api/answer` | `Command(resume="0"-"3")` |
| "סיום ודוח" (finish) | `POST /api/answer` with `"q"` | `Command(resume="q")`, `final_report` runs |

- `MemorySaver` + `thread_id` keep each quiz between clicks, so several people (tabs) can practice at once.
- The answer is streamed back in 2 lines (NDJSON): the feedback right after `check_answer`, and then the next question.
  So the site shows the explanation while the model is still writing the next question.
- The correct answer is not sent to the browser with the question, only after answering.
- The site is in Hebrew, right-to-left; code stays left-to-right. The terminal fix (`FIX_HEBREW`, `python-bidi`) is used only in `main.py`.

### Changing the design (needs Node.js)

The site's code is in `web/src` (`App.jsx` = the screens, `styles.css` = the design).
1. Install Node.js (LTS) from https://nodejs.org, once.
2. In one terminal: `python run.py` (the server). In a second terminal: `cd web`, `npm install` (once), `npm run dev`.
3. Open http://localhost:5173 . Every save in `web/src` shows up at once.
4. When done: `npm run build` (in `web`). This updates `web/dist`, which is what `python run.py` shows. Commit it.

### The API key

The Gemini key is read only by the Python server, from `.env`, and never reaches the browser or GitHub
(`.env` is in `.gitignore`). Each person who downloads the project uses their own key.

| Start | Answer + explanation | Report |
|---|---|---|
| ![Start](images/web-start.png) | ![Question](images/web-question.png) | ![Report](images/web-report.png) |

## The graph

```mermaid
flowchart LR
    S([START]) --> G[generate_question]
    G --> A[ask_user<br/>interrupt]
    A --> C[check_answer]
    C -->|route: not finished| G
    C -->|route: Q pressed or 20 questions| R[final_report]
    R --> E([END])
```

- **Loop + conditional edge:** after `check_answer`, the `route` function decides: another question, or the report.
- **Human-in-the-loop:** `ask_user` calls `interrupt()`. The graph stops and waits; `main.py` resumes it with
  `Command(resume=answer)` (the site does the same through `api.py`). `MemorySaver` + `thread_id` remember where the graph stopped.

## Project structure

| File | Purpose |
|---|---|
| `graph.py` | The graph and its nodes |
| `state.py` | The State definition and the `Question` shape |
| `logic.py` | Difficulty, finish and report rules (no model, easy to test) |
| `prompts.py` | Prompts for the model: question v1 and v2, report |
| `main.py` | Run in the terminal |
| `api.py` | The web server: the graph over HTTP, and the React site |
| `run.py` | Starts the web server and opens the browser |
| `web/` | The React site (`src` = code, `dist` = built site) |
| `create_dataset.py` | Creates the LangSmith Dataset (20 requests) |
| `evaluators.py` | The quality checks for the experiments |
| `run_experiment.py` | Runs one experiment (v1 or v2) in LangSmith |
| `tests/` | pytest tests |

## Rules (logic.py)

| Situation | What happens |
|---|---|
| 2 correct in a row | Level goes up one step, streak resets |
| Wrong answer | Level goes down one step, streak resets |
| At Hard / at Easy | Stays at the same level |
| Mastery: 3 of the last 4 correct, at least one at Medium or Hard | A message only, the quiz goes on |
| Q pressed, or 20 questions answered | Final report |

## LangSmith

### Tracing

With `LANGSMITH_TRACING=true` in `.env`, every run of the graph is sent to LangSmith as a Trace,
with every node and every call to Gemini (input, output, time, tokens). No code change is needed.

### Evaluation: before and after

**Dataset** (`python-quiz-questions`): 20 fixed requests for a Python question –
topic, difficulty and concept (Variables, Lists, Loops, Functions, and a few narrower ones), all 3 levels.
Both prompt versions run on the same 20 requests, so the scores can be compared fairly.

**Evaluators** (`evaluators.py`), each gives 1 (passed) or 0 (failed):

| Evaluator | How | What it checks |
|---|---|---|
| `structure` | Code | Exactly 4 different options, and `correct_index` is 0-3 |
| `correctness` | LLM-as-judge | The marked option is really correct, and the only correct one |
| `difficulty_match` | LLM-as-judge | The question matches the requested level |

The two judge checks are asked in one call, to save model quota.

**The change:** v1 only said "Difficulty: Hard". v2 (`QUESTION_PROMPT_V2`) adds `LEVEL_GUIDE`:
a definition and an example question for each level
(Easy = one basic fact, Medium = apply the concept / read 2-4 lines of code, Hard = edge case or common mistake).

The experiments use `QUESTION_PROMPT_V1` and `QUESTION_PROMPT_V2` without the Hebrew line,
so the results below are for English questions.

### Results

| Metric | v1 (before) | v2 (after) |
|---|---|---|
| structure | 1.00 | 1.00 |
| correctness | 1.00 | 0.95 |
| difficulty_match | **0.70** | **1.00** |

![Comparing the two experiments](images/compare-v1-v2.png)

![The v2 experiment](images/experiment-v2.png)

Note: the judge uses the same `LEVEL_GUIDE` as v2. So part of the improvement is that the model and the
judge now mean the same thing by "Medium". Without a written definition, "Medium" is just a guess.

### Insights from the Traces

**1. Without a definition, the model guesses the level – and misses 30% of the time.**
In v1, 6 of 20 questions did not match the requested level. For example, a *Medium* request got a question on
mutable default arguments (`def f(x=[])`); the judge explained this is a classic pitfall, so it is *Hard*.
After adding a definition and an example per level (v2), all 20 matched.

**2. Harder questions are easier to get wrong – the judge caught a real mistake.**
In v2 one *Hard* question (changing a list while looping over it) had the wrong answer marked.
The judge traced the code step by step and showed the real output was a different option.
So the improvement has a cost: v2 writes truly hard questions, and one of them was wrong.
The comparison also shows v2 uses more input tokens (the prompt is longer), so each question costs a bit more.
A next step could be a "self-check" node that traces the code before showing the question.

**3. The Traces found a bug that the terminal did not show.**
Every question's trace was marked red with `GeneratorExit`, although the quiz worked fine.
The cause: `main.py` did `return` from inside the `graph.stream(...)` loop, which closed the stream by force.
The fix: let the loop finish and return the question after it.

Before the fix:

![Before the fix – failed traces](images/before-fix-overview.png)

![The GeneratorExit error](images/before-fix-error.png)

After the fix (newest on top – green; the older red ones are from before the fix and one rate-limit error):

![After the fix](images/after-fix-traces.png)
