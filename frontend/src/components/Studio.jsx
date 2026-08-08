import { useState } from 'react'
import { synth } from '../lib/api.js'
import Waveform from './Waveform.jsx'

// The A/B studio: pick a line from the script, tweak two tagged variants, and
// synthesize both to compare how the tags change the delivery. In mock mode the
// audio is a deterministic tag-aware tone, so the comparison still works with
// no API key.
export default function Studio({ scriptLines }) {
  const [a, setA] = useState('[whispers] We need to talk about the numbers.')
  const [b, setB] = useState('[shouts] We need to talk about the numbers!')
  const [audioA, setAudioA] = useState(null)
  const [audioB, setAudioB] = useState(null)
  const [busy, setBusy] = useState(false)

  // Offer the script's non-empty lines as quick-fill options.
  const options = scriptLines.filter((l) => l.trim().length > 0)

  const generate = async () => {
    setBusy(true)
    try {
      const [ra, rb] = await Promise.all([synth(a, 'A'), synth(b, 'B')])
      setAudioA(ra.url)
      setAudioB(rb.url)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="card">
      <div className="card__head">
        <h2>A/B Studio</h2>
        <div className="spacer" />
        <span className="hint">Compare two takes of the same line</span>
      </div>
      <div className="card__body">
        <select
          className="studio__lines"
          defaultValue=""
          onChange={(e) => {
            if (e.target.value) {
              setA(e.target.value)
              setB(e.target.value)
            }
          }}
        >
          <option value="">Prefill both variants from a script line…</option>
          {options.map((l, i) => (
            <option key={i} value={l}>
              {l.length > 70 ? l.slice(0, 70) + '…' : l}
            </option>
          ))}
        </select>

        <div className="ab">
          <Variant tag="A" text={a} setText={setA} audio={audioA} />
          <Variant tag="B" text={b} setText={setB} audio={audioB} />
        </div>

        <div style={{ marginTop: 14 }}>
          <button
            className={`btn-accent${busy ? ' busy' : ''}`}
            onClick={generate}
            disabled={busy}
          >
            {busy ? 'Synthesizing…' : 'Generate A / B'}
          </button>
        </div>
      </div>
    </div>
  )
}

function Variant({ tag, text, setText, audio }) {
  return (
    <div className={`variant ${tag.toLowerCase()}`}>
      <div className="variant__head">
        <span className="variant__tag">{tag}</span>
        <span className="hint">Variant {tag}</span>
      </div>
      <div className="variant__body">
        <textarea value={text} onChange={(e) => setText(e.target.value)} />
        {audio ? (
          <Waveform url={audio} />
        ) : (
          <div className="hint" style={{ marginTop: 10 }}>
            Not generated yet.
          </div>
        )}
      </div>
    </div>
  )
}
