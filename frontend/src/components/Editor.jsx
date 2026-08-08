import { useEffect, useMemo, useRef } from 'react'
import { buildBackdrop } from '../lib/highlight.js'

// A textarea layered over a highlight backdrop. The backdrop renders the same
// text with wavy underlines under flagged spans; the textarea sits transparent
// on top so the caret and editing are native. Scroll is mirrored so long
// scripts stay aligned.
export default function Editor({ value, onChange, findings, textareaRef }) {
  const backdropRef = useRef(null)
  const html = useMemo(() => buildBackdrop(value, findings), [value, findings])

  useEffect(() => {
    const ta = textareaRef.current
    const bd = backdropRef.current
    if (!ta || !bd) return
    const sync = () => {
      bd.scrollTop = ta.scrollTop
      bd.scrollLeft = ta.scrollLeft
    }
    ta.addEventListener('scroll', sync)
    return () => ta.removeEventListener('scroll', sync)
  }, [textareaRef])

  return (
    <div className="editor">
      <div
        className="editor__backdrop"
        ref={backdropRef}
        aria-hidden="true"
        dangerouslySetInnerHTML={{ __html: html }}
      />
      <textarea
        ref={textareaRef}
        className="editor__textarea"
        value={value}
        spellCheck={false}
        onChange={(e) => onChange(e.target.value)}
        aria-label="v3 script editor"
      />
    </div>
  )
}
