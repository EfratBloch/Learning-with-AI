// Shows model text: ```code blocks``` and `inline code` stay left-to-right,
// everything else is Hebrew, right-to-left. No library needed.

export default function RichText({ text, className = '' }) {
  const blocks = String(text ?? '').split(/```/)
  return (
    <div className={`rich ${className}`}>
      {blocks.map((block, i) =>
        i % 2 === 1 ? (
          <pre key={i} dir="ltr"><code>{block.replace(/^[a-zA-Z]*\n/, '')}</code></pre>
        ) : (
          block.split('\n').filter((l) => l.trim()).map((line, j) => (
            <p key={`${i}-${j}`}>{inline(line)}</p>
          ))
        ),
      )}
    </div>
  )
}

function inline(line) {
  return line.split(/`([^`]+)`/).map((part, i) =>
    i % 2 === 1 ? <code key={i} dir="ltr">{part}</code> : <span key={i}>{part.replace(/\*\*/g, '')}</span>,
  )
}
