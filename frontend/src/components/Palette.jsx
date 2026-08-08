// Clickable dictionary of known tags, grouped by category. Clicking a chip
// inserts the tag at the caret — a quick way to write valid tags.
export default function Palette({ categories, onInsert }) {
  if (!categories) return null
  return (
    <div>
      {Object.entries(categories).map(([cat, tags]) => (
        <div className="palette__group" key={cat}>
          <div className="palette__label">{cat}</div>
          <div className="palette">
            {tags.map((t) => (
              <button
                key={t}
                className="chip"
                title={`Insert [${t}]`}
                onClick={() => onInsert(`[${t}]`)}
              >
                {t}
              </button>
            ))}
          </div>
        </div>
      ))}
    </div>
  )
}
