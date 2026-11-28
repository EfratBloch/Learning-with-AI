// Talking to the Python server (api.py).
// The server answers in NDJSON: one JSON object per line, sent the moment it is ready.
// After an answer the first line is the feedback, the second is the next question
// (or the report), so we can show the explanation while the model is still writing.
// While developing (npm run dev), Vite sends /api to the Python server on port 8000.

async function stream(path, body, onEvent) {
  const res = await fetch(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!res.ok) {
    const data = await res.json().catch(() => ({}))
    throw new Error(data.detail || `שגיאת שרת (${res.status})`)
  }
  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  while (true) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const lines = buffer.split('\n')
    buffer = lines.pop()                       // the last piece may not be complete yet
    for (const line of lines) {
      if (!line.trim()) continue
      const event = JSON.parse(line)
      if (event.type === 'error') throw new Error(event.message)
      onEvent(event)
    }
  }
}

export const startQuiz = (topic, level, onEvent) =>
  stream('/api/start', { topic, level }, onEvent)

export const sendAnswer = (threadId, answer, onEvent) =>
  stream('/api/answer', { thread_id: threadId, answer }, onEvent)
