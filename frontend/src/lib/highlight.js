// Build the backdrop HTML for the editor overlay: the same text as the
// textarea, with flagged character ranges wrapped in <span> elements carrying a
// severity-colored wavy underline. Rendered behind a transparent textarea whose
// metrics match exactly, so the squiggles line up with the characters.

const SEVERITY_RANK = { info: 1, warning: 2, error: 3 }

function escapeHtml(s) {
  return s
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
}

// For one line, produce an array of severity levels per character (or null).
function severityMap(lineLen, lineFindings) {
  const map = new Array(lineLen).fill(null)
  for (const f of lineFindings) {
    for (let c = f.col_start; c < f.col_end && c < lineLen; c++) {
      const cur = map[c]
      if (!cur || SEVERITY_RANK[f.severity] > SEVERITY_RANK[cur]) {
        map[c] = f.severity
      }
    }
  }
  return map
}

export function buildBackdrop(script, findings) {
  const lines = script.split('\n')
  const byLine = new Map()
  for (const f of findings) {
    if (!byLine.has(f.line)) byLine.set(f.line, [])
    byLine.get(f.line).push(f)
  }

  const out = lines.map((line, i) => {
    const lineFindings = byLine.get(i + 1) || []
    if (lineFindings.length === 0) return escapeHtml(line)

    const map = severityMap(line.length, lineFindings)
    let html = ''
    let run = ''
    let runSev = null
    const flush = () => {
      if (run === '') return
      html += runSev
        ? `<span class="sq sq-${runSev}">${escapeHtml(run)}</span>`
        : escapeHtml(run)
      run = ''
    }
    for (let c = 0; c < line.length; c++) {
      if (map[c] !== runSev) {
        flush()
        runSev = map[c]
      }
      run += line[c]
    }
    flush()
    return html
  })

  // Trailing newline keeps the backdrop height in step with the textarea.
  return out.join('\n') + '\n'
}
