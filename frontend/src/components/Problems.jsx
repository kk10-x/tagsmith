// The "Problems" panel — every finding, severity-ranked, with the location and
// a one-click fix when the rule offers a safe replacement.
export default function Problems({ result, onApplyFix }) {
  const findings = result?.findings || []
  const stats = result?.stats || {}

  return (
    <div className="card problems">
      <div className="card__head">
        <h2>Problems</h2>
        <div className="spacer" />
        <div className="counts">
          <span className="count error">{stats.errors ?? 0}</span>
          <span className="count warning">{stats.warnings ?? 0}</span>
          <span className="count info">{stats.info ?? 0}</span>
        </div>
      </div>

      {findings.length === 0 ? (
        <div className="empty">
          <div className="big">✓</div>
          No problems. {stats.tags ? `${stats.tags} tag(s) checked.` : 'Start typing a script.'}
        </div>
      ) : (
        <div className="findings">
          {findings.map((f, i) => (
            <div className="finding" key={i} style={{ '--i': Math.min(i, 12) }}>
              <span className={`finding__dot ${f.severity}`} />
              <div className="finding__body">
                <div className="finding__top">
                  <span className="finding__rule">{f.rule}</span>
                  <span className="finding__loc">
                    {f.line}:{f.col_start + 1}
                  </span>
                </div>
                <div className="finding__msg">{f.message}</div>
                {f.suggestion && <div className="finding__sugg">{f.suggestion}</div>}
                {f.fix != null && (
                  <button className="finding__fix" onClick={() => onApplyFix(f)}>
                    Apply fix → {f.fix === '' ? '(remove)' : f.fix}
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
