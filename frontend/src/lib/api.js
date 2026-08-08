// Thin fetch wrappers around the backend. Relative paths work in dev (Vite
// proxy) and in the container (SPA served by the backend).

export async function getConfig() {
  const r = await fetch('/api/config')
  if (!r.ok) throw new Error('config failed')
  return r.json()
}

export async function getTags() {
  const r = await fetch('/api/tags')
  if (!r.ok) throw new Error('tags failed')
  return r.json()
}

export async function lint(script) {
  const r = await fetch('/api/lint', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ script }),
  })
  if (!r.ok) throw new Error('lint failed')
  return r.json()
}

// Returns an object URL for the synthesized audio plus whether it was live.
export async function synth(text, variant) {
  const r = await fetch('/api/synth', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ text, variant }),
  })
  if (!r.ok) throw new Error('synth failed')
  const blob = await r.blob()
  return {
    url: URL.createObjectURL(blob),
    live: r.headers.get('X-Tagsmith-Live') === 'true',
  }
}
