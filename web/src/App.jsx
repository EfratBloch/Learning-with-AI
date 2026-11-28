import { useState } from 'react'
import { startQuiz, sendAnswer } from './api.js'
import RichText from './RichText.jsx'

const LEVELS = [
  { id: 'Easy', name: 'קל', icon: '🌱', hint: 'מושגי יסוד והגדרות' },
  { id: 'Medium', name: 'בינוני', icon: '⚡', hint: 'יישום והבנת קוד' },
  { id: 'Hard', name: 'קשה', icon: '🔥', hint: 'מקרי קצה ומלכודות' },
]
const LETTERS = ['א', 'ב', 'ג', 'ד']
const TOPICS = ['Python', 'SQL', 'JavaScript', 'מבני נתונים', 'גאוגרפיה', 'כימיה']

export default function App() {
  // screen: 'start' | 'quiz' | 'report'
  const [screen, setScreen] = useState('start')
  const [threadId, setThreadId] = useState(null)
  const [question, setQuestion] = useState(null)   // the question on screen
  const [status, setStatus] = useState(null)       // number, level, correct...
  const [chosen, setChosen] = useState(null)       // index the user clicked
  const [feedback, setFeedback] = useState(null)   // result of the last answer
  const [next, setNext] = useState(null)           // the next question / report, ready in the background
  const [report, setReport] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  // Every event from the server goes through here.
  function handle(event) {
    if (event.thread_id) setThreadId(event.thread_id)
    if (event.type === 'feedback') setFeedback(event.feedback)
    if (event.type === 'question' || event.type === 'report') setNext(event)
  }

  async function run(action) {
    setError('')
    setBusy(true)
    try {
      await action()
    } catch (e) {
      setError(e.message || 'משהו השתבש')
    } finally {
      setBusy(false)
    }
  }

  // Show what is waiting in "next" (a question or the report).
  function showNext(event) {
    setChosen(null)
    setFeedback(null)
    setNext(null)
    if (event.type === 'question') {
      setQuestion(event.question)
      setStatus(event.status)
      setScreen('quiz')
    } else {
      setReport(event)
      setStatus(event.status)
      setScreen('report')
    }
  }

  function begin(topic, level) {
    setScreen('loading')
    run(async () => {
      let first = null
      await startQuiz(topic, level, (e) => { handle(e); if (e.type === 'question') first = e })
      if (first) showNext(first)
    }).then(() => setScreen((s) => (s === 'loading' ? 'start' : s)))
  }

  function answer(i) {
    if (chosen !== null) return
    setChosen(i)
    run(() => sendAnswer(threadId, String(i), handle))
  }

  function finish() {
    // "q" goes to the question that is waiting at interrupt() right now.
    setScreen('finishing')
    run(async () => {
      let rep = null
      await sendAnswer(threadId, 'q', (e) => { handle(e); if (e.type === 'report') rep = e })
      if (rep) showNext(rep)
    })
  }

  function restart() {
    setScreen('start'); setThreadId(null); setQuestion(null); setStatus(null)
    setChosen(null); setFeedback(null); setNext(null); setReport(null); setError('')
  }

  // Finish is possible when a question is waiting: before answering, or once the next one is ready.
  const canFinish = screen === 'quiz' && !busy && (chosen === null || next?.type === 'question')

  return (
    <div className="page">
      <div className="bg-orb orb-1" /><div className="bg-orb orb-2" /><div className="bg-orb orb-3" />
      <header className="topbar">
        <div className="brand" onClick={restart} role="button">
          <span className="logo">🎓</span>
          <span>לומדים <b>חכם</b></span>
        </div>
        {status && screen === 'quiz' && <Stats status={status} />}
      </header>

      <main className="main">
        {error && <div className="toast" onClick={() => setError('')}>⚠️ {error}</div>}

        {screen === 'start' && <Start onStart={begin} />}
        {screen === 'loading' && <Loading text="בונים את השאלה הראשונה בשבילך..." />}
        {screen === 'finishing' && <Loading text="מסכמים את התרגול ומכינים דוח..." />}

        {screen === 'quiz' && question && (
          <div className="quiz fade-in" key={status?.number}>
            <Progress status={status} />
            <section className="card question-card">
              <div className="q-meta">
                <span className={`pill level-${status.level}`}>{status.level_name}</span>
                <span className="pill ghost">{question.concept}</span>
                <span className="q-num">שאלה {status.number} מתוך {status.max_questions}</span>
              </div>
              <RichText text={question.question} className="q-text" />
              <div className="options">
                {question.options.map((opt, i) => (
                  <button key={i} className={optionClass(i, chosen, feedback, question)}
                          onClick={() => answer(i)} disabled={chosen !== null}>
                    <span className="letter">{LETTERS[i]}</span>
                    <RichText text={opt} className="opt-text" />
                    {chosen === i && !feedback && <span className="dot-spin" />}
                  </button>
                ))}
              </div>
            </section>

            {feedback && <Feedback fb={feedback} />}

            <div className="actions">
              {feedback && (
                <button className="btn primary" disabled={!next} onClick={() => showNext(next)}>
                  {!next ? <><span className="spinner" /> מכינים את השאלה הבאה...</>
                    : next.type === 'report' ? 'לדוח הסיום ←' : 'לשאלה הבאה ←'}
                </button>
              )}
              <button className="btn ghost" onClick={finish} disabled={!canFinish}>סיום ודוח ✋</button>
            </div>
          </div>
        )}

        {screen === 'report' && report && <Report report={report} onRestart={restart} />}
      </main>

      <footer className="foot">LangGraph · LangChain · Gemini · LangSmith</footer>
    </div>
  )
}

function optionClass(i, chosen, feedback, question) {
  let c = 'option'
  if (chosen === i) c += ' chosen'
  if (feedback) {
    if (question.options[i] === feedback.correct_option) c += ' correct'
    else if (chosen === i) c += ' wrong'
    else c += ' faded'
  }
  return c
}

function Start({ onStart }) {
  const [topic, setTopic] = useState('')
  const [level, setLevel] = useState('Easy')
  const submit = (e) => { e.preventDefault(); onStart(topic.trim() || 'Python', level) }
  return (
    <form className="start fade-in" onSubmit={submit}>
      <div className="hero">
        <span className="eyebrow">✨ חידון אדפטיבי מבוסס AI</span>
        <h1>לומדים בקצב <span className="grad">שמתאים בדיוק לכם</span></h1>
        <p>בוחרים נושא ורמה. כל תשובה נכונה מעלה את האתגר, וכל טעות מחזירה צעד אחורה, עד שהחומר יושב טוב.</p>
      </div>

      <div className="card start-card">
        <label className="label">על איזה נושא לתרגל?</label>
        <input className="input" value={topic} onChange={(e) => setTopic(e.target.value)}
               placeholder="לדוגמה: Python, רשימות, לולאות..." autoFocus />
        <div className="chips">
          {TOPICS.map((t) => (
            <button type="button" key={t} className={`chip ${topic === t ? 'on' : ''}`} onClick={() => setTopic(t)}>{t}</button>
          ))}
        </div>

        <label className="label">רמת התחלה</label>
        <div className="levels">
          {LEVELS.map((l) => (
            <button type="button" key={l.id} className={`level-card ${level === l.id ? 'on' : ''} lv-${l.id}`}
                    onClick={() => setLevel(l.id)}>
              <span className="lv-icon">{l.icon}</span>
              <span className="lv-name">{l.name}</span>
              <span className="lv-hint">{l.hint}</span>
            </button>
          ))}
        </div>

        <button className="btn primary big" type="submit">התחלת תרגול ←</button>
      </div>

      <div className="features">
        <div><b>20</b><span>שאלות בתרגול</span></div>
        <div><b>3</b><span>רמות קושי</span></div>
        <div><b>2 ברצף</b><span>ועולים רמה</span></div>
      </div>
    </form>
  )
}

function Stats({ status }) {
  return (
    <div className="stats">
      <span>✅ {status.correct}</span>
      <span className={`pill level-${status.level}`}>{status.level_name}</span>
    </div>
  )
}

function Progress({ status }) {
  const pct = (status.answered / status.max_questions) * 100
  return (
    <div className="progress"><div className="bar" style={{ width: `${pct}%` }} /></div>
  )
}

function Feedback({ fb }) {
  const changed = fb.new_difficulty !== fb.difficulty
  const up = ['Easy', 'Medium', 'Hard'].indexOf(fb.new_difficulty) > ['Easy', 'Medium', 'Hard'].indexOf(fb.difficulty)
  return (
    <section className={`card feedback slide-up ${fb.is_correct ? 'ok' : 'bad'}`}>
      <div className="fb-head">
        <span className="fb-icon">{fb.is_correct ? '🎉' : '💡'}</span>
        <h3>{fb.is_correct ? 'תשובה נכונה!' : 'לא הפעם'}</h3>
      </div>
      {!fb.is_correct && (
        <div className="fb-correct"><span>התשובה הנכונה:</span> <RichText text={fb.correct_option} /></div>
      )}
      <RichText text={fb.explanation} className="fb-text" />
      <div className="fb-tags">
        {changed && (
          <span className={`tag ${up ? 'up' : 'down'}`}>
            {up ? '⬆️ עולים רמה' : '⬇️ יורדים רמה'}: {fb.difficulty_name} ← {fb.new_difficulty_name}
          </span>
        )}
        {fb.mastery_now && <span className="tag gold">🏆 הגעתם לשליטה בנושא! אפשר להמשיך או לסיים</span>}
      </div>
      {fb.mastery_now && <Confetti />}
    </section>
  )
}

function Loading({ text }) {
  return (
    <div className="loading fade-in">
      <div className="loader"><span /><span /><span /></div>
      <p>{text}</p>
      <div className="card skeleton"><i /><i /><i className="short" /></div>
    </div>
  )
}

function Ring({ percent }) {
  const r = 70, c = 2 * Math.PI * r
  return (
    <svg className="ring" viewBox="0 0 180 180">
      <defs>
        <linearGradient id="rg" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#a78bfa" /><stop offset="1" stopColor="#22d3ee" />
        </linearGradient>
      </defs>
      <circle cx="90" cy="90" r={r} className="ring-bg" />
      <circle cx="90" cy="90" r={r} className="ring-fg" stroke="url(#rg)"
              strokeDasharray={c} strokeDashoffset={c * (1 - percent / 100)} />
      <text x="90" y="98" textAnchor="middle" className="ring-text">{percent}%</text>
    </svg>
  )
}

function Report({ report, onRestart }) {
  const s = report.stats
  if (!s || s.total === 0) {
    return (
      <div className="card report fade-in">
        <h2>לא נענו שאלות</h2>
        <p className="muted">אין עדיין נתונים לדוח. אפשר להתחיל תרגול חדש.</p>
        <button className="btn primary" onClick={onRestart}>חידון חדש</button>
      </div>
    )
  }
  return (
    <div className="report fade-in">
      <div className="card report-hero">
        <Ring percent={s.percent} />
        <div>
          <span className="eyebrow">דוח סיום · {s.topic}</span>
          <h2>{s.percent >= 80 ? 'עבודה מצוינת! 🌟' : s.percent >= 50 ? 'התקדמות יפה 💪' : 'יש על מה לעבוד 📚'}</h2>
          <div className="metrics">
            <div><b>{s.correct}/{s.total}</b><span>נכונות</span></div>
            <div><b>{s.final_level_name}</b><span>רמה סופית</span></div>
          </div>
        </div>
      </div>

      <div className="grid2">
        <div className="card">
          <h4>💪 נושאים חזקים</h4>
          <div className="chips">{s.strong.length ? s.strong.map((c) => <span key={c} className="chip on green">{c}</span>) : <span className="muted">עדיין אין</span>}</div>
        </div>
        <div className="card">
          <h4>🎯 נושאים לחיזוק</h4>
          <div className="chips">{s.weak.length ? s.weak.map((c) => <span key={c} className="chip on red">{c}</span>) : <span className="muted">אין, כל הכבוד!</span>}</div>
        </div>
      </div>

      {report.recommendation && (
        <div className="card reco"><h4>🧭 ההמלצה שלנו</h4><RichText text={report.recommendation} /></div>
      )}

      <details className="card history">
        <summary>כל השאלות ({report.history.length})</summary>
        <ol>
          {report.history.map((h, i) => (
            <li key={i} className={h.is_correct ? 'ok' : 'bad'}>
              <span className="mark">{h.is_correct ? '✓' : '✗'}</span>
              <RichText text={h.question} />
              <span className="pill ghost small">{h.level_name}</span>
            </li>
          ))}
        </ol>
      </details>

      <button className="btn primary big" onClick={onRestart}>חידון חדש ↻</button>
    </div>
  )
}

function Confetti() {
  const colors = ['#a78bfa', '#22d3ee', '#f472b6', '#facc15', '#34d399']
  return (
    <div className="confetti" aria-hidden>
      {Array.from({ length: 40 }).map((_, i) => (
        <i key={i} style={{ left: `${(i * 37) % 100}%`, background: colors[i % 5], animationDelay: `${(i % 10) * 0.08}s` }} />
      ))}
    </div>
  )
}
