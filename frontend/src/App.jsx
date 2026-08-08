import { useCallback, useEffect, useRef, useState } from 'react'
import Editor from './components/Editor.jsx'
import Palette from './components/Palette.jsx'
import Problems from './components/Problems.jsx'
import Studio from './components/Studio.jsx'
import { getConfig, getTags, lint } from './lib/api.js'

const FALLBACK = `[cheerful] Welcome to Tagsmith!
[WHISPERS] This tag is uppercase by mistake.
[laughts] And this one is misspelled.`

// Absolute string offset of a (1-based line, 0-based col) position.
function offsetOf(text, line, col) {
  const lines = text.split('\n')
  let offset = 0
  for (let i = 0; i < line - 1; i++) offset += lines[i].length + 1
  return offset + col
}

export default function App() {
  const [script, setScript] = useState(FALLBACK)
  const [result, setResult] = useState({ findings: [], stats: {} })
  const [cfg, setCfg] = useState(null)
  const [tags, setTags] = useState(null)
  const textareaRef = useRef(null)
  const lintTimer = useRef(null)

  // Load config (default sample script + mock/live) and the tag dictionary.
  useEffect(() => {
    getConfig()
      .then((c) => {
        setCfg(c)
        if (c.sample_script) setScript(c.sample_script.replace(/\n$/, ''))
      })
      .catch(() => {})
    getTags()
      .then(setTags)
      .catch(() => {})
  }, [])

  // Debounced lint on every edit.
  useEffect(() => {
    clearTimeout(lintTimer.current)
    lintTimer.current = setTimeout(() => {
      lint(script)
        .then(setResult)
        .catch(() => {})
    }, 220)
    return () => clearTimeout(lintTimer.current)
  }, [script])

  const insertAtCaret = useCallback(
    (snippet) => {
      const ta = textareaRef.current
      const start = ta ? ta.selectionStart : script.length
      const end = ta ? ta.selectionEnd : script.length
      const next = script.slice(0, start) + snippet + script.slice(end)
      setScript(next)
      // Restore caret just after the inserted snippet.
      requestAnimationFrame(() => {
        if (!ta) return
        ta.focus()
        const pos = start + snippet.length
        ta.setSelectionRange(pos, pos)
      })
    },
    [script],
  )

  const applyFix = useCallback(
    (f) => {
      if (f.fix == null) return
      const from = offsetOf(script, f.line, f.col_start)
      const to = offsetOf(script, f.line, f.col_end)
      setScript(script.slice(0, from) + f.fix + script.slice(to))
    },
    [script],
  )

  const mock = cfg?.mock ?? true

  return (
    <div className="app">
      <div className="aurora" aria-hidden="true" />
      <header className="topbar">
        <div className="brand">
          <span className="logo">[ ]</span>
          <div>
            <h1>Tagsmith</h1>
            <p>A linter &amp; A/B studio for ElevenLabs v3 audio tags</p>
          </div>
        </div>
        <div className="spacer" />
        <span className={`badge ${mock ? 'mock' : 'live'}`}>
          {mock ? 'demo · mock synth' : 'live · eleven v3'}
        </span>
      </header>

      <div className="layout">
        <div className="col">
          <div className="card">
            <div className="card__head">
              <h2>Script</h2>
              <div className="spacer" />
              <span className="hint">
                {result.stats?.tags ?? 0} tags · {result.stats?.known_tags ?? 0} known
              </span>
            </div>
            <Editor
              value={script}
              onChange={setScript}
              findings={result.findings}
              textareaRef={textareaRef}
            />
            <div className="card__body" style={{ borderTop: '1px solid var(--border)' }}>
              <Palette categories={tags?.categories} onInsert={insertAtCaret} />
            </div>
          </div>

          <Studio scriptLines={script.split('\n')} />
        </div>

        <Problems result={result} onApplyFix={applyFix} />
      </div>
    </div>
  )
}
